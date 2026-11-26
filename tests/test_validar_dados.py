import unittest

from nucleo_chatbot import EMOCOES
from validar_dados import RAIZ, ler_dados, validar_datasets, validar_entradas, validar_respostas


class DadosProjetoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entradas = ler_dados(RAIZ / 'dados/intencoes.json')
        cls.fontes = ler_dados(RAIZ / 'dados/fontes.json')['fontes']

    def test_bases_ativas_e_fontes_sao_validas(self):
        self.assertEqual(validar_datasets(), [])
        self.assertGreaterEqual(sum(a['particao'] == 'teste' for a in self.entradas), 20)

    def test_textos_normalizados_nao_vazam_entre_particoes(self):
        linha = {**self.entradas[0], 'id': 'duplicada', 'particao': 'teste', 'grupo': 'outro',
                 'texto': self.entradas[0]['texto'].upper()}
        erros = validar_entradas([*self.entradas, linha], self.fontes)
        self.assertTrue(any('texto normalizado duplicado' in erro for erro in erros))

    def test_familias_de_exemplos_nao_vazam_entre_particoes(self):
        linha = {**self.entradas[0], 'id': 'nova', 'particao': 'teste',
                 'texto': 'Outra maneira de formular uma situação próxima.'}
        erros = validar_entradas([*self.entradas, linha], self.fontes)
        self.assertTrue(any('cruza partições' in erro for erro in erros))

    def test_fonte_publica_precisa_de_atribuicao(self):
        linha = {**self.entradas[0], 'fonte': 'tatoeba', 'referencia': '', 'autor': ''}
        erros = validar_entradas([linha, *self.entradas[1:]], self.fontes)
        self.assertTrue(any('requer autor e referência' in erro for erro in erros))

    def test_base_de_cada_emocao_cobre_o_mesmo_conjunto_de_cenarios(self):
        cenarios = ler_dados(RAIZ / 'dados/cenarios.json')
        for nome in EMOCOES:
            with self.subTest(emocao=nome):
                respostas = ler_dados(RAIZ / 'emocoes' / nome / 'dados_respostas.json')
                self.assertEqual(validar_respostas(nome, respostas, cenarios), [])
                del respostas['por_cenario'][cenarios[0]['id']]
                self.assertTrue(validar_respostas(nome, respostas, cenarios))
