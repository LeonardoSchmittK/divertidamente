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
from werkzeug.exceptions import RequestEntityTooLarge

from cena_emocoes import montar_cena
from memoria_conversa import (
    ErroMemoria,
    MemoriaConversa,
    SessaoInexistente,
    validar_sessao_id,
)
from nucleo_chatbot import (
    EMOCOES,
    ErroEntrada,
    estado_emocoes,
    instante_utc,
    detectar_mensagem_de_crise,
    normalizar_contexto,
    processar_emocao,
    resposta_de_encaminhamento,
    validar_pensamento,
)


RAIZ_PROJETO = Path(__file__).resolve().parent
registros_carregados = {}


def carregar_modelos_disponiveis(nomes=EMOCOES):
    """Carrega pesos próprios e abre as outras vozes com a referência Medo."""
    from modelo_emocao import ModeloEmocao

    nomes = tuple(nomes)
    modelos = {}
    for nome in dict.fromkeys(('medo', *nomes)):
        try:
            modelos[nome] = ModeloEmocao(nome).carregar()
        except FileNotFoundError:
            continue
        except (OSError, ValueError, TypeError, KeyError) as erro:
            logging.warning('Artefato de %s rejeitado (%s). Rode python treinar.py %s.',
                            nome, type(erro).__name__, nome)

    referencia = modelos.get('medo')
    registros = {}
    for nome in nomes:
        modelo = modelos.get(nome)
        modo = 'treinado'
        if modelo is None:
            if referencia is None:
                logging.warning('Emoção %s indisponível. Treine a referência Medo.', nome)
                continue
            try:
                modelo = ModeloEmocao(nome).carregar_base(referencia)
            except (OSError, ValueError, TypeError, KeyError) as erro:
                logging.warning('Base da emoção %s indisponível (%s).', nome, type(erro).__name__)
                continue
            modo = 'base'
        registros[nome] = {
            'modelo': modelo, 'recuperador': modelo.recuperador, 'modo_modelo': modo,
        }
        logging.info('Emoção %s carregada em modo %s.', nome, modo)
    registros_carregados.clear()
    registros_carregados.update(registros)
    return registros_carregados


def create_app(registros=None, caminho_memoria=None):
    """Cria a API com registros e arquivo de memória configuráveis."""
    app = Flask(__name__)
    app.config['MAX_CONTENT_LENGTH'] = 65536
    CORS(app, origins=[r'http://(?:localhost|127\.0\.0\.1)(?::\d+)?'])
    memoria = MemoriaConversa(
        caminho_memoria or os.environ.get('DIVERTIA_MEMORIA_DB')
        or RAIZ_PROJETO / 'var' / 'memoria.sqlite3'
    )

    def obter_registros():
        return registros if registros is not None else registros_carregados

    @app.get('/api/emocoes')
    def listar_emocoes():
        return jsonify(estado_emocoes(obter_registros()))

    @app.errorhandler(ErroEntrada)
    def entrada_invalida(erro):
        return jsonify({'error': str(erro)}), 400

    @app.errorhandler(RequestEntityTooLarge)
    def corpo_excedido(_erro):
        return jsonify({'error': 'O corpo da requisição excede 64 KiB.'}), 413

    @app.errorhandler(SessaoInexistente)
    def sessao_inexistente(_erro):
        return jsonify({'error': 'Sessão de conversa inexistente.'}), 404

    @app.errorhandler(ErroMemoria)
    def memoria_indisponivel(erro):
        app.logger.error('Memória indisponível (%s).', type(erro.__cause__).__name__)
        return jsonify({'error': str(erro)}), 503

    def ler_entrada():
        dados = request.get_json(silent=True)
        pensamento, contexto = validar_pensamento(dados)
        return pensamento, contexto, dados.get('sessao_id')

    def ler_sessao(sessao_id):
        if sessao_id is None:
            return None, {}
        sessao_id = validar_sessao_id(sessao_id)
        return sessao_id, memoria.ler_contextos(sessao_id)

    def memorizar(sessao_id, pensamento, respostas):
        if sessao_id is not None:
            memoria.registrar(sessao_id, pensamento, {
                nome: resultado['texto']
                for nome, resultado in respostas.items()
                if resultado['status'] == 'pronto' and resultado['texto']
            })

    def responder(dados, sessao_id=None, status=200):
        if sessao_id is not None:
            dados['sessao_id'] = sessao_id
        resposta = jsonify(dados)
        if sessao_id is not None:
            resposta.headers['Cache-Control'] = 'no-store'
        return resposta, status

    @app.post('/api/sessoes')
    def criar_sessao():
        return responder({}, memoria.criar_sessao(), status=201)

    @app.delete('/api/sessoes/<sessao_id>')
    def apagar_sessao(sessao_id):
        memoria.apagar_sessao(validar_sessao_id(sessao_id))
        return '', 204

    @app.post('/api/pensamento/emocao/<nome>')
    def processar_emocao_individual(nome):
        nome = nome.casefold()
        if nome not in EMOCOES:
            return jsonify({'error': f"Emoção '{nome}' inválida."}), 404

        pensamento, contexto, sessao_id = ler_entrada()
        if detectar_mensagem_de_crise(pensamento):
            return jsonify(resposta_de_encaminhamento(nome))
        sessao_id, anteriores = ler_sessao(sessao_id)
        resultado = processar_emocao(
            nome, pensamento, normalizar_contexto(anteriores.get(nome, []) + contexto),
            obter_registros().get(nome),
        )
        if resultado['status'] == 'nao_treinado':
            return responder(resultado, sessao_id, status=503)
        if resultado['status'] == 'erro':
            logging.error('Falha durante a resposta de %s.', nome)
            return responder(resultado, sessao_id, status=500)
        memorizar(sessao_id, pensamento, {nome: resultado})
        return responder(resultado, sessao_id)

    @app.post('/api/pensamento')
    def processar_pensamento():
        pensamento, contexto, sessao_id = ler_entrada()
        if detectar_mensagem_de_crise(pensamento):
            respostas = {nome: resposta_de_encaminhamento(nome) for nome in EMOCOES}
            return jsonify({
                'pensamento': pensamento,
                'timestamp': instante_utc(),
                'status': 'encaminhamento',
                'respostas': respostas,
                'cena': montar_cena(respostas),
            })
        sessao_id, anteriores = ler_sessao(sessao_id)
        disponiveis = obter_registros()
        respostas = {
            nome: processar_emocao(
                nome, pensamento, normalizar_contexto(anteriores.get(nome, []) + contexto),
                disponiveis.get(nome),
            )
            for nome in EMOCOES
        }
        cena = montar_cena(respostas)
        memorizar(sessao_id, pensamento, respostas)
        parcial = any(item['status'] != 'pronto' for item in respostas.values())
        return responder({
            'pensamento': pensamento,
            'timestamp': instante_utc(),
            'status': 'parcial' if parcial else 'pronto',
            'respostas': respostas,
            'cena': cena,
        }, sessao_id)

    return app


app = create_app()


if __name__ == '__main__':
    if sys.platform == 'win32':
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    carregar_modelos_disponiveis()
    print('\nServidor DivertIA em http://127.0.0.1:5000\n')
    app.run(host='127.0.0.1', port=5000, debug=False)
