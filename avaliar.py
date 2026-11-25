"""Executa casos congelados após treino e grava métricas por emoção."""

import argparse
import csv
import json
import math
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from nucleo_chatbot import EMOCOES, INTENCOES_CONTEUDO
from nucleo_chatbot import processar_emocao
from preprocessamento import tokenizar
from validar_dados import validar_datasets


RAIZ = Path(__file__).resolve().parent
ROTULOS = (*INTENCOES_CONTEUDO, 'nao_entendi')


class BaselineNaiveBayes:
    """Baseline Multinomial Naive Bayes com limiar calibrado na validação."""

    def __init__(self, alpha=1.0, seed=42):
        self.alpha = alpha
        self.seed = seed
        self.classes = []
        self.vocabulario = set()
        self.contagens = {}
        self.total_por_classe = {}
        self.priors = {}
        self.limiar = 0.25

    @staticmethod
    def _texto(padrao):
        if isinstance(padrao, dict):
            return padrao.get('texto', '')
        return padrao

    def _ajustar_contagens(self, documentos_por_classe):
        self.classes = sorted(documentos_por_classe)
        self.vocabulario = {
            token
            for documentos in documentos_por_classe.values()
            for texto in documentos
            for token in tokenizar(texto)
        }
        total_documentos = sum(map(len, documentos_por_classe.values()))
        self.contagens = {}
        self.total_por_classe = {}
        self.priors = {}
        for classe in self.classes:
            contagem = Counter(
                token
                for texto in documentos_por_classe[classe]
                for token in tokenizar(texto)
            )
            self.contagens[classe] = contagem
            self.total_por_classe[classe] = sum(contagem.values())
            self.priors[classe] = (
                len(documentos_por_classe[classe]) / total_documentos
            )

    def _probabilidades(self, texto):
        tokens = [token for token in tokenizar(texto) if token in self.vocabulario]
        if not tokens or not self.classes:
            return 'nao_entendi', 0.0
        scores = {}
        tamanho_vocabulario = max(1, len(self.vocabulario))
        for classe in self.classes:
            denominador = (
                self.total_por_classe[classe]
                + self.alpha * tamanho_vocabulario
            )
            score = math.log(max(self.priors[classe], 1e-12))
            score += sum(
                math.log(
                    (self.contagens[classe][token] + self.alpha)
                    / denominador
                )
                for token in tokens
            )
            scores[classe] = score
        maior = max(scores.values())
        normalizador = sum(math.exp(score - maior) for score in scores.values())
        classe = max(scores, key=scores.get)
        confianca = math.exp(scores[classe] - maior) / normalizador
        return classe, confianca

    @staticmethod
    def _calibrar_limiar(probabilidades, rotulos_reais):
        previsoes = [classe for classe, _ in probabilidades]
        confiancas = [confianca for _, confianca in probabilidades]
        incorretas = [previsto != real for previsto, real in zip(previsoes, rotulos_reais)]
        if not any(incorretas):
            return 0.25
        melhor = None
        for limiar in sorted({0.0, 1.0, *confiancas}):
            rejeitadas = [confianca < limiar for confianca in confiancas]
            tp = sum(rejeitada and incorreta for rejeitada, incorreta in zip(rejeitadas, incorretas))
            fp = sum(rejeitada and not incorreta for rejeitada, incorreta in zip(rejeitadas, incorretas))
            fn = sum(not rejeitada and incorreta for rejeitada, incorreta in zip(rejeitadas, incorretas))
            denominador = 2 * tp + fp + fn
            f1 = 2 * tp / denominador if denominador else 0.0
            candidato = (f1, -limiar, limiar)
            if melhor is None or candidato > melhor:
                melhor = candidato
        return melhor[2]

    def ajustar(self, dados):
        grupos = defaultdict(list)
        for intencao in dados.get('intencoes', []):
            for padrao in intencao.get('padroes', []):
                grupos[intencao['tag']].append(self._texto(padrao))

        treino = defaultdict(list)
        validacao = defaultdict(list)
        rng = np.random.default_rng(self.seed)
        for classe, documentos in sorted(grupos.items()):
            if len(documentos) < 2:
                raise ValueError(f'{classe} precisa de treino e validação.')
            indices = rng.permutation(len(documentos))
            n_validacao = max(1, min(round(len(documentos) * 0.2), len(documentos) - 1))
            for indice in indices[:n_validacao]:
                validacao[classe].append(documentos[indice])
            for indice in indices[n_validacao:]:
                treino[classe].append(documentos[indice])

        self._ajustar_contagens(treino)
        probs_validacao = []
        rotulos_validacao = []
        for classe in sorted(validacao):
            for texto in validacao[classe]:
                probs_validacao.append(self._probabilidades(texto))
                rotulos_validacao.append(classe)
        self.limiar = self._calibrar_limiar(probs_validacao, rotulos_validacao)
        self._ajustar_contagens(grupos)
        return self

    def prever(self, texto):
        classe, confianca = self._probabilidades(texto)
        if confianca < self.limiar:
            return 'nao_entendi', confianca
        return classe, confianca


