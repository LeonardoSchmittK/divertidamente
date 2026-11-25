"""Regras independentes de framework para o contrato do chatbot."""

from __future__ import annotations

import logging
from datetime import datetime, timezone


EMOCOES = ('raiva', 'alegria', 'tristeza', 'nojinho', 'medo', 'ansiedade')
INTENCOES_CONTEUDO = (
    'estudos_trabalho', 'relacionamentos', 'decisoes_mudancas'
)
INTENCOES_SERVICO = ('saudacao', 'despedida', 'nao_entendi')
TAGS_ESPERADAS = INTENCOES_SERVICO + INTENCOES_CONTEUDO
TAMANHO_MAXIMO_MENSAGEM = 2000
MAXIMO_TURNOS_CONTEXTO = 6
TAMANHO_MAXIMO_TURNO = 600
TAMANHO_MAXIMO_CONTEXTO = 2400


class ErroEntrada(ValueError):
    """Entrada incompatível com o contrato da API."""


def normalizar_contexto(contexto):
    """Valida e limita o contexto opcional sem manter estado entre usuários."""
    if contexto is None:
        return []
    if not isinstance(contexto, list):
        raise ErroEntrada('O campo contexto precisa ser uma lista de turnos.')

    turnos = []
    for turno in contexto[-MAXIMO_TURNOS_CONTEXTO:]:
        if not isinstance(turno, dict):
            raise ErroEntrada('Cada turno do contexto precisa ser um objeto.')
        papel = turno.get('papel', turno.get('role', turno.get('autor', '')))
        texto = turno.get('texto', turno.get('content', ''))
        if papel == 'voce':
            papel = 'user'
        if papel not in ('user', 'assistant'):
            raise ErroEntrada('O papel do turno precisa ser user ou assistant.')
        if not isinstance(texto, str):
            raise ErroEntrada('O texto de cada turno precisa ser uma string.')
        texto = texto.strip()[:TAMANHO_MAXIMO_TURNO]
        if texto:
            turnos.append({'papel': papel, 'texto': texto})

    total = 0
    limitados = []
    for turno in reversed(turnos):
        restante = TAMANHO_MAXIMO_CONTEXTO - total
        if restante <= 0:
            break
        texto = turno['texto'][-restante:]
        limitados.append({'papel': turno['papel'], 'texto': texto})
        total += len(texto)
    return list(reversed(limitados))


def validar_pensamento(dados):
    """Valida payload e retorna mensagem limpa e contexto limitado."""
    if not isinstance(dados, dict):
        raise ErroEntrada('O corpo da requisição precisa ser um objeto JSON.')
    pensamento = dados.get('pensamento')
    if not isinstance(pensamento, str) or not pensamento.strip():
        raise ErroEntrada('Pensamento vazio.')
    pensamento = pensamento.strip()
    if len(pensamento) > TAMANHO_MAXIMO_MENSAGEM:
        raise ErroEntrada(
            f'O pensamento pode ter no máximo {TAMANHO_MAXIMO_MENSAGEM} caracteres.'
        )
    return pensamento, normalizar_contexto(dados.get('contexto'))


def _falar(modelo, gerador, pensamento, contexto):
    """Produz uma saída sem enviar casos de fallback ao gerador neural."""
    resposta, tag, confianca = modelo.prever(pensamento)
    fallback = tag == 'nao_entendi'
    tipo = 'fallback' if fallback else 'cadastrada'

    if not fallback and tag not in INTENCOES_SERVICO and gerador is not None:
        try:
            resposta = gerador.gerar(
                pensamento, intencao=tag, contexto=contexto
            )
            tipo = 'lstm'
        except (RuntimeError, ValueError, KeyError):
            # Uma falha do gerador ainda permite a resposta cadastrada.
            resposta = modelo.responder_intencao(tag) or resposta
            tipo = 'cadastrada'

    return {
        'emocao': modelo.nome,
        'texto': resposta,
        'tag': tag,
        'confianca': float(confianca),
        'tipo_resposta': tipo,
        'status': 'pronto',
    }


def processar_emocao(nome, pensamento, contexto, registro):
    """Executa um modelo se carregado; informa falta de treino por emoção."""
    modelo = registro.get('modelo') if registro else None
    if modelo is None:
        return {
            'emocao': nome,
            'texto': None,
            'tag': None,
            'confianca': None,
            'tipo_resposta': None,
            'status': 'nao_treinado',
            'error': f'O classificador da emoção {nome} ainda não está treinado.',
        }

    try:
        return _falar(
            modelo,
            registro.get('gerador'),
            pensamento,
            contexto,
        )
    except Exception:
        # A exceção concreta é registrada no servidor; não vaza detalhes internos.
        logging.exception('Falha no processamento da emoção %s.', nome)
        return {
            'emocao': nome,
            'texto': None,
            'tag': None,
            'confianca': None,
            'tipo_resposta': None,
            'status': 'erro',
            'error': 'Não foi possível processar esta emoção.',
        }


def estado_emocoes(registros):
    """Retorna um status estável para as seis emoções, mesmo sem pesos."""
    estado = {}
    for nome in EMOCOES:
        registro = registros.get(nome, {})
        classificador = registro.get('modelo') is not None
        gerador = registro.get('gerador') is not None
        estado[nome] = {
            'classificador': classificador,
            'gerador': gerador,
            'disponivel': classificador,
            'status': 'pronto' if classificador else 'nao_treinado',
        }
    return estado


def instante_utc():
    """Timestamp UTC ISO-8601 para respostas agregadas."""
    return datetime.now(timezone.utc).isoformat(timespec='seconds')
