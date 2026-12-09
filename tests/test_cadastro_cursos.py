"""Cadastro configurável de cursos (issue #17)."""
import json

import pytest

import config_coleta


def cadastro():
    return json.loads(config_coleta.ARQ_CURSOS.read_text(encoding="utf-8"))


def gravar(dir_temporario, dados):
    arquivo = dir_temporario / "cursos.json"
    arquivo.write_text(json.dumps(dados), encoding="utf-8")
    return arquivo


def test_lista_tem_30_cursos_e_computacao_compartilha_a_base():
    assert len(cadastro()["cursos"]) == 30
    computacao = {c for c, area in config_coleta.CURSOS.items() if area == "computacao"}
    assert len(computacao) == 3


def test_area_nova_entra_so_pelo_json(dir_temporario):
    dados = cadastro()
    dados["areas"]["direito"] = {
        "fontes": ["crossref", "scielo"], "sementes": [{"pt": "direito penal", "en": "criminal law"}],
        "lcc": ["K"], "wos": ["LAW"], "pistas": ["direito"]}
    next(c for c in dados["cursos"] if c["id"] == "direito")["area"] = "direito"
    assert "direito" in config_coleta.carregar_cadastro(gravar(dir_temporario, dados))["areas"]


@pytest.mark.parametrize("estragar", [
    lambda d: d["areas"]["psicologia"].pop("sementes"),
    lambda d: d["areas"]["psicologia"].update(fontes=["googel"]),
    lambda d: d["cursos"][0].update(area="inexistente"),
    lambda d: d["cursos"].append(dict(d["cursos"][0])),
])
def test_erro_no_cadastro_e_recusado(dir_temporario, estragar):
    dados = cadastro()
    estragar(dados)
    with pytest.raises(ValueError):
        config_coleta.carregar_cadastro(gravar(dir_temporario, dados))
