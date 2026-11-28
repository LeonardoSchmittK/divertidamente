"""Memória local e limitada de conversas opt-in do DivertIA."""

import json
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from uuid import UUID, uuid4

from nucleo_chatbot import ErroEntrada, normalizar_contexto


class ErroMemoria(RuntimeError):
    """O armazenamento da memória está indisponível."""


class SessaoInexistente(LookupError):
    """A sessão não foi criada ou já foi apagada."""


def validar_sessao_id(valor):
    """Valida o formato dos identificadores gerados pelo servidor."""
    mensagem = 'O campo sessao_id precisa ser um UUID v4.'
    if not isinstance(valor, str) or len(valor) != 36:
        raise ErroEntrada(mensagem)
    try:
        identificador = UUID(valor)
    except ValueError as erro:
        raise ErroEntrada(mensagem) from erro
    if identificador.version != 4 or str(identificador) != valor.lower():
        raise ErroEntrada(mensagem)
    return str(identificador)


class MemoriaConversa:
    """Armazena a janela recente por sessão e emoção em um arquivo SQLite."""

    def __init__(self, caminho):
        self.caminho = Path(caminho)

    @contextmanager
    def _conectar(self):
        try:
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(self.caminho)) as banco, banco:
                banco.execute('PRAGMA foreign_keys = ON')
                banco.execute('PRAGMA secure_delete = ON')
                banco.execute('''
                    CREATE TABLE IF NOT EXISTS sessao (
                        id TEXT PRIMARY KEY NOT NULL
                    )
                ''')
                banco.execute('''
                    CREATE TABLE IF NOT EXISTS conversa (
                        sessao_id TEXT NOT NULL REFERENCES sessao(id) ON DELETE CASCADE,
                        emocao TEXT NOT NULL,
                        contexto TEXT NOT NULL,
                        PRIMARY KEY (sessao_id, emocao)
                    )
                ''')
                yield banco
        except (OSError, sqlite3.Error, json.JSONDecodeError) as erro:
            raise ErroMemoria('A memória da conversa está indisponível.') from erro

    def criar_sessao(self):
        sessao_id = str(uuid4())
        with self._conectar() as banco:
            banco.execute('INSERT INTO sessao (id) VALUES (?)', (sessao_id,))
        return sessao_id

    def apagar_sessao(self, sessao_id):
        with self._conectar() as banco:
            exclusao = banco.execute('DELETE FROM sessao WHERE id = ?', (sessao_id,))
            if not exclusao.rowcount:
                raise SessaoInexistente

    @staticmethod
    def _ler_contextos(banco, sessao_id):
        sessao = banco.execute('SELECT id FROM sessao WHERE id = ?', (sessao_id,))
        if sessao.fetchone() is None:
            raise SessaoInexistente
        return {
            emocao: json.loads(contexto)
            for emocao, contexto in banco.execute(
                'SELECT emocao, contexto FROM conversa WHERE sessao_id = ?',
                (sessao_id,),
            )
        }

    def ler_contextos(self, sessao_id):
        with self._conectar() as banco:
            banco.execute('BEGIN')
            return self._ler_contextos(banco, sessao_id)

    def registrar(self, sessao_id, pensamento, respostas):
        """Adiciona respostas bem-sucedidas em uma única transação."""
        if not respostas:
            return

        with self._conectar() as banco:
            banco.execute('BEGIN IMMEDIATE')
            # Lê a janela atual sob a transação para preservar gravações concorrentes.
            contextos = self._ler_contextos(banco, sessao_id)
            for emocao, texto in respostas.items():
                contexto = normalizar_contexto([
                    *contextos.get(emocao, []),
                    {'papel': 'user', 'texto': pensamento},
                    {'papel': 'assistant', 'texto': texto},
                ])
                banco.execute(
                    '''
                    INSERT INTO conversa (sessao_id, emocao, contexto) VALUES (?, ?, ?)
                    ON CONFLICT (sessao_id, emocao) DO UPDATE SET contexto = excluded.contexto
                    ''',
                    (sessao_id, emocao, json.dumps(contexto)),
                )