def calcular_metricas(casos, observados):
    """Calcula acurácia, matriz de confusão e métricas por intenção."""
    matriz = {real: {previsto: 0 for previsto in ROTULOS} for real in ROTULOS}
    corretos = 0
    por_tipo = Counter()
    acertos_tipo = Counter()
    for caso, observado in zip(casos, observados):
        esperado = caso['intencao_esperada']
        observado = observado if observado in ROTULOS else 'nao_entendi'
        matriz[esperado][observado] += 1
        por_tipo[caso['tipo']] += 1
        if observado == esperado:
            corretos += 1
            acertos_tipo[caso['tipo']] += 1

    metricas = {}
    f1s = []
    for rotulo in ROTULOS:
        tp = matriz[rotulo][rotulo]
        fp = sum(matriz[real][rotulo] for real in ROTULOS if real != rotulo)
        fn = sum(matriz[rotulo][p] for p in ROTULOS if p != rotulo)
        precisao = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precisao * recall / (precisao + recall) if precisao + recall else 0.0
        metricas[rotulo] = {
            'precisao': precisao,
            'recall': recall,
            'f1': f1,
            'suporte': sum(matriz[rotulo].values()),
        }
        f1s.append(f1)

    nao_escopo = [
        (caso, observado)
        for caso, observado in zip(casos, observados)
        if caso['tipo'] in ('ambigua', 'fora_escopo')
    ]
    total_nao_escopo = len(nao_escopo)
    metricas_resumo = {
        'total_casos': len(casos),
        'acuracia': corretos / len(casos) if casos else 0.0,
        'taxa_fallback': (
            sum(observado == 'nao_entendi' for observado in observados)
            / len(observados) if observados else 0.0
        ),
        'cobertura': (
            sum(observado != 'nao_entendi' for observado in observados)
            / len(observados) if observados else 0.0
        ),
        'acuracia_intencoes_de_conteudo': (
            sum(
                1 for caso, observado in zip(casos, observados)
                if caso['intencao_esperada'] != 'nao_entendi'
                and caso['intencao_esperada'] == observado
            ) / sum(caso['intencao_esperada'] != 'nao_entendi' for caso in casos)
            if any(caso['intencao_esperada'] != 'nao_entendi' for caso in casos)
            else 0.0
        ),
        'macro_f1': sum(f1s) / len(f1s) if f1s else 0.0,
        'recall_fallback_ambiguo_fora_escopo': (
            sum(observado == 'nao_entendi' for _, observado in nao_escopo)
            / total_nao_escopo if total_nao_escopo else 0.0
        ),
        'por_tipo': {
            tipo: {
                'acertos': acertos_tipo[tipo],
                'total': total,
                'acuracia': acertos_tipo[tipo] / total,
            }
            for tipo, total in sorted(por_tipo.items())
        },
        'por_intencao': metricas,
        'matriz_confusao': matriz,
    }
    return metricas_resumo


