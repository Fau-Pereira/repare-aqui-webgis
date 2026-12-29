from datetime import datetime, timedelta, timezone
import json
import logging
import math
from pathlib import Path

from shapely.geometry import Point, shape
from sqlalchemy import func, text

from app.models import Ocorrencia, UnidadeTerritorial, db

logger = logging.getLogger(__name__)

REF_TERRITORIOS_PATH = Path(__file__).resolve().parents[1] / "data" / "salvador_territorios_ref.json"
EARTH_RADIUS_METERS = 6371000.0


def _is_postgres() -> bool:
    return db.engine.dialect.name == "postgresql"


def distancia_haversine_metros(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calcula distância geodésica aproximada em metros (fallback para testes sem PostGIS)."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * EARTH_RADIUS_METERS * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _sincronizar_geom_unidade_postgis(unidade: UnidadeTerritorial) -> None:
    if not _is_postgres():
        return
    db.session.execute(
        text(
            "UPDATE unidades_territoriais "
            "SET geom = ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(:gj), 4326)) "
            "WHERE id = :uid"
        ),
        {"gj": unidade.geojson_geom, "uid": unidade.id},
    )


def sincronizar_geom_ocorrencia_postgis(ocorrencia: Ocorrencia) -> None:
    """Atualiza a coluna nativa PostGIS geometry(Point, 4326) quando rodando em PostgreSQL."""
    if not _is_postgres():
        return
    db.session.execute(
        text(
            "UPDATE ocorrencias "
            "SET geom = ST_SetSRID(ST_MakePoint(:lng, :lat), 4326) "
            "WHERE id = :oid"
        ),
        {"lng": ocorrencia.longitude, "lat": ocorrencia.latitude, "oid": ocorrencia.id},
    )


def seed_territorios_salvador(caminho_json: Path | None = None) -> dict[str, int]:
    """Carrega de forma idempotente município, 10 Prefeituras-Bairro e bairros de referência."""
    fonte = caminho_json or REF_TERRITORIOS_PATH
    dados = json.loads(Path(fonte).read_text(encoding="utf-8"))

    criados = {"municipio": 0, "prefeitura_bairro": 0, "bairro": 0}

    mun_data = dados["municipio"]
    municipio = UnidadeTerritorial.query.filter_by(tipo="municipio", nome=mun_data["nome"]).first()
    if not municipio:
        municipio = UnidadeTerritorial(
            tipo="municipio",
            nome=mun_data["nome"],
            codigo_ibge=mun_data.get("codigo_ibge"),
            geojson_geom=json.dumps(mun_data["geometry"]),
        )
        db.session.add(municipio)
        db.session.flush()
        _sincronizar_geom_unidade_postgis(municipio)
        criados["municipio"] += 1

    for pb_data in dados.get("prefeituras_bairro", []):
        pb = UnidadeTerritorial.query.filter_by(tipo="prefeitura_bairro", nome=pb_data["nome"]).first()
        if not pb:
            pb = UnidadeTerritorial(
                tipo="prefeitura_bairro",
                nome=pb_data["nome"],
                codigo_ibge=pb_data.get("codigo"),
                unidade_pai_id=municipio.id,
                geojson_geom=json.dumps(pb_data["geometry"]),
            )
            db.session.add(pb)
            db.session.flush()
            _sincronizar_geom_unidade_postgis(pb)
            criados["prefeitura_bairro"] += 1

        for b_data in pb_data.get("bairros", []):
            bairro = UnidadeTerritorial.query.filter_by(tipo="bairro", nome=b_data["nome"]).first()
            if not bairro:
                bairro = UnidadeTerritorial(
                    tipo="bairro",
                    nome=b_data["nome"],
                    unidade_pai_id=pb.id,
                    geojson_geom=json.dumps(b_data["geometry"]),
                )
                db.session.add(bairro)
                db.session.flush()
                _sincronizar_geom_unidade_postgis(bairro)
                criados["bairro"] += 1

    db.session.commit()
    return criados


def validar_ponto_em_salvador(latitude: float, longitude: float) -> tuple[bool, str | None]:
    """Valida pertencimento da coordenada ao polígono municipal de Salvador (SRID 4326)."""
    municipio = UnidadeTerritorial.query.filter_by(tipo="municipio").first()
    if not municipio:
        # Fallback seguro caso a tabela territorial ainda não tenha sido populada
        if -13.03 <= latitude <= -12.73 and -38.70 <= longitude <= -38.30:
            return True, None
        return False, "Coordenadas fora da área de cobertura do município de Salvador-BA."

    if _is_postgres():
        row = db.session.execute(
            text(
                "SELECT ST_Covers(geom, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)) "
                "FROM unidades_territoriais WHERE id = :uid"
            ),
            {"lng": longitude, "lat": latitude, "uid": municipio.id},
        ).scalar()
        dentro = bool(row)
    else:
        poligono = shape(json.loads(municipio.geojson_geom))
        dentro = poligono.covers(Point(longitude, latitude))

    if not dentro:
        return False, "Coordenadas fora da área de cobertura do município de Salvador-BA."
    return True, None


def identificar_territorio(latitude: float, longitude: float) -> dict[str, int | str | None]:
    """Identifica Bairro e Prefeitura-Bairro via ST_Intersects (PostGIS) ou Shapely."""
    resultado: dict[str, int | str | None] = {
        "bairro_id": None,
        "bairro_nome": None,
        "prefeitura_bairro_id": None,
        "prefeitura_bairro_nome": None,
    }

    if _is_postgres():
        rows = db.session.execute(
            text(
                "SELECT id, tipo, nome, unidade_pai_id FROM unidades_territoriais "
                "WHERE tipo IN ('bairro', 'prefeitura_bairro') "
                "AND ST_Intersects(geom, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326))"
            ),
            {"lng": longitude, "lat": latitude},
        ).mappings().all()

        for r in rows:
            if r["tipo"] == "bairro" and resultado["bairro_id"] is None:
                resultado["bairro_id"] = r["id"]
                resultado["bairro_nome"] = r["nome"]
                if r["unidade_pai_id"] and resultado["prefeitura_bairro_id"] is None:
                    pai = db.session.get(UnidadeTerritorial, r["unidade_pai_id"])
                    if pai:
                        resultado["prefeitura_bairro_id"] = pai.id
                        resultado["prefeitura_bairro_nome"] = pai.nome
            elif r["tipo"] == "prefeitura_bairro" and resultado["prefeitura_bairro_id"] is None:
                resultado["prefeitura_bairro_id"] = r["id"]
                resultado["prefeitura_bairro_nome"] = r["nome"]
        return resultado

    ponto = Point(longitude, latitude)
    unidades = UnidadeTerritorial.query.filter(
        UnidadeTerritorial.tipo.in_(["bairro", "prefeitura_bairro"])
    ).all()

    for u in unidades:
        if u.tipo == "bairro" and shape(json.loads(u.geojson_geom)).covers(ponto):
            resultado["bairro_id"] = u.id
            resultado["bairro_nome"] = u.nome
            if u.unidade_pai_id:
                pai = db.session.get(UnidadeTerritorial, u.unidade_pai_id)
                if pai:
                    resultado["prefeitura_bairro_id"] = pai.id
                    resultado["prefeitura_bairro_nome"] = pai.nome
            break

    if resultado["prefeitura_bairro_id"] is None:
        for u in unidades:
            if u.tipo == "prefeitura_bairro" and shape(json.loads(u.geojson_geom)).covers(ponto):
                resultado["prefeitura_bairro_id"] = u.id
                resultado["prefeitura_bairro_nome"] = u.nome
                break

    return resultado


def buscar_ocorrencias_proximas(
    latitude: float,
    longitude: float,
    tipo: str | None = None,
    raio_metros: float = 50.0,
    dias: int = 7,
) -> list[dict]:
    """Detecta ocorrências próximas no espaço (EPSG:31984 no PostGIS) e no tempo."""
    limite_data = datetime.now(timezone.utc) - timedelta(days=dias)

    if _is_postgres():
        filtro_tipo = "AND tipo = :tipo" if tipo else ""
        sql = text(
            f"""
            SELECT id, protocolo, tipo, status, latitude, longitude,
                   ST_Distance(
                       ST_Transform(geom, 31984),
                       ST_Transform(ST_SetSRID(ST_MakePoint(:lng, :lat), 4326), 31984)
                   ) AS distancia_m
            FROM ocorrencias
            WHERE data_criacao >= :limite_data
              AND status != 'Resolvido'
              {filtro_tipo}
              AND ST_DWithin(
                  ST_Transform(geom, 31984),
                  ST_Transform(ST_SetSRID(ST_MakePoint(:lng, :lat), 4326), 31984),
                  :raio_m
              )
            ORDER BY distancia_m ASC
            LIMIT 10
            """
        )
        params = {"lat": latitude, "lng": longitude, "raio_m": raio_metros, "limite_data": limite_data}
        if tipo:
            params["tipo"] = tipo
        rows = db.session.execute(sql, params).mappings().all()
        return [
            {
                "id": r["id"],
                "protocolo": r["protocolo"],
                "tipo": r["tipo"],
                "status": r["status"],
                "distancia_metros": round(float(r["distancia_m"]), 1),
            }
            for r in rows
        ]

    query = Ocorrencia.query.filter(Ocorrencia.status != "Resolvido")
    if tipo:
        query = query.filter(Ocorrencia.tipo == tipo)

    encontradas = []
    for occ in query.all():
        criacao = occ.data_criacao
        if criacao and criacao.tzinfo is None:
            criacao = criacao.replace(tzinfo=timezone.utc)
        if criacao and criacao < limite_data:
            continue
        dist = distancia_haversine_metros(latitude, longitude, occ.latitude, occ.longitude)
        if dist <= raio_metros:
            encontradas.append(
                {
                    "id": occ.id,
                    "protocolo": occ.protocolo,
                    "tipo": occ.tipo,
                    "status": occ.status,
                    "distancia_metros": round(dist, 1),
                }
            )
    encontradas.sort(key=lambda x: x["distancia_metros"])
    return encontradas[:10]


def aplicar_filtro_bbox(query, bbox_str: str | None):
    """Aplica filtro espacial por bounding box 'minLon,minLat,maxLon,maxLat'."""
    if not bbox_str:
        return query
    partes = [p.strip() for p in bbox_str.split(",")]
    if len(partes) != 4:
        raise ValueError("Parâmetro 'bbox' deve seguir o formato 'minLon,minLat,maxLon,maxLat'.")
    min_lon, min_lat, max_lon, max_lat = (float(p) for p in partes)
    if min_lon >= max_lon or min_lat >= max_lat:
        raise ValueError("Intervalo de 'bbox' inválido.")

    if _is_postgres():
        return query.filter(
            text("ST_Intersects(ocorrencias.geom, ST_MakeEnvelope(:minx, :miny, :maxx, :maxy, 4326))").bindparams(
                minx=min_lon, miny=min_lat, maxx=max_lon, maxy=max_lat
            )
        )

    return query.filter(
        Ocorrencia.longitude >= min_lon,
        Ocorrencia.longitude <= max_lon,
        Ocorrencia.latitude >= min_lat,
        Ocorrencia.latitude <= max_lat,
    )


def resumo_por_territorio() -> list[dict]:
    """Retorna indicadores territoriais agregados por Prefeitura-Bairro."""
    rows = (
        db.session.query(
            UnidadeTerritorial.id,
            UnidadeTerritorial.nome,
            func.count(Ocorrencia.id).label("total"),
            func.sum(db.case((Ocorrencia.status == "Aberto", 1), else_=0)).label("abertos"),
            func.sum(db.case((Ocorrencia.status == "Resolvido", 1), else_=0)).label("resolvidos"),
            func.sum(db.case((Ocorrencia.urgencia == "Alta", 1), else_=0)).label("urgencia_alta"),
        )
        .outerjoin(Ocorrencia, Ocorrencia.prefeitura_bairro_id == UnidadeTerritorial.id)
        .filter(UnidadeTerritorial.tipo == "prefeitura_bairro")
        .group_by(UnidadeTerritorial.id, UnidadeTerritorial.nome)
        .order_by(func.count(Ocorrencia.id).desc(), UnidadeTerritorial.nome.asc())
        .all()
    )

    return [
        {
            "prefeitura_bairro_id": r.id,
            "prefeitura_bairro": r.nome,
            "total": int(r.total or 0),
            "abertos": int(r.abertos or 0),
            "resolvidos": int(r.resolvidos or 0),
            "urgencia_alta": int(r.urgencia_alta or 0),
            "taxa_resolucao_pct": round((int(r.resolvidos or 0) / int(r.total)) * 100, 1) if r.total else 0.0,
        }
        for r in rows
    ]
