"""Valida a base ativa, a proveniência e a separação das partições."""
import json
import hashlib
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

from nucleo_chatbot import EMOCOES, INTENCOES_CONTEUDO, TAGS_ESPERADAS

RAIZ = Path(__file__).resolve().parent
PARTICOES = {'treino': 12, 'validacao': 4, 'teste': 4}


def ler_dados(caminho):
    return json.loads(Path(caminho).read_text(encoding='utf-8'))


def normalizar_texto(texto):
    texto = unicodedata.normalize('NFKD', texto.casefold())
    return ' '.join(re.findall(r'[a-z0-9]+', ''.join(
        c for c in texto if not unicodedata.combining(c)
    )))


def validar_entradas(entradas, fontes):
    erros = []
    if not isinstance(entradas, list) or not isinstance(fontes, dict):
        return ['Intenções devem ser uma lista e fontes devem ser um objeto.']

    ids, textos, grupos = set(), set(), {}
    contagem = Counter()
    campos = ('id', 'texto', 'intencao', 'particao', 'fonte', 'grupo')
    for numero, entrada in enumerate(entradas, 1):
        if not isinstance(entrada, dict) or any(
            not isinstance(entrada.get(campo), str) or not entrada[campo].strip()
            for campo in campos
        ):
            erros.append(f'Entrada {numero}: ID, texto, intenção, partição, fonte e grupo obrigatórios.')
            continue
        codigo, texto, tag, particao, fonte, grupo = (entrada[campo] for campo in campos)
        grafia = normalizar_texto(texto)
        if codigo in ids or (grafia and grafia in textos):
            erros.append(f'{codigo}: ID ou texto normalizado duplicado.')
        ids.add(codigo)
        textos.add(grafia)
        if (not grafia and tag != 'nao_entendi') or len(texto) > 2000:
            erros.append(f'{codigo}: texto sem palavras ou acima de 2.000 caracteres.')
        if tag not in TAGS_ESPERADAS or particao not in PARTICOES:
            erros.append(f'{codigo}: intenção ou partição desconhecida.')
        if grupos.setdefault(grupo, particao) != particao:
            erros.append(f'{codigo}: grupo {grupo} cruza partições.')
        if fonte not in fontes:
            erros.append(f'{codigo}: fonte {fonte} ausente do catálogo.')
        if fonte == 'tatoeba' and not all(entrada.get(c) for c in ('autor', 'referencia')):
            erros.append(f'{codigo}: entrada do Tatoeba requer autor e referência.')
        contagem[particao, tag] += 1

    for particao, minimo in PARTICOES.items():
        for tag in TAGS_ESPERADAS:
            quantidade = contagem[particao, tag]
            if quantidade < minimo:
                erros.append(f'{particao}/{tag}: {quantidade} entradas (mínimo {minimo}).')
    return erros


def validar_cenarios(cenarios):
    erros, ids = [], set()
    if not isinstance(cenarios, list):
        return ['Cenários devem ser uma lista.']
    contagem = Counter()
    for cenario in cenarios:
        if not isinstance(cenario, dict):
            erros.append('Cada cenário deve ser um objeto.')
            continue
        codigo = cenario.get('id')
        tag = cenario.get('intencao')
        sinais = cenario.get('sinais')
        if not isinstance(codigo, str) or not re.fullmatch(r'[a-z_]+', codigo) or codigo in ids:
            erros.append(f'{codigo}: ID de cenário inválido ou duplicado.')
            continue
        ids.add(codigo)
        if not isinstance(tag, str) or tag not in INTENCOES_CONTEUDO:
            erros.append(f'{codigo}: intenção de cenário inválida.')
            continue
        contagem[tag] += 1
        if not isinstance(sinais, list) or len(sinais) < 2 or any(
            not isinstance(sinal, str) or not normalizar_texto(sinal) for sinal in sinais
        ):
            erros.append(f'{codigo}: informe ao menos dois sinais de recuperação.')
    for tag in INTENCOES_CONTEUDO:
        if contagem[tag] < 2:
            erros.append(f'{tag}: informe ao menos dois cenários de recuperação.')
    return erros


def validar_respostas(nome, respostas, cenarios):
    if not isinstance(respostas, dict):
        return [f'{nome}: base de respostas deve ser um objeto.']
    erros = []
    for campo, chaves in (
        ('por_intencao', set(TAGS_ESPERADAS)),
        ('por_cenario', {c['id'] for c in cenarios}),
        ('por_continuacao', set(INTENCOES_CONTEUDO)),
    ):
        mapa = respostas.get(campo)
        if not isinstance(mapa, dict) or set(mapa) != chaves:
            erros.append(f'{nome}/{campo}: as chaves devem cobrir exatamente os IDs esperados.')
            continue
        for chave, texto in mapa.items():
            if not isinstance(texto, str) or not 4 <= len(texto.split()) <= 80:
                erros.append(f'{nome}/{chave}: resposta deve conter entre 4 e 80 palavras.')
    sinais = respostas.get('sinais_por_cenario')
    if not isinstance(sinais, dict) or set(sinais) != {c['id'] for c in cenarios}:
        erros.append(f'{nome}/sinais_por_cenario: informe os sinais de cada cenário.')
    else:
        for chave, frases in sinais.items():
            if not isinstance(frases, list) or not frases or any(
                not isinstance(frase, str) or not normalizar_texto(frase) for frase in frases
            ):
                erros.append(f'{nome}/{chave}: inclua ao menos um sinal textual da emoção.')
    return erros


def validar_datasets(raiz=RAIZ, emocoes=EMOCOES):
    raiz = Path(raiz)
    try:
        bruto = (raiz / 'dados/intencoes.json').read_text(encoding='utf-8')
        entradas = json.loads(bruto)
        catalogo = ler_dados(raiz / 'dados/fontes.json')
        cenarios = ler_dados(raiz / 'dados/cenarios.json')
        erros = validar_entradas(entradas, catalogo.get('fontes') if isinstance(catalogo, dict) else None)
        if isinstance(catalogo, dict) and catalogo.get('sha256_do_arquivo') != hashlib.sha256(
            bruto.encode()
        ).hexdigest():
            erros.append('O hash da base de intenções diverge do recorte congelado no catálogo.')
        erros_cenarios = validar_cenarios(cenarios)
        erros.extend(erros_cenarios)
        if erros_cenarios:
            return erros
        for nome in emocoes:
            try:
                respostas = ler_dados(raiz / 'emocoes' / nome / 'dados_respostas.json')
                erros.extend(validar_respostas(nome, respostas, cenarios))
            except (OSError, ValueError) as erro:
                erros.append(f'{nome}: {erro}')
        return erros
    except (OSError, ValueError) as erro:
        return [str(erro)]


def main():
    erros = validar_datasets()
    if erros:
        for erro in erros:
            print(f'- {erro}', file=sys.stderr)
        return 1
    print('Dados válidos para as seis emoções. Origem, cobertura e partições verificadas.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
