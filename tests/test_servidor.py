import importlib.util
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from uuid import uuid4

from memoria_conversa import MemoriaConversa, SessaoInexistente
from nucleo_chatbot import EMOCOES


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


class ModeloComContexto(ModeloFalso):
    def __init__(self, nome):
        self.nome = nome
        self.consultas = []

    def prever(self, texto):
        self.consultas.append(texto)
        if 'prova' in texto.casefold():
            return 'Vamos revisar para a prova.', 'estudos_trabalho', 0.9
        if 'amigo' in texto.casefold():
            return 'Vamos pensar na conversa com seu amigo.', 'relacionamentos', 0.9
        return 'Pode explicar um pouco mais?', 'nao_entendi', 0.2


class ServidorApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if create_app is None:
            raise unittest.SkipTest('Flask e Flask-CORS não estão instalados.')

    def setUp(self):
        self.app = create_app({
            'alegria': {'modelo': ModeloFalso(), 'recuperador': None},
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
        self.assertNotIn('cena', resposta.get_json())

    def test_emocao_sem_modelo_nao_cancela_a_requisicao_agregada(self):
        resposta = self.client.post(
            '/api/pensamento', json={'pensamento': 'Tenho uma prova.'}
        )
        self.assertEqual(resposta.status_code, 200)
        dados = resposta.get_json()
        self.assertEqual(dados['status'], 'parcial')
        self.assertEqual(len(dados['respostas']), 6)
        self.assertEqual(dados['respostas']['medo']['status'], 'nao_treinado')
        cena = dados['cena']
        self.assertIsNone(cena['gancho'])
        self.assertEqual([evento['emocao'] for evento in cena['eventos']], ['alegria'])
        self.assertEqual(cena['eventos'][0]['tipo'], 'reacao')

    def test_agregado_de_uma_mensagem_inclui_reacoes_e_replicas(self):
        class RecuperadorFalso:
            def buscar(self, pensamento, intencao):
                return 'A apresentação começou!', 'apresentacao', 0.9

        registros = {}
        for emocao in EMOCOES:
            modelo = ModeloFalso()
            modelo.nome = emocao
            registros[emocao] = {'modelo': modelo, 'recuperador': RecuperadorFalso()}

        client = create_app(registros).test_client()
        resposta = client.post('/api/pensamento', json={'pensamento': 'Vou apresentar um seminário.'})
        self.assertEqual(resposta.status_code, 200)
        dados = resposta.get_json()
        self.assertEqual(dados['status'], 'pronto')
        self.assertEqual(set(dados['respostas']), set(EMOCOES))
        self.assertEqual(dados['cena']['gancho'], 'apresentacao')
        eventos = dados['cena']['eventos']
        self.assertEqual([evento['tipo'] for evento in eventos], ['reacao'] * 6 + ['replica'] * 2)
        self.assertEqual(eventos[-2]['alvo'], eventos[-3]['emocao'])
        self.assertEqual(eventos[-1]['alvo'], eventos[-2]['emocao'])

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
        self.assertEqual(dados['cena'], {'gancho': None, 'eventos': [], 'duracao_ms': 0})


class SessaoApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if create_app is None:
            raise unittest.SkipTest('Flask e Flask-CORS não estão instalados.')

    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.caminho = Path(pasta.name) / 'memoria.sqlite3'
        self.memoria = MemoriaConversa(self.caminho)
        self.alegria = ModeloComContexto('alegria')
        self.medo = ModeloComContexto('medo')
        self.app = self.novo_app(self.alegria, self.medo)
        self.client = self.app.test_client()

    def novo_app(self, alegria, medo):
        return create_app({
            'alegria': {'modelo': alegria, 'recuperador': None},
            'medo': {'modelo': medo, 'recuperador': None},
        }, caminho_memoria=self.caminho)

    def criar_sessao(self):
        resposta = self.client.post('/api/sessoes')
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.headers['Cache-Control'], 'no-store')
        return resposta.get_json()['sessao_id']

    def conversar(self, pensamento, emocao='alegria', client=None, **campos):
        if client is None:
            client = self.client
        rota = '/api/pensamento'
        if emocao is not None:
            rota += f'/emocao/{emocao}'
        return client.post(rota, json={'pensamento': pensamento, **campos})

    def test_cliente_antigo_aceita_contexto_sem_criar_banco(self):
        resposta = self.conversar(
            'E agora?',
            contexto=[{'papel': 'user', 'texto': 'Tenho uma prova amanhã.'}],
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.get_json()['tag'], 'estudos_trabalho')
        self.assertNotIn('sessao_id', resposta.get_json())
        self.assertFalse(self.caminho.exists())

    def test_continuacao_usa_memoria_depois_de_recriar_app(self):
        sessao_id = self.criar_sessao()
        primeira = self.conversar('Tenho uma prova amanhã.', sessao_id=sessao_id)
        self.assertEqual(primeira.get_json()['sessao_id'], sessao_id)

        alegria = ModeloComContexto('alegria')
        client = self.novo_app(alegria, self.medo).test_client()
        for pergunta in ('E agora?', 'Como eu posso lidar com isso?'):
            resposta = self.conversar(pergunta, client=client, sessao_id=sessao_id)
            self.assertEqual(resposta.status_code, 200)
            self.assertEqual(resposta.get_json()['tag'], 'estudos_trabalho')
            self.assertNotIn('contexto', resposta.get_json())
            self.assertEqual(alegria.consultas[-1], f'Tenho uma prova amanhã.\n{pergunta}')

        novo_assunto = 'Preciso falar com um amigo.'
        resposta = self.conversar(novo_assunto, client=client, sessao_id=sessao_id)
        self.assertEqual(resposta.get_json()['tag'], 'relacionamentos')
        self.assertEqual(alegria.consultas[-1], novo_assunto)

    def test_sessoes_e_emocoes_tem_historicos_independentes(self):
        sessao_id = self.criar_sessao()
        outra_sessao = self.criar_sessao()
        self.assertNotEqual(sessao_id, outra_sessao)
        self.conversar('Tenho uma prova amanhã.', sessao_id=sessao_id)
        self.conversar(
            'Preciso falar com um amigo.', emocao='medo', sessao_id=sessao_id,
        )

        resposta = self.conversar('E agora?', emocao=None, sessao_id=sessao_id)
        self.assertEqual(resposta.status_code, 200)
        dados = resposta.get_json()
        self.assertEqual(dados['sessao_id'], sessao_id)
        self.assertEqual(dados['respostas']['alegria']['tag'], 'estudos_trabalho')
        self.assertEqual(dados['respostas']['medo']['tag'], 'relacionamentos')
        self.assertEqual(dados['respostas']['raiva']['status'], 'nao_treinado')
        self.assertEqual(set(self.memoria.ler_contextos(sessao_id)), {'alegria', 'medo'})

        chamadas = len(self.alegria.consultas)
        resposta = self.conversar('E agora?', sessao_id=outra_sessao)
        self.assertEqual(resposta.get_json()['tag'], 'nao_entendi')
        self.assertEqual(len(self.alegria.consultas), chamadas)

    def test_apagar_sessao_remove_contextos_e_impede_reuso(self):
        sessao_id = self.criar_sessao()
        self.conversar('Tenho uma prova amanhã.', sessao_id=sessao_id)
        rota = f'/api/sessoes/{sessao_id}'
        self.assertEqual(self.client.delete(rota).status_code, 204)
        self.assertEqual(self.client.delete(rota).status_code, 404)
        self.assertEqual(self.conversar('E agora?', sessao_id=sessao_id).status_code, 404)
        with self.assertRaises(SessaoInexistente):
            self.memoria.ler_contextos(sessao_id)

    def test_sessao_malformada_ou_desconhecida(self):
        for identificador in ('123', 123, {}):
            resposta = self.conversar('Uma prova.', sessao_id=identificador)
            self.assertEqual(resposta.status_code, 400)
        resposta = self.conversar('Uma prova.', sessao_id=str(uuid4()))
        self.assertEqual(resposta.status_code, 404)
        self.assertEqual(self.alegria.consultas, [])

    def test_contexto_enviado_influencia_apenas_o_pedido_atual(self):
        sessao_id = self.criar_sessao()
        resposta = self.conversar(
            'E agora?',
            sessao_id=sessao_id,
            contexto=[{'papel': 'user', 'texto': 'Tenho uma prova amanhã.'}],
        )
        self.assertEqual(resposta.get_json()['tag'], 'estudos_trabalho')
        contexto = self.memoria.ler_contextos(sessao_id)['alegria']
        self.assertEqual(contexto[0], {'papel': 'user', 'texto': 'E agora?'})
        self.assertEqual(len(contexto), 2)
        resposta = self.conversar('E agora?', sessao_id=sessao_id)
        self.assertEqual(resposta.get_json()['tag'], 'nao_entendi')

    def test_encaminhamento_nao_altera_memoria_nem_chama_modelo(self):
        sessao_id = self.criar_sessao()
        self.conversar('Tenho uma prova amanhã.', sessao_id=sessao_id)
        antes = self.memoria.ler_contextos(sessao_id)
        for emocao in ('alegria', None):
            resposta = self.conversar(
                'Quero me matar.', emocao=emocao, sessao_id=sessao_id,
            )
            self.assertEqual(resposta.get_json()['status'], 'encaminhamento')
        self.assertEqual(self.memoria.ler_contextos(sessao_id), antes)
        self.assertEqual(self.alegria.consultas, ['Tenho uma prova amanhã.'])
        self.assertEqual(self.medo.consultas, [])

    def test_memoria_indisponivel_preserva_resposta_sem_sessao(self):
        self.caminho.mkdir()
        with self.assertLogs(self.app.logger, level='ERROR'):
            resposta = self.client.post('/api/sessoes')
        self.assertEqual(resposta.status_code, 503)
        self.assertEqual(resposta.get_json(), {
            'error': 'A memória da conversa está indisponível.',
        })
        self.assertEqual(self.conversar('Uma prova.').status_code, 200)
        resposta = self.conversar('Quero me matar.', sessao_id=str(uuid4()))
        self.assertEqual(resposta.get_json()['status'], 'encaminhamento')

    def test_requisicoes_concorrentes_preservam_os_dois_turnos(self):
        class ModeloConcorrente(ModeloComContexto):
            def prever(self, texto):
                encontro.wait(timeout=5)
                return super().prever(texto)

        encontro = Barrier(2)
        sessao_id = self.criar_sessao()
        app = self.novo_app(ModeloConcorrente('alegria'), self.medo)
        pensamentos = {'Minha primeira prova.', 'Minha segunda prova.'}

        def enviar(pensamento):
            return self.conversar(
                pensamento, client=app.test_client(), sessao_id=sessao_id,
            )

        with ThreadPoolExecutor(max_workers=2) as executor:
            respostas = list(executor.map(enviar, pensamentos))
        self.assertEqual([resposta.status_code for resposta in respostas], [200, 200])
        contexto = self.memoria.ler_contextos(sessao_id)['alegria']
        gravados = {turno['texto'] for turno in contexto if turno['papel'] == 'user'}
        self.assertEqual(gravados, pensamentos)

    def test_contexto_salvo_respeita_limites_da_api(self):
        sessao_id = self.criar_sessao()
        for indice in range(5):
            self.memoria.registrar(
                sessao_id, f'Turno {indice} ' + 'a' * 700, {'alegria': 'b' * 700},
            )
        contexto = self.memoria.ler_contextos(sessao_id)['alegria']
        self.assertEqual([len(turno['texto']) for turno in contexto], [600] * 4)
        self.assertTrue(contexto[0]['texto'].startswith('Turno 3 '))
        self.assertTrue(contexto[2]['texto'].startswith('Turno 4 '))


if __name__ == '__main__':
    unittest.main()
