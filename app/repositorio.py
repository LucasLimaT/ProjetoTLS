"""Persiste usuários e arquivos cifrados em um banco SQLite local.
Consultas parametrizadas isolam valores de entrada do SQL e vinculam cada
arquivo ao dono. Uma transação grava os dois cifrados como a mesma unidade.
"""

import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path


class Repositorio:
    """Centraliza abertura, transações e consultas ao banco do laboratório."""

    def __init__(self, caminho: Path):
        """Define o arquivo de banco e cria as tabelas necessárias."""
        self.caminho = caminho
        with self.conexao() as banco:
            banco.executescript("""
                CREATE TABLE IF NOT EXISTS usuarios (
                    nome TEXT PRIMARY KEY,
                    senha_hash TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS arquivos (
                    id TEXT PRIMARY KEY,
                    dono TEXT NOT NULL REFERENCES usuarios(nome),
                    conteudo BLOB NOT NULL,
                    dek BLOB NOT NULL
                );
            """)

    @contextmanager
    def conexao(self):
        """Confirma a escrita em caso de sucesso e sempre libera a conexão."""
        # closing fecha a conexão. O contexto do SQLite confirma ou desfaz a transação.
        with closing(sqlite3.connect(self.caminho)) as banco, banco:
            banco.execute("PRAGMA foreign_keys = ON")             # A política vale por conexão.
            yield banco

    def criar_usuario(self, nome: str, senha_hash: str) -> bool:
        """Grava o hash e informa se o cadastro foi criado."""
        with self.conexao() as banco:
            insercao = banco.execute(
                "INSERT INTO usuarios VALUES (?, ?) ON CONFLICT(nome) DO NOTHING",
                (nome, senha_hash),
            )
            return insercao.rowcount == 1

    def buscar_hash(self, nome: str) -> str | None:
        """Localiza o hash PHC associado a um usuário."""
        with self.conexao() as banco:
            linha = banco.execute("SELECT senha_hash FROM usuarios WHERE nome = ?", (nome,)).fetchone()
        return linha[0] if linha else None

    def guardar_arquivo(self, id_arquivo: str, dono: str, conteudo: bytes, dek: bytes) -> None:
        """Grava o conteúdo cifrado e a DEK cifrada na mesma linha."""
        with self.conexao() as banco:
            banco.execute("INSERT INTO arquivos VALUES (?, ?, ?, ?)", (id_arquivo, dono, conteudo, dek))

    def buscar_arquivo(self, id_arquivo: str, dono: str) -> tuple[bytes, bytes] | None:
        """Entrega os dados apenas se o identificador pertence ao usuário."""
        with self.conexao() as banco:
            return banco.execute(
                "SELECT conteudo, dek FROM arquivos WHERE id = ? AND dono = ?",
                (id_arquivo, dono),                                  # Aplica a autorização na consulta.
            ).fetchone()
