"""Chat DivertIA no terminal, com o mesmo fluxo da API Flask."""
import argparse
import sys
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory

from nucleo_chatbot import EMOCOES
from servidor import carregar_modelos_disponiveis, create_app


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--emocao', '-e', choices=EMOCOES)
    parser.add_argument('--debug', '-d', action='store_true', help='Exibe a decisão do chatbot.')
    parser.add_argument('--sessao', metavar='nova|UUID', help='Cria ou retoma uma sessão persistente.')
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
        print('DivertIA. Digite um pensamento ou use /sair para encerrar.')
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
            resultados = [dados] if args.emocao else dados['respostas'].values()
            for resultado in resultados:
                if resultado['texto'] is None:
                    print(f'{resultado["emocao"].capitalize()}: treino pendente.')
                    continue
                print(f'{resultado["emocao"].capitalize()}: {resultado["texto"]}')
                if args.debug:
                    print(
                        f'  [{resultado["tag"]} | {resultado["tipo_resposta"]} '
                        f'| confiança {resultado["confianca"]} | cenário {resultado.get("cenario")} '
                        f'| contexto {resultado.get("contexto_usado", False)}]'
                    )


if __name__ == '__main__':
    if sys.platform == 'win32':
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    raise SystemExit(main())
