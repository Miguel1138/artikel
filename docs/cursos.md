# Cadastro de cursos (`data/cursos.json`)

Uma **área** é uma base de artigos. Um **curso** aponta para uma área, e vários cursos podem
compartilhar a mesma (os três de computação usam `computacao`).

## Incluir um curso

1. Se a área já existe, preencha o campo `area` do curso.
2. Se não existe, crie a entrada em `areas` e aponte o curso para ela:

| Campo | Conteúdo |
|---|---|
| `fontes` | `crossref`, `scielo`, `europepmc`, `doaj` |
| `sementes` | temas buscados, cada um com `pt` e `en` |
| `lcc` | prefixos de assunto LCC do periódico (DOAJ) |
| `wos` | trechos da área Web of Science (SciELO) |
| `lcc_exclui`, `wos_exclui` | opcionais: o que descartar |
| `doaj_artigos` | só com a fonte `doaj`: lista de `termo` e `assunto` |
| `pistas` | palavras que indicam a área na pergunta (minúsculas) |

3. Colete: `python scripts/coleta/pipeline.py --curso <id>`.

Curso com `area: null` ainda não tem base. Os sinônimos pt/en (`ALIASES` e `CONCEITOS` em
`app/recuperacao.py`) são ajuste opcional da busca atual.

## Lista de cursos

A lista é uma **estimativa**. `confianca` indica a origem: `alta` (matrículas de 2024), `media`
(recortes por rede ou modalidade) e `baixa` (inscrições no Sisu e escolha do autor). Falta
revisar com a sinopse do Censo 2025 do Inep.
