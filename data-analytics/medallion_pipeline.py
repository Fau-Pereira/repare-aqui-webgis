"""Pipeline Analítico Medalhão (Bronze / Silver / Gold) — RepareAqui Smart Cities.

Executa extração incremental anonimizada (ZERO PII) do banco operacional para Parquet (Bronze),
aplica limpeza, validação de qualidade e cálculo de MTTR via DuckDB (Silver), e publica
Data Marts dimensionais e territoriais (Gold) consumíveis por Power BI, Metabase, Superset e QGIS.
"""
from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path

import duckdb
from sqlalchemy import create_engine, text

logger = logging.getLogger(__name__)

COLUNAS_PROIBIDAS_PII = {"cpf", "email", "nome_completo", "usuario_id", "senha_hash"}


def _ler_watermark(caminho: Path) -> str | None:
    if not caminho.exists():
        return None
    try:
        return json.loads(caminho.read_text(encoding="utf-8")).get("last_updated_at")
    except (OSError, json.JSONDecodeError):
        return None


def _salvar_watermark(caminho: Path, valor_iso: str) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(
        json.dumps({"last_updated_at": valor_iso, "updated_em": datetime.now(timezone.utc).isoformat()}, indent=2),
        encoding="utf-8",
    )


def extrair_bronze(database_url: str, lakehouse_dir: Path, incremental: bool = True) -> dict:
    """Camada Bronze: extração anonimizada (sem PII) para Parquet."""
    bronze_dir = lakehouse_dir / "bronze"
    bronze_dir.mkdir(parents=True, exist_ok=True)
    watermark_path = bronze_dir / "_watermark.json"
    ultimo_watermark = _ler_watermark(watermark_path) if incremental else None

    engine = create_engine(database_url)
    con = duckdb.connect(database=":memory:")

    try:
        with engine.connect() as db_conn:
            filtro_inc = "WHERE o.atualizado_em > :wm" if ultimo_watermark else ""
            params = {"wm": ultimo_watermark} if ultimo_watermark else {}

            # Barreira LGPD: nenhum dado pessoal (CPF, e-mail, nome ou usuario_id) é selecionado
            sql_occ = text(
                f"""
                SELECT
                    o.id,
                    o.protocolo,
                    o.tipo,
                    o.status,
                    o.urgencia,
                    COALESCE(o.urgencia_ia, o.urgencia) AS urgencia_ia,
                    o.secretaria_sugerida,
                    COALESCE(s.sigla, o.secretaria_sugerida, 'Triagem Manual') AS secretaria_atribuida,
                    COALESCE(b.nome, 'Não identificado') AS bairro,
                    COALESCE(pb.nome, 'Não identificada') AS prefeitura_bairro,
                    o.latitude,
                    o.longitude,
                    o.data_criacao,
                    o.atualizado_em,
                    o.resolvido_em,
                    o.revisado_em,
                    (SELECT COUNT(*) FROM apoios_ocorrencia a WHERE a.ocorrencia_id = o.id) AS total_apoios
                FROM ocorrencias o
                LEFT JOIN secretarias s ON s.id = o.secretaria_id
                LEFT JOIN unidades_territoriais b ON b.id = o.bairro_id
                LEFT JOIN unidades_territoriais pb ON pb.id = o.prefeitura_bairro_id
                {filtro_inc}
                ORDER BY o.id ASC
                """
            )
            occ_rows = [dict(r) for r in db_conn.execute(sql_occ, params).mappings().all()]

            sql_ia = text(
                """
                SELECT
                    id,
                    ocorrencia_id,
                    prompt_version,
                    model_name,
                    origem_triagem,
                    urgencia_ia,
                    secretaria_ia,
                    confianca,
                    requer_revisao_humana,
                    latencia_ms,
                    tokens_entrada,
                    tokens_saida,
                    criado_em
                FROM auditoria_triagem_ia
                ORDER BY id ASC
                """
            )
            ia_rows = [dict(r) for r in db_conn.execute(sql_ia).mappings().all()]

        # Converte datetimes para ISO-8601 string para serialização portátil em JSON/Parquet
        def _normalizar_linhas(linhas: list[dict]) -> list[dict]:
            out = []
            for linha in linhas:
                limpa = {}
                for k, v in linha.items():
                    if k in COLUNAS_PROIBIDAS_PII:
                        raise RuntimeError(f"Violação LGPD bloqueada: coluna PII '{k}' detectada na Bronze.")
                    limpa[k] = v.isoformat() if hasattr(v, "isoformat") else v
                out.append(limpa)
            return out

        occ_norm = _normalizar_linhas(occ_rows)
        ia_norm = _normalizar_linhas(ia_rows)

        occ_ndjson = bronze_dir / "_tmp_ocorrencias.ndjson"
        ia_ndjson = bronze_dir / "_tmp_auditoria_ia.ndjson"
        occ_parquet = bronze_dir / "ocorrencias_raw.parquet"
        ia_parquet = bronze_dir / "auditoria_ia_raw.parquet"

        if occ_norm:
            occ_ndjson.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in occ_norm), encoding="utf-8")
            if occ_parquet.exists() and ultimo_watermark:
                con.execute(
                    f"""
                    COPY (
                        SELECT * FROM read_parquet('{occ_parquet.as_posix()}')
                        UNION ALL BY NAME
                        SELECT * FROM read_json_auto('{occ_ndjson.as_posix()}')
                    ) TO '{occ_parquet.as_posix()}' (FORMAT PARQUET)
                    """
                )
            else:
                con.execute(
                    f"COPY (SELECT * FROM read_json_auto('{occ_ndjson.as_posix()}')) "
                    f"TO '{occ_parquet.as_posix()}' (FORMAT PARQUET)"
                )
            occ_ndjson.unlink(missing_ok=True)
            maior_wm = max((r["atualizado_em"] for r in occ_norm if r.get("atualizado_em")), default=None)
            if maior_wm:
                _salvar_watermark(watermark_path, maior_wm)
        elif not occ_parquet.exists():
            con.execute(
                f"""
                COPY (
                    SELECT
                        CAST(NULL AS BIGINT) AS id,
                        CAST(NULL AS VARCHAR) AS protocolo,
                        CAST(NULL AS VARCHAR) AS tipo,
                        CAST(NULL AS VARCHAR) AS status,
                        CAST(NULL AS VARCHAR) AS urgencia,
                        CAST(NULL AS VARCHAR) AS urgencia_ia,
                        CAST(NULL AS VARCHAR) AS secretaria_sugerida,
                        CAST(NULL AS VARCHAR) AS secretaria_atribuida,
                        CAST(NULL AS VARCHAR) AS bairro,
                        CAST(NULL AS VARCHAR) AS prefeitura_bairro,
                        CAST(NULL AS DOUBLE) AS latitude,
                        CAST(NULL AS DOUBLE) AS longitude,
                        CAST(NULL AS VARCHAR) AS data_criacao,
                        CAST(NULL AS VARCHAR) AS atualizado_em,
                        CAST(NULL AS VARCHAR) AS resolvido_em,
                        CAST(NULL AS VARCHAR) AS revisado_em,
                        CAST(NULL AS BIGINT) AS total_apoios
                    WHERE 1=0
                ) TO '{occ_parquet.as_posix()}' (FORMAT PARQUET)
                """
            )

        if ia_norm:
            ia_ndjson.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in ia_norm), encoding="utf-8")
            con.execute(
                f"COPY (SELECT * FROM read_json_auto('{ia_ndjson.as_posix()}')) "
                f"TO '{ia_parquet.as_posix()}' (FORMAT PARQUET)"
            )
            ia_ndjson.unlink(missing_ok=True)
        elif not ia_parquet.exists():
            con.execute(
                f"""
                COPY (
                    SELECT
                        CAST(NULL AS BIGINT) AS id,
                        CAST(NULL AS BIGINT) AS ocorrencia_id,
                        CAST(NULL AS VARCHAR) AS prompt_version,
                        CAST(NULL AS VARCHAR) AS model_name,
                        CAST(NULL AS VARCHAR) AS origem_triagem,
                        CAST(NULL AS VARCHAR) AS urgencia_ia,
                        CAST(NULL AS VARCHAR) AS secretaria_ia,
                        CAST(NULL AS DOUBLE) AS confianca,
                        CAST(NULL AS BOOLEAN) AS requer_revisao_humana,
                        CAST(NULL AS BIGINT) AS latencia_ms,
                        CAST(NULL AS BIGINT) AS tokens_entrada,
                        CAST(NULL AS BIGINT) AS tokens_saida,
                        CAST(NULL AS VARCHAR) AS criado_em
                    WHERE 1=0
                ) TO '{ia_parquet.as_posix()}' (FORMAT PARQUET)
                """
            )

        return {"ocorrencias_extraidas": len(occ_norm), "auditorias_ia_extraidas": len(ia_norm)}
    finally:
        con.close()
        engine.dispose()


