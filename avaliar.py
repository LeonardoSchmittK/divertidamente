"""Executa casos congelados após treino e grava métricas por emoção."""

import argparse
import csv
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

from nucleo_chatbot import EMOCOES, INTENCOES_CONTEUDO


RAIZ = Path(__file__).resolve().parent
ROTULOS = (*INTENCOES_CONTEUDO, 'nao_entendi')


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
    from gerador_lstm import GeradorLSTM
    from modelo_emocao import INTENCOES_SIMPLES, ModeloEmocao

    modelo = ModeloEmocao(nome)
    modelo.carregar()
    gerador = GeradorLSTM(nome)
    try:
        gerador.carregar()
    except (FileNotFoundError, ValueError, OSError):
        gerador = None

    random.seed(42)
    np.random.seed(42)
    linhas = []
    observados = []
    for caso in casos:
        inicio = time.perf_counter()
        texto, observado, confianca = modelo.prever(caso['mensagem'])
        tipo_resposta = 'fallback' if observado == 'nao_entendi' else 'cadastrada'
        if observado not in INTENCOES_SIMPLES and gerador is not None:
            try:
                texto = gerador.gerar(
                    caso['mensagem'], intencao=observado, temperatura=0
                )
                tipo_resposta = 'lstm'
            except (RuntimeError, ValueError, KeyError):
                texto = modelo.responder_intencao(observado) or texto
        duracao_ms = (time.perf_counter() - inicio) * 1000
        esperado = caso['intencao_esperada']
        aprovado = esperado == observado
        observados.append(observado)
        linhas.append({
            'id': caso['id'],
            'tipo': caso['tipo'],
            'mensagem': caso['mensagem'],
            'intencao_esperada': esperado,
            'intencao_obtida': observado,
            'confianca': f'{confianca:.6f}',
            'fallback': str(observado == 'nao_entendi').lower(),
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


def main():
    parser = argparse.ArgumentParser(
        description='Avalia classificadores treinados com os casos congelados.'
    )
    parser.add_argument('--emocao', choices=EMOCOES, help='Avalia apenas uma emoção.')
    parser.add_argument(
        '--saida', type=Path, default=RAIZ / 'avaliacao' / 'resultados',
        help='Pasta para CSVs e métricas (padrão: avaliacao/resultados).',
    )
    args = parser.parse_args()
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
        except (FileNotFoundError, ValueError, OSError, RuntimeError) as erro:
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
