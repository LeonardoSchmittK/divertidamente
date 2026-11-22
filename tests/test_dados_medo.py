import json
import unittest
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PASTA_MEDO = RAIZ / 'emocoes' / 'medo'
INTENCOES_SIMPLES = {'saudacao', 'despedida', 'nao_entendi'}
PALAVRAS_MEDO = (
    'medo', 'preocup', 'insegur', 'nervos', 'assust', 'pânico',
    'receio', 'apavor', 'ansios',
)
MARCADORES_MEDO = (
    'e se', 'medo', 'preocup', 'insegur', 'risco', 'cuidado', 'confer',
    'melhor', 'plano b', 'vai que', 'nunca se sabe', 'precau', 'pior',
    'errado', 'problema', 'assust', 'perigo', 'ameaça', 'desconfi',
    'cautel', 'atento', 'observ', 'evita', 'protege', 'garantia',
)


def carregar(nome):
    with open(PASTA_MEDO / nome, encoding='utf-8') as arquivo:
        return json.load(arquivo)


class DadosMedoTests(unittest.TestCase):
    def setUp(self):
        self.treino = carregar('dados_treino.json')
        self.respostas = carregar('dados_respostas.json')

    def test_tags_e_padroes_sem_duplicatas(self):
        tags = [intencao['tag'] for intencao in self.treino['intencoes']]
        self.assertEqual(len(tags), len(set(tags)))

        padroes = [
            padrao
            for intencao in self.treino['intencoes']
            for padrao in intencao['padroes']
        ]
        duplicados = [
            padrao
            for padrao, quantidade in Counter(padroes).items()
            if quantidade > 1
        ]
        self.assertEqual(duplicados, [])

    def test_sem_respostas_provisorias(self):
        for arquivo in ('dados_treino.json', 'dados_respostas.json'):
            texto = (PASTA_MEDO / arquivo).read_text(encoding='utf-8')
            self.assertNotIn('PREENCHA:', texto)

    def test_conversas_apontam_para_intencoes_existentes(self):
        tags = {intencao['tag'] for intencao in self.treino['intencoes']}
        for conversa in self.respostas['conversas']:
            self.assertIn(conversa['intencao'], tags)

    def test_toda_intencao_de_conteudo_tem_conversas(self):
        tags = {
            intencao['tag'] for intencao in self.treino['intencoes']
        } - INTENCOES_SIMPLES
        usadas = {
            conversa['intencao'] for conversa in self.respostas['conversas']
        }
        self.assertEqual(tags - usadas, set())

    def test_cada_intencao_tem_entrada_neutra(self):
        tags = {
            intencao['tag'] for intencao in self.treino['intencoes']
        } - INTENCOES_SIMPLES - {'medo_geral'}

        for tag in tags:
            frases = [
                conversa['entrada']
                for conversa in self.respostas['conversas']
                if conversa['intencao'] == tag
            ]
            frases.extend(
                variacao
                for conversa in self.respostas['conversas']
                if conversa['intencao'] == tag
                for variacao in conversa.get('variacoes', [])
            )
            neutras = [
                frase for frase in frases
                if not any(
                    palavra in frase.casefold()
                    for palavra in PALAVRAS_MEDO
                )
            ]
            self.assertTrue(
                neutras,
                f'a intenção {tag} não tem entrada neutra',
            )

    def test_respostas_expressam_cautela_do_medo(self):
        for conversa in self.respostas['conversas']:
            resposta = conversa['resposta'].casefold()
            self.assertTrue(
                any(marcador in resposta for marcador in MARCADORES_MEDO),
                f'resposta sem cautela do medo: {conversa["resposta"]}',
            )

    def test_conversas_tem_entrada_e_resposta(self):
        for conversa in self.respostas['conversas']:
            self.assertTrue(conversa['entrada'].strip())
            self.assertTrue(conversa['resposta'].strip())
            for variacao in conversa.get('variacoes', []):
                self.assertTrue(variacao.strip())

    def test_entradas_e_variacoes_sem_duplicatas(self):
        frases = []
        for conversa in self.respostas['conversas']:
            frases.append(conversa['entrada'])
            frases.extend(conversa.get('variacoes', []))

        duplicadas = [
            frase
            for frase, quantidade in Counter(frases).items()
            if quantidade > 1
        ]
        self.assertEqual(duplicadas, [])

    def test_minimo_de_pares_para_o_gerador(self):
        pares = sum(
            1 + len(conversa.get('variacoes', []))
            for conversa in self.respostas['conversas']
        )
        self.assertGreaterEqual(pares, 8)


if __name__ == '__main__':
    unittest.main()
