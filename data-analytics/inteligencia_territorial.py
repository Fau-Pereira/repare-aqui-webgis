"""Inteligência Territorial Avançada (P3.2): Equidade Territorial e Hotspots Estatísticos via DuckDB."""
import json
from pathlib import Path

import duckdb

REF_SOCIO_PATH = Path(__file__).resolve().parent / "dados_referencia" / "ibge_prefeituras_bairro_salvador_ref.json"


def gerar_inteligencia_territorial(
    lakehouse_dir: Path,
    caminho_socioeconomico: Path = REF_SOCIO_PATH,
) -> dict:
    """Cruza Gold territorial com dados socioeconômicos e calcula equidade + hotspots Z-score."""
    gold_dir = lakehouse_dir / "gold"
    terr_parquet = (gold_dir / "agg_indicadores_territoriais.parquet").as_posix()
    recorr_parquet = (gold_dir / "agg_recorrencia_espacial.parquet").as_posix()

    equidade_parquet = (gold_dir / "agg_equidade_territorial.parquet").as_posix()
    hotspots_parquet = (gold_dir / "agg_hotspots_estatisticos.parquet").as_posix()

    dados_ref = json.loads(Path(caminho_socioeconomico).read_text(encoding="utf-8"))
    socio_ndjson = gold_dir / "_tmp_socio_ref.ndjson"
    socio_ndjson.write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in dados_ref.get("territorios", [])),
        encoding="utf-8",
    )

    con = duckdb.connect(database=":memory:")
    try:
        # 1. Cruzamento territorial x população x vulnerabilidade (Equidade Territorial)
        con.execute(
            f"""
            COPY (
                WITH por_pb AS (
                    SELECT
                        prefeitura_bairro,
                        SUM(total_ocorrencias) AS total_ocorrencias,
                        SUM(abertos) AS abertos,
                        SUM(resolvidos) AS resolvidos,
                        ROUND(100.0 * SUM(resolvidos) / NULLIF(SUM(total_ocorrencias), 0), 1) AS taxa_resolucao_pct,
                        ROUND(AVG(mttr_medio_horas), 2) AS mttr_medio_horas,
                        SUM(urgencia_alta) AS urgencia_alta
                    FROM read_parquet('{terr_parquet}')
                    GROUP BY prefeitura_bairro
                )
                SELECT
                    s.prefeitura_bairro,
                    s.populacao_ref,
                    s.indice_vulnerabilidade,
                    s.faixa_vulnerabilidade,
                    COALESCE(p.total_ocorrencias, 0) AS total_ocorrencias,
                    COALESCE(p.abertos, 0) AS abertos,
                    COALESCE(p.resolvidos, 0) AS resolvidos,
                    COALESCE(p.taxa_resolucao_pct, 0.0) AS taxa_resolucao_pct,
                    p.mttr_medio_horas,
                    ROUND(100000.0 * COALESCE(p.total_ocorrencias, 0) / NULLIF(s.populacao_ref, 0), 2) AS ocorrencias_por_100k_hab
                FROM read_json_auto('{socio_ndjson.as_posix()}') s
                LEFT JOIN por_pb p ON p.prefeitura_bairro = s.prefeitura_bairro
                ORDER BY ocorrencias_por_100k_hab DESC
            ) TO '{equidade_parquet}' (FORMAT PARQUET)
            """
        )

        # 2. Hotspots Estatísticos (Z-score local por célula espacial ~100m)
        con.execute(
            f"""
            COPY (
                WITH base AS (
                    SELECT
                        celula_lat,
                        celula_lng,
                        prefeitura_bairro,
                        bairro,
                        tipo,
                        recorrencias,
                        apoios_acumulados,
                        (recorrencias + COALESCE(apoios_acumulados, 0)) AS peso_demanda
                    FROM read_parquet('{recorr_parquet}')
                ),
                stats AS (
                    SELECT
                        AVG(peso_demanda) AS media,
                        STDDEV_POP(peso_demanda) AS desvio
                    FROM base
                )
                SELECT
                    b.*,
                    ROUND(
                        CASE WHEN s.desvio > 0 THEN (b.peso_demanda - s.media) / s.desvio ELSE 0.0 END,
                        3
                    ) AS z_score,
                    CASE
                        WHEN s.desvio > 0 AND (b.peso_demanda - s.media) / s.desvio >= 1.5 THEN 'Crítico'
                        WHEN s.desvio > 0 AND (b.peso_demanda - s.media) / s.desvio >= 0.5 THEN 'Atenção'
                        ELSE 'Normal'
                    END AS classificacao_hotspot
                FROM base b
                CROSS JOIN stats s
                ORDER BY z_score DESC, peso_demanda DESC
            ) TO '{hotspots_parquet}' (FORMAT PARQUET)
            """
        )

        resumo_faixas = con.execute(
            f"""
            SELECT
                faixa_vulnerabilidade,
                SUM(total_ocorrencias) AS total,
                ROUND(100.0 * SUM(resolvidos) / NULLIF(SUM(total_ocorrencias), 0), 1) AS taxa_resolucao_pct,
                ROUND(AVG(mttr_medio_horas), 2) AS mttr_medio_horas
            FROM read_parquet('{equidade_parquet}')
            WHERE total_ocorrencias > 0
            GROUP BY faixa_vulnerabilidade
            """
        ).fetchall()

        por_faixa = {
            row[0]: {
                "total": int(row[1]),
                "taxa_resolucao_pct": float(row[2]) if row[2] is not None else 0.0,
                "mttr_medio_horas": float(row[3]) if row[3] is not None else None,
            }
            for row in resumo_faixas
        }

        gap_resolucao = None
        if "Alta" in por_faixa and "Baixa" in por_faixa:
            gap_resolucao = round(
                por_faixa["Alta"]["taxa_resolucao_pct"] - por_faixa["Baixa"]["taxa_resolucao_pct"],
                1,
            )

        hotspots_criticos = con.execute(
            f"SELECT COUNT(*) FROM read_parquet('{hotspots_parquet}') WHERE classificacao_hotspot = 'Crítico'"
        ).fetchone()[0]

        relatorio = {
            "nota_metodologica": dados_ref["metadata"]["descricao"],
            "equidade_por_vulnerabilidade": por_faixa,
            "gap_resolucao_alta_vs_baixa_pp": gap_resolucao,
            "hotspots_criticos": int(hotspots_criticos),
        }
        (gold_dir / "relatorio_inteligencia_territorial.json").write_text(
            json.dumps(relatorio, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return relatorio
    finally:
        socio_ndjson.unlink(missing_ok=True)
        con.close()
