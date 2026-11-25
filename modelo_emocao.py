"""
Classe principal do modelo de emoção.

Cada emoção (raiva, medo, alegria, tristeza, nojinho) é uma instância
de ModeloEmocao que encapsula:
- Construção de rede neural com Keras/TensorFlow
- Treinamento com dados específicos da emoção
- Predição de intenção e geração de resposta
- Integração com a base de conhecimento compartilhada
"""

import os
import sys
import json
import hashlib
import random
from pathlib import Path
import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

from preprocessamento import (
    preparar_dados,
    tokenizar,
    texto_para_bow,
    salvar_preprocessamento,
    carregar_preprocessamento,
)

# Garante que prints com caracteres especiais funcionem no Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Intenções curtas que usam respostas cadastradas em vez da LSTM.
INTENCOES_SIMPLES = ('saudacao', 'despedida', 'nao_entendi')
SEMENTE_TREINO = 42
FRACAO_VALIDACAO = 0.2


class ModeloEmocao:
    """Modelo de classificação de intenção para uma emoção específica."""

    def __init__(self, nome_emocao):
        """
        Args:
            nome_emocao: nome da emoção (ex: 'raiva', 'medo', 'alegria').
        """
        self.nome = nome_emocao
        self.pasta = Path(__file__).resolve().parent / 'emocoes' / nome_emocao
        self.modelo = None
        self.vocabulario = None
        self.tags = None
        self.dados_treino = None
        self.limiar_fallback = 0.25
        self.limiar_calibrado = False
        self.semente_treino = SEMENTE_TREINO

    # ------------------------------------------------------------------ #
    #  Carregamento de dados                                              #
    # ------------------------------------------------------------------ #

    def carregar_dados_treino(self):
        """Carrega o dataset JSON da emoção."""
        caminho = self.pasta / 'dados_treino.json'
        with open(caminho, 'r', encoding='utf-8') as f:
            self.dados_treino = json.load(f)
        return self.dados_treino

    def _hash_dados_treino(self):
        caminho = self.pasta / 'dados_treino.json'
        return hashlib.sha256(caminho.read_bytes()).hexdigest()

    # ------------------------------------------------------------------ #
    #  Construção e treinamento do modelo                                 #
    # ------------------------------------------------------------------ #

    def construir_modelo(self, tam_entrada, tam_saida):
        """
        Constrói a rede neural sequencial com Keras.

        Arquitetura:
            Input(tam_entrada) -> Dense(128, relu) -> Dropout(0.5)
                               -> Dense(64, relu)  -> Dropout(0.5)
                               -> Dense(tam_saida, softmax)
        """
        self.modelo = keras.Sequential([
            layers.Input(shape=(tam_entrada,)),
            layers.Dense(128, activation='relu'),
            layers.Dropout(0.5),
            layers.Dense(64, activation='relu'),
            layers.Dropout(0.5),
            layers.Dense(tam_saida, activation='softmax'),
        ])

        self.modelo.compile(
            optimizer='adam',
            loss='categorical_crossentropy',
            metrics=['accuracy'],
        )

        return self.modelo

    def treinar(self, epochs=200, batch_size=8, seed=SEMENTE_TREINO):
        """
        Pipeline completo de treinamento:
        1. Carrega dados de treino
        2. Prepara bag-of-words e labels
        3. Constrói e treina o modelo

        Args:
            epochs: número de épocas de treinamento.
            batch_size: tamanho do batch.

        Returns:
            Objeto History do Keras com métricas de treino.
        """
        self.carregar_dados_treino()
        self.semente_treino = seed
        random.seed(seed)
        np.random.seed(seed)
        tf.random.set_seed(seed)

        X, y, self.vocabulario, self.tags = preparar_dados(self.dados_treino)

        indices_treino, indices_validacao = self._dividir_dados(y, seed)

        self.construir_modelo(X.shape[1], y.shape[1])

        print(f"\n{'='*50}")
        print(f"🎭  Treinando emoção: {self.nome.upper()}")
        print(f"📊  Vocabulário: {len(self.vocabulario)} palavras")
        print(f"🏷️   Intenções: {len(self.tags)} tags")
        print(f"📝  Exemplos de treino: {len(X)}")
        print(f"{'='*50}\n")

        historico = self.modelo.fit(
            X[indices_treino], y[indices_treino],
            validation_data=(X[indices_validacao], y[indices_validacao]),
            epochs=epochs,
            batch_size=batch_size,
            callbacks=[
                keras.callbacks.EarlyStopping(
                    monitor='val_loss', patience=20, restore_best_weights=True
                )
            ],
            verbose=1,
        )

        probabilidades = self.modelo.predict(
            X[indices_validacao], verbose=0
        )
        indices_reais = np.argmax(y[indices_validacao], axis=1)
        self.limiar_fallback, self.limiar_calibrado = (
            self._calibrar_limiar(probabilidades, indices_reais)
        )

        return historico

    @staticmethod
    def _dividir_dados(y, seed):
        """Cria validação estratificada e determinística por classe."""
        rng = np.random.default_rng(seed)
        indices_treino = []
        indices_validacao = []
        for classe in range(y.shape[1]):
            indices = np.flatnonzero(y[:, classe] == 1)
            if len(indices) < 2:
                raise ValueError(
                    'Cada intenção precisa de ao menos dois padrões para '
                    'treino e validação.'
                )
            indices = rng.permutation(indices)
            quantidade_validacao = max(1, int(round(len(indices) * FRACAO_VALIDACAO)))
            quantidade_validacao = min(quantidade_validacao, len(indices) - 1)
            indices_validacao.extend(indices[:quantidade_validacao])
            indices_treino.extend(indices[quantidade_validacao:])
        return (
            np.array(sorted(indices_treino)),
            np.array(sorted(indices_validacao)),
        )

    @staticmethod
    def _calibrar_limiar(probabilidades, indices_reais):
        """Escolhe um limiar que rejeita previsões erradas na validação."""
        previsoes = np.argmax(probabilidades, axis=1)
        confiancas = np.max(probabilidades, axis=1)
        incorretas = previsoes != indices_reais
        if not np.any(incorretas):
            # Sem erros na validação não há base para calibrar rejeição.
            return 0.25, False

        candidatos = sorted({0.0, 1.0, *map(float, confiancas)})
        melhor = None
        for limiar in candidatos:
            rejeitadas = confiancas < limiar
            verdadeiros_positivos = int(np.sum(rejeitadas & incorretas))
            falsos_positivos = int(np.sum(rejeitadas & ~incorretas))
            falsos_negativos = int(np.sum(~rejeitadas & incorretas))
            denominador = (
                2 * verdadeiros_positivos + falsos_positivos + falsos_negativos
            )
            f1_rejeicao = (
                2 * verdadeiros_positivos / denominador if denominador else 0.0
            )
            candidato = (f1_rejeicao, -limiar, limiar)
            if melhor is None or candidato > melhor:
                melhor = candidato
        return melhor[2], True

    # ------------------------------------------------------------------ #
    #  Persistência                                                       #
    # ------------------------------------------------------------------ #

    def salvar(self):
        """Salva o modelo .keras e o pickle de preprocessamento."""
        caminho_modelo = self.pasta / f'modelo_{self.nome}.keras'
        caminho_prep = self.pasta / f'preprocessamento_{self.nome}.pkl'
        caminho_config = self.pasta / 'configuracao_modelo.json'

        self.pasta.mkdir(parents=True, exist_ok=True)
        self.modelo.save(caminho_modelo)
        salvar_preprocessamento(self.vocabulario, self.tags, caminho_prep)
        with open(caminho_config, 'w', encoding='utf-8') as arquivo:
            json.dump({
                'limiar_fallback': self.limiar_fallback,
                'limiar_calibrado': self.limiar_calibrado,
                'semente_treino': self.semente_treino,
                'fracao_validacao': FRACAO_VALIDACAO,
                'hash_dados_treino': self._hash_dados_treino(),
            }, arquivo, ensure_ascii=False, indent=2)

        print(f"\n✅ Modelo salvo em: {caminho_modelo}")
        print(f"✅ Preprocessamento salvo em: {caminho_prep}")

    def carregar(self):
        """Carrega modelo treinado, preprocessamento e dados."""
        caminho_modelo = self.pasta / f'modelo_{self.nome}.keras'
        caminho_prep = self.pasta / f'preprocessamento_{self.nome}.pkl'

        if not os.path.exists(caminho_modelo):
            raise FileNotFoundError(
                f"Modelo não encontrado: {caminho_modelo}\n"
                f"Treine primeiro com: python treinar.py {self.nome}"
            )

        self.modelo = keras.models.load_model(caminho_modelo)
        self.vocabulario, self.tags = carregar_preprocessamento(caminho_prep)
        self.carregar_dados_treino()
        tags_atuais = [intencao['tag'] for intencao in self.dados_treino['intencoes']]
        if self.tags != tags_atuais:
            raise ValueError(
                f'Pesos de {self.nome} usam tags antigas. Execute novamente '
                f'python treinar.py {self.nome}.'
            )
        caminho_config = self.pasta / 'configuracao_modelo.json'
        if not caminho_config.exists():
            raise ValueError(
                f'Pesos de {self.nome} não têm metadados do treino atual. '
                f'Execute novamente python treinar.py {self.nome}.'
            )
        with open(caminho_config, 'r', encoding='utf-8') as arquivo:
            configuracao = json.load(arquivo)
        if configuracao.get('hash_dados_treino') != self._hash_dados_treino():
            raise ValueError(
                f'Dados de {self.nome} mudaram desde o treino. '
                f'Execute novamente python treinar.py {self.nome}.'
            )
        self.limiar_fallback = float(
            configuracao.get('limiar_fallback', self.limiar_fallback)
        )
        self.limiar_calibrado = bool(
            configuracao.get('limiar_calibrado', False)
        )

    # ------------------------------------------------------------------ #
    #  Predição e resposta                                                #
    # ------------------------------------------------------------------ #

    def prever(self, texto):
        """
        Classifica a intenção do texto e retorna uma resposta no tom da emoção.

        Args:
            texto: pensamento digitado pelo usuário.

        Returns:
            Tupla (resposta, tag, confianca).
        """
        tag, confianca = self.classificar(texto)

        # Um classificador incerto não encaminha lixo para o gerador.
        if confianca < self.limiar_fallback:
            return self._resposta_padrao(), 'nao_entendi', confianca

        resposta = self.responder_intencao(tag)
        if resposta is not None:
            return resposta, tag, confianca

        return self._resposta_padrao(), 'nao_entendi', confianca

    def responder_intencao(self, tag):
        """Escolhe uma resposta cadastrada, ignorando textos provisórios."""
        for intencao in self.dados_treino['intencoes']:
            if intencao['tag'] == tag:
                respostas = [
                    resposta for resposta in intencao['respostas']
                    if 'PREENCHA:' not in resposta
                ]
                if not respostas:
                    return None
                return random.choice(respostas)
        return None

    def classificar(self, texto):
        """Retorna somente a intenção prevista e sua confiança."""
        tokens = tokenizar(texto)
        conhecidos = set(self.vocabulario)
        cobertura = sum(token in conhecidos for token in tokens) / max(1, len(tokens))
        bow = texto_para_bow(texto, self.vocabulario)
        if not np.any(bow) or cobertura < 0.2:
            return 'nao_entendi', 0.0
        resultado = self.modelo.predict(np.array([bow]), verbose=0)[0]

        idx = np.argmax(resultado)
        confianca = float(resultado[idx])
        tag = self.tags[idx]
        return tag, confianca

    def _resposta_padrao(self):
        """Retorna resposta genérica quando a confiança é baixa."""
        for intencao in self.dados_treino['intencoes']:
            if intencao['tag'] in ('nao_entendi', 'desconhecido', 'padrao'):
                return random.choice(intencao['respostas'])
        return 'Não consegui entender. Pode explicar de outro jeito?'
