import json
import unittest

from cena_emocoes import CAMINHO_ROTEIROS, ORDEM_REACOES, montar_cena
from nucleo_chatbot import EMOCOES


def respostas_de_cenario(cenario='jogo_vitoria', **ajustes):
    return {
        emocao: {
            'emocao': emocao,
            'tag': 'estudos_trabalho',
            'status': 'pronto',
            'tipo_resposta': 'recuperada',
            'cenario': cenario,
            'texto': f'Fala de {emocao}.',
            **ajustes,
        } for emocao in EMOCOES
    }


class CenaEmocoesTests(unittest.TestCase):
    def test_roteiros_usam_cenarios_existentes_e_replicas_encadeadas(self):
        roteiros = json.loads(CAMINHO_ROTEIROS.read_text(encoding='utf-8'))
        caminho_cenarios = CAMINHO_ROTEIROS.with_name('cenarios.json')
        cenarios = json.loads(caminho_cenarios.read_text(encoding='utf-8'))
        self.assertLessEqual(set(roteiros), {cenario['id'] for cenario in cenarios})
        self.assertGreaterEqual(len(roteiros), 3)

        for gancho, replicas in roteiros.items():
            with self.subTest(gancho=gancho):
                self.assertIn(len(replicas), (1, 2))
                vozes = {replica['emocao'] for replica in replicas}
                self.assertEqual(len(vozes), len(replicas))
                for replica in replicas:
                    self.assertIn(replica['emocao'], EMOCOES)
                    self.assertIn(replica['alvo'], EMOCOES)
                    self.assertNotEqual(replica['emocao'], replica['alvo'])
                    self.assertTrue(replica['texto'].strip())
                if len(replicas) == 2:
                    self.assertEqual(replicas[1]['alvo'], replicas[0]['emocao'])

    def test_reage_uma_vez_por_emocao_antes_do_dialogo(self):
        respostas = respostas_de_cenario(modo_modelo='base')
        cena = montar_cena(respostas)
        self.assertEqual(cena['gancho'], 'jogo_vitoria')
        reacoes, replicas = cena['eventos'][:6], cena['eventos'][6:]
        self.assertEqual({evento['emocao'] for evento in reacoes}, set(EMOCOES))
        for evento in reacoes:
            self.assertEqual(evento['tipo'], 'reacao')
            self.assertEqual(evento['texto'], respostas[evento['emocao']]['texto'])
            self.assertNotIn('alvo', evento)
        self.assertEqual(len(replicas), 2)
        anterior = reacoes[-1]
        for replica in replicas:
            self.assertEqual(replica['tipo'], 'replica')
            self.assertEqual(replica['alvo'], anterior['emocao'])
            anterior = replica

    def test_layout_temporal_respeita_tamanho_e_intervalos(self):
        respostas = respostas_de_cenario(cenario=None)
        respostas['raiva']['texto'] = 'Esta fala contém mais palavras para exigir algum tempo de leitura.'
        cena = montar_cena(respostas)
        eventos = cena['eventos']
        self.assertIsNone(cena['gancho'])
        self.assertEqual([evento['emocao'] for evento in eventos], list(ORDEM_REACOES))
        self.assertEqual(eventos[0]['inicio_ms'], 0)
        self.assertGreater(eventos[1]['duracao_ms'], eventos[0]['duracao_ms'])
        for anterior, posterior in zip(eventos, eventos[1:]):
            fim = anterior['inicio_ms'] + anterior['duracao_ms']
            self.assertGreaterEqual(posterior['inicio_ms'] - fim, 260)
        self.assertEqual(cena['duracao_ms'], eventos[-1]['inicio_ms'] + eventos[-1]['duracao_ms'])

    def test_cena_parcial_mantem_apenas_as_reacoes_disponiveis(self):
        respostas = respostas_de_cenario()
        respostas['tristeza']['status'] = 'nao_treinado'
        cena = montar_cena(respostas)
        self.assertIsNone(cena['gancho'])
        self.assertEqual(len(cena['eventos']), 5)
        self.assertTrue(all(evento['tipo'] == 'reacao' for evento in cena['eventos']))
        self.assertNotIn('tristeza', {evento['emocao'] for evento in cena['eventos']})

    def test_dialogo_exige_consenso_e_cenario_dos_interlocutores(self):
        respostas = respostas_de_cenario()
        for emocao in ('raiva', 'nojinho'):
            respostas[emocao]['cenario'] = 'jogo_derrota'
        self.assertEqual(montar_cena(respostas)['gancho'], 'jogo_vitoria')
        respostas['tristeza']['cenario'] = 'jogo_derrota'
        self.assertIsNone(montar_cena(respostas)['gancho'])

        respostas = respostas_de_cenario()
        respostas['medo']['cenario'] = 'jogo_derrota'
        self.assertIsNone(montar_cena(respostas)['gancho'])

    def test_servico_e_continuacao_nao_disparam_replicas(self):
        for ajustes in ({'tag': 'saudacao'}, {'tipo_resposta': 'continuacao'}):
            with self.subTest(ajustes=ajustes):
                cena = montar_cena(respostas_de_cenario(**ajustes))
                self.assertIsNone(cena['gancho'])
                self.assertEqual(len(cena['eventos']), 6)
                self.assertTrue(all(evento['tipo'] == 'reacao' for evento in cena['eventos']))

    def test_prioridade_interrompe_a_cena(self):
        respostas = respostas_de_cenario()
        respostas['alegria']['status'] = 'encaminhamento'
        self.assertEqual(montar_cena(respostas), {'gancho': None, 'eventos': [], 'duracao_ms': 0})


if __name__ == '__main__':
    unittest.main()
