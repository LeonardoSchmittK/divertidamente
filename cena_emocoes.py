"""Organiza as reações das emoções e inclui réplicas autorais quando cabem na cena."""

import json
import logging
from collections import Counter
from functools import cache
from pathlib import Path

from nucleo_chatbot import INTENCOES_CONTEUDO


ORDEM_REACOES = ('alegria', 'raiva', 'medo', 'nojinho', 'tristeza', 'ansiedade')
PAUSA_REACAO_MS = 420
PAUSA_REPLICA_MS = 260
TEMPO_MINIMO_MS = 1600
TEMPO_POR_PALAVRA_MS = 210
CAMINHO_ROTEIROS = Path(__file__).resolve().parent / 'dados' / 'roteiro_cenas.json'


@cache
def _roteiros():
    try:
        with CAMINHO_ROTEIROS.open(encoding='utf-8') as arquivo:
            return json.load(arquivo)
    except (OSError, ValueError) as erro:
        logging.warning('Roteiro de cenas indisponível (%s).', type(erro).__name__)
        return {}


def _escolher_roteiro(reacoes):
    if len(reacoes) < len(ORDEM_REACOES) or any(
        resposta.get('tag') not in INTENCOES_CONTEUDO for resposta in reacoes.values()
    ):
        return None, ()

    cenarios_por_emocao = {
        emocao: resposta.get('cenario')
        for emocao, resposta in reacoes.items()
        if resposta.get('tipo_resposta') == 'recuperada' and resposta.get('cenario')
    }
    cenarios = Counter(cenarios_por_emocao.values())
    if not cenarios:
        return None, ()

    gancho, total = cenarios.most_common(1)[0]
    replicas = _roteiros().get(gancho)
    if total <= len(reacoes) // 2 or not replicas:
        return None, ()

    # As duas pontas precisam ter falado do mesmo assunto para citar uma à outra.
    if any(
        cenarios_por_emocao.get(replica[personagem]) != gancho
        for replica in replicas
        for personagem in ('emocao', 'alvo')
    ):
        return None, ()
    return gancho, replicas


def montar_cena(respostas):
    """Monta a linha do tempo em milissegundos, sem atrasar a resposta da API."""
    if any(resposta.get('status') == 'encaminhamento' for resposta in respostas.values()):
        return {'gancho': None, 'eventos': [], 'duracao_ms': 0}

    reacoes = {
        emocao: resposta
        for emocao, resposta in respostas.items()
        if emocao in ORDEM_REACOES and resposta.get('status') == 'pronto'
        and isinstance(resposta.get('texto'), str) and resposta['texto'].strip()
    }
    gancho, replicas = _escolher_roteiro(reacoes)
    ordem = ORDEM_REACOES
    if replicas:
        # A primeira réplica entra logo depois da reação à qual responde.
        alvo = replicas[0]['alvo']
        ordem = tuple(emocao for emocao in ordem if emocao != alvo) + (alvo,)

    falas = [
        {'tipo': 'reacao', 'emocao': emocao, 'texto': reacoes[emocao]['texto']}
        for emocao in ordem if emocao in reacoes
    ]
    falas.extend({'tipo': 'replica', **replica} for replica in replicas)

    eventos = []
    relogio = 0
    for fala in falas:
        if eventos:
            relogio += PAUSA_REPLICA_MS if fala['tipo'] == 'replica' else PAUSA_REACAO_MS
        duracao = max(TEMPO_MINIMO_MS, len(fala['texto'].split()) * TEMPO_POR_PALAVRA_MS)
        eventos.append({**fala, 'inicio_ms': relogio, 'duracao_ms': duracao})
        relogio += duracao
    return {'gancho': gancho, 'eventos': eventos, 'duracao_ms': relogio}
