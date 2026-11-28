"""Classificador logístico e recuperação TF-IDF de respostas por emoção."""
import hashlib
import json
import os
import tempfile
from itertools import chain
from pathlib import Path

import numpy as np
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import FeatureUnion

from nucleo_chatbot import TAGS_ESPERADAS
from validar_dados import RAIZ, ler_dados, normalizar_texto, validar_cenarios, validar_respostas

VERSAO_MODELO = 1
TOKEN_PATTERN = r'(?u)\b\w+\b'


def vetorizar():
    return FeatureUnion([
        ('palavras', TfidfVectorizer(
            strip_accents='unicode', ngram_range=(1, 2), token_pattern=TOKEN_PATTERN,
            sublinear_tf=True,
        )),
        ('caracteres', TfidfVectorizer(
            strip_accents='unicode', analyzer='char_wb', ngram_range=(3, 5),
            min_df=2, sublinear_tf=True,
        )),
    ], transformer_weights={'caracteres': 0.7})


def salvar_json_atomico(caminho, dados):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode='w', encoding='utf-8', dir=caminho.parent, delete=False, newline='\n',
    ) as temporario:
        arquivo = Path(temporario.name)
    try:
        arquivo.write_text(
            json.dumps(dados, ensure_ascii=False, separators=(',', ':')) + '\n',
            encoding='utf-8', newline='\n',
        )
        os.replace(arquivo, caminho)
    finally:
        arquivo.unlink(missing_ok=True)


