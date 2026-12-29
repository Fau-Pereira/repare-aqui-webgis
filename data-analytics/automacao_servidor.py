"""Rotina batch de automação analítica (executável via cron, systemd timer ou GitHub Actions)."""
import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

from export_data import exportar_gold_para_csv
from inteligencia_territorial import gerar_inteligencia_territorial
from medallion_pipeline import executar_pipeline_medalhao

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def executar_rotina_batch() -> dict:
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("DATABASE_URL não configurada para execução batch.")

    lakehouse_dir = Path(os.getenv("LAKEHOUSE_DIR", Path(__file__).resolve().parent / "lakehouse"))
    resumo_pipeline = executar_pipeline_medalhao(db_url, lakehouse_dir, incremental=True)
    resumo_inteligencia = gerar_inteligencia_territorial(lakehouse_dir)
    csvs = exportar_gold_para_csv(lakehouse_dir, lakehouse_dir / "exports")

    resultado = {
        "pipeline": resumo_pipeline,
        "inteligencia_territorial": resumo_inteligencia,
        "exports_csv": csvs,
    }
    logger.info("Rotina analítica Medalhão concluída: %s", json.dumps(resultado, ensure_ascii=False))
    return resultado


if __name__ == "__main__":
    executar_rotina_batch()
