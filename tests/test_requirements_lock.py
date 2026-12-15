"""O requirements.lock (usado pelo CI) precisa acompanhar o requirements.txt.

O Dependabot atualiza o requirements.txt, não o lock: estes testes pegam o desvio.
"""
import re
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

RAIZ = Path(__file__).resolve().parents[1]
LINHA_FIXADA = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s;\\]+)")


def _requisitos_ativos():
    ativos = []
    for linha in (RAIZ / "requirements.txt").read_text(encoding="utf-8").splitlines():
        linha = linha.split("#", 1)[0].strip()
        if linha:
            ativos.append(Requirement(linha))
    return ativos


def _entradas_do_lock():
    """{nome normalizado: {"versao": ..., "hashes": quantidade de --hash}} do lock."""
    entradas = {}
    atual = None
    for linha in (RAIZ / "requirements.lock").read_text(encoding="utf-8").splitlines():
        if linha[:1] not in ("", " ", "\t", "#"):
            casou = LINHA_FIXADA.match(linha)
            atual = canonicalize_name(casou.group(1)) if casou else None
            if casou:
                entradas[atual] = {"versao": casou.group(2), "hashes": 0}
        elif atual and "--hash=" in linha:
            entradas[atual]["hashes"] += 1
    return entradas


def test_todo_requisito_ativo_esta_no_lock_em_versao_valida():
    lock = _entradas_do_lock()
    assert lock, "nenhuma entrada fixada encontrada em requirements.lock"
    for req in _requisitos_ativos():
        nome = canonicalize_name(req.name)
        assert nome in lock, f"{req.name} está em requirements.txt mas não em requirements.lock"
        versao = lock[nome]["versao"]
        assert req.specifier.contains(versao, prereleases=True), (
            f"{req.name}: requirements.lock tem {versao}, requirements.txt pede {req.specifier}")


def test_toda_entrada_fixada_no_lock_tem_hash():
    lock = _entradas_do_lock()
    assert lock, "nenhuma entrada fixada encontrada em requirements.lock"
    sem_hash = sorted(nome for nome, entrada in lock.items() if entrada["hashes"] == 0)
    assert not sem_hash, f"entradas sem --hash no requirements.lock: {sem_hash}"
