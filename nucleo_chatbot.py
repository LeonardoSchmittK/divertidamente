"""Regras independentes de framework para o contrato do chatbot."""

from __future__ import annotations

import logging
import re
import unicodedata
from datetime import datetime, timezone


EMOCOES = ('raiva', 'alegria', 'tristeza', 'nojinho', 'medo', 'ansiedade')
INTENCOES_CONTEUDO = (
    'estudos_trabalho', 'relacionamentos', 'decisoes_mudancas', 'cotidiano'
)
INTENCOES_SERVICO = ('saudacao', 'despedida', 'nao_entendi')
TAGS_ESPERADAS = INTENCOES_SERVICO + INTENCOES_CONTEUDO
TAMANHO_MAXIMO_MENSAGEM = 2000
MAXIMO_TURNOS_CONTEXTO = 6
TAMANHO_MAXIMO_TURNO = 600
TAMANHO_MAXIMO_CONTEXTO = 2400
RESPOSTA_ENCAMINHAMENTO = (
    'Esta mensagem pode indicar uma situação de risco. O DivertIA não é um '
    'serviço de emergência e não consegue acionar ajuda por você. Se houver '
    'perigo imediato, ligue para o SAMU pelo 192 ou procure uma UPA/pronto-socorro. '
    'Se puder, chame agora alguém de confiança para ficar com você. O CVV oferece '
    'apoio emocional gratuito pelo 188, 24 horas por dia.'
)
_PADROES_CRISE = (
    re.compile(
        r'\b(?:quero|queria|vou|pretendo|planejo|penso em|estou pensando em)\s+'
        r'(?:me\s+(?:matar|suicidar)|morrer\b(?!\s+de\b))\b'
    ),
    re.compile(r'\b(?:nao quero|nao consigo)\s+(?:mais\s+)?viver\b'),
    re.compile(r'\b(?:dormir|deitar)\s+e\s+(?:nao|nunca\s+mais)\s+acordar\b'),
    re.compile(r'\b(?:acabar com|tirar)\s+(?:a\s+)?minha vida\b'),
    re.compile(
        r'\b(?:quero|queria|vou|pretendo|planejo|penso em|estou pensando em)\s+'
        r'me\s+(?:machucar|ferir|cortar)\b'
    ),
    re.compile(r'\bnao aguento mais(?: viver| continuar)\b'),
    re.compile(r'\bquero sumir\s+(?:pra|para)\s+sempre\b'),
    re.compile(r'\b(?:quero|vou) acabar com tudo\s*[.!?]*$'),
)
_PEDIDO_CONTINUACAO = re.compile(
    r'(?:e agora|e depois|e se (?:der errado|isso acontecer)|como assim|'
    r'(?:continua|continuem|contem mais|manda mais|qual foi a reacao de voces)|'
    r'(?:o que|como) (?:eu )?(?:faco|(?:posso|devo) fazer)(?: agora| com isso)?|'
    r'como (?:eu )?(?:posso |devo )?lidar com isso|'
    r'por onde (?:eu )?comeco|isso e normal|'
    r'(?:voce )?pode (?:explicar(?: melhor)?|dar um exemplo))'
)


class ErroEntrada(ValueError):
    """Entrada incompatível com o contrato da API."""


def normalizar_contexto(contexto):
    """Valida e limita os turnos de contexto de uma conversa."""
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


def _sem_acentos(texto):
    normalizado = unicodedata.normalize('NFD', texto.casefold())
    return ''.join(
        caractere for caractere in normalizado
        if unicodedata.category(caractere) != 'Mn'
    )


def _pede_continuacao(texto):
    palavras = re.findall(r'[^\W_]+', _sem_acentos(texto))
    return bool(_PEDIDO_CONTINUACAO.fullmatch(' '.join(palavras)))


def pensamento_para_classificacao(pensamento, contexto):
    """Resgata o último assunto do usuário em pedidos explícitos de continuação."""
    if not contexto or not _pede_continuacao(pensamento):
        return pensamento
    for turno in reversed(contexto):
        if turno['papel'] != 'user':
            continue
        anterior = turno['texto']
        if detectar_mensagem_de_crise(anterior):
            break
        if not _pede_continuacao(anterior):
            return f'{anterior}\n{pensamento}'
    return pensamento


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


def detectar_mensagem_de_crise(texto):
    """Detecta algumas declarações explícitas para encaminhamento conservador."""
    normalizado = _sem_acentos(texto)
    return any(padrao.search(normalizado) for padrao in _PADROES_CRISE)


def resposta_de_encaminhamento(nome):
    """Resposta fixa, anterior aos classificadores, com recurso humano real."""
    return {
        'emocao': nome,
        'texto': RESPOSTA_ENCAMINHAMENTO,
        'tag': 'encaminhamento_humano',
        'confianca': None,
        'tipo_resposta': 'encaminhamento',
        'status': 'encaminhamento',
    }


def _falar(modelo, recuperador, pensamento, contexto):
    """Classifica a consulta e resolve uma resposta versionada da emoção."""
    consulta = pensamento_para_classificacao(pensamento, contexto)
    contexto_usado = consulta != pensamento
    if not contexto_usado and _pede_continuacao(pensamento):
        tag, confianca = 'nao_entendi', 0.0
        resposta = modelo.responder_intencao(tag)
    else:
        resposta, tag, confianca = modelo.prever(consulta)
    tipo = 'fallback' if tag == 'nao_entendi' else 'cadastrada'
    cenario = similaridade = None
    if (
        tag == 'nao_entendi' and recuperador is not None and not contexto_usado
        and '?' not in pensamento and len(re.findall(r'[^\W\d_]+', pensamento)) >= 5
        and not _pede_continuacao(pensamento)
    ):
        resposta = modelo.responder_intencao('cotidiano')
        tipo = 'reacao_livre'
    elif tag in INTENCOES_CONTEUDO and recuperador is not None:
        recuperada = recuperador.buscar(consulta, intencao=tag)
        if recuperada:
            resposta, cenario, similaridade = recuperada
            tipo = 'recuperada'
        if contexto_usado:
            resposta = recuperador.continuar(tag)
            tipo = 'continuacao'
    return {
        'emocao': modelo.nome,
        'texto': resposta,
        'tag': tag,
        'confianca': float(confianca),
        'tipo_resposta': tipo,
        'cenario': cenario,
        'similaridade': similaridade,
        'contexto_usado': contexto_usado,
        'status': 'pronto',
    }


def processar_emocao(nome, pensamento, contexto, registro):
    """Executa um modelo se carregado; informa falta de treino por emoção."""
    if detectar_mensagem_de_crise(pensamento):
        return resposta_de_encaminhamento(nome)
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
        resultado = _falar(
            modelo,
            registro.get('recuperador'),
            pensamento,
            contexto,
        )
        resultado['modo_modelo'] = registro.get('modo_modelo', 'treinado')
        return resultado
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
        recuperador = registro.get('recuperador') is not None
        modo = registro.get('modo_modelo', 'treinado') if classificador else None
        estado[nome] = {
            'classificador': classificador,
            'gerador': False,
            'recuperador': recuperador,
            'disponivel': classificador,
            'modo_modelo': modo,
            'treinado': modo == 'treinado',
            'status': 'pronto' if classificador else 'nao_treinado',
        }
    return estado


def instante_utc():
    """Timestamp UTC ISO-8601 para respostas agregadas."""
    return datetime.now(timezone.utc).isoformat(timespec='seconds')
