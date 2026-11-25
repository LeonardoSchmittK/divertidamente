"""API Flask para a interface React do DivertIA.

Execução local: ``python servidor.py``. Os pesos são carregados somente ao
iniciar o servidor e cada emoção falha de forma independente.
"""

import logging
import os
import sys
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS

from nucleo_chatbot import (
    EMOCOES,
    ErroEntrada,
    estado_emocoes,
    instante_utc,
    detectar_mensagem_de_crise,
    processar_emocao,
    resposta_de_encaminhamento,
    validar_pensamento,
)
from validar_dados import validar_datasets


if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '2')

RAIZ_PROJETO = Path(__file__).resolve().parent
modelos = {}
geradores = {}


def carregar_modelos_disponiveis():
    """Carrega cada classificador e gerador sem interromper as outras emoções."""
    modelos.clear()
    geradores.clear()
    erros_origem = validar_datasets()
    if erros_origem:
        logging.error(
            'Modelos não serão carregados enquanto a origem dos dados não '
            'estiver aprovada: %s',
            '; '.join(erros_origem),
        )
        return

    from gerador_lstm import GeradorLSTM
    from modelo_emocao import ModeloEmocao

    for nome in EMOCOES:
        try:
            modelo = ModeloEmocao(nome)
            modelo.carregar()
            modelos[nome] = modelo
            logging.info('Classificador %s carregado.', nome)
        except Exception as erro:  # noqa: BLE001 - falha isolada por emoção
            logging.warning('Classificador %s indisponível: %s', nome, erro)

        try:
            gerador = GeradorLSTM(nome, pasta_raiz=RAIZ_PROJETO)
            gerador.carregar()
            geradores[nome] = gerador
            logging.info('Gerador %s carregado.', nome)
        except Exception as erro:  # noqa: BLE001 - pode usar resposta cadastrada
            logging.warning('Gerador %s indisponível: %s', nome, erro)


def _registros_atuais():
    return {
        nome: {
            'modelo': modelos.get(nome),
            'gerador': geradores.get(nome),
        }
        for nome in EMOCOES
    }


def create_app(registros=None):
    """Cria a API; ``registros`` permite testar rotas sem carregar pesos."""
    app = Flask(__name__)
    CORS(app)

    def obter_registros():
        return registros if registros is not None else _registros_atuais()

    @app.get('/api/emocoes')
    def listar_emocoes():
        return jsonify(estado_emocoes(obter_registros()))

    def ler_entrada():
        try:
            return validar_pensamento(request.get_json(silent=True)), None
        except ErroEntrada as erro:
            return None, (jsonify({'error': str(erro)}), 400)

    @app.post('/api/pensamento/emocao/<nome>')
    def processar_emocao_individual(nome):
        nome = nome.casefold()
        if nome not in EMOCOES:
            return jsonify({'error': f"Emoção '{nome}' inválida."}), 404

        entrada, erro = ler_entrada()
        if erro:
            return erro
        pensamento, contexto = entrada
        if detectar_mensagem_de_crise(pensamento):
            return jsonify(resposta_de_encaminhamento(nome))
        resultado = processar_emocao(
            nome, pensamento, contexto, obter_registros().get(nome)
        )
        if resultado['status'] == 'nao_treinado':
            return jsonify(resultado), 503
        if resultado['status'] == 'erro':
            logging.error('Falha durante a resposta de %s.', nome)
            return jsonify(resultado), 500
        return jsonify(resultado)

    @app.post('/api/pensamento')
    def processar_pensamento():
        entrada, erro = ler_entrada()
        if erro:
            return erro
        pensamento, contexto = entrada
        if detectar_mensagem_de_crise(pensamento):
            return jsonify({
                'pensamento': pensamento,
                'timestamp': instante_utc(),
                'status': 'encaminhamento',
                'respostas': {
                    nome: resposta_de_encaminhamento(nome) for nome in EMOCOES
                },
            })
        disponiveis = obter_registros()
        respostas = {
            nome: processar_emocao(
                nome, pensamento, contexto, disponiveis.get(nome)
            )
            for nome in EMOCOES
        }
        parcial = any(item['status'] != 'pronto' for item in respostas.values())
        return jsonify({
            'pensamento': pensamento,
            'timestamp': instante_utc(),
            'status': 'parcial' if parcial else 'pronto',
            'respostas': respostas,
        })

    return app


app = create_app()


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    carregar_modelos_disponiveis()
    print('\nServidor DivertIA em http://127.0.0.1:5000\n')
    app.run(host='127.0.0.1', port=5000, debug=False)
