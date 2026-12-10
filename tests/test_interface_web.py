"""Verificações da interface web (web/) que também rodam no CI, junto com o pytest.

Os scripts de Node são chamados por subprocess. Sem `node` no ambiente, os testes que o
usam pulam; o teste de CSS roda sempre.
"""
import json
import re
import shutil
from pathlib import Path
import subprocess

import pytest

RAIZ = Path(__file__).resolve().parents[1]
WEB = RAIZ / "web"
NODE = shutil.which("node")
precisa_node = pytest.mark.skipif(NODE is None, reason="node não está instalado")

SCRIPT_BASE = (
    "const m = require(process.argv[1]);"
    "try { console.log(JSON.stringify({ ok: m.baseSegura(process.argv[2]) })); }"
    "catch (e) { console.log(JSON.stringify({ erro: e.message })); }"
)


def rodar_node(*argumentos):
    return subprocess.run([NODE, *argumentos], capture_output=True, text=True,
                          encoding="utf-8", timeout=120)


@precisa_node
def test_verificar_interface_passa():
    r = rodar_node(str(WEB / "_verificar_interface.js"))
    assert r.returncode == 0, r.stdout + r.stderr


@precisa_node
@pytest.mark.parametrize("entrada, esperado", [
    ("http://127.0.0.1:8000", "http://127.0.0.1:8000"),
    ("https://localhost:8443", "https://localhost:8443"),
    ("http://[::1]:8000", "http://[::1]:8000"),
])
def test_base_segura_aceita_loopback(entrada, esperado):
    r = rodar_node("-e", SCRIPT_BASE, str(WEB / "_verificar_contrato.js"), entrada)
    assert json.loads(r.stdout) == {"ok": esperado}


@precisa_node
@pytest.mark.parametrize("entrada", [
    "8000@evil.com",
    "http://evil.example",
    "http://127.0.0.1@evil.example",
    "http://evil.example:8000",
    "http://127.0.0.1:65536",
    "http://127.0.0.1",
    "file:///etc/passwd",
])
def test_base_segura_rejeita_destino_fora_do_loopback(entrada):
    r = rodar_node("-e", SCRIPT_BASE, str(WEB / "_verificar_contrato.js"), entrada)
    assert "erro" in json.loads(r.stdout)


@precisa_node
def test_limpar_tira_quebra_de_linha_e_controle():
    script = ("const m = require(process.argv[1]);"
              "console.log(JSON.stringify(m.limpar('a\\r\\nb\\x1b[31mc')));")
    r = rodar_node("-e", script, str(WEB / "_verificar_contrato.js"))
    assert json.loads(r.stdout) == "ab[31mc"


def test_estilo_css_nao_repete_propriedade_no_mesmo_bloco():
    css = (WEB / "estilo.css").read_text(encoding="utf-8")
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for bloco in re.findall(r"\{([^{}]*)\}", css):
        nomes = [d.split(":", 1)[0].strip().lower() for d in bloco.split(";") if ":" in d]
        repetidas = sorted({n for n in nomes if nomes.count(n) > 1})
        assert not repetidas, f"propriedades repetidas no mesmo bloco: {repetidas}"
