"""Coleta incremental: inserir ou atualizar por DOI, sem nunca encolher a base (issue #16)."""
import json

import pytest

import pipeline


def artigo(doi, area="psicologia", **campos):
    return {"id": doi, "doi": doi, "area": area, "titulo": f"T {doi}", "autores": [],
            "ano": 2024, "issn": [], "palavras_chave": [], "resumo": None,
            "fonte": "teste", "data_coleta": None, **campos}


def coletor(por_area):
    def coletar(area, vistos, funil, scielo_por_issn, periodicos):
        resultado = por_area.get(area, [])
        if isinstance(resultado, Exception):
            raise resultado
        return [dict(r) for r in resultado if r["doi"] not in vistos]
    return coletar


@pytest.fixture
def arquivos(dir_temporario):
    return tuple(dir_temporario / n for n in ("base.json", "periodicos.json", "relatorio.md"))


def rodar(arquivos, antes, por_area, areas=("psicologia",)):
    arquivos[0].write_text(json.dumps(antes), encoding="utf-8")
    resumo = pipeline.main(list(areas), arquivos, coletor(por_area))
    return {a["doi"]: a for a in json.loads(arquivos[0].read_text(encoding="utf-8"))}, resumo


def test_coleta_parcial_nao_reduz_a_base(arquivos):
    antes = [artigo(d, data_coleta="2026-10-23") for d in ("a", "b", "c")]
    base, resumo = rodar(arquivos, antes, {"psicologia": [artigo("a", resumo="novo"), artigo("d")]})
    assert set(base) == {"a", "b", "c", "d"}
    assert resumo["psicologia"] == {"entraram": 1, "atualizados": 1, "sem_mudanca": 0,
                                    "mantidos": 2, "candidatos_com_falha": 0}
    assert base["b"]["data_coleta"] == "2026-10-23"
    assert base["a"]["data_coleta"] == base["d"]["data_coleta"] == pipeline.hoje()
    assert "Resultado desta execução" in arquivos[2].read_text(encoding="utf-8")


def test_campo_vazio_nao_apaga_o_que_ja_existia(arquivos):
    base, resumo = rodar(arquivos, [artigo("a", resumo="antigo")], {"psicologia": [artigo("a")]})
    assert base["a"]["resumo"] == "antigo"
    assert resumo["psicologia"]["sem_mudanca"] == 1


def test_area_que_falha_nao_interrompe_as_outras(arquivos):
    antes = [artigo("a"), artigo("b", "biologia")]
    base, resumo = rodar(arquivos, antes,
                         {"psicologia": RuntimeError("fora do ar"),
                          "biologia": [artigo("c", "biologia")]},
                         areas=("psicologia", "biologia"))
    assert set(base) == {"a", "b", "c"}
    assert "fora do ar" in resumo["psicologia"]["erro"]
    assert resumo["biologia"]["entraram"] == 1


def test_doi_de_area_que_ainda_vai_rodar_nao_duplica(arquivos):
    antes = [artigo("a", "biologia")]
    base, resumo = rodar(arquivos, antes, {"psicologia": [artigo("a")]},
                         areas=("psicologia", "biologia"))
    assert base["a"]["area"] == "biologia"
    assert resumo["psicologia"]["entraram"] == 0
    assert len(json.loads(arquivos[0].read_text(encoding="utf-8"))) == 1
