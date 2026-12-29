import json
from flask import Blueprint, Response, jsonify, request
from sqlalchemy import func

from app.models import MunicipioConfig, Ocorrencia, Secretaria, UnidadeTerritorial, db
from app.security import limiter
from app.services.export_svc import gerar_csv_ocorrencias, gerar_geojson_ocorrencias
from app.services.geo_svc import resumo_por_territorio
from app.services.ocorrencia_svc import calcular_resumo_operacional

transparencia_bp = Blueprint("transparencia", __name__)


def _obter_municipio_ativo() -> dict:
    mun = MunicipioConfig.query.filter_by(ativo=True).first()
    if not mun:
        return {
            "slug": "salvador-ba",
            "nome": "Salvador",
            "uf": "BA",
            "codigo_ibge": "2927408",
            "subtitulo": "Ouvindo Nosso Bairro",
            "centro_lat": -12.9777,
            "centro_lng": -38.5016,
            "zoom_inicial": 13,
            "canais_atendimento": [
                {"nome": "Fala Salvador (Central 156)", "detalhe": "Atendimento 24h • Disque 156"},
                {"nome": "Ouvidoria Geral do Município", "detalhe": "ouvidoria@salvador.ba.gov.br"},
                {"nome": "Prefeitura-Bairro", "detalhe": "Atendimento presencial nas unidades regionais"},
            ],
        }
    canais = []
    if mun.canais_atendimento_json:
        try:
            canais = json.loads(mun.canais_atendimento_json)
        except json.JSONDecodeError:
            canais = []
    return {
        "slug": mun.slug,
        "nome": mun.nome,
        "uf": mun.uf,
        "codigo_ibge": mun.codigo_ibge,
        "subtitulo": mun.subtitulo,
        "centro_lat": mun.centro_lat,
        "centro_lng": mun.centro_lng,
        "zoom_inicial": mun.zoom_inicial,
        "canais_atendimento": canais,
    }


@transparencia_bp.route("/config/municipio", methods=["GET"])
def config_municipio():
    """Retorna configuração parametrizada do município ativo (suporte multi-cidade)."""
    return jsonify(_obter_municipio_ativo()), 200


@transparencia_bp.route("/transparencia/indicadores", methods=["GET"])
@limiter.limit("60 per minute")
def indicadores_publicos():
    """Indicadores agregados de Transparência Ativa (LAI — sem dados pessoais)."""
    resumo = calcular_resumo_operacional(gestor=None)

    por_categoria = [
        {"categoria": tipo, "total": int(qtd)}
        for tipo, qtd in (
            db.session.query(Ocorrencia.tipo, func.count(Ocorrencia.id))
            .group_by(Ocorrencia.tipo)
            .order_by(func.count(Ocorrencia.id).desc())
            .all()
        )
    ]

    por_secretaria = [
        {"secretaria": sigla or "Triagem Manual", "total": int(qtd)}
        for sigla, qtd in (
            db.session.query(
                func.coalesce(Secretaria.sigla, Ocorrencia.secretaria_sugerida),
                func.count(Ocorrencia.id),
            )
            .outerjoin(Secretaria, Ocorrencia.secretaria_id == Secretaria.id)
            .group_by(func.coalesce(Secretaria.sigla, Ocorrencia.secretaria_sugerida))
            .order_by(func.count(Ocorrencia.id).desc())
            .all()
        )
    ]

    por_territorio = resumo_por_territorio()

    return jsonify({
        "municipio": _obter_municipio_ativo(),
        "licenca_dados": "CC-BY-4.0 (Lei de Acesso à Informação nº 12.527/2011)",
        "resumo": resumo,
        "por_categoria": por_categoria,
        "por_secretaria": por_secretaria,
        "por_prefeitura_bairro": por_territorio,
    }), 200


@transparencia_bp.route("/transparencia/hotspots", methods=["GET"])
@limiter.limit("60 per minute")
def hotspots_publicos():
    """Retorna células espaciais (~100m) com maior concentração de ocorrências (sem PII)."""
    rows = (
        db.session.query(
            func.round(Ocorrencia.latitude, 3).label("lat_celula"),
            func.round(Ocorrencia.longitude, 3).label("lng_celula"),
            Ocorrencia.tipo,
            func.coalesce(UnidadeTerritorial.nome, "Não identificada").label("prefeitura_bairro"),
            func.count(Ocorrencia.id).label("total"),
        )
        .outerjoin(UnidadeTerritorial, Ocorrencia.prefeitura_bairro_id == UnidadeTerritorial.id)
        .group_by(
            func.round(Ocorrencia.latitude, 3),
            func.round(Ocorrencia.longitude, 3),
            Ocorrencia.tipo,
            UnidadeTerritorial.nome,
        )
        .order_by(func.count(Ocorrencia.id).desc())
        .limit(20)
        .all()
    )

    return jsonify([
        {
            "latitude": float(r.lat_celula),
            "longitude": float(r.lng_celula),
            "tipo": r.tipo,
            "prefeitura_bairro": r.prefeitura_bairro,
            "total": int(r.total),
        }
        for r in rows
    ]), 200


@transparencia_bp.route("/transparencia/dados-abertos", methods=["GET"])
@limiter.limit("30 per minute")
def dados_abertos():
    """Download público de dados abertos anonimizados (CSV ou GeoJSON RFC 7946)."""
    formato = (request.args.get("formato") or "geojson").strip().lower()
    status = request.args.get("status", default=None, type=str)

    if formato == "csv":
        return Response(
            gerar_csv_ocorrencias(status=status),
            status=200,
            mimetype="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": "attachment; filename=repareaqui_dados_abertos.csv",
                "X-License": "CC-BY-4.0",
            },
        )

    if formato == "geojson":
        colecao = gerar_geojson_ocorrencias(status=status)
        return Response(
            json.dumps(colecao, ensure_ascii=False, indent=2),
            status=200,
            mimetype="application/geo+json; charset=utf-8",
            headers={
                "Content-Disposition": "attachment; filename=repareaqui_dados_abertos.geojson",
                "X-License": "CC-BY-4.0",
            },
        )

    return jsonify({"erro": "Formato inválido. Utilize 'csv' ou 'geojson'."}), 400