def transformar_silver(lakehouse_dir: Path) -> dict:
    """Camada Silver: deduplicação, padronização, validação espacial/domínio e MTTR via DuckDB."""
    bronze_occ = (lakehouse_dir / "bronze" / "ocorrencias_raw.parquet").as_posix()
    silver_dir = lakehouse_dir / "silver"
    silver_dir.mkdir(parents=True, exist_ok=True)
    silver_occ = (silver_dir / "ocorrencias_silver.parquet").as_posix()

    con = duckdb.connect(database=":memory:")
    try:
        con.execute(
            f"""
            COPY (
                WITH dedup AS (
                    SELECT *,
                           ROW_NUMBER() OVER (PARTITION BY id ORDER BY atualizado_em DESC) AS rn
                    FROM read_parquet('{bronze_occ}')
                    WHERE id IS NOT NULL
                )
                SELECT
                    id,
                    TRIM(protocolo) AS protocolo,
                    TRIM(tipo) AS tipo,
                    TRIM(status) AS status,
                    COALESCE(TRIM(urgencia), 'Não avaliada') AS urgencia,
                    COALESCE(TRIM(urgencia_ia), 'Não avaliada') AS urgencia_ia,
                    COALESCE(TRIM(secretaria_sugerida), 'Triagem Manual') AS secretaria_sugerida,
                    COALESCE(TRIM(secretaria_atribuida), 'Triagem Manual') AS secretaria_atribuida,
                    COALESCE(TRIM(bairro), 'Não identificado') AS bairro,
                    COALESCE(TRIM(prefeitura_bairro), 'Não identificada') AS prefeitura_bairro,
                    CAST(latitude AS DOUBLE) AS latitude,
                    CAST(longitude AS DOUBLE) AS longitude,
                    (latitude BETWEEN -13.03 AND -12.73 AND longitude BETWEEN -38.70 AND -38.30) AS coordenada_valida_salvador,
                    CAST(data_criacao AS TIMESTAMPTZ) AS data_criacao_ts,
                    CAST(atualizado_em AS TIMESTAMPTZ) AS atualizado_em_ts,
                    CAST(resolvido_em AS TIMESTAMPTZ) AS resolvido_em_ts,
                    (revisado_em IS NOT NULL) AS revisado_manual,
                    CASE
                        WHEN revisado_em IS NOT NULL THEN (urgencia_ia = urgencia AND secretaria_sugerida = secretaria_atribuida)
                        ELSE NULL
                    END AS ia_concordou,
                    CASE
                        WHEN resolvido_em IS NOT NULL AND data_criacao IS NOT NULL
                        THEN ROUND(EXTRACT(EPOCH FROM (CAST(resolvido_em AS TIMESTAMPTZ) - CAST(data_criacao AS TIMESTAMPTZ))) / 3600.0, 2)
                        ELSE NULL
                    END AS mttr_horas,
                    STRFTIME(CAST(data_criacao AS TIMESTAMPTZ), '%Y-%m') AS ano_mes,
                    ROUND(CAST(latitude AS DOUBLE), 3) AS celula_lat,
                    ROUND(CAST(longitude AS DOUBLE), 3) AS celula_lng,
                    COALESCE(CAST(total_apoios AS BIGINT), 0) AS total_apoios
                FROM dedup
                WHERE rn = 1
            ) TO '{silver_occ}' (FORMAT PARQUET)
            """
        )

        # Relatório automatizado de qualidade de dados (Data Quality Gates)
        colunas = {
            row[0]
            for row in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{silver_occ}')").fetchall()
        }
        colunas_pii_vazadas = sorted(colunas.intersection(COLUNAS_PROIBIDAS_PII))

        stats = con.execute(
            f"""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN protocolo IS NULL OR tipo IS NULL THEN 1 ELSE 0 END) AS nulos_criticos,
                SUM(CASE WHEN coordenada_valida_salvador THEN 1 ELSE 0 END) AS coords_validas,
                SUM(CASE WHEN status IN ('Aberto', 'Em Andamento', 'Resolvido') THEN 1 ELSE 0 END) AS status_validos
            FROM read_parquet('{silver_occ}')
            """
        ).fetchone()

        total = int(stats[0] or 0)
        relatorio_qualidade = {
            "total_registros_silver": total,
            "nulos_criticos": int(stats[1] or 0),
            "coordenadas_validas_salvador_pct": round((int(stats[2] or 0) / total) * 100, 2) if total else 100.0,
            "status_validos_pct": round((int(stats[3] or 0) / total) * 100, 2) if total else 100.0,
            "colunas_pii_detectadas": colunas_pii_vazadas,
            "aprovado_lgpd_e_qualidade": len(colunas_pii_vazadas) == 0 and int(stats[1] or 0) == 0,
        }
        (silver_dir / "quality_report.json").write_text(
            json.dumps(relatorio_qualidade, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return relatorio_qualidade
    finally:
        con.close()


def construir_gold(lakehouse_dir: Path) -> dict:
    """Camada Gold: Data Marts territoriais, qualidade da IA e recorrência espacial."""
    silver_occ = (lakehouse_dir / "silver" / "ocorrencias_silver.parquet").as_posix()
    bronze_ia = (lakehouse_dir / "bronze" / "auditoria_ia_raw.parquet").as_posix()
    gold_dir = lakehouse_dir / "gold"
    gold_dir.mkdir(parents=True, exist_ok=True)

    fato_path = (gold_dir / "fato_ocorrencias.parquet").as_posix()
    terr_path = (gold_dir / "agg_indicadores_territoriais.parquet").as_posix()
    ia_path = (gold_dir / "agg_qualidade_ia.parquet").as_posix()
    recorr_path = (gold_dir / "agg_recorrencia_espacial.parquet").as_posix()

    con = duckdb.connect(database=":memory:")
    try:
        # 1. Fato Ocorrências (pronta para BI / Star Schema)
        con.execute(f"COPY (SELECT * FROM read_parquet('{silver_occ}')) TO '{fato_path}' (FORMAT PARQUET)")

        # 2. Indicadores Territoriais por Prefeitura-Bairro e Bairro
        con.execute(
            f"""
            COPY (
                SELECT
                    prefeitura_bairro,
                    bairro,
                    COUNT(*) AS total_ocorrencias,
                    SUM(CASE WHEN status = 'Aberto' THEN 1 ELSE 0 END) AS abertos,
                    SUM(CASE WHEN status = 'Em Andamento' THEN 1 ELSE 0 END) AS em_andamento,
                    SUM(CASE WHEN status = 'Resolvido' THEN 1 ELSE 0 END) AS resolvidos,
                    ROUND(100.0 * SUM(CASE WHEN status = 'Resolvido' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 1) AS taxa_resolucao_pct,
                    ROUND(AVG(mttr_horas), 2) AS mttr_medio_horas,
                    SUM(CASE WHEN urgencia = 'Alta' THEN 1 ELSE 0 END) AS urgencia_alta,
                    SUM(total_apoios) AS total_apoios
                FROM read_parquet('{silver_occ}')
                GROUP BY prefeitura_bairro, bairro
                ORDER BY total_ocorrencias DESC
            ) TO '{terr_path}' (FORMAT PARQUET)
            """
        )

        # 3. Qualidade e Telemetria da IA
        con.execute(
            f"""
            COPY (
                SELECT
                    a.origem_triagem,
                    a.model_name,
                    a.prompt_version,
                    COUNT(*) AS total_inferencias,
                    ROUND(AVG(a.confianca), 3) AS confianca_media,
                    ROUND(AVG(a.latencia_ms), 1) AS latencia_media_ms,
                    SUM(CASE WHEN a.requer_revisao_humana THEN 1 ELSE 0 END) AS sinalizadas_revisao,
                    ROUND(100.0 * AVG(CASE WHEN s.ia_concordou IS NOT NULL THEN CAST(s.ia_concordou AS INT) END), 1) AS taxa_concordancia_humana_pct
                FROM read_parquet('{bronze_ia}') a
                LEFT JOIN read_parquet('{silver_occ}') s ON s.id = a.ocorrencia_id
                GROUP BY a.origem_triagem, a.model_name, a.prompt_version
            ) TO '{ia_path}' (FORMAT PARQUET)
            """
        )

        # 4. Recorrência Espacial (células ~100m com múltiplos registros da mesma categoria)
        con.execute(
            f"""
            COPY (
                SELECT
                    celula_lat,
                    celula_lng,
                    prefeitura_bairro,
                    bairro,
                    tipo,
                    COUNT(*) AS recorrencias,
                    SUM(total_apoios) AS apoios_acumulados
                FROM read_parquet('{silver_occ}')
                GROUP BY celula_lat, celula_lng, prefeitura_bairro, bairro, tipo
                ORDER BY recorrencias DESC
            ) TO '{recorr_path}' (FORMAT PARQUET)
            """
        )

        tot_terr = con.execute(f"SELECT COUNT(*) FROM read_parquet('{terr_path}')").fetchone()[0]
        tot_ia = con.execute(f"SELECT COUNT(*) FROM read_parquet('{ia_path}')").fetchone()[0]
        tot_rec = con.execute(f"SELECT COUNT(*) FROM read_parquet('{recorr_path}')").fetchone()[0]

        return {
            "grupos_territoriais": int(tot_terr),
            "grupos_qualidade_ia": int(tot_ia),
            "celulas_recorrencia": int(tot_rec),
        }
    finally:
        con.close()


def executar_pipeline_medalhao(database_url: str, lakehouse_dir: Path, incremental: bool = True) -> dict:
    """Orquestra Bronze -> Silver -> Gold e retorna resumo completo da execução."""
    res_bronze = extrair_bronze(database_url, lakehouse_dir, incremental=incremental)
    res_silver = transformar_silver(lakehouse_dir)
    res_gold = construir_gold(lakehouse_dir)
    return {
        "bronze": res_bronze,
        "silver": res_silver,
        "gold": res_gold,
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise SystemExit("Defina DATABASE_URL antes de executar o pipeline Medalhão.")
    destino = Path(os.getenv("LAKEHOUSE_DIR", Path(__file__).resolve().parent / "lakehouse"))
    resultado = executar_pipeline_medalhao(db_url, destino, incremental=True)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
