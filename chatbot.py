"""
Interface principal do chatbot Divertida Mente.

Carrega as emoções treinadas e executa um loop interativo onde o usuário
digita pensamentos e cada emoção reage no seu estilo.

Uso:
    python chatbot.py                   # Todas as emoções
    python chatbot.py --emocao raiva    # Apenas a raiva
    python chatbot.py --debug           # Mostra tags e confiança
"""

import sys
import os
import argparse

# Garante que prints com caracteres especiais funcionem no Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Suprime avisos verbosos do TensorFlow
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

from modelo_emocao import ModeloEmocao, INTENCOES_SIMPLES
from gerador_lstm import GeradorLSTM
from nucleo_chatbot import EMOCOES as EMOCOES_IDS

# Configuração visual de cada emoção
EMOCOES = {
    'raiva': {'emoji': '😡', 'cor': '\033[91m', 'nome': 'RAIVA'},
    'alegria': {'emoji': '😄', 'cor': '\033[93m', 'nome': 'ALEGRIA'},
    'tristeza': {'emoji': '😢', 'cor': '\033[94m', 'nome': 'TRISTEZA'},
    'nojinho': {'emoji': '🤢', 'cor': '\033[92m', 'nome': 'NOJINHO'},
    'medo': {'emoji': '😨', 'cor': '\033[95m', 'nome': 'MEDO'},
    'ansiedade': {'emoji': '😰', 'cor': '\033[33m', 'nome': 'ANSIEDADE'},
}
RESET = '\033[0m'


def exibir_banner():
    """Exibe o banner do chatbot."""
    print("""
╔══════════════════════════════════════════════════════╗
║           🧠  DIVERTIDA MENTE — CHATBOT  🧠          ║
║                                                      ║
║   Digite um pensamento e veja como cada emoção       ║
║   reage!  Digite 'sair' para encerrar.               ║
╚══════════════════════════════════════════════════════════╝
    """)


def carregar_emocoes(filtro=None):
    """
    Carrega os modelos treinados.

    Args:
        filtro: lista de nomes de emoção para carregar, ou None para todas.

    Returns:
        Dicionários de classificadores e geradores carregados.
    """
    modelos = {}
    geradores = {}
    lista = filtro if filtro else list(EMOCOES_IDS)

    for emocao in lista:
        if emocao not in EMOCOES:
            print(f"  ⚠️  '{emocao}' não é uma emoção válida. Pulando...")
            continue
        try:
            modelo = ModeloEmocao(emocao)
            modelo.carregar()
            modelos[emocao] = modelo
        except Exception as erro:  # falha de uma emoção não cancela as outras
            print(f"  ⚠️  Classificador de {emocao} indisponível: {erro}")
            continue

        try:
            gerador = GeradorLSTM(emocao)
            gerador.carregar()
            geradores[emocao] = gerador
        except Exception as erro:
            print(f"  ℹ️  {emocao}: respostas cadastradas serão usadas ({erro})")
        info = EMOCOES[emocao]
        print(f"  ✅ {info['emoji']} {info['nome']} carregada!")

    return modelos, geradores


def chat_loop(modelos, geradores, debug=False):
    """Loop principal de interação com o usuário."""
    contexto = []
    while True:
        try:
            pensamento = input("\n💭 Pensamento: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\n👋 Até mais!")
            break

        if not pensamento:
            continue
        if pensamento.lower() in ('sair', 'exit', 'quit'):
            print("\n👋 Até mais!")
            break

        print(f"\n{'─' * 55}")

        respostas_turno = []
        for emocao, modelo in modelos.items():
            info = EMOCOES[emocao]
            resposta, tag, confianca = modelo.prever(pensamento)
            if tag not in INTENCOES_SIMPLES and emocao in geradores:
                try:
                    resposta = geradores[emocao].gerar(
                        pensamento, intencao=tag, contexto=contexto
                    )
                except (RuntimeError, ValueError, KeyError):
                    resposta = modelo.responder_intencao(tag) or resposta

            linha = f"  {info['cor']}{info['emoji']} {info['nome']}: {resposta}{RESET}"
            print(linha)
            respostas_turno.append((emocao, resposta))

            if debug:
                print(f"       [tag: {tag} | confiança: {confianca:.2%}]")

        print(f"{'─' * 55}")
        contexto.append({'papel': 'user', 'texto': pensamento})
        contexto.extend(
            {'papel': 'assistant', 'texto': resposta}
            for _, resposta in respostas_turno
        )
        contexto = contexto[-6:]


def main():
    parser = argparse.ArgumentParser(description='🧠 Divertida Mente — Chatbot')
    parser.add_argument(
        '--emocao', '-e', type=str, default=None,
        help='Testar apenas uma emoção específica (ex: raiva)',
    )
    parser.add_argument(
        '--debug', '-d', action='store_true',
        help='Exibir tag e confiança de cada predição',
    )
    args = parser.parse_args()

    exibir_banner()

    print("🔄 Carregando emoções...\n")

    filtro = [args.emocao.lower()] if args.emocao else None
    modelos, geradores = carregar_emocoes(filtro)

    if not modelos:
        print("\n❌ Nenhuma emoção treinada encontrada!")
        print("   Treine pelo menos uma: python treinar.py <emocao>")
        print(f"   Opções: {', '.join(EMOCOES.keys())}")
        sys.exit(1)

    chat_loop(modelos, geradores, debug=args.debug)


if __name__ == '__main__':
    main()
