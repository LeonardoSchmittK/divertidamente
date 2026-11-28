import unittest
from unittest.mock import patch

from modelo_emocao import ModeloEmocao
from nucleo_chatbot import EMOCOES
from servidor import carregar_modelos_disponiveis, create_app


class ModeloReferenciaTests(unittest.TestCase):
    def test_seis_vozes_com_apenas_um_artefato_treinado(self):
        medo = ModeloEmocao('medo').carregar()

        def carregar_so_referencia(modelo):
            if modelo.nome != 'medo':
                raise FileNotFoundError(modelo.caminho_modelo)
            return medo

        with patch.object(ModeloEmocao, 'carregar', carregar_so_referencia):
            registros = carregar_modelos_disponiveis().copy()
        cliente = create_app(registros).test_client()
        estado = cliente.get('/api/emocoes').get_json()
        self.assertEqual(set(estado), set(EMOCOES))
        self.assertTrue(all(voz['disponivel'] for voz in estado.values()))
        self.assertEqual([nome for nome in estado if estado[nome]['treinado']], ['medo'])
        self.assertIs(registros['alegria']['modelo'].classificador_referencia, medo)

        cena = cliente.post('/api/pensamento', json={
            'pensamento': 'Ganhei a partida no último segundo!',
        }).get_json()
        self.assertEqual(cena['status'], 'pronto')
        self.assertEqual(cena['respostas']['alegria']['modo_modelo'], 'base')
        self.assertEqual(cena['respostas']['medo']['modo_modelo'], 'treinado')
        falas = [e['texto'] for e in cena['cena']['eventos'] if e['tipo'] == 'reacao']
        self.assertEqual(len(set(falas)), len(EMOCOES))

        cena_prova = cliente.post('/api/pensamento', json={
            'pensamento': 'tenho uma prova amanha',
        }).get_json()
        medo_prova = cena_prova['respostas']['medo']
        self.assertEqual(medo_prova['cenario'], 'prova')
        self.assertIn('E se der branco', medo_prova['texto'])
        self.assertEqual(len(cena_prova['cena']['eventos']), 6)
