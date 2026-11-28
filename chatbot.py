"""Chat DivertIA no terminal, com o mesmo fluxo da API Flask."""
import argparse
import sys
import time
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory

from nucleo_chatbot import EMOCOES
from servidor import carregar_modelos_disponiveis, create_app


RITMOS = {'normal': 1.0, 'rapido': 0.65, 'pausado': 1.35, 'instantaneo': 0.0}


def exibir_reacao(resultado, debug):
    nome = resultado['emocao'].capitalize()
    if resultado['texto'] is None:
        print(f'{nome}: voz indisponível.')
        return
    print(f'{nome}: {resultado["texto"]}')
    if debug:
        exibir_decisao(resultado)


def exibir_decisao(resultado):
    print(
        f'  [{resultado["tag"]} | {resultado["tipo_resposta"]} '
        f'| {resultado.get("modo_modelo", "-")} | confiança {resultado["confianca"]} '
        f'| cenário {resultado.get("cenario")} | contexto {resultado.get("contexto_usado", False)}]'
    )


def reproduzir_cena(cena, ritmo):
    inicio = time.monotonic()
    for evento in cena['eventos']:
        esperar = evento['inicio_ms'] * ritmo / 1000 - (time.monotonic() - inicio)
        if esperar > 0:
            time.sleep(esperar)
        locutor = evento['emocao'].capitalize()
        if evento['tipo'] == 'replica':
            locutor += f' (para {evento["alvo"].capitalize()})'
        print(f'{locutor}: {evento["texto"]}', flush=True)
    esperar = cena['duracao_ms'] * ritmo / 1000 - (time.monotonic() - inicio)
    if esperar > 0:
        time.sleep(esperar)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--emocao', '-e', choices=EMOCOES)
    parser.add_argument('--debug', '-d', action='store_true', help='Exibe a decisão do chatbot.')
    parser.add_argument('--sessao', metavar='nova|UUID', help='Cria ou retoma uma sessão persistente.')
    parser.add_argument('--ritmo', choices=RITMOS, default='normal', help='Controla o tempo entre as falas.')
    args = parser.parse_args(argv)
    nomes = (args.emocao,) if args.emocao else EMOCOES
    registros = carregar_modelos_disponiveis(nomes)
    if not registros:
        print('Treine uma emoção com python treinar.py medo e execute novamente.', file=sys.stderr)
        return 1

    ambiente = TemporaryDirectory() if args.sessao is None else nullcontext()
    with ambiente as pasta:
        app = create_app(registros, Path(pasta) / 'chat.sqlite3' if pasta else None)
        cliente = app.test_client()
        sessao = args.sessao
        if sessao in (None, 'nova'):
            resposta = cliente.post('/api/sessoes')
            if resposta.status_code != 201:
                print('Não foi possível iniciar a sessão.', file=sys.stderr)
                return 1
            sessao = resposta.get_json()['sessao_id']
        if args.sessao:
            print(f'Sessão {sessao}')
        print('DivertIA. Mande uma situação e veja a cena. Digite /sair para encerrar.')
        rota = '/api/pensamento'
        if args.emocao:
            rota += f'/emocao/{args.emocao}'
        while True:
            try:
                pensamento = input('\nVocê: ').strip()
            except (EOFError, KeyboardInterrupt):
                print()
                return 0
            if pensamento.casefold() in ('/sair', 'sair', 'exit', 'quit'):
                return 0
            if not pensamento:
                continue
            resposta = cliente.post(rota, json={'pensamento': pensamento, 'sessao_id': sessao})
            dados = resposta.get_json(silent=True) or {}
            if resposta.status_code != 200:
                print(dados.get('error', 'Não foi possível processar o pensamento.'))
                if resposta.status_code == 404:
                    return 1
                continue
            if args.emocao:
                exibir_reacao(dados, args.debug)
                continue
            if dados['status'] == 'encaminhamento':
                print(dados['respostas']['medo']['texto'])
                continue
            cena = dados['cena']
            try:
                reproduzir_cena(cena, RITMOS[args.ritmo])
            except KeyboardInterrupt:
                print()
                return 0
            if args.debug:
                print(f'  [gancho {cena["gancho"]} | duração prevista {cena["duracao_ms"]} ms]')
                for resultado in dados['respostas'].values():
                    print(f'  {resultado["emocao"].capitalize()}')
                    exibir_decisao(resultado)
            if dados['status'] == 'parcial':
                for resultado in dados['respostas'].values():
                    if resultado['texto'] is None:
                        exibir_reacao(resultado, False)


if __name__ == '__main__':
    if sys.platform == 'win32':
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    raise SystemExit(main())
