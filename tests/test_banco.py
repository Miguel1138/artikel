"""Banco SQLite com sqlite-vec (issue #18)."""
import json
from contextlib import closing

import sqlite_vec

import banco
from config_coleta import ARQ_BASE


def artigo(doi="10.1/a", area="psicologia", **campos):
    return {"doi": doi, "titulo": "T", "autores": ["A"], "licenca": "cc-by", "area": area,
            **campos}


def test_base_versionada_migra_sem_perder_doi_nem_licenca(dir_temporario):
    arquivo = dir_temporario / "artikel.db"
    base = json.loads(ARQ_BASE.read_text(encoding="utf-8"))
    assert banco.sincronizar(arquivo) == len(base)
    assert banco.sincronizar(arquivo) == len(base), "importar de novo não duplica"
    with closing(banco.conectar(arquivo)) as con:
        no_banco = dict(con.execute("SELECT doi, licenca FROM artigos"))
    assert no_banco == {a["doi"]: a["licenca"] for a in base}


def test_artigo_pode_pertencer_a_mais_de_uma_area(dir_temporario):
    with closing(banco.conectar(dir_temporario / "a.db")) as con:
        banco.importar(con, [artigo(resumo="antigo")], [], [])
        banco.importar(con, [artigo(area="medicina")], [], [])
        areas = [r[0] for r in con.execute("SELECT area FROM artigo_areas ORDER BY area")]
        assert areas == ["medicina", "psicologia"]
        assert con.execute("SELECT resumo FROM artigos").fetchone()[0] == "antigo"


def test_busca_vetorial_encontra_o_trecho_mais_proximo(dir_temporario):
    with closing(banco.conectar(dir_temporario / "v.db")) as con:
        banco.importar(con, [artigo()], [], [])
        for i in (1, 2):
            con.execute("INSERT INTO trechos VALUES (?, '10.1/a', 'resumo', ?, 'x')", (i, i))
            vetor = [0.0] * banco.DIMENSAO
            vetor[i] = 1.0
            con.execute("INSERT INTO vetores VALUES (?, ?)",
                        (i, sqlite_vec.serialize_float32(vetor)))
        alvo = [0.0] * banco.DIMENSAO
        alvo[2] = 1.0
        achado = con.execute("SELECT trecho_id FROM vetores WHERE embedding MATCH ? AND k = 1",
                             (sqlite_vec.serialize_float32(alvo),)).fetchone()
        assert achado[0] == 2
