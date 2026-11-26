import unittest

from nucleo_chatbot import (
    EMOCOES, ErroEntrada, detectar_mensagem_de_crise, estado_emocoes,
    normalizar_contexto, processar_emocao, validar_pensamento,
)


class ModeloSimulado:
    nome = 'ansiedade'

    def __init__(self, tag='estudos_trabalho'):
        self.tag = tag
        self.consulta = None

    def prever(self, pensamento):
        self.consulta = pensamento
        return self.responder_intencao(self.tag), self.tag, 0.8

    def responder_intencao(self, tag):
        return 'Pode explicar de outro jeito?' if tag == 'nao_entendi' else 'Vamos por partes.'


class RecuperadorSimulado:
    def __init__(self, recupera=True):
        self.recupera = recupera
        self.chamada = None

    def buscar(self, pensamento, intencao):
        self.chamada = pensamento, intencao
        if self.recupera:
            return 'Confira a matéria da prova.', 'prova', 0.75
        return None

    def continuar(self, intencao):
        return 'Escolha a próxima atividade agora.'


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
            {'role': 'user', 'content': f'mensagem {indice}'} for indice in range(10)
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

    def test_recuperacao_de_resposta_informa_cenario(self):
        modelo, recuperador = ModeloSimulado(), RecuperadorSimulado()
        resultado = processar_emocao(
            'ansiedade', 'Tenho uma prova.', [],
            {'modelo': modelo, 'recuperador': recuperador},
        )
        self.assertEqual(resultado['texto'], 'Confira a matéria da prova.')
        self.assertEqual(resultado['cenario'], 'prova')
        self.assertEqual(resultado['tipo_resposta'], 'recuperada')

    def test_contexto_da_continuacao_chega_ao_classificador_e_a_busca(self):
        modelo, recuperador = ModeloSimulado(), RecuperadorSimulado()
        resultado = processar_emocao(
            'ansiedade', 'E depois?', [{'papel': 'user', 'texto': 'Tenho uma prova.'}],
            {'modelo': modelo, 'recuperador': recuperador},
        )
        self.assertEqual(modelo.consulta, 'Tenho uma prova.\nE depois?')
        self.assertEqual(recuperador.chamada[0], modelo.consulta)
        self.assertEqual(resultado['tipo_resposta'], 'continuacao')
        self.assertTrue(resultado['contexto_usado'])

    def test_continuacao_sem_contexto_pede_esclarecimento_sem_classificar(self):
        modelo = ModeloSimulado()
        resultado = processar_emocao('ansiedade', 'E depois?', [], {'modelo': modelo})
        self.assertEqual(resultado['tipo_resposta'], 'fallback')
        self.assertIsNone(modelo.consulta)

    def test_fallback_nao_chama_recuperador(self):
        recuperador = RecuperadorSimulado()
        resultado = processar_emocao(
            'ansiedade', '???', [],
            {'modelo': ModeloSimulado(tag='nao_entendi'), 'recuperador': recuperador},
        )
        self.assertEqual(resultado['status'], 'pronto')
        self.assertEqual(resultado['tipo_resposta'], 'fallback')
        self.assertIsNone(recuperador.chamada)

    def test_similaridade_baixa_usa_resposta_geral_da_intencao(self):
        resultado = processar_emocao(
            'ansiedade', 'Não estou bem nos estudos.', [],
            {'modelo': ModeloSimulado(), 'recuperador': RecuperadorSimulado(recupera=False)},
        )
        self.assertEqual(resultado['texto'], 'Vamos por partes.')
        self.assertEqual(resultado['tipo_resposta'], 'cadastrada')
        self.assertIsNone(resultado['cenario'])

    def test_declaracao_explicita_de_crise_encaminha_e_ignora_modelo(self):
        for texto in ('Quero me matar', 'Não quero mais viver', 'quero me machucar'):
            with self.subTest(texto=texto):
                self.assertTrue(detectar_mensagem_de_crise(texto))
                self.assertEqual(
                    processar_emocao('medo', texto, [], {})['status'], 'encaminhamento',
                )
        self.assertFalse(detectar_mensagem_de_crise('Tenho uma prova amanhã'))
        self.assertFalse(detectar_mensagem_de_crise('Quero dormir e acordar cedo para a prova'))
        self.assertFalse(detectar_mensagem_de_crise('Não aguento mais esse prazo'))
        self.assertFalse(detectar_mensagem_de_crise('Vou morrer de rir'))

    def test_estado_lista_seis_emocoes_sem_pesos(self):
        estado = estado_emocoes({})
        self.assertEqual(tuple(estado), EMOCOES)
        self.assertTrue(all(item['status'] == 'nao_treinado' for item in estado.values()))
