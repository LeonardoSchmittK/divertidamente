import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import tensorflow  # noqa: F401
except ModuleNotFoundError as erro:
    raise unittest.SkipTest(
        'TensorFlow não está instalado; testes do gerador exigem '
        'requirements.txt.'
    ) from erro

import numpy as np

from gerador_lstm import TOKEN_START, GeradorLSTM
from modelo_emocao import ModeloEmocao


class GeradorLSTMTests(unittest.TestCase):
    def test_carrega_pares_e_variacoes(self):
        with tempfile.TemporaryDirectory() as pasta:
            diretorio = Path(pasta) / 'emocoes' / 'alegria'
            diretorio.mkdir(parents=True)
            conversas = [
                {
                    'entrada': f'Frase de entrada {indice}',
                    'variacoes': [f'Outra forma de dizer {indice}'],
                    'intencao': 'teste',
                    'resposta': f'Resposta de exemplo {indice}.',
                }
                for indice in range(8)
            ]
            (diretorio / 'dados_respostas.json').write_text(
                json.dumps({'conversas': conversas}, ensure_ascii=False),
                encoding='utf-8',
            )

            gerador = GeradorLSTM('alegria', pasta_raiz=pasta)

            pares = gerador.carregar_dados()
            self.assertEqual(len(pares), 16)
            self.assertTrue(all(intencao == 'teste' for _, _, intencao in pares))

    def test_nao_repete_resposta_literalmente(self):
        gerador = GeradorLSTM('alegria')
        gerador.modelo = object()
        gerador.tamanho_entrada = 1
        gerador._codificar_entrada = lambda *args: np.zeros(
            (1, 1), dtype=np.int32
        )

        with patch.object(gerador, '_amostrar', return_value='Olá!'):
            respostas = [gerador.gerar('Oi') for _ in range(12)]

        self.assertEqual(respostas[0], 'Olá!')
        for indice, resposta in enumerate(respostas):
            anteriores = respostas[max(0, indice - 8):indice]
            self.assertNotIn(resposta, anteriores)

    def test_codifica_intencao_treinada_e_usa_geral_para_as_outras(self):
        gerador = GeradorLSTM('ansiedade')
        gerador.intencoes = {'geral', 'prova_estudos'}
        gerador.ids = {
            'ansiedade': 1,
            'geral': 2,
            'prova': 3,
            'estudos': 4,
            'amanha': 5,
        }
        gerador.tamanho_entrada = 5

        entrada_prova = gerador._codificar_entrada(
            'amanha', intencao='prova_estudos'
        )
        entrada_social = gerador._codificar_entrada(
            'amanha', intencao='ansiedade_social'
        )

        np.testing.assert_array_equal(entrada_prova, [[1, 3, 4, 5, 0]])
        np.testing.assert_array_equal(entrada_social, [[1, 2, 5, 0, 0]])

    def test_resolve_intencao_ausente_para_a_geral_da_emocao(self):
        gerador = GeradorLSTM('medo')
        gerador.intencoes = {'medo_geral', 'prova_estudos'}

        self.assertEqual(
            gerador._intencao_contexto('desconhecida'),
            'medo_geral',
        )
        self.assertEqual(
            gerador._intencao_contexto('prova_estudos'),
            'prova_estudos',
        )

    def test_prefixo_decoder_inclui_intencao_quando_treinado(self):
        gerador = GeradorLSTM('medo')
        gerador.intencoes = {'medo_geral'}
        gerador.ids = {'medo': 7, 'geral': 8}

        gerador.usa_intencao_decoder = True
        self.assertEqual(
            gerador._prefixo_decoder('outra'),
            [TOKEN_START, 7, 8],
        )

        gerador.usa_intencao_decoder = False
        self.assertEqual(gerador._prefixo_decoder('outra'), [TOKEN_START])

    def test_formata_capitaliza_inicio_das_frases(self):
        self.assertEqual(
            GeradorLSTM._formatar(['olá', '.', 'tudo', 'bem', '?']),
            'Olá. Tudo bem?',
        )
        self.assertEqual(
            GeradorLSTM._formatar(['tudo', 'bem']),
            'Tudo bem.',
        )

    def test_resposta_da_intencao_ignora_placeholder(self):
        modelo = ModeloEmocao('ansiedade')
        modelo.dados_treino = {
            'intencoes': [
                {
                    'tag': 'saudacao',
                    'respostas': [
                        'PREENCHA: resposta provisória',
                        'Boa tarde! Como você está?',
                    ],
                },
                {
                    'tag': 'despedida',
                    'respostas': ['PREENCHA: despedida'],
                },
            ]
        }
        modelo.base_conhecimento = {}

        self.assertEqual(
            modelo.responder_intencao('saudacao'),
            'Boa tarde! Como você está?',
        )
        self.assertIsNone(modelo.responder_intencao('despedida'))


if __name__ == '__main__':
    unittest.main()
