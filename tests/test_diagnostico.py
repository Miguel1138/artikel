"""Testes das funções que validam o argumento de porta/URL dos scripts de diagnóstico.

Impedem que o argv vire um destino arbitrário da requisição (SSRF).
"""
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts" / "diagnostico"))

import _verificar_api  # noqa: E402
import _verificar_retornos  # noqa: E402


@pytest.mark.parametrize("porta, esperado", [("8000", "http://127.0.0.1:8000"),
                                             ("1", "http://127.0.0.1:1"),
                                             ("65535", "http://127.0.0.1:65535")])
def test_base_da_porta_monta_url_local(porta, esperado):
    assert _verificar_api.base_da_porta(porta) == esperado


@pytest.mark.parametrize("porta", ["0", "65536", "-1", "abc", "", "8000@evil.com", "1.5"])
def test_base_da_porta_rejeita_valor_invalido(porta):
    with pytest.raises(SystemExit):
        _verificar_api.base_da_porta(porta)


@pytest.mark.parametrize("entrada, esperado", [
    ("http://127.0.0.1:8000", "http://127.0.0.1:8000"),
    ("https://localhost:8443", "https://localhost:8443"),
    ("http://[::1]:8000", "http://[::1]:8000"),
])
def test_base_segura_aceita_loopback(entrada, esperado):
    assert _verificar_retornos.base_segura(entrada) == esperado


@pytest.mark.parametrize("entrada", [
    "8000@evil.com",
    "http://evil.example",
    "http://127.0.0.1@evil.example",
    "http://evil.example:8000",
    "http://127.0.0.1:65536",
    "http://127.0.0.1:0",
    "http://127.0.0.1",
    "file:///etc/passwd",
    "ftp://127.0.0.1:8000",
])
def test_base_segura_rejeita_destino_fora_do_loopback(entrada):
    with pytest.raises(SystemExit):
        _verificar_retornos.base_segura(entrada)
