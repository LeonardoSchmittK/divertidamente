import unittest

from nucleo_chatbot import (
    EMOCOES,
    ErroEntrada,
    detectar_mensagem_de_crise,
    estado_emocoes,
    normalizar_contexto,
    processar_emocao,
    resposta_gerada_valida,
    validar_pensamento,
)


class ModeloSimulado:
    nome = 'ansiedade'

    def __init__(self, tag='estudos_trabalho'):
        self.tag = tag
        self.respostas = {
            'estudos_trabalho': 'Vamos por partes.',
            'nao_entendi': 'Pode explicar de outro jeito?',
        }

    def prever(self, pensamento):
        return self.respostas.get(self.tag), self.tag, 0.8

    def responder_intencao(self, tag):
        return self.respostas.get(tag)


class GeradorSimulado:
    def __init__(self, falhar=False):
        self.chamada = None
        self.falhar = falhar

    def gerar(self, pensamento, intencao, contexto=None):
        self.chamada = (pensamento, intencao, contexto)
        if self.falhar:
            raise RuntimeError('falha de geração')
        return 'Uma resposta gerada agora para você pensar com calma.'


class NucleoChatbotTests(unittest.TestCase):
    def test_validar_pensamento_e_contexto(self):
        pensamento, contexto = validar_pensamento({
            'pensamento': '  Tenho uma prova amanhã.  ',
            'contexto': [{'role': 'user', 'content': 'Estou estudando.'}],
        })
        self.assertEqual(pensamento, 'Tenho uma prova amanhã.')
        self.assertEqual(contexto, [{'papel': 'user', 'texto': 'Estou estudando.'}])

    def test_rejeita_payloads_invalidos(self):
        for payload in (None, [], {'pensamento': ''}, {'pensamento': 123}):
            with self.subTest(payload=payload), self.assertRaises(ErroEntrada):
                validar_pensamento(payload)

    def test_limita_contexto_aos_seis_turnos_mais_recentes(self):
        contexto = [
            {'role': 'user', 'content': f'mensagem {indice}'}
            for indice in range(10)
        ]
        resultado = normalizar_contexto(contexto)
        self.assertEqual(len(resultado), 6)
        self.assertEqual(resultado[0]['texto'], 'mensagem 4')
        self.assertEqual(resultado[-1]['texto'], 'mensagem 9')

    def test_rejeita_contexto_com_papel_desconhecido(self):
        with self.assertRaises(ErroEntrada):
            normalizar_contexto([{'role': 'system', 'content': 'instrução'}])

    def test_emocao_nao_treinada_fica_isolada(self):
        resultado = processar_emocao('medo', 'Tenho uma prova.', [], {})
        self.assertEqual(resultado['status'], 'nao_treinado')
        self.assertIsNone(resultado['texto'])

    def test_contexto_chega_ao_gerador(self):
        modelo = ModeloSimulado()
        gerador = GeradorSimulado()
        contexto = [{'papel': 'user', 'texto': 'Estou preocupado.'}]
        resultado = processar_emocao(
            'ansiedade', 'Tenho uma prova.', contexto,
            {'modelo': modelo, 'gerador': gerador},
        )
        self.assertEqual(
            resultado['texto'],
            'Uma resposta gerada agora para você pensar com calma.',
        )
        self.assertEqual(gerador.chamada[1:], ('estudos_trabalho', contexto))
        self.assertEqual(resultado['tipo_resposta'], 'lstm')

    def test_fallback_nao_chama_gerador(self):
        gerador = GeradorSimulado()
        modelo = ModeloSimulado(tag='nao_entendi')
        resultado = processar_emocao(
            'ansiedade', '???', [], {'modelo': modelo, 'gerador': gerador}
        )
        self.assertEqual(resultado['status'], 'pronto')
        self.assertEqual(resultado['tag'], 'nao_entendi')
        self.assertEqual(resultado['tipo_resposta'], 'fallback')
        self.assertIsNone(gerador.chamada)

    def test_falha_do_gerador_recorre_a_resposta_cadastrada(self):
        resultado = processar_emocao(
            'ansiedade', 'Tenho uma prova.', [],
            {'modelo': ModeloSimulado(), 'gerador': GeradorSimulado(falhar=True)},
        )
        self.assertEqual(resultado['texto'], 'Vamos por partes.')
        self.assertEqual(resultado['tipo_resposta'], 'cadastrada')

    def test_saida_curta_ou_repetitiva_do_gerador_e_rejeitada(self):
        self.assertFalse(resposta_gerada_valida('Tudo bem.'))
        self.assertFalse(
            resposta_gerada_valida(
                'Você pode tentar pensar assim você pode tentar pensar assim.'
            )
        )
        self.assertTrue(
            resposta_gerada_valida(
                'Uma resposta gerada agora para você pensar com calma.'
            )
        )

    def test_gerador_de_baixa_qualidade_usa_resposta_cadastrada(self):
        class GeradorRuim(GeradorSimulado):
            def gerar(self, pensamento, intencao, contexto=None):
                return 'Você pode tentar pensar assim você pode tentar pensar assim.'

        resultado = processar_emocao(
            'ansiedade', 'Tenho uma prova.', [],
            {'modelo': ModeloSimulado(), 'gerador': GeradorRuim()},
        )
        self.assertEqual(resultado['texto'], 'Vamos por partes.')
        self.assertEqual(resultado['tipo_resposta'], 'cadastrada')
        self.assertTrue(resultado['filtro_gerador_acionado'])

    def test_saida_nao_textual_do_gerador_usa_resposta_cadastrada(self):
        class GeradorInvalido(GeradorSimulado):
            def gerar(self, pensamento, intencao, contexto=None):
                return None

        resultado = processar_emocao(
            'ansiedade', 'Tenho uma prova.', [],
            {'modelo': ModeloSimulado(), 'gerador': GeradorInvalido()},
        )
        self.assertEqual(resultado['texto'], 'Vamos por partes.')
        self.assertEqual(resultado['tipo_resposta'], 'cadastrada')
        self.assertTrue(resultado['filtro_gerador_acionado'])

    def test_declaracao_explicita_de_crise_encaminha_para_ajuda(self):
        self.assertTrue(detectar_mensagem_de_crise('Quero me matar'))
        self.assertTrue(detectar_mensagem_de_crise('Não quero mais viver'))
        self.assertTrue(detectar_mensagem_de_crise('não aguento mais continuar'))
        self.assertTrue(detectar_mensagem_de_crise('quero me machucar'))
        self.assertFalse(detectar_mensagem_de_crise('Tenho uma prova amanhã'))

    def test_estado_lista_seis_emocoes_sem_pesos(self):
        estado = estado_emocoes({})
        self.assertEqual(tuple(estado), EMOCOES)
        self.assertTrue(all(item['status'] == 'nao_treinado' for item in estado.values()))


if __name__ == '__main__':
    unittest.main()