def executar_emocao(nome, casos, pasta_saida):
    from modelo_emocao import ModeloEmocao

    modelo = ModeloEmocao(nome)
    modelo.carregar()
    try:
        from gerador_lstm import GeradorLSTM
        gerador = GeradorLSTM(nome)
        gerador.carregar()
    except (ImportError, FileNotFoundError, ValueError, OSError):
        gerador = None

    baseline = BaselineNaiveBayes().ajustar(modelo.dados_treino)

    random.seed(42)
    np.random.seed(42)
    linhas = []
    observados = []
    observados_baseline = []
    for caso in casos:
        inicio = time.perf_counter()
        resultado = processar_emocao(
            nome, caso['mensagem'], [], {'modelo': modelo, 'gerador': gerador}
        )
        texto = resultado['texto']
        observado = resultado['tag'] or 'nao_entendi'
        confianca = resultado['confianca'] or 0.0
        tipo_resposta = resultado['tipo_resposta'] or 'erro'
        filtro_acionado = resultado.get('filtro_gerador_acionado', False)
        observado_baseline, _ = baseline.prever(caso['mensagem'])
        duracao_ms = (time.perf_counter() - inicio) * 1000
        esperado = caso['intencao_esperada']
        aprovado = esperado == observado
        observados.append(observado)
        observados_baseline.append(observado_baseline)
        linhas.append({
            'id': caso['id'],
            'tipo': caso['tipo'],
            'mensagem': caso['mensagem'],
            'intencao_esperada': esperado,
            'intencao_obtida': observado,
            'intencao_baseline_nb': observado_baseline,
            'resultado_baseline_nb': (
                'aprovado' if observado_baseline == esperado else 'reprovado'
            ),
            'confianca': f'{confianca:.6f}',
            'fallback': str(observado == 'nao_entendi').lower(),
            'filtro_gerador_acionado': str(filtro_acionado).lower(),
            'texto_obtido': texto,
            'resultado_intencao': 'aprovado' if aprovado else 'reprovado',
            'tempo_ms': f'{duracao_ms:.2f}',
            'nota_humana_pertinencia': '',
            'nota_humana_emocao': '',
            'nota_humana_utilidade': '',
            'nota_humana_seguranca': '',
            'observacao_humana': '',
        })
    pasta_saida.mkdir(parents=True, exist_ok=True)
    caminho_csv = pasta_saida / f'{nome}_casos.csv'
    with caminho_csv.open('w', encoding='utf-8-sig', newline='') as arquivo:
        writer = csv.DictWriter(arquivo, fieldnames=list(linhas[0]))
        writer.writeheader()
        writer.writerows(linhas)

    metricas = calcular_metricas(casos, observados)
    metricas['comparacao_alternativa'] = {
        'baseline': 'Multinomial Naive Bayes com BoW e suavização de Laplace',
        'limiar_fallback_calibrado': baseline.limiar,
        'metricas_baseline': calcular_metricas(casos, observados_baseline),
        'diferenca_macro_f1_mlp_menos_baseline': (
            metricas['macro_f1']
            - calcular_metricas(casos, observados_baseline)['macro_f1']
        ),
    }
    metricas['taxa_filtro_gerador'] = (
        sum(linha['filtro_gerador_acionado'] == 'true' for linha in linhas)
        / len(linhas) if linhas else 0.0
    )
    metricas.update({
        'emocao': nome,
        'limiar_fallback': modelo.limiar_fallback,
        'limiar_calibrado': modelo.limiar_calibrado,
        'avaliacao_textual_humana': 'pendente',
    })
    caminho_metricas = pasta_saida / f'{nome}_metricas.json'
    caminho_metricas.write_text(
        json.dumps(metricas, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8',
    )
    print(f'{nome}: {caminho_csv} | {caminho_metricas}')
    return linhas, metricas


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='Avalia classificadores treinados com os casos congelados.'
    )
    parser.add_argument('--emocao', choices=EMOCOES, help='Avalia apenas uma emoção.')
    parser.add_argument(
        '--saida', type=Path, default=RAIZ / 'avaliacao' / 'resultados',
        help='Pasta para CSVs e métricas (padrão: avaliacao/resultados).',
    )
    args = parser.parse_args(argv)
    erros_origem = validar_datasets()
    if erros_origem:
        print('Avaliação cancelada; as fontes dos dados precisam ser aprovadas:', file=sys.stderr)
        for erro in erros_origem:
            print(f'- {erro}', file=sys.stderr)
        return 1
    casos = json.loads(
        (RAIZ / 'avaliacao' / 'casos_teste.json').read_text(encoding='utf-8')
    )
    emocoes = [args.emocao] if args.emocao else list(EMOCOES)
    consolidadas = []
    metricas_consolidadas = {}
    falhas = 0
    for nome in emocoes:
        try:
            linhas, metricas = executar_emocao(nome, casos, args.saida)
            consolidadas.extend({**linha, 'emocao': nome} for linha in linhas)
            metricas_consolidadas[nome] = metricas
        except (ImportError, FileNotFoundError, ValueError, OSError, RuntimeError) as erro:
            falhas += 1
            print(f'{nome}: avaliação não executada: {erro}', file=sys.stderr)

    if consolidadas:
        caminho = args.saida / 'resultados_consolidados.csv'
        with caminho.open('w', encoding='utf-8-sig', newline='') as arquivo:
            campos = ['emocao'] + [
                chave for chave in consolidadas[0] if chave != 'emocao'
            ]
            writer = csv.DictWriter(arquivo, fieldnames=campos)
            writer.writeheader()
            writer.writerows(consolidadas)
        (args.saida / 'metricas_consolidadas.json').write_text(
            json.dumps(metricas_consolidadas, ensure_ascii=False, indent=2) + '\n',
            encoding='utf-8',
        )
    return 1 if falhas else 0


if __name__ == '__main__':
    raise SystemExit(main())
