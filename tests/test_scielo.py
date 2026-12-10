"""Testes do cliente do SciELO (ArticleMeta)."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts" / "coleta"))

import scielo  # noqa: E402


def test_base_usa_https():
    assert scielo.BASE.startswith("https://")
