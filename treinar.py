"""Treina classificador e gerador de uma emoção por vez.

Uso: ``python treinar.py <emocao|todas> [epochs] [--seed 42]``.
"""

import argparse
import os
import sys

os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '2')

from nucleo_chatbot import EMOCOES
from validar_dados import validar_datasets


def _treinar_emocao(emocao, epochs, seed):
    from gerador_lstm import GeradorLSTM
    from modelo_emocao import ModeloEmocao

    modelo = ModeloEmocao(emocao)
    historico = modelo.treinar(epochs=epochs, seed=seed)
    modelo.salvar()

    gerador = GeradorLSTM(emocao)
    gerador.treinar(epochs=epochs, seed=seed)
    gerador.salvar()

    ultima_epoca = len(historico.history.get('loss', []))
    print(
        f"Treino de {emocao} concluído; classificador: {ultima_epoca} épocas, "
        f"limiar de fallback {'calibrado' if modelo.limiar_calibrado else 'provisório'}."
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description='Treina os modelos DivertIA.')
    parser.add_argument('emocao', choices=(*EMOCOES, 'todas'))
    parser.add_argument('epochs', nargs='?', type=int, default=200)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args(argv)
    if args.epochs < 1:
        parser.error('epochs precisa ser maior que zero.')

    erros = validar_datasets()
    if erros:
        print('Treinamento cancelado; corrija os dados primeiro:', file=sys.stderr)
        for erro in erros:
            print(f'- {erro}', file=sys.stderr)
        return 1

    emocoes = list(EMOCOES) if args.emocao == 'todas' else [args.emocao]
    for emocao in emocoes:
        _treinar_emocao(emocao, args.epochs, args.seed)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
