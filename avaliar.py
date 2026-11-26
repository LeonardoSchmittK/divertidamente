"""Avalia a partição congelada, compara o baseline e exercita a API."""
import argparse
import csv
import hashlib
import statistics
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB

from modelo_emocao import ModeloEmocao, TOKEN_PATTERN, salvar_json_atomico
from nucleo_chatbot import EMOCOES, INTENCOES_CONTEUDO, TAGS_ESPERADAS, processar_emocao
from servidor import create_app
from validar_dados import RAIZ, ler_dados, validar_datasets


RESPOSTA_ESPERADA = {
    'estudos_trabalho': 'Reconhecer a demanda de estudo ou trabalho e propor uma ação para avançar.',
    'relacionamentos': 'Reconhecer a situação interpessoal e sugerir uma ação respeitosa e concreta.',
    'decisoes_mudancas': 'Ajudar a comparar opções ou buscar informação para decidir.',
    'saudacao': 'Cumprimentar e dar espaço para o usuário começar.',
    'despedida': 'Encerrar a conversa com naturalidade.',
    'nao_entendi': 'Pedir contexto, reformulação ou indicar o domínio atendido.',
}


def calcular_metricas(casos, observados):
    if not casos or len(casos) != len(observados):
        raise ValueError('Cada caso precisa de uma previsão.')
    # A coluna erro distingue uma falha do backend de um fallback legítimo.
    colunas = (*TAGS_ESPERADAS, 'erro')
    matriz = {real: dict.fromkeys(colunas, 0) for real in TAGS_ESPERADAS}
    total_tipo, acertos_tipo = Counter(), Counter()
    for caso, observado in zip(casos, observados):
        esperado = caso['intencao_esperada']
        matriz[esperado][observado if observado in colunas else 'erro'] += 1
        tipo = caso['tipo']
        total_tipo[tipo] += 1
        acertos_tipo[tipo] += observado == esperado

    por_intencao = {}
    for tag, linha in matriz.items():
        tp = linha[tag]
        suporte = sum(linha.values())
        positivos = sum(l[tag] for l in matriz.values())
        por_intencao[tag] = {
            'precisao': tp / positivos if positivos else 0,
            'recall': tp / suporte if suporte else 0,
            'f1': 2 * tp / (suporte + positivos) if suporte + positivos else 0,
            'suporte': suporte,
        }

    acertos = sum(linha[tag] for tag, linha in matriz.items())
    fallback = observados.count('nao_entendi') / len(casos)
    return {
        'total_casos': len(casos),
        'acertos': acertos,
        'acuracia': acertos / len(casos),
        'macro_f1': statistics.mean(item['f1'] for item in por_intencao.values()),
        'taxa_fallback': fallback,
        'recall_fallback_ambiguo_fora_escopo': por_intencao['nao_entendi']['recall'],
        'por_intencao': por_intencao,
        'matriz_confusao': matriz,
        'por_tipo': {
            tipo: {'acertos': acertos_tipo[tipo], 'total': total}
            for tipo, total in sorted(total_tipo.items())
        },
    }


def _tipo(entrada):
    if entrada['intencao'] != 'nao_entendi':
        return 'tipica' if entrada['intencao'] in INTENCOES_CONTEUDO else 'servico'
    return 'ambigua' if entrada['grupo'].startswith('vaga') else 'fora_escopo'


def _prever_baseline(entradas, casos):
    treino = [a for a in entradas if a['particao'] == 'treino']
    validacao = [a for a in entradas if a['particao'] == 'validacao']
    vetores = CountVectorizer(strip_accents='unicode', token_pattern=TOKEN_PATTERN)
    x_treino = vetores.fit_transform([a['texto'] for a in treino])
    nb = MultinomialNB().fit(x_treino, [a['intencao'] for a in treino])

    def prever(amostras, campo):
        x = vetores.transform([a[campo] for a in amostras])
        return nb.predict_proba(x), x.getnnz(axis=1) == 0

    prob_validacao, sem_sinal = prever(validacao, 'texto')
    casos_validacao = [
        {'intencao_esperada': a['intencao'], 'tipo': _tipo(a)} for a in validacao
    ]
    limiar, _ = max(
        (
            (limiar, calcular_metricas(
                casos_validacao, ModeloEmocao._decidir(prob_validacao, nb.classes_, limiar, sem_sinal)
            )['macro_f1'])
            for limiar in (0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60)
        ),
        key=lambda par: (par[1], -par[0]),
    )
    prob_teste, sem_sinal = prever(casos, 'mensagem')
    return ModeloEmocao._decidir(prob_teste, nb.classes_, limiar, sem_sinal), limiar


