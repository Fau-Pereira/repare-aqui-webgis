import csv
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

DB_PATH = Path("banco.db")
CSV_PATH = Path("ocorrencias_exportadas.csv")
GEOJSON_PATH = Path("ocorrencias_exportadas.geojson")


def obter_conexao(caminho_banco: Path = DB_PATH) -> sqlite3.Connection:
    """Cria e retorna uma conexão configurada com o banco SQLite."""
    conexao = sqlite3.connect(caminho_banco, timeout=10)
    conexao.row_factory = sqlite3.Row
    return conexao


def buscar_ocorrencias(caminho_banco: Path = DB_PATH) -> list[dict[str, Any]]:
    """Busca todas as ocorrências registradas no banco de dados."""
    if not caminho_banco.exists():
        raise FileNotFoundError(f"Banco de dados não encontrado em: {caminho_banco}")

    with closing(obter_conexao(caminho_banco)) as conexao:
        cursor = conexao.execute(
            "SELECT id, tipo, descricao, latitude, longitude FROM ocorrencias"
        )
        return [dict(linha) for linha in cursor.fetchall()]


def exportar_para_csv(ocorrencias: list[dict[str, Any]], caminho_destino: Path = CSV_PATH) -> None:
    """Exporta a lista de ocorrências para um arquivo CSV."""
    colunas = ["id", "tipo", "descricao", "latitude", "longitude"]

    with caminho_destino.open(mode="w", newline="", encoding="utf-8") as arquivo_csv:
        escritor = csv.DictWriter(arquivo_csv, fieldnames=colunas)
        escritor.writeheader()
        escritor.writerows(ocorrencias)


def converter_para_geojson(ocorrencias: list[dict[str, Any]]) -> dict[str, Any]:
    """Transforma a lista de ocorrências em uma estrutura FeatureCollection GeoJSON."""
    features = [
        {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [ocorrencia["longitude"], ocorrencia["latitude"]],
            },
            "properties": {
                "id": ocorrencia["id"],
                "tipo": ocorrencia["tipo"],
                "descricao": ocorrencia["descricao"],
            },
        }
        for ocorrencia in ocorrencias
    ]

    return {
        "type": "FeatureCollection",
        "features": features,
    }


def exportar_para_geojson(ocorrencias: list[dict[str, Any]], caminho_destino: Path = GEOJSON_PATH) -> None:
    """Exporta a lista de ocorrências para um arquivo GeoJSON compatível com SIG (QGIS)."""
    estrutura_geojson = converter_para_geojson(ocorrencias)

    with caminho_destino.open(mode="w", encoding="utf-8") as arquivo_geojson:
        json.dump(estrutura_geojson, arquivo_geojson, ensure_ascii=False, indent=2)


def executar_exportacao() -> None:
    """Orquestra o fluxo de leitura do banco e exportação dos dados."""
    try:
        ocorrencias = buscar_ocorrencias()

        if not ocorrencias:
            print("Nenhuma ocorrência encontrada para exportar.")
            return

        exportar_para_csv(ocorrencias)
        exportar_para_geojson(ocorrencias)

        print(f"Exportação concluída com sucesso! ({len(ocorrencias)} registros)")
        print(f" - CSV salvo em: {CSV_PATH}")
        print(f" - GeoJSON salvo em: {GEOJSON_PATH}")

    except (sqlite3.Error, OSError) as erro:
        print(f"Erro durante a exportação dos dados: {erro}")


if __name__ == "__main__":
    executar_exportacao()
