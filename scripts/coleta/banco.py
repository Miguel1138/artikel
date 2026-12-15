"""Banco SQLite do Artikel, com `sqlite-vec` para os embeddings (issue #18).

Por enquanto `data/knowledge_base.json` continua sendo a fonte, e o banco é gerado a partir
dele (`python scripts/coleta/banco.py`, e ao fim de cada coleta). Importar de novo insere ou
atualiza por DOI e nunca remove. `trechos` e `vetores` ficam vazias até o texto completo (#19)
e a busca híbrida (#22).
"""
import json
import sqlite3
from contextlib import closing
from pathlib import Path

import sqlite_vec

from config_coleta import ARQ_BANCO, ARQ_BASE, ARQ_CURSOS, ARQ_PERIODICOS, carregar_cadastro

DIMENSAO = 384   # multilingual-e5-small
CAMPOS_ARTIGO = ("doi", "titulo", "autores", "ano", "periodico", "issn", "volume", "numero",
                 "paginas", "resumo", "palavras_chave", "idioma", "licenca", "fonte", "url",
                 "data_coleta")
CAMPOS_LISTA = ("autores", "issn", "palavras_chave")

ESQUEMA = f"""
CREATE TABLE IF NOT EXISTS artigos (
    doi TEXT PRIMARY KEY, titulo TEXT, autores TEXT, ano INTEGER, periodico TEXT, issn TEXT,
    volume TEXT, numero TEXT, paginas TEXT, resumo TEXT, palavras_chave TEXT, idioma TEXT,
    licenca TEXT NOT NULL, fonte TEXT, url TEXT, data_coleta TEXT
);
CREATE TABLE IF NOT EXISTS artigo_areas (
    doi TEXT NOT NULL REFERENCES artigos(doi) ON DELETE CASCADE,
    area TEXT NOT NULL,
    PRIMARY KEY (doi, area)
);
CREATE TABLE IF NOT EXISTS cursos (id TEXT PRIMARY KEY, nome TEXT NOT NULL, area TEXT);
CREATE TABLE IF NOT EXISTS periodicos (chave TEXT PRIMARY KEY, dados TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS trechos (
    id INTEGER PRIMARY KEY,
    doi TEXT NOT NULL REFERENCES artigos(doi) ON DELETE CASCADE,
    secao TEXT, ordem INTEGER NOT NULL, texto TEXT NOT NULL,
    UNIQUE (doi, ordem)
);
CREATE VIRTUAL TABLE IF NOT EXISTS vetores USING vec0(
    trecho_id INTEGER PRIMARY KEY, embedding float[{DIMENSAO}]
);
"""


def conectar(arquivo: Path = ARQ_BANCO) -> sqlite3.Connection:
    con = sqlite3.connect(arquivo)
    con.enable_load_extension(True)
    sqlite_vec.load(con)
    con.enable_load_extension(False)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(ESQUEMA)
    return con


def importar(con: sqlite3.Connection, artigos: list[dict], periodicos: list[dict],
             cursos: list[dict]) -> None:
    """Insere ou atualiza tudo em uma transação. Campo vazio não apaga o que já existia."""
    colunas = ", ".join(CAMPOS_ARTIGO)
    marcas = ", ".join("?" * len(CAMPOS_ARTIGO))
    atualiza = ", ".join(f"{c} = COALESCE(excluded.{c}, {c})" for c in CAMPOS_ARTIGO[1:])

    def valor(artigo, campo):
        v = artigo.get(campo)
        if v in (None, "", []):
            return None
        return json.dumps(v, ensure_ascii=False) if campo in CAMPOS_LISTA else v

    with con:
        for a in artigos:
            con.execute(f"INSERT INTO artigos ({colunas}) VALUES ({marcas}) "
                        f"ON CONFLICT (doi) DO UPDATE SET {atualiza}",
                        [valor(a, c) for c in CAMPOS_ARTIGO])
            if a.get("area"):
                con.execute("INSERT OR IGNORE INTO artigo_areas VALUES (?, ?)",
                            (a["doi"], a["area"]))
        for p in periodicos:
            chave = (p.get("issn") or [p.get("titulo")])[0]
            con.execute("INSERT OR REPLACE INTO periodicos VALUES (?, ?)",
                        (chave, json.dumps(p, ensure_ascii=False)))
        for c in cursos:
            con.execute("INSERT OR REPLACE INTO cursos VALUES (?, ?, ?)",
                        (c["id"], c["nome"], c["area"]))


def sincronizar(arquivo: Path = ARQ_BANCO, arq_base: Path = ARQ_BASE,
                arq_periodicos: Path = ARQ_PERIODICOS, arq_cursos: Path = ARQ_CURSOS) -> int:
    """Leva os JSON versionados para o banco e devolve o total de artigos nele."""
    ler = lambda p: json.loads(p.read_text(encoding="utf-8"))
    with closing(conectar(arquivo)) as con:
        importar(con, ler(arq_base), ler(arq_periodicos), carregar_cadastro(arq_cursos)["cursos"])
        return con.execute("SELECT COUNT(*) FROM artigos").fetchone()[0]


if __name__ == "__main__":
    print(f"{sincronizar()} artigos em {ARQ_BANCO}")
