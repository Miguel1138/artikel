"""Parâmetros da coleta do Marco 2. Altere aqui, não nos clientes."""
import json
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DIR_RAW = RAIZ / "data" / "raw"
ARQ_BASE = RAIZ / "data" / "knowledge_base.json"
ARQ_PERIODICOS = RAIZ / "data" / "periodicos.json"
ARQ_RELATORIO = RAIZ / "data" / "relatorio_coleta.md"

MAILTO = ""  # opcional: e-mail de contato (polite pool do Crossref). Não é chave.

# --- Recorte -----------------------------------------------------------
# De 2016 até o ano corrente, no nível de ano (as APIs filtram por ano de publicação).
# O início é fixo: avançá-lo faria a recoleta descartar artigos que já estão na base.
def ano_fim(hoje: date | None = None) -> int:
    """Último ano do recorte: o ano corrente, para a coleta não envelhecer na virada do ano."""
    return (hoje or date.today()).year


ANO_INICIO, ANO_FIM = 2016, ano_fim()
IDIOMAS = {"pt", "en"}
ARTIGOS_POR_SEMENTE = 75          # 8 sementes x 75 = 600 por área, ~3000 na base
CANDIDATOS_POR_CONSULTA = 500     # margem para os filtros (o fora_do_tema descarta a maioria)
MAX_ARTIGOS_POR_PERIODICO = 300   # SciELO: limita requisições por periódico

# --- Cursos e áreas -----------------------------------------------------
# Tudo vem de `data/cursos.json`. Uma ÁREA é uma base de artigos; vários cursos podem
# apontar para a mesma. Para incluir um curso, edite só o JSON (formato em docs/cursos.md).
# A ordem das áreas importa: artigo achado por duas sementes fica com a primeira.
ARQ_CURSOS = RAIZ / "data" / "cursos.json"
ARQ_BANCO = RAIZ / "data" / "artikel.db"      # gerado por banco.py, fora do git
FONTES_VALIDAS = {"crossref", "scielo", "europepmc", "doaj"}


def carregar_cadastro(arquivo: Path = ARQ_CURSOS) -> dict:
    """Lê e valida o cadastro, para um erro de digitação falhar antes de qualquer coleta."""
    cadastro = json.loads(arquivo.read_text(encoding="utf-8"))
    for nome, area in cadastro["areas"].items():
        for campo in ("fontes", "sementes", "lcc", "wos", "pistas"):
            if not area.get(campo):
                raise ValueError(f"área {nome}: campo '{campo}' ausente ou vazio")
        if desconhecidas := set(area["fontes"]) - FONTES_VALIDAS:
            raise ValueError(f"área {nome}: fonte desconhecida {sorted(desconhecidas)}")
        if "doaj" in area["fontes"] and not area.get("doaj_artigos"):
            raise ValueError(f"área {nome}: a fonte doaj exige 'doaj_artigos'")
        if any(set(s) != {"pt", "en"} for s in area["sementes"]):
            raise ValueError(f"área {nome}: cada semente precisa de 'pt' e 'en'")
    ids = [c["id"] for c in cadastro["cursos"]]
    if len(ids) != len(set(ids)):
        raise ValueError("curso repetido no cadastro")
    for curso in cadastro["cursos"]:
        if curso["area"] is not None and curso["area"] not in cadastro["areas"]:
            raise ValueError(f"curso {curso['id']}: área '{curso['area']}' não existe")
    return cadastro


_CADASTRO = carregar_cadastro()
_AREAS = _CADASTRO["areas"]
# Curso -> área, só para os que já têm base configurada.
CURSOS = {c["id"]: c["area"] for c in _CADASTRO["cursos"] if c["area"]}

SEMENTES = {a: d["sementes"] for a, d in _AREAS.items()}
FONTES_POR_AREA = {a: d["fontes"] for a, d in _AREAS.items()}
DOAJ_ARTIGOS = {a: d["doaj_artigos"] for a, d in _AREAS.items() if d.get("doaj_artigos")}

# --- Curadoria ---------------------------------------------------------
# CC0 (domínio público) e CC-BY (só exige atribuição). SA/NC/ND ficam de fora.
LICENCAS_ACEITAS = {"cc-by", "cc0"}

# Periódico indexado no MEDLINE (NLM Catalog) também conta como indexação válida.
ACEITAR_MEDLINE = True

# Conferência de área pelo assunto do periódico: prefixos LCC (DOAJ) e trechos da área WoS
# (SciELO). As listas `*_exclui` tiram o que contém o prefixo mas é de outra área.
AREA_LCC = {a: tuple(d["lcc"]) for a, d in _AREAS.items()}
AREA_WOS = {a: tuple(d["wos"]) for a, d in _AREAS.items()}
AREA_LCC_EXCLUI = {a: tuple(d["lcc_exclui"]) for a, d in _AREAS.items() if d.get("lcc_exclui")}
AREA_WOS_EXCLUI = {a: tuple(d["wos_exclui"]) for a, d in _AREAS.items() if d.get("wos_exclui")}
