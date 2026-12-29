import csv
import io
from sqlalchemy.orm import joinedload

from app.models import Ocorrencia

COLUNAS_CSV = [
    "id",
    "protocolo",
    "tipo",
    "descricao",
    "status",
    "urgencia",
    "urgencia_ia",
    "secretaria",
    "bairro",
    "prefeitura_bairro",
    "total_apoios",
    "latitude",
    "longitude",
    "data_criacao",
    "atualizado_em",
    "resolvido_em",
]


def _buscar_ocorrencias_anonimizadas(status: str | None = None) -> list[Ocorrencia]:
    query = Ocorrencia.query.options(
        joinedload(Ocorrencia.secretaria),
        joinedload(Ocorrencia.bairro),
        joinedload(Ocorrencia.prefeitura_bairro),
        joinedload(Ocorrencia.apoios),
    )
    if status and status != "Todos":
        query = query.filter(Ocorrencia.status == status)
    return query.order_by(Ocorrencia.id.asc()).all()


def _ocorrencia_para_linha(occ: Ocorrencia) -> dict:
    """Extrai exclusivamente atributos operacionais/espaciais sem PII (LGPD)."""
    secretaria = occ.secretaria.sigla if occ.secretaria else (occ.secretaria_sugerida or "Triagem Manual")
    return {
        "id": occ.id,
        "protocolo": occ.protocolo,
        "tipo": occ.tipo,
        "descricao": occ.descricao or "",
        "status": occ.status,
        "urgencia": occ.urgencia or "Não avaliada",
        "urgencia_ia": occ.urgencia_ia or occ.urgencia or "Não avaliada",
        "secretaria": secretaria,
        "bairro": occ.bairro.nome if occ.bairro else "",
        "prefeitura_bairro": occ.prefeitura_bairro.nome if occ.prefeitura_bairro else "",
        "total_apoios": len(occ.apoios) if occ.apoios is not None else 0,
        "latitude": occ.latitude,
        "longitude": occ.longitude,
        "data_criacao": occ.data_criacao.isoformat() if occ.data_criacao else "",
        "atualizado_em": occ.atualizado_em.isoformat() if occ.atualizado_em else "",
        "resolvido_em": occ.resolvido_em.isoformat() if occ.resolvido_em else "",
    }


def gerar_csv_ocorrencias(status: str | None = None) -> str:
    buffer = io.StringIO()
    escritor = csv.DictWriter(buffer, fieldnames=COLUNAS_CSV)
    escritor.writeheader()
    for occ in _buscar_ocorrencias_anonimizadas(status=status):
        escritor.writerow(_ocorrencia_para_linha(occ))
    return buffer.getvalue()


def gerar_geojson_ocorrencias(status: str | None = None) -> dict:
    """Gera FeatureCollection RFC 7946 compatível com QGIS (ordem [longitude, latitude], sem PII)."""
    features = []
    for occ in _buscar_ocorrencias_anonimizadas(status=status):
        linha = _ocorrencia_para_linha(occ)
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [occ.longitude, occ.latitude],
                },
                "properties": {
                    "id": linha["id"],
                    "protocolo": linha["protocolo"],
                    "tipo": linha["tipo"],
                    "descricao": linha["descricao"],
                    "status": linha["status"],
                    "urgencia": linha["urgencia"],
                    "urgencia_ia": linha["urgencia_ia"],
                    "secretaria": linha["secretaria"],
                    "bairro": linha["bairro"],
                    "prefeitura_bairro": linha["prefeitura_bairro"],
                    "total_apoios": linha["total_apoios"],
                    "data_criacao": linha["data_criacao"],
                    "atualizado_em": linha["atualizado_em"],
                    "resolvido_em": linha["resolvido_em"],
                },
            }
        )

    return {
        "type": "FeatureCollection",
        "features": features,
    }
