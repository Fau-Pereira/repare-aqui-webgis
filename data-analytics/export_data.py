"""Exportador analítico da camada Gold (Parquet -> CSV/JSON para BI e QGIS)."""
import json
import os
from pathlib import Path

import duckdb


def exportar_gold_para_csv(lakehouse_dir: Path, destino_dir: Path) -> list[str]:
    gold_dir = lakehouse_dir / "gold"
    destino_dir.mkdir(parents=True, exist_ok=True)
    exportados = []

    con = duckdb.connect(database=":memory:")
    try:
        for arquivo in sorted(gold_dir.glob("*.parquet")):
            csv_saida = destino_dir / f"{arquivo.stem}.csv"
            con.execute(
                f"COPY (SELECT * FROM read_parquet('{arquivo.as_posix()}')) "
                f"TO '{csv_saida.as_posix()}' (HEADER, DELIMITER ',')"
            )
            exportados.append(str(csv_saida))
    finally:
        con.close()
    return exportados


if __name__ == "__main__":
    base = Path(os.getenv("LAKEHOUSE_DIR", Path(__file__).resolve().parent / "lakehouse"))
    saida = base / "exports"
    arquivos = exportar_gold_para_csv(base, saida)
    print(json.dumps({"exportados": arquivos}, ensure_ascii=False, indent=2))
