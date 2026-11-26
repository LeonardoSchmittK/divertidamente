import json
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path

from avaliar import BaselineNaiveBayes, main as executar_avaliacao
from nucleo_chatbot import EMOCOES, INTENCOES_CONTEUDO, TAGS_ESPERADAS
from treinar import main as executar_treino
from validar_dados import validar_datasets


RAIZ = Path(__file__).resolve().parents[1]


class DadosProjetoTests(unittest.TestCase):
    def test_fontes_nao_aprovadas_bloqueiam_treino_e_avaliacao(self):
        erros = validar_datasets(RAIZ)
        self.assertTrue(any('Treino e avaliação bloqueados' in erro for erro in erros))
        self.assertTrue(any('fontes de entrada aprovadas' in erro for erro in erros))

    def test_dados_sinteticos_nao_estao_nos_caminhos_ativos(self):
        for emocao in EMOCOES:
            with self.subTest(emocao=emocao):
                self.assertFalse(
                    (RAIZ / 'emocoes' / emocao / 'dados_treino.json').exists()
                )
                self.assertFalse(
                    (RAIZ / 'emocoes' / emocao / 'dados_respostas.json').exists()
                )
        self.assertFalse((RAIZ / 'avaliacao' / 'casos_teste.json').exists())

    def test_arquivos_legados_estao_preservados_e_identificados(self):
        manifesto = json.loads(
            (RAIZ / 'emocoes' / 'origem_dos_dados.json')
            .read_text(encoding='utf-8')
        )
        self.assertEqual(manifesto['status'], 'bloqueado')
        self.assertEqual(manifesto['fontes_aprovadas'], [])
        self.assertEqual(len(manifesto['arquivos_legados_sinteticos']), 13)
        for caminho in manifesto['arquivos_legados_sinteticos']:
            with self.subTest(caminho=caminho):
                self.assertTrue((RAIZ / caminho).is_file())

    def test_taxonomia_dos_datasets_legados_preservada(self):
        for emocao in EMOCOES:
            with self.subTest(emocao=emocao):
                dados = json.loads(
                    (RAIZ / 'dados_legados_sinteticos' / 'emocoes' / emocao
                     / 'dados_treino.json').read_text(encoding='utf-8')
                )
                self.assertEqual(
                    [item['tag'] for item in dados['intencoes']],
                    list(TAGS_ESPERADAS),
                )

    def test_casos_legados_nao_sao_conjunto_de_avaliacao_ativo(self):
        casos = json.loads(
            (RAIZ / 'dados_legados_sinteticos' / 'avaliacao'
             / 'casos_teste.json').read_text(encoding='utf-8')
        )
        self.assertEqual(len(casos), 30)
        self.assertEqual(
            {caso['tipo'] for caso in casos},
            {'tipica', 'parafrase', 'ambigua', 'fora_escopo'},
        )

    def test_conversas_legadas_cobrem_taxonomia_anterior(self):
        for emocao in EMOCOES:
            with self.subTest(emocao=emocao):
                dados = json.loads(
                    (RAIZ / 'dados_legados_sinteticos' / 'emocoes' / emocao
                     / 'dados_respostas.json').read_text(encoding='utf-8')
                )
                tags = {item['intencao'] for item in dados['conversas']}
                self.assertEqual(tags, set(INTENCOES_CONTEUDO))

    def test_treino_e_avaliacao_nao_usam_fontes_nao_aprovadas(self):
        saida_treino = StringIO()
        saida_avaliacao = StringIO()
        with redirect_stderr(saida_treino):
            resultado_treino = executar_treino(['ansiedade', '1'])
        with redirect_stderr(saida_avaliacao):
            resultado_avaliacao = executar_avaliacao(['--emocao', 'ansiedade'])
        self.assertEqual(resultado_treino, 1)
        self.assertEqual(resultado_avaliacao, 1)
        self.assertIn('Treinamento cancelado', saida_treino.getvalue())
        self.assertIn('Avaliação cancelada', saida_avaliacao.getvalue())

    def test_baseline_naive_bayes_e_executavel_sem_tensorflow(self):
        dados = {
            'intencoes': [
                {
                    'tag': 'estudos_trabalho',
                    'padroes': [
                        'prova aula estudo', 'prova escola caderno',
                        'trabalho prova aula',
                    ],
                },
                {
                    'tag': 'relacionamentos',
                    'padroes': [
                        'amigo conversa relação', 'família conversa afeto',
                        'amizade relação pessoa',
                    ],
                },
                {
                    'tag': 'decisoes_mudancas',
                    'padroes': [
                        'mudar cidade plano', 'escolher curso decisão',
                        'planejar mudança opção',
                    ],
                },
                {
                    'tag': 'nao_entendi',
                    'padroes': [
                        'não entendi pergunta', 'assunto desconhecido texto',
                        'não sei explicar',
                    ],
                },
            ]
        }
        modelo = BaselineNaiveBayes().ajustar(dados)
        self.assertEqual(modelo.prever('prova aula')[0], 'estudos_trabalho')


if __name__ == '__main__':
    unittest.main()
