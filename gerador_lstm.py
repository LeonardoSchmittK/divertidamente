"""Gerador de respostas seq2seq com encoder/decoder LSTM."""

import json
import hashlib
import os
import re
import threading
from pathlib import Path
from collections import deque

import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers


TOKENS_ESPECIAIS = ('<pad>', '<unk>', '<start>', '<end>')
TOKEN_PAD, TOKEN_UNK, TOKEN_START, TOKEN_END = range(4)
TOKEN_RE = re.compile(r"[^\W_]+(?:['’][^\W_]+)?|[.,!?;:]", re.UNICODE)
VARIACOES = (
    'E o que você acha que poderia ajudar agora?',
    'Qual parte disso você gostaria de resolver primeiro?',
    'O que mais importa para você nessa situação?',
    'Que pequeno passo parece possível neste momento?',
    'Quer me contar um pouco mais sobre o que aconteceu?',
    'Como você gostaria que as coisas seguissem daqui?',
)
AUGMENTOS_ENTRADA = ('', 'me ajuda com isso: ', 'quero conversar sobre: ')


@keras.utils.register_keras_serializable(package='DivertidaMente')
def mascara_tokens(tokens):
    return tf.not_equal(tokens, TOKEN_PAD)


class GeradorLSTM:
    """Constrói, treina, salva, carrega e usa um gerador LSTM por emoção."""

    def __init__(self, nome_emocao, pasta_raiz=None):
        self.nome = nome_emocao
        if pasta_raiz is None:
            pasta_raiz = Path(__file__).resolve().parent
        self.pasta = os.path.join(str(pasta_raiz), 'emocoes', nome_emocao)
        self.modelo = None
        self.vocabulario = []
        self.ids = {}
        self.intencoes = set()
        self.tamanho_entrada = 0
        self.tamanho_saida = 0
        self.usa_intencao_decoder = False
        self.semente_treino = 42
        self.recentes = deque(maxlen=8)
        self._contador_variacoes = 0
        self._lock = threading.Lock()

    @staticmethod
    def tokenizar(texto):
        """Tokeniza palavras e mantém pontuação para a geração."""
        return TOKEN_RE.findall(texto.lower())

    def carregar_conversas(self):
        """Carrega conversas sem misturar paráfrases entre treino e validação."""
        caminho = os.path.join(self.pasta, 'dados_respostas.json')
        with open(caminho, 'r', encoding='utf-8') as arquivo:
            dados = json.load(arquivo)

        conversas = dados.get('conversas') if isinstance(dados, dict) else None
        if not isinstance(conversas, list):
            raise ValueError(f'{caminho} precisa conter uma lista "conversas".')

        conversas_validas = []
        for numero, exemplo in enumerate(conversas, start=1):
            if not isinstance(exemplo, dict):
                raise ValueError(
                    f'{caminho}: item {numero} precisa ser um objeto.'
                )

            entrada = exemplo.get('entrada', '')
            resposta = exemplo.get('resposta', '')
            variacoes = exemplo.get('variacoes', [])
            if not isinstance(entrada, str) or not isinstance(resposta, str):
                raise ValueError(
                    f'{caminho}: "entrada" e "resposta" do item {numero} '
                    'precisam ser textos.'
                )
            if not isinstance(variacoes, list) or not all(
                isinstance(frase, str) for frase in variacoes
            ):
                raise ValueError(
                    f'{caminho}: "variacoes" do item {numero} precisa ser '
                    'uma lista de textos.'
                )

            entrada = entrada.strip()
            resposta = resposta.strip()
            intencao = exemplo.get('intencao', 'geral')
            if not isinstance(intencao, str):
                raise ValueError(
                    f'{caminho}: "intencao" do item {numero} precisa ser texto.'
                )
            if not entrada or not resposta:
                raise ValueError(
                    f'{caminho}: item {numero} precisa de entrada e resposta.'
                )
            frases = [entrada] + variacoes
            if any(not frase.strip() for frase in frases):
                raise ValueError(
                    f'{caminho}: item {numero} contém entrada/variação vazia.'
                )
            conversas_validas.append({
                'entrada': entrada,
                'variacoes': [frase.strip() for frase in variacoes],
                'resposta': resposta,
                'intencao': intencao.strip() or 'geral',
            })

        if len(conversas_validas) < 8:
            raise ValueError(
                f'{caminho} precisa conter pelo menos 8 conversas válidas.'
            )
        return conversas_validas

    @staticmethod
    def _expandir_conversas(conversas):
        pares = []
        for exemplo in conversas:
            frases = [exemplo['entrada']] + exemplo['variacoes']
            pares.extend(
                (frase, exemplo['resposta'], exemplo['intencao'])
                for frase in frases
            )
        return pares

    def carregar_dados(self):
        """Expande entradas e variações em pares (entrada, resposta, tag)."""
        pares = self._expandir_conversas(self.carregar_conversas())

        if len(pares) < 8:
            raise ValueError(
                'dados_respostas.json precisa conter pelo menos 8 pares válidos.'
            )

        return pares

    def treinar(self, epochs=200, batch_size=8, seed=42):
        """Treina a rede com exemplos de conversas escritos para a emoção."""
        self.semente_treino = seed
        np.random.seed(seed)
        tf.random.set_seed(seed)
        conversas = self.carregar_conversas()
        conversas_treino, conversas_validacao = self._dividir_conversas(
            conversas, seed=seed
        )
        pares_originais = self._expandir_conversas(conversas_treino)
        pares_validacao = self._expandir_conversas(conversas_validacao)
        self.intencoes = {
            intencao
            for _, _, intencao in self._expandir_conversas(conversas)
        }
        pares = [
            (prefixo + entrada, resposta, intencao)
            for entrada, resposta, intencao in pares_originais
            for prefixo in AUGMENTOS_ENTRADA
        ]
        entradas = [
            self.tokenizar(f'{self.nome} {intencao} {entrada}')
            for entrada, _, intencao in pares
        ]
        respostas = [
            self.tokenizar(resposta) for _, resposta, _ in pares
        ]
        tokens = {
            token
            for sequencia in entradas + respostas
            for token in sequencia
        }
        tokens.add('geral')

        self.vocabulario = list(TOKENS_ESPECIAIS) + sorted(tokens)
        self.ids = {
            token: indice for indice, token in enumerate(self.vocabulario)
        }
        intencoes_decoder = [
            self.tokenizar(self._intencao_contexto(intencao))
            for _, _, intencao in pares
        ]
        self.tamanho_entrada = max(len(sequencia) for sequencia in entradas)
        self.tamanho_saida = max(
            len(tokens_intencao) + len(tokens_resposta) + 1
            for tokens_intencao, tokens_resposta
            in zip(intencoes_decoder, respostas)
        )
        self.usa_intencao_decoder = True

        treino = self._montar_arrays(
            pares, self.tamanho_entrada, self.tamanho_saida
        )
        validacao = self._montar_arrays(
            pares_validacao, self.tamanho_entrada, self.tamanho_saida
        )

        self.modelo = self._construir_modelo(len(self.vocabulario))
        self.modelo.fit(
            treino[0],
            treino[1],
            sample_weight=treino[2],
            validation_data=(validacao[0], validacao[1], validacao[2]),
            epochs=epochs,
            batch_size=min(batch_size, len(pares)),
            callbacks=[
                keras.callbacks.EarlyStopping(
                    monitor='val_loss', patience=20, restore_best_weights=True
                )
            ],
            verbose=1,
        )
        return self.modelo

    @staticmethod
    def _dividir_conversas(conversas, seed):
        """Reserva conversas inteiras por intenção para evitar vazamento."""
        rng = np.random.default_rng(seed)
        grupos = {}
        for conversa in conversas:
            grupos.setdefault(conversa['intencao'], []).append(conversa)
        treino = []
        validacao = []
        for intencao, exemplos in sorted(grupos.items()):
            if len(exemplos) < 2:
                raise ValueError(
                    f'A intenção {intencao} precisa de ao menos duas conversas '
                    'para reservar validação.'
                )
            ordem = rng.permutation(len(exemplos))
            quantidade = max(1, int(round(len(exemplos) * 0.2)))
            quantidade = min(quantidade, len(exemplos) - 1)
            validacao.extend(exemplos[indice] for indice in ordem[:quantidade])
            treino.extend(exemplos[indice] for indice in ordem[quantidade:])
        return treino, validacao

    def _montar_arrays(self, pares, tamanho_entrada, tamanho_saida):
        encoder_x = np.zeros((len(pares), tamanho_entrada), dtype=np.int32)
        decoder_x = np.zeros((len(pares), tamanho_saida), dtype=np.int32)
        decoder_y = np.zeros((len(pares), tamanho_saida), dtype=np.int32)
        pesos = np.zeros((len(pares), tamanho_saida), dtype=np.float32)
        for indice, (entrada, resposta, intencao) in enumerate(pares):
            tokens_entrada = self.tokenizar(
                f'{self.nome} {intencao} {entrada}'
            )
            entrada_ids = [
                self.ids[token] for token in tokens_entrada if token in self.ids
            ][:tamanho_entrada]
            tokens_resposta = self.tokenizar(resposta)
            alvo_ids = [
                self.ids[token] for token in tokens_resposta if token in self.ids
            ] + [TOKEN_END]
            tokens_tag = self.tokenizar(self._intencao_contexto(intencao))
            ids_tag = [self.ids[token] for token in tokens_tag if token in self.ids]
            entrada_decoder = [TOKEN_START] + ids_tag + alvo_ids[:-1]
            if len(entrada_decoder) > tamanho_saida:
                entrada_decoder = entrada_decoder[:tamanho_saida]
                alvo_ids = alvo_ids[:tamanho_saida - len(ids_tag)]
            inicio_alvo = len(entrada_decoder) - len(alvo_ids)
            fim_alvo = inicio_alvo + len(alvo_ids)
            encoder_x[indice, :len(entrada_ids)] = entrada_ids
            decoder_x[indice, :len(entrada_decoder)] = entrada_decoder
            decoder_y[indice, inicio_alvo:fim_alvo] = alvo_ids
            pesos[indice, inicio_alvo:fim_alvo] = 1.0
        return [encoder_x, decoder_x], decoder_y, pesos

    def _construir_modelo(self, tamanho_vocabulario):
        tamanho_embedding = 64
        unidades_lstm = 96

        entrada_encoder = keras.Input(
            shape=(None,), dtype='int32', name='entrada'
        )
        entrada_decoder = keras.Input(
            shape=(None,), dtype='int32', name='resposta_parcial'
        )
        mascara_encoder = layers.Lambda(
            mascara_tokens, name='mascara_entrada'
        )(entrada_encoder)
        mascara_decoder = layers.Lambda(
            mascara_tokens, name='mascara_resposta'
        )(entrada_decoder)
        embedding = layers.Embedding(
            tamanho_vocabulario,
            tamanho_embedding,
            mask_zero=False,
            name='embedding',
        )
        encoder_lstm = layers.LSTM(
            unidades_lstm, return_state=True, name='encoder_lstm'
        )
        _, estado_h, estado_c = encoder_lstm(
            embedding(entrada_encoder),
            mask=mascara_encoder,
        )

        decoder_lstm = layers.LSTM(
            unidades_lstm, return_sequences=True, name='decoder_lstm'
        )
        saida_decoder = decoder_lstm(
            embedding(entrada_decoder),
            initial_state=[estado_h, estado_c],
            mask=mascara_decoder,
        )
        probabilidades = layers.Dense(
            tamanho_vocabulario, activation='softmax', name='palavra_seguinte'
        )(saida_decoder)

        modelo = keras.Model(
            [entrada_encoder, entrada_decoder], probabilidades
        )
        modelo.compile(
            optimizer='adam',
            loss='sparse_categorical_crossentropy',
        )
        return modelo

    def salvar(self):
        if self.modelo is None:
            raise RuntimeError('Treine o gerador antes de salvá-lo.')

        os.makedirs(self.pasta, exist_ok=True)
        caminho_modelo = os.path.join(
            self.pasta, f'gerador_{self.nome}.keras'
        )
        caminho_vocabulario = os.path.join(
            self.pasta, f'vocabulario_gerador_{self.nome}.json'
        )
        self.modelo.save(caminho_modelo)

        with open(caminho_vocabulario, 'w', encoding='utf-8') as arquivo:
            json.dump({
                'vocabulario': self.vocabulario,
                'intencoes': sorted(self.intencoes),
                'tamanho_entrada': self.tamanho_entrada,
                'tamanho_saida': self.tamanho_saida,
                'usa_intencao_decoder': self.usa_intencao_decoder,
                'semente_treino': self.semente_treino,
                'fracao_validacao': 0.2,
                'hash_dados_respostas': hashlib.sha256(
                    Path(self.pasta, 'dados_respostas.json').read_bytes()
                ).hexdigest(),
            }, arquivo, ensure_ascii=False, indent=2)

    def carregar(self):
        caminho_modelo = os.path.join(
            self.pasta, f'gerador_{self.nome}.keras'
        )
        caminho_vocabulario = os.path.join(
            self.pasta, f'vocabulario_gerador_{self.nome}.json'
        )
        if not os.path.exists(caminho_modelo):
            raise FileNotFoundError(
                f'Gerador LSTM não encontrado: {caminho_modelo}. '
                f'Treine com: python treinar.py {self.nome}'
            )

        with open(caminho_vocabulario, 'r', encoding='utf-8') as arquivo:
            dados = json.load(arquivo)
        hash_dados_atual = hashlib.sha256(
            Path(self.pasta, 'dados_respostas.json').read_bytes()
        ).hexdigest()
        if dados.get('hash_dados_respostas') != hash_dados_atual:
            raise ValueError(
                f'Gerador de {self.nome} está desatualizado ou sem metadados. '
                f'Execute novamente python treinar.py {self.nome}.'
            )
        self.vocabulario = dados['vocabulario']
        self.ids = {
            token: indice for indice, token in enumerate(self.vocabulario)
        }
        self.intencoes = set(dados.get('intencoes', []))
        self.tamanho_entrada = dados['tamanho_entrada']
        self.tamanho_saida = dados['tamanho_saida']
        self.usa_intencao_decoder = bool(
            dados.get('usa_intencao_decoder', False)
        )
        self.semente_treino = int(dados.get('semente_treino', 42))
        self.modelo = keras.models.load_model(caminho_modelo)

    def gerar(self, texto, intencao='geral', temperatura=0.55, contexto=None):
        """Gera texto por amostragem e evita repetir as últimas respostas."""
        if self.modelo is None:
            raise RuntimeError('Carregue ou treine o gerador antes de usá-lo.')

        with self._lock:
            entrada = self._codificar_entrada(texto, intencao, contexto)
            resposta = None
            ultima_tentativa = ''

            for _ in range(5):
                tentativa = self._amostrar(entrada, temperatura, intencao)
                ultima_tentativa = tentativa or ultima_tentativa
                if tentativa and tentativa.casefold() not in {
                    item.casefold() for item in self.recentes
                }:
                    resposta = tentativa
                    break

            if resposta is None:
                resposta = self._acrescentar_variacao(ultima_tentativa)

            self.recentes.append(resposta)
            return resposta

    def _intencao_contexto(self, intencao):
        """Resolve a intenção para um rótulo presente no treinamento."""
        if intencao in self.intencoes:
            return intencao
        geral = f'{self.nome}_geral'
        if geral in self.intencoes:
            return geral
        return 'geral'

    def _codificar_entrada(self, texto, intencao='geral', contexto=None):
        prefixo = [self.nome]
        if self.intencoes:
            prefixo.append(self._intencao_contexto(intencao))
        tokens_prefixo = self.tokenizar(' '.join(prefixo))
        turnos = [] if contexto is None else contexto
        texto_contexto = ' '.join(
            turno.get('texto', '') if isinstance(turno, dict) else str(turno)
            for turno in turnos
        )
        tokens_conteudo = self.tokenizar(' '.join(
            parte for parte in (texto_contexto, texto) if parte
        ))
        tokens = tokens_prefixo + tokens_conteudo
        if len(tokens) > self.tamanho_entrada:
            preservar = min(len(tokens_prefixo), self.tamanho_entrada)
            tokens = tokens[:preservar] + tokens[-(self.tamanho_entrada - preservar):]
        ids = [self.ids[token] for token in tokens if token in self.ids]
        ids = ids[:self.tamanho_entrada]
        vetor = np.zeros((1, self.tamanho_entrada), dtype=np.int32)
        vetor[0, :len(ids)] = ids
        return vetor

    def _prefixo_decoder(self, intencao):
        """Monta o início do decoder, incluindo a intenção quando treinado."""
        tokens = [TOKEN_START]
        if self.usa_intencao_decoder:
            tokens_intencao = self.tokenizar(
                self._intencao_contexto(intencao)
            )
            tokens.extend(
                self.ids[token] for token in tokens_intencao
                if token in self.ids
            )
        return tokens

    def _amostrar(self, entrada, temperatura, intencao='geral'):
        tokens_gerados = []
        tokens_decoder = self._prefixo_decoder(intencao)
        max_passos = self.tamanho_saida - len(tokens_decoder) + 1

        for _ in range(max_passos):
            decoder = np.zeros((1, self.tamanho_saida), dtype=np.int32)
            decoder[0, :len(tokens_decoder)] = tokens_decoder
            previsoes = self.modelo(
                [entrada, decoder], training=False
            ).numpy()[0]
            probabilidades = previsoes[len(tokens_decoder) - 1].astype(
                np.float64
            )
            probabilidades[:len(TOKENS_ESPECIAIS)] = 0.0

            if temperatura <= 0:
                proximo = int(np.argmax(probabilidades))
            else:
                logits = np.log(np.maximum(probabilidades, 1e-12))
                logits /= temperatura
                logits -= np.max(logits)
                probabilidades = np.exp(logits)
                probabilidades /= probabilidades.sum()
                proximo = int(np.random.choice(
                    len(probabilidades), p=probabilidades
                ))

            if proximo == TOKEN_END:
                break

            tokens_decoder.append(proximo)
            token = self.vocabulario[proximo]
            tokens_gerados.append(token)
            if token in ('.', '!', '?') and len(tokens_gerados) >= 8:
                break

        return self._formatar(tokens_gerados)

    @staticmethod
    def _formatar(tokens):
        texto = ' '.join(tokens)
        texto = re.sub(r'\s+([.,!?;:])', r'\1', texto).strip()
        if texto:
            texto = re.sub(
                r'(^|[.!?]\s+)(\w)',
                lambda match: match.group(1) + match.group(2).upper(),
                texto,
            )
            if texto[-1] not in '.!?':
                texto += '.'
        return texto

    def _acrescentar_variacao(self, resposta):
        if not resposta:
            resposta = 'Vamos pensar nisso com calma.'
        recentes = {item.casefold() for item in self.recentes}
        inicio = self._contador_variacoes % len(VARIACOES)

        for deslocamento in range(len(VARIACOES)):
            indice = (inicio + deslocamento) % len(VARIACOES)
            candidato = f'{resposta.rstrip()} {VARIACOES[indice]}'
            if candidato.casefold() not in recentes:
                self._contador_variacoes = indice + 1
                return candidato

        for primeiro in range(len(VARIACOES)):
            for segundo in range(len(VARIACOES)):
                candidato = (
                    f'{resposta.rstrip()} {VARIACOES[primeiro]} '
                    f'{VARIACOES[segundo]}'
                )
                if candidato.casefold() not in recentes:
                    self._contador_variacoes = primeiro + segundo + 1
                    return candidato

        return f'{resposta.rstrip()} {VARIACOES[inicio]}'
