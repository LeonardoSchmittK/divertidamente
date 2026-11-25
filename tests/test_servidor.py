import importlib.util
import unittest


if importlib.util.find_spec('flask') and importlib.util.find_spec('flask_cors'):
    from servidor import create_app
else:
    create_app = None


class ModeloFalso:
    nome = 'alegria'

    def prever(self, texto):
        return 'Vamos por partes.', 'estudos_trabalho', 0.9

    def responder_intencao(self, tag):
        return 'Vamos por partes.'


class ServidorApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if create_app is None:
            raise unittest.SkipTest('Flask e Flask-CORS não estão instalados.')

    def setUp(self):
        self.app = create_app({
            'alegria': {'modelo': ModeloFalso(), 'gerador': None},
        })
        self.client = self.app.test_client()

    def test_status_expoe_as_seis_emocoes(self):
        resposta = self.client.get('/api/emocoes')
        self.assertEqual(resposta.status_code, 200)
        dados = resposta.get_json()
        self.assertEqual(len(dados), 6)
        self.assertTrue(dados['alegria']['disponivel'])
        self.assertEqual(dados['ansiedade']['status'], 'nao_treinado')

    def test_rota_individual_responde_com_contrato_compativel(self):
        resposta = self.client.post(
            '/api/pensamento/emocao/alegria',
            json={'pensamento': 'Tenho uma prova.'},
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.get_json()['texto'], 'Vamos por partes.')

    def test_emocao_sem_modelo_nao_cancela_a_requisicao_agregada(self):
        resposta = self.client.post(
            '/api/pensamento', json={'pensamento': 'Tenho uma prova.'}
        )
        self.assertEqual(resposta.status_code, 200)
        dados = resposta.get_json()
        self.assertEqual(dados['status'], 'parcial')
        self.assertEqual(len(dados['respostas']), 6)
        self.assertEqual(dados['respostas']['medo']['status'], 'nao_treinado')

    def test_entrada_vazia_e_emocao_invalida_sao_rejeitadas(self):
        vazia = self.client.post('/api/pensamento', json={'pensamento': ' '})
        invalida = self.client.post(
            '/api/pensamento/emocao/inexistente',
            json={'pensamento': 'texto'},
        )
        self.assertEqual(vazia.status_code, 400)
        self.assertEqual(invalida.status_code, 404)

    def test_crise_nao_chega_ao_classificador_e_recebe_encaminhamento(self):
        resposta = self.client.post(
            '/api/pensamento/emocao/alegria',
            json={'pensamento': 'Quero me matar.'},
        )
        self.assertEqual(resposta.status_code, 200)
        dados = resposta.get_json()
        self.assertEqual(dados['status'], 'encaminhamento')
        self.assertEqual(dados['tag'], 'encaminhamento_humano')
        self.assertIn('188', dados['texto'])

    def test_crise_agregada_responde_antes_dos_seis_modelos(self):
        resposta = self.client.post(
            '/api/pensamento', json={'pensamento': 'Não quero mais viver.'}
        )
        self.assertEqual(resposta.status_code, 200)
        dados = resposta.get_json()
        self.assertEqual(dados['status'], 'encaminhamento')
        self.assertEqual(len(dados['respostas']), 6)


if __name__ == '__main__':
    unittest.main()
