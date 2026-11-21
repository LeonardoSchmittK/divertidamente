"""
API Flask para integrar o frontend React (Vite) com os modelos Keras/TensorFlow.

Execução:
    python servidor.py
"""

import os
import sys
from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime

# UTF-8 para Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

from modelo_emocao import ModeloEmocao, INTENCOES_SIMPLES
from gerador_lstm import GeradorLSTM

app = Flask(__name__)
CORS(app)

EMOCOES_LIST = [
    'raiva', 'alegria', 'tristeza', 'nojinho', 'medo', 'ansiedade'
]
modelos = {}
geradores = {}

# Tenta carregar todos os modelos já disponíveis
for nome in EMOCOES_LIST:
    try:
        m = ModeloEmocao(nome)
        m.carregar()
        modelos[nome] = m
        print(f"✅ Modelo '{nome}' carregado com sucesso!")
    except Exception as e:
        print(f"⏳ Modelo '{nome}' ainda não disponível: {e}")

    try:
        gerador = GeradorLSTM(nome)
        gerador.carregar()
        geradores[nome] = gerador
        print(f"✅ Gerador LSTM '{nome}' carregado com sucesso!")
    except FileNotFoundError as e:
        print(f"⏳ Gerador LSTM '{nome}' ainda não treinado: {e}")


def gerar_resposta_emocao(nome, pensamento):
    """Gera uma fala com a LSTM e inclui a classificação quando disponível."""
    gerador = geradores.get(nome)
    if gerador is None:
        raise FileNotFoundError(
            f"Gerador da emoção '{nome}' não treinado. "
            f"Execute: python treinar.py {nome}"
        )

    modelo = modelos.get(nome)
    if modelo:
        tag, confianca = modelo.classificar(pensamento)
    else:
        tag, confianca = 'geracao_lstm', 0.0

    texto = (
        modelo.responder_intencao(tag)
        if modelo and tag in INTENCOES_SIMPLES else None
    )
    if texto is None:
        texto = gerador.gerar(pensamento, intencao=tag)
    return texto, tag, confianca, modelo is not None


@app.route('/api/pensamento/emocao/<nome>', methods=['POST'])
def processar_emocao_individual(nome):
    """
    Recebe um pensamento e devolve a resposta de UMA emoção específica.
    Permite ao front consultar as emoções de forma assíncrona/independente,
    fazendo com que cada bot reaja no seu próprio tempo!
    """
    nome = nome.lower()
    if nome not in EMOCOES_LIST:
        return jsonify({'error': f"Emoção '{nome}' inválida"}), 400

    data = request.get_json() or {}
    pensamento = data.get('pensamento', '').strip()

    if not pensamento:
        return jsonify({'error': 'Pensamento vazio'}), 400

    try:
        resposta, tag, confianca, treinado = gerar_resposta_emocao(
            nome, pensamento
        )
    except FileNotFoundError as erro:
        return jsonify({
            'error': str(erro),
            'emocao': nome,
        }), 503

    return jsonify({
        'emocao': nome,
        'texto': resposta,
        'tag': tag,
        'confianca': float(confianca),
        'treinado': treinado,
    })

def listar_emocoes():
    """Retorna o status dos modelos treinados."""
    return jsonify({
        nome: (nome in modelos)
        for nome in EMOCOES_LIST
    })

@app.route('/api/pensamento', methods=['POST'])
def processar_pensamento():
    """Recebe um pensamento e devolve as respostas de cada emoção."""
    data = request.get_json() or {}
    pensamento = data.get('pensamento', '').strip()

    if not pensamento:
        return jsonify({'error': 'Pensamento vazio'}), 400

    respostas = {}

    for nome in EMOCOES_LIST:
        try:
            resposta, tag, confianca, _ = gerar_resposta_emocao(
                nome, pensamento
            )
        except FileNotFoundError as erro:
            return jsonify({'error': str(erro)}), 503

        respostas[nome] = {
            'texto': resposta,
            'tag': tag,
            'confianca': float(confianca),
        }

    return jsonify({
        'pensamento': pensamento,
        'timestamp': datetime.now().strftime('%H:%M'),
        'respostas': respostas
    })

if __name__ == '__main__':
    print("\n🚀 Servidor Divertida Mente rodando em http://127.0.0.1:5000\n")
    app.run(port=5000, debug=False)
