"""O recorte de anos acompanha o calendário e é igual na API e na coleta (issue #15)."""
from datetime import date

import config
import config_coleta
import pipeline


def test_ano_final_acompanha_o_calendario():
    for modulo in (config, config_coleta):
        assert modulo.ano_fim(date(2027, 1, 1)) == 2027
        assert modulo.ANO_FIM == date.today().year


def test_api_e_coleta_usam_o_mesmo_recorte():
    assert (config.ANO_INICIO, config.ANO_FIM) == (config_coleta.ANO_INICIO, config_coleta.ANO_FIM)


def test_pipeline_usa_o_recorte_da_configuracao():
    assert (pipeline.ANO_INICIO, pipeline.ANO_FIM) == (config_coleta.ANO_INICIO, config_coleta.ANO_FIM)