class ModeloEmocao:
    """Treina em partições fixas e carrega parâmetros numéricos em JSON."""

    def __init__(self, nome_emocao, raiz=RAIZ):
        self.nome = nome_emocao
        self.raiz = Path(raiz)
        self.pasta = self.raiz / 'emocoes' / self.nome
        self.caminho_modelo = self.pasta / 'modelo.json'
        self.passo = vetorizar()
        self.classificador_referencia = None

    def _carregar_bases(self):
        caminho = self.raiz / 'dados/intencoes.json'
        bruto = caminho.read_text(encoding='utf-8')
        self.entradas = json.loads(bruto)
        caminhos = (self.raiz / 'dados/cenarios.json', self.pasta / 'dados_respostas.json')
        textos_base = [p.read_text(encoding='utf-8') for p in caminhos]
        cenarios, respostas = [json.loads(texto) for texto in textos_base]
        erros = validar_cenarios(cenarios)
        if not erros:
            erros = validar_respostas(self.nome, respostas, cenarios)
        if erros:
            raise ValueError('; '.join(erros))
        self.respostas = respostas
        self.hash_treino = hashlib.sha256(bruto.encode()).hexdigest()
        self.hash_base = hashlib.sha256('\0'.join(textos_base).encode()).hexdigest()
        return cenarios

    def _ajustar_vetores(self):
        treino = [a for a in self.entradas if a['particao'] == 'treino']
        textos = [a['texto'] for a in treino]
        self.vocabulario = set(normalizar_texto(' '.join(textos)).split())
        return self.passo.fit_transform(textos), [a['intencao'] for a in treino]

    def _sem_evidencia(self, texto):
        return not self.vocabulario.intersection(normalizar_texto(texto).split())

    def treinar(self, seed=42):
        cenarios = self._carregar_bases()
        x, y = self._ajustar_vetores()
        validacao = [a for a in self.entradas if a['particao'] == 'validacao']
        textos = [a['texto'] for a in validacao]
        reais = [a['intencao'] for a in validacao]
        x_validacao = self.passo.transform(textos)
        sem_evidencia = [self._sem_evidencia(texto) for texto in textos]
        melhor = None
        for regularizacao in (1, 4, 12, 32):
            classificador = LogisticRegression(
                C=regularizacao, max_iter=500, random_state=seed, class_weight='balanced',
            ).fit(x, y)
            probabilidades = classificador.predict_proba(x_validacao)
            for limiar in (0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60):
                previsoes = self._decidir(probabilidades, classificador.classes_, limiar, sem_evidencia)
                macro_f1 = f1_score(reais, previsoes, labels=TAGS_ESPERADAS, average='macro')
                pontuacao = (macro_f1, -regularizacao, -limiar)
                if melhor is None or pontuacao > melhor[0]:
                    melhor = pontuacao, classificador, limiar

        (f1_validacao, _, _), classificador, self.limiar = melhor
        self.classes = tuple(classificador.classes_)
        self.coeficientes = classificador.coef_
        self.intercepto = classificador.intercept_
        self.metadados = {
            'versao': VERSAO_MODELO,
            'sklearn': sklearn.__version__,
            'emocao': self.nome,
            'seed': seed,
            'C': classificador.C,
            'limiar': self.limiar,
            'macro_f1_validacao': round(float(f1_validacao), 6),
            'hash_intencoes': self.hash_treino,
            'hash_respostas_cenarios': self.hash_base,
        }
        self.recuperador = RecuperadorRespostas(cenarios, self.respostas)
        self.classificador_referencia = None
        return self.metadados

    @staticmethod
    def _decidir(probabilidades, classes, limiar, sem_evidencia):
        return [
            'nao_entendi' if sem_sinal or linha.max() < limiar else str(classes[linha.argmax()])
            for linha, sem_sinal in zip(probabilidades, sem_evidencia)
        ]

    def salvar(self):
        salvar_json_atomico(self.caminho_modelo, {
            **self.metadados,
            'classes': self.classes,
            'coeficientes': self.coeficientes.round(10).tolist(),
            'intercepto': self.intercepto.round(10).tolist(),
        })

    def carregar(self):
        dados = ler_dados(self.caminho_modelo)
        if not isinstance(dados, dict):
            raise ValueError('O artefato treinado precisa ser um objeto JSON.')
        cenarios = self._carregar_bases()
        esperado = {
            'versao': VERSAO_MODELO,
            'sklearn': sklearn.__version__,
            'emocao': self.nome,
            'hash_intencoes': self.hash_treino,
            'hash_respostas_cenarios': self.hash_base,
        }
        if any(dados.get(chave) != valor for chave, valor in esperado.items()):
            raise ValueError(f'Pesos incompatíveis. Rode python treinar.py {self.nome}.')
        self.classes = tuple(dados['classes'])
        total = len(TAGS_ESPERADAS)
        if len(self.classes) != total or set(self.classes) != set(TAGS_ESPERADAS):
            raise ValueError('Classes incompatíveis no artefato treinado.')
        x, _ = self._ajustar_vetores()
        self.coeficientes = np.asarray(dados['coeficientes'], dtype=float)
        self.intercepto = np.asarray(dados['intercepto'], dtype=float)
        self.limiar = float(dados['limiar'])
        if (
            self.coeficientes.shape != (total, x.shape[1])
            or self.intercepto.shape != (total,)
            or not np.isfinite(self.coeficientes).all()
            or not np.isfinite(self.intercepto).all()
            or not 0 < self.limiar < 1
        ):
            raise ValueError('Parâmetros inválidos no artefato treinado.')
        self.metadados = {k: v for k, v in dados.items() if k not in (
            'classes', 'coeficientes', 'intercepto',
        )}
        self.recuperador = RecuperadorRespostas(cenarios, self.respostas)
        self.classificador_referencia = None
        return self

    def carregar_base(self, referencia):
        """Usa a intenção do modelo de referência com as falas da própria emoção."""
        cenarios = self._carregar_bases()
        if self.hash_treino != referencia.hash_treino:
            raise ValueError('A base de intenções mudou desde o treino da referência.')
        self.classificador_referencia = referencia
        self.recuperador = RecuperadorRespostas(cenarios, self.respostas)
        return self

    def responder_intencao(self, tag):
        return self.respostas['por_intencao'][tag]

    def classificar(self, texto):
        if self.classificador_referencia is not None:
            return self.classificador_referencia.classificar(texto)
        if self._sem_evidencia(texto):
            return 'nao_entendi', 0.0
        logits = (self.passo.transform([texto]) @ self.coeficientes.T)[0] + self.intercepto
        pesos = np.exp(logits - logits.max())
        probabilidades = pesos / pesos.sum()
        tag, = self._decidir([probabilidades], self.classes, self.limiar, [False])
        return tag, float(probabilidades.max())

    def prever(self, texto):
        tag, confianca = self.classificar(texto)
        return self.responder_intencao(tag), tag, confianca


class RecuperadorRespostas:
    """Busca sinais dos cenários da intenção e devolve a resposta da emoção."""

    LIMIAR = 0.25

    def __init__(self, cenarios, respostas):
        self.respostas = respostas['por_cenario']
        self.continuacoes = respostas['por_continuacao']
        self.vetores = TfidfVectorizer(
            strip_accents='unicode', token_pattern=TOKEN_PATTERN, ngram_range=(1, 2),
        )
        pares = [
            (cenario, sinal)
            for cenario in cenarios
            for sinal in chain(cenario['sinais'], respostas['sinais_por_cenario'][cenario['id']])
        ]
        self.indices, indicios = zip(*pares)
        self.matriz = self.vetores.fit_transform(indicios)

    def continuar(self, intencao):
        return self.continuacoes[intencao]

    def buscar(self, pensamento, intencao):
        consulta = self.vetores.transform([pensamento])
        similaridades = (self.matriz @ consulta.T).toarray().ravel()
        candidatos = [
            (float(score), i) for i, score in enumerate(similaridades)
            if score >= self.LIMIAR and self.indices[i]['intencao'] == intencao
        ]
        if not candidatos:
            return None
        score, indice = max(candidatos, key=lambda item: item[0])
        codigo = self.indices[indice]['id']
        return self.respostas[codigo], codigo, score
