import json
import unittest
from pathlib import Path

from nucleo_chatbot import EMOCOES, INTENCOES_CONTEUDO, TAGS_ESPERADAS
from validar_dados import validar_datasets


RAIZ = Path(__file__).resolve().parents[1]


class DadosProjetoTests(unittest.TestCase):
    def test_seis_datasets_passam_no_validador(self):
        self.assertEqual(validar_datasets(RAIZ), [])

    def test_todas_as_emocoes_usam_a_taxonomia_comum(self):
        for emocao in EMOCOES:
            with self.subTest(emocao=emocao):
                dados = json.loads(
                    (RAIZ / 'emocoes' / emocao / 'dados_treino.json')
                    .read_text(encoding='utf-8')
                )
                self.assertEqual(
                    [item['tag'] for item in dados['intencoes']],
                    list(TAGS_ESPERADAS),
                )

    def test_cada_emocao_tem_conversas_nas_tres_categorias(self):
        for emocao in EMOCOES:
            with self.subTest(emocao=emocao):
                dados = json.loads(
                    (RAIZ / 'emocoes' / emocao / 'dados_respostas.json')
                    .read_text(encoding='utf-8')
                )
                tags = {item['intencao'] for item in dados['conversas']}
                self.assertEqual(tags, set(INTENCOES_CONTEUDO))

    def test_avaliacao_tem_30_casos_e_cobertura_exigida(self):
        casos = json.loads(
            (RAIZ / 'avaliacao' / 'casos_teste.json').read_text(encoding='utf-8')
        )
        self.assertEqual(len(casos), 30)
        self.assertEqual(
            {caso['tipo'] for caso in casos},
            {'tipica', 'parafrase', 'ambigua', 'fora_escopo'},
        )


if __name__ == '__main__':
    unittest.main()
