import unittest

from avaliar import calcular_metricas


class AvaliacaoMetricasTests(unittest.TestCase):
    def test_matriz_metricas_e_recall_de_fallback(self):
        casos = [
            {'tipo': 'tipica', 'intencao_esperada': 'estudos_trabalho'},
            {'tipo': 'tipica', 'intencao_esperada': 'relacionamentos'},
            {'tipo': 'ambigua', 'intencao_esperada': 'nao_entendi'},
            {'tipo': 'fora_escopo', 'intencao_esperada': 'nao_entendi'},
        ]
        metricas = calcular_metricas(
            casos,
            [
                'estudos_trabalho', 'decisoes_mudancas',
                'nao_entendi', 'decisoes_mudancas',
            ],
        )
        self.assertEqual(metricas['total_casos'], 4)
        self.assertEqual(metricas['acuracia'], 0.5)
        self.assertEqual(metricas['por_intencao']['relacionamentos']['recall'], 0)
        self.assertEqual(metricas['recall_fallback_ambiguo_fora_escopo'], 0.5)
        self.assertEqual(
            metricas['matriz_confusao']['relacionamentos']['decisoes_mudancas'],
            1,
        )


if __name__ == '__main__':
    unittest.main()
