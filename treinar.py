"""Treina e grava os parâmetros de uma emoção ou das seis em sequência."""
import argparse
import sys

from modelo_emocao import ModeloEmocao
from nucleo_chatbot import EMOCOES
from validar_dados import validar_datasets


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('emocao', choices=(*EMOCOES, 'todas'))
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args(argv)
    nomes = EMOCOES if args.emocao == 'todas' else (args.emocao,)

    erros = validar_datasets(emocoes=nomes)
    if erros:
        print('\n'.join(['Treinamento cancelado.', *erros]), file=sys.stderr)
        return 1
    for nome in nomes:
        modelo = ModeloEmocao(nome)
        resultado = modelo.treinar(seed=args.seed)
        modelo.salvar()
        print(
            f'{nome} | macro-F1 validação {resultado["macro_f1_validacao"]:.3f} '
            f'| C {resultado["C"]} | limiar {resultado["limiar"]:.2f} '
            f'| {modelo.caminho_modelo}'
        )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
