import json
from flask import Blueprint, Response, jsonify, request
from flask_jwt_extended import get_jwt_identity
from pydantic import ValidationError

from app.models import Usuario, db
from app.schemas import (
    PERFIS_CORPORATIVOS,
    STATUS_PERMITIDOS,
    AtualizarStatusSchema,
    RevisarTriagemSchema,
)
from app.security import require_roles
from app.services.export_svc import gerar_csv_ocorrencias, gerar_geojson_ocorrencias
from app.services.geo_svc import resumo_por_territorio
from app.services.ocorrencia_svc import (
    atualizar_status_ocorrencia,
    listar_ocorrencias_corporativo,
    obter_auditoria_ia,
    obter_historico_status,
    revisar_triagem_ocorrencia,
)

corporativo_bp = Blueprint("corporativo", __name__)


@corporativo_bp.route("/ocorrencias", methods=["GET"])
@require_roles(*PERFIS_CORPORATIVOS)
def listar_todas_ocorrencias():
    gestor = db.session.get(Usuario, get_jwt_identity())
    page = request.args.get("page", default=1, type=int)
    per_page = request.args.get("per_page", default=20, type=int)
    status = request.args.get("status", default=None, type=str)
    busca = request.args.get("q", default=None, type=str)
    urgencia = request.args.get("urgencia", default=None, type=str)
    secretaria = request.args.get("secretaria", default=None, type=str)
    prefeitura_bairro_id = request.args.get("prefeitura_bairro_id", default=None, type=int)
    bbox = request.args.get("bbox", default=None, type=str)

    try:
        resultado = listar_ocorrencias_corporativo(
            gestor=gestor,
            page=page,
            per_page=per_page,
            status=status,
            busca=busca,
            urgencia=urgencia,
            secretaria=secretaria,
            prefeitura_bairro_id=prefeitura_bairro_id,
            bbox=bbox,
        )
    except ValueError as exc:
        return jsonify({"erro": str(exc)}), 400
    return jsonify(resultado), 200


@corporativo_bp.route("/ocorrencias/<int:id_ocorrencia>/status", methods=["PUT"])
@require_roles(*PERFIS_CORPORATIVOS)
def atualizar_status(id_ocorrencia: int):
    bruto = request.get_json(silent=True)
    if not isinstance(bruto, dict):
        return jsonify({"erro": "Payload JSON inválido ou ausente."}), 400

    try:
        payload = AtualizarStatusSchema.model_validate(bruto)
    except ValidationError:
        return jsonify({"erro": "O campo 'status' é obrigatório."}), 400

    if payload.status not in STATUS_PERMITIDOS:
        permitidos = ", ".join(sorted(STATUS_PERMITIDOS))
        return jsonify({"erro": f"Status inválido. Valores permitidos: {permitidos}."}), 422

    gestor = db.session.get(Usuario, get_jwt_identity())
    ocorrencia, motivo_erro = atualizar_status_ocorrencia(
        ocorrencia_id=id_ocorrencia,
        novo_status=payload.status,
        gestor=gestor,
        observacao=payload.observacao,
    )
    if motivo_erro == "not_found":
        return jsonify({"erro": "Ocorrência não encontrada."}), 404
    if motivo_erro == "forbidden":
        return jsonify({"erro": "Acesso negado. Ocorrência fora do escopo da sua secretaria/regional."}), 403

    return jsonify({
        "mensagem": "Status atualizado com sucesso!",
        "protocolo": ocorrencia.protocolo,
        "novo_status": ocorrencia.status,
        "resolvido_em": ocorrencia.resolvido_em.isoformat() if ocorrencia.resolvido_em else None,
    }), 200


@corporativo_bp.route("/ocorrencias/<int:id_ocorrencia>/triagem", methods=["PUT"])
@require_roles(*PERFIS_CORPORATIVOS)
def revisar_triagem(id_ocorrencia: int):
    """Revisão Humana (HITL) para confirmar ou corrigir urgência e secretaria sugeridas pela IA."""
    bruto = request.get_json(silent=True)
    if not isinstance(bruto, dict):
        return jsonify({"erro": "Payload JSON inválido ou ausente."}), 400

    try:
        payload = RevisarTriagemSchema.model_validate(bruto)
    except ValidationError as exc:
        return jsonify({"erro": str(exc.errors()[0].get("msg", "Dados de triagem inválidos."))}), 422

    gestor = db.session.get(Usuario, get_jwt_identity())
    ocorrencia, motivo_erro = revisar_triagem_ocorrencia(
        ocorrencia_id=id_ocorrencia,
        urgencia_final=payload.urgencia,
        secretaria_sigla=payload.secretaria_sigla,
        gestor=gestor,
        observacao=payload.observacao,
    )
    if motivo_erro == "not_found":
        return jsonify({"erro": "Ocorrência não encontrada."}), 404
    if motivo_erro == "forbidden":
        return jsonify({"erro": "Acesso negado. Ocorrência fora do seu escopo."}), 403
    if motivo_erro == "invalid_secretaria":
        return jsonify({"erro": "Secretaria informada não existe no catálogo."}), 422

    return jsonify({
        "mensagem": "Triagem revisada com sucesso!",
        "protocolo": ocorrencia.protocolo,
        "urgencia": ocorrencia.urgencia,
        "secretaria_atribuida": ocorrencia.secretaria.sigla if ocorrencia.secretaria else None,
    }), 200


@corporativo_bp.route("/ocorrencias/<int:id_ocorrencia>/historico", methods=["GET"])
@require_roles(*PERFIS_CORPORATIVOS)
def consultar_historico_status(id_ocorrencia: int):
    eventos = obter_historico_status(id_ocorrencia)
    if eventos is None:
        return jsonify({"erro": "Ocorrência não encontrada."}), 404
    return jsonify(eventos), 200


@corporativo_bp.route("/ocorrencias/<int:id_ocorrencia>/auditoria-ia", methods=["GET"])
@require_roles(*PERFIS_CORPORATIVOS)
def consultar_auditoria_ia(id_ocorrencia: int):
    registros = obter_auditoria_ia(id_ocorrencia)
    if registros is None:
        return jsonify({"erro": "Ocorrência não encontrada."}), 404
    return jsonify(registros), 200


@corporativo_bp.route("/territorios/resumo", methods=["GET"])
@require_roles(*PERFIS_CORPORATIVOS)
def obter_resumo_territorial():
    return jsonify(resumo_por_territorio()), 200


@corporativo_bp.route("/exportar", methods=["GET"])
@require_roles(*PERFIS_CORPORATIVOS)
def exportar_dados():
    formato = (request.args.get("formato") or "geojson").strip().lower()
    status = request.args.get("status", default=None, type=str)

    if formato == "csv":
        conteudo_csv = gerar_csv_ocorrencias(status=status)
        return Response(
            conteudo_csv,
            status=200,
            mimetype="text/csv; charset=utf-8",
            headers={"Content-Disposition": "attachment; filename=repareaqui_ocorrencias.csv"},
        )

    if formato == "geojson":
        colecao = gerar_geojson_ocorrencias(status=status)
        return Response(
            json.dumps(colecao, ensure_ascii=False, indent=2),
            status=200,
            mimetype="application/geo+json; charset=utf-8",
            headers={"Content-Disposition": "attachment; filename=repareaqui_ocorrencias.geojson"},
        )

    return jsonify({"erro": "Formato inválido. Utilize 'csv' ou 'geojson'."}), 400