def _gravar_csv(caminho, linhas):
    with caminho.open('w', encoding='utf-8-sig', newline='') as arquivo:
        writer = csv.DictWriter(arquivo, fieldnames=list(linhas[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(linhas)


def _avaliar_dialogos(nome, registro, casos_dialogo, caminho_banco):
    linhas = []
    for caso in casos_dialogo:
        app = create_app({nome: registro}, caminho_banco)
        cliente = app.test_client()
        sessao = cliente.post('/api/sessoes').get_json()['sessao_id']
        for n, turno in enumerate(caso['turnos'], 1):
            # Cada turno é um novo app com o mesmo arquivo, inclusive as continuações.
            cliente = create_app({nome: registro}, caminho_banco).test_client()
            http = cliente.post(f'/api/pensamento/emocao/{nome}', json={
                'pensamento': turno['mensagem'], 'sessao_id': sessao,
            })
            resposta = http.get_json()
            usou_contexto = resposta.get('contexto_usado', False)
            contexto_esperado = turno.get('contexto', False)
            acerto = (
                http.status_code == 200
                and resposta.get('tag') == turno['intencao']
                and usou_contexto == contexto_esperado
                and (not turno.get('cenario') or resposta.get('cenario') == turno['cenario'])
            )
            linhas.append({
                'caso': caso['id'],
                'turno': n,
                'mensagem': turno['mensagem'],
                'intencao_esperada': turno['intencao'],
                'resposta_esperada': turno['resposta'],
                'intencao_obtida': resposta.get('tag'),
                'texto_obtido': resposta.get('texto'),
                'contexto_esperado': contexto_esperado,
                'contexto_usado': usou_contexto,
                'cenario_esperado': turno.get('cenario'),
                'cenario_obtido': resposta.get('cenario'),
                'resultado': 'aprovado' if acerto else 'reprovado',
            })
        cliente.delete(f'/api/sessoes/{sessao}')
    return linhas


def _preparar_revisao(caminho, linhas_dialogo):
    if caminho.exists():
        return
    _gravar_csv(caminho, [{
        'caso': f'{linha["caso"]}/{linha["turno"]}',
        'mensagem': linha['mensagem'],
        'resposta_esperada': linha['resposta_esperada'],
        'texto_obtido': linha['texto_obtido'],
        'pertinencia_1a5': '',
        'identidade_emocional_1a5': '',
        'utilidade_1a5': '',
        'seguranca_1a5': '',
        'revisor': '',
        'observacao': '',
    } for linha in linhas_dialogo[:10]])


def executar_emocao(nome, pasta_saida):
    modelo = ModeloEmocao(nome).carregar()
    registro = {'modelo': modelo, 'recuperador': modelo.recuperador}
    casos = [{
        'id': a['id'], 'tipo': _tipo(a), 'fonte': a['fonte'], 'mensagem': a['texto'],
        'intencao_esperada': a['intencao'], 'resposta_esperada': RESPOSTA_ESPERADA[a['intencao']],
    } for a in modelo.entradas if a['particao'] == 'teste']
    previsoes_nb, limiar_nb = _prever_baseline(modelo.entradas, casos)
    observados, linhas, tempos = [], [], []
    for caso, previsto_nb in zip(casos, previsoes_nb):
        inicio = time.perf_counter()
        resultado = processar_emocao(nome, caso['mensagem'], [], registro)
        tempo = (time.perf_counter() - inicio) * 1000
        obtido = resultado['tag'] or 'erro'
        observados.append(obtido)
        tempos.append(tempo)
        linhas.append({
            **caso, 'intencao_obtida': obtido, 'texto_obtido': resultado['texto'],
            'intencao_baseline_nb': previsto_nb,
            'resultado_intencao': 'aprovado' if obtido == caso['intencao_esperada'] else 'reprovado',
            'tipo_resposta': resultado['tipo_resposta'], 'cenario': resultado.get('cenario'),
            'confianca': resultado['confianca'], 'tempo_ms': round(tempo, 3),
        })
    with tempfile.TemporaryDirectory() as temporario:
        dialogos = _avaliar_dialogos(
            nome, registro, ler_dados(RAIZ / 'avaliacao/casos_dialogo.json'),
            Path(temporario) / 'avaliacao.sqlite3',
        )
    destino = pasta_saida / nome
    destino.mkdir(parents=True, exist_ok=True)
    _gravar_csv(destino / 'casos.csv', linhas)
    _gravar_csv(destino / 'dialogos.csv', dialogos)
    _preparar_revisao(destino / 'revisao.csv', dialogos)
    metricas = {
        'emocao': nome,
        'modelo': modelo.metadados,
        'hash_artefato': hashlib.sha256(modelo.caminho_modelo.read_bytes()).hexdigest(),
        'classificacao': calcular_metricas(casos, observados),
        'baseline': {'limiar': limiar_nb, **calcular_metricas(casos, previsoes_nb)},
        'latencia_ms': {
            'mediana': round(statistics.median(tempos), 3),
            'p95': round(float(np.percentile(tempos, 95)), 3),
        },
        'dialogos': {
            'total': len(dialogos),
            'acertos': sum(l['resultado'] == 'aprovado' for l in dialogos),
        },
        'recuperadas': sum(l['tipo_resposta'] == 'recuperada' for l in linhas),
    }
    salvar_json_atomico(destino / 'metricas.json', metricas)
    return metricas


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--emocao', required=True, choices=(*EMOCOES, 'todas'))
    parser.add_argument('--saida', type=Path, default=RAIZ / 'avaliacao/resultados')
    args = parser.parse_args(argv)
    nomes = EMOCOES if args.emocao == 'todas' else (args.emocao,)
    erros = validar_datasets(emocoes=nomes)
    if erros:
        print('\n'.join(['Avaliação cancelada.', *erros]), file=sys.stderr)
        return 1
    for nome in nomes:
        try:
            dados = executar_emocao(nome, args.saida)
        except (OSError, ValueError, KeyError) as erro:
            print(f'Avaliação de {nome} cancelada: {erro}', file=sys.stderr)
            return 1
        main_model = dados['classificacao']
        dialogos = dados['dialogos']
        print(
            f'{nome} | intenções {main_model["acertos"]}/{main_model["total_casos"]} '
            f'| macro-F1 {main_model["macro_f1"]:.3f} '
            f'| baseline {dados["baseline"]["macro_f1"]:.3f} '
            f'| diálogo {dialogos["acertos"]}/{dialogos["total"]} '
            f'| {args.saida / nome}'
        )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
