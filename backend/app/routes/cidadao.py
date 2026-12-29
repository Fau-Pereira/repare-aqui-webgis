import logging
from pathlib import Path
from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from pydantic import ValidationError

from app.models import CategoriaOcorrencia, Ocorrencia, Usuario, db
from app.schemas import RegistrarOcorrenciaSchema
from app.security import limiter
from app.services.geo_svc import buscar_ocorrencias_proximas
from app.services.ocorrencia_svc import (
    ErroDominio,
    apoiar_ocorrencia,
    criar_ocorrencia,
    listar_historico_cidadao,
    listar_ocorrencias_cidadao,
    listar_ocorrencias_publicas,
)
from app.services.upload_svc import validar_e_salvar_foto

logger = logging.getLogger(__name__)
cidadao_bp = Blueprint("cidadao", __name__)


def _primeiro_erro_pydantic(exc: ValidationError) -> str:
    erros = exc.errors()
    if not erros:
        return "Dados inválidos."
    primeiro = erros[0]
    campo = ".".join(str(p) for p in primeiro.get("loc", []))
    msg = primeiro.get("msg", "Valor inválido")
    return f"Campo '{campo}': {msg}" if campo else msg


@cidadao_bp.route("/categorias", methods=["GET"])
def listar_categorias():
    categorias = (
        CategoriaOcorrencia.query.filter_by(ativa=True)
        .order_by(CategoriaOcorrencia.id.asc())
        .all()
    )
    return jsonify([{"id": c.id, "nome": c.nome} for c in categorias]), 200


@cidadao_bp.route("/registrar", methods=["POST"])
@jwt_required()
@limiter.limit("20 per hour")
def registrar_ocorrencia():
    bruto = request.get_json(silent=True)
    if not isinstance(bruto, dict):
        return jsonify({"erro": "Payload JSON inválido ou ausente."}), 400

    try:
        dados_validados = RegistrarOcorrenciaSchema.model_validate(bruto)
    except ValidationError as exc:
        return jsonify({"erro": _primeiro_erro_pydantic(exc)}), 400

    usuario_atual = db.session.get(Usuario, get_jwt_identity())
    if not usuario_atual:
        return jsonify({"erro": "Usuário autenticado não encontrado."}), 401

    try:
        nova, duplicatas = criar_ocorrencia(usuario_atual, dados_validados)
        return jsonify({
            "mensagem": "Ocorrência registrada com sucesso!",
            "id": nova.id,
            "protocolo": nova.protocolo,
            "status": nova.status,
            "bairro": nova.bairro.nome if nova.bairro else None,
            "prefeitura_bairro": nova.prefeitura_bairro.nome if nova.prefeitura_bairro else None,
            "possiveis_duplicatas": duplicatas,
        }), 201
    except ErroDominio as exc:
        return jsonify({"erro": str(exc)}), 422
    except Exception:
        db.session.rollback()
        logger.exception("Erro interno ao registrar ocorrência")
        return jsonify({"erro": "Falha interna ao processar sua solicitação."}), 500


@cidadao_bp.route("/ocorrencias", methods=["GET"])
def listar_ocorrencias():
    """Listagem pública anonimizada (sem usuario_id ou PII) com suporte a bbox."""
    page = request.args.get("page", default=1, type=int)
    per_page = request.args.get("per_page", default=100, type=int)
    bbox = request.args.get("bbox", default=None, type=str)
    try:
        return jsonify(listar_ocorrencias_publicas(page=page, per_page=per_page, bbox=bbox)), 200
    except ValueError as exc:
        return jsonify({"erro": str(exc)}), 400


@cidadao_bp.route("/ocorrencias/proximas", methods=["GET"])
def ocorrencias_proximas():
    lat = request.args.get("lat", type=float)
    lng = request.args.get("lng", type=float)
    tipo = request.args.get("tipo", default=None, type=str)
    raio = request.args.get("raio_m", default=50.0, type=float)
    if lat is None or lng is None:
        return jsonify({"erro": "Parâmetros 'lat' e 'lng' são obrigatórios."}), 400
    raio = max(10.0, min(raio, 1000.0))
    return jsonify(buscar_ocorrencias_proximas(lat, lng, tipo=tipo, raio_metros=raio)), 200


@cidadao_bp.route("/ocorrencias/<int:id_ocorrencia>/apoiar", methods=["POST"])
@jwt_required()
def apoiar(id_ocorrencia: int):
    total, ja_apoiava = apoiar_ocorrencia(id_ocorrencia, get_jwt_identity())
    if total is None:
        return jsonify({"erro": "Ocorrência não encontrada."}), 404
    return jsonify({
        "mensagem": "Apoio já registrado anteriormente." if ja_apoiava else "Apoio registrado com sucesso!",
        "total_apoios": total,
        "ja_apoiava": ja_apoiava,
    }), 200


@cidadao_bp.route("/ocorrencias/<int:id_ocorrencia>/foto", methods=["POST"])
@jwt_required()
def enviar_foto_ocorrencia(id_ocorrencia: int):
    ocorrencia = db.session.get(Ocorrencia, id_ocorrencia)
    if not ocorrencia:
        return jsonify({"erro": "Ocorrência não encontrada."}), 404
    if ocorrencia.usuario_id != get_jwt_identity():
        return jsonify({"erro": "Acesso negado. Apenas o titular pode anexar foto."}), 403

    arquivo = request.files.get("foto")
    if not arquivo:
        return jsonify({"erro": "Envie o arquivo de imagem no campo 'foto'."}), 400

    try:
        upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
        nome_salvo = validar_e_salvar_foto(arquivo.read(), upload_dir)
    except ValueError as exc:
        return jsonify({"erro": str(exc)}), 400

    ocorrencia.foto_caminho = nome_salvo
    db.session.commit()
    return jsonify({"mensagem": "Foto anexada com sucesso (metadados EXIF removidos).", "foto": nome_salvo}), 201


@cidadao_bp.route("/minhas-ocorrencias", methods=["GET"])
@jwt_required()
def minhas_ocorrencias():
    """Retorna apenas ocorrências do cidadão autenticado para o mapa."""
    usuario = db.session.get(Usuario, get_jwt_identity())
    if not usuario:
        return jsonify({"erro": "Usuário não encontrado."}), 401
    return jsonify(listar_ocorrencias_cidadao(usuario.id)), 200


@cidadao_bp.route("/meu-historico", methods=["GET"])
@jwt_required()
def meu_historico():
    """Histórico protegido contra IDOR: deriva o titular exclusivamente do JWT."""
    usuario = db.session.get(Usuario, get_jwt_identity())
    if not usuario:
        return jsonify({"erro": "Usuário não encontrado."}), 401
    return jsonify(listar_historico_cidadao(usuario.id)), 200
