"""Validação comum dos datasets e do conjunto congelado de avaliação."""

import json
import sys
from collections import Counter
from pathlib import Path

from nucleo_chatbot import EMOCOES, INTENCOES_CONTEUDO, TAGS_ESPERADAS


RAIZ = Path(__file__).resolve().parent
MINIMO_PADROES_POR_TAG = 10
MINIMO_CONVERSAS_POR_INTENCAO = 5


def ler_json(caminho, erros):
    try:
        with caminho.open(encoding='utf-8') as arquivo:
            return json.load(arquivo)
    except (OSError, json.JSONDecodeError) as erro:
        erros.append(f'{caminho.relative_to(RAIZ)}: {erro}')
        return None


def validar_datasets(raiz=RAIZ):
    """Retorna lista de problemas; lista vazia indica consistência estrutural."""
    raiz = Path(raiz)
    erros = []
    frases_treino = set()
    frases_conversa_dataset = set()

    origem = ler_json(raiz / 'emocoes' / 'origem_dos_dados.json', erros)
    if isinstance(origem, dict) and (
        origem.get('status') != 'aprovado'
        or origem.get('treinamento_liberado') is not True
        or origem.get('avaliacao_liberada') is not True
        or not origem.get('fontes_aprovadas')
    ):
        erros.extend([
            'Treino e avaliação bloqueados: não há fonte real e rastreável '
            'aprovada para as entradas atuais.',
            'Não há fontes de entrada aprovadas no manifesto.',
            'As bases anteriores foram arquivadas em dados_legados_sinteticos/.',
        ])
        return erros

    for emocao in EMOCOES:
        pasta = raiz / 'emocoes' / emocao
        treino = ler_json(pasta / 'dados_treino.json', erros)
        respostas = ler_json(pasta / 'dados_respostas.json', erros)
        if not isinstance(treino, dict) or not isinstance(respostas, dict):
            continue

        intencoes = treino.get('intencoes')
        if not isinstance(intencoes, list):
            erros.append(f'{emocao}: "intencoes" precisa ser uma lista.')
            continue
        tags = [item.get('tag') for item in intencoes if isinstance(item, dict)]
        if tags != list(TAGS_ESPERADAS):
            erros.append(
                f'{emocao}: ordem de tags inválida; esperado: '
                f'{", ".join(TAGS_ESPERADAS)}.'
            )

        padroes_vistos = set()
        mapa_intencoes = {}
        for item in intencoes:
            if not isinstance(item, dict):
                erros.append(f'{emocao}: item de intenção não é objeto.')
                continue
            tag = item.get('tag')
            padroes = item.get('padroes')
            respostas_cadastradas = item.get('respostas')
            if not isinstance(tag, str):
                erros.append(f'{emocao}: tag ausente ou inválida.')
                continue
            mapa_intencoes[tag] = item
            if not isinstance(padroes, list) or not padroes:
                erros.append(f'{emocao}/{tag}: lista de padrões vazia ou inválida.')
                continue
            if len(padroes) < MINIMO_PADROES_POR_TAG:
                erros.append(
                    f'{emocao}/{tag}: {len(padroes)} padrões; mínimo '
                    f'{MINIMO_PADROES_POR_TAG}.'
                )
            for frase in padroes:
                if not isinstance(frase, str) or not frase.strip():
                    erros.append(f'{emocao}/{tag}: padrão vazio ou não textual.')
                    continue
                chave = frase.casefold().strip()
                if chave in padroes_vistos:
                    erros.append(f'{emocao}: padrão duplicado "{frase}".')
                padroes_vistos.add(chave)
                frases_treino.add(chave)
            if not isinstance(respostas_cadastradas, list) or not respostas_cadastradas:
                erros.append(f'{emocao}/{tag}: precisa de resposta cadastrada.')
            elif any(
                not isinstance(texto, str)
                or not texto.strip()
                or 'PREENCHA:' in texto
                for texto in respostas_cadastradas
            ):
                erros.append(f'{emocao}/{tag}: resposta vazia ou provisória.')

        conteudo = respostas.get('conversas')
        if not isinstance(conteudo, list):
            erros.append(f'{emocao}: "conversas" precisa ser uma lista.')
            continue
        contagem = Counter()
        frases_conversa = set()
        for numero, conversa in enumerate(conteudo, start=1):
            if not isinstance(conversa, dict):
                erros.append(f'{emocao}: conversa {numero} não é objeto.')
                continue
            tag = conversa.get('intencao')
            if tag not in INTENCOES_CONTEUDO:
                erros.append(f'{emocao}: intenção inválida na conversa {numero}.')
            else:
                contagem[tag] += 1
            entrada = conversa.get('entrada')
            resposta = conversa.get('resposta')
            variacoes = conversa.get('variacoes', [])
            if not isinstance(entrada, str) or not entrada.strip():
                erros.append(f'{emocao}: entrada vazia na conversa {numero}.')
            if not isinstance(resposta, str) or not resposta.strip():
                erros.append(f'{emocao}: resposta vazia na conversa {numero}.')
            if not isinstance(variacoes, list):
                erros.append(f'{emocao}: variações inválidas na conversa {numero}.')
                continue
            frases = [entrada] + variacoes if isinstance(entrada, str) else variacoes
            for frase in frases:
                if not isinstance(frase, str) or not frase.strip():
                    erros.append(f'{emocao}: frase vazia na conversa {numero}.')
                    continue
                chave = frase.casefold().strip()
                if chave in frases_conversa:
                    erros.append(f'{emocao}: entrada/variação duplicada "{frase}".')
                frases_conversa.add(chave)
                frases_conversa_dataset.add(chave)

        for tag in INTENCOES_CONTEUDO:
            if contagem[tag] < MINIMO_CONVERSAS_POR_INTENCAO:
                erros.append(
                    f'{emocao}/{tag}: {contagem[tag]} conversas; mínimo '
                    f'{MINIMO_CONVERSAS_POR_INTENCAO}.'
                )
            if tag not in mapa_intencoes:
                erros.append(f'{emocao}: sem classificador para {tag}.')

    if isinstance(origem, dict):
        if origem.get('emocoes') != list(EMOCOES):
            erros.append('origem_dos_dados.json não lista as seis emoções.')
        if origem.get('status') != 'aprovado':
            erros.append(
                'Treino e avaliação bloqueados: não há fonte real e rastreável '
                'aprovada para as entradas atuais.'
            )
        if origem.get('treinamento_liberado') is not True:
            erros.append('O manifesto não libera o treinamento dos classificadores.')
        if origem.get('avaliacao_liberada') is not True:
            erros.append('O manifesto não libera a avaliação dos casos atuais.')
        fontes = origem.get('fontes_aprovadas')
        if not isinstance(fontes, list) or not fontes:
            erros.append('Não há fontes de entrada aprovadas no manifesto.')
            ids_fontes = set()
        else:
            ids_fontes = {
                fonte.get('id') for fonte in fontes
                if isinstance(fonte, dict)
                and fonte.get('id')
                and fonte.get('url')
                and fonte.get('licenca')
                and fonte.get('natureza') == 'real'
                and fonte.get('autorizacao_redistribuicao') is True
            }
            if len(ids_fontes) != len(fontes):
                erros.append(
                    'Cada fonte precisa documentar id, URL, licença, natureza '
                    'real e autorização de redistribuição.'
                )
        arquivos = origem.get('arquivos_verificados', {})
        arquivos_necessarios = {
            f'emocoes/{emocao}/dados_treino.json' for emocao in EMOCOES
        } | {
            f'emocoes/{emocao}/dados_respostas.json' for emocao in EMOCOES
        } | {'avaliacao/casos_teste.json'}
        for caminho in sorted(arquivos_necessarios):
            registro = arquivos.get(caminho) if isinstance(arquivos, dict) else None
            if not isinstance(registro, dict):
                erros.append(f'{caminho}: falta registro de proveniência do arquivo.')
                continue
            referencias = registro.get('fontes_ids')
            if not isinstance(referencias, list) or not referencias:
                erros.append(f'{caminho}: não referencia fontes de entrada.')
            elif any(fonte_id not in ids_fontes for fonte_id in referencias):
                erros.append(f'{caminho}: referencia fonte não aprovada.')
            if registro.get('entradas_reais_verificadas') is not True:
                erros.append(f'{caminho}: entradas reais não foram verificadas.')
    else:
        ids_fontes = set()

    casos = ler_json(raiz / 'avaliacao' / 'casos_teste.json', erros)
    if isinstance(casos, list):
        if len(casos) < 20:
            erros.append('A avaliação precisa conter pelo menos 20 casos.')
        ids = [caso.get('id') for caso in casos if isinstance(caso, dict)]
        if len(ids) != len(set(ids)):
            erros.append('Há IDs de caso repetidos na avaliação.')
        tipos = {caso.get('tipo') for caso in casos if isinstance(caso, dict)}
        if not {'tipica', 'parafrase', 'ambigua', 'fora_escopo'} <= tipos:
            erros.append('A avaliação precisa incluir quatro tipos de caso.')
        for caso in casos:
            if not isinstance(caso, dict):
                erros.append('Caso de avaliação precisa ser objeto.')
                continue
            texto = caso.get('mensagem')
            esperado = caso.get('intencao_esperada')
            if not isinstance(texto, str) or not texto.strip():
                erros.append(f"{caso.get('id', '?')}: mensagem vazia.")
            if esperado not in (*INTENCOES_CONTEUDO, 'nao_entendi'):
                erros.append(f"{caso.get('id', '?')}: intenção esperada inválida.")
            if isinstance(texto, str) and texto.casefold().strip() in (
                frases_treino | frases_conversa_dataset
            ):
                erros.append(f"{caso.get('id', '?')}: caso de teste aparece no treino.")

    return erros


def main():
    erros = validar_datasets()
    if erros:
        print('Falhas de validação dos dados:')
        for erro in erros:
            print(f'- {erro}')
        return 1
    print('Datasets das seis emoções e conjunto de avaliação válidos.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
