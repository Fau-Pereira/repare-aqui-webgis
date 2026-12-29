from datetime import datetime, timezone
import logging
import time
import uuid

from flask import current_app
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from app.models import (
    ApoioOcorrencia,
    AuditoriaTriagemIA,
    CategoriaOcorrencia,
    HistoricoStatus,
    Ocorrencia,
    Secretaria,
    Usuario,
    db,
)
from app.schemas import RegistrarOcorrenciaSchema
from app.services.ai_svc import analisar_ocorrencia_agente
from app.services.email_svc import enviar_email_confirmacao
from app.services.geo_svc import (
    aplicar_filtro_bbox,
    buscar_ocorrencias_proximas,
    identificar_territorio,
    sincronizar_geom_ocorrencia_postgis,
    validar_ponto_em_salvador,
)

logger = logging.getLogger(__name__)


class ErroDominio(ValueError):
    """Exceção de regra de negócio/validação territorial (mapeada para HTTP 422)."""


def _resolver_nome_secretaria(occ: Ocorrencia) -> str:
    if occ.secretaria:
        return occ.secretaria.sigla
    return occ.secretaria_sugerida or "Triagem Manual"


def serializar_ocorrencia_publica(occ: Ocorrencia) -> dict:
    """Serialização anonimizada para mapa público (sem usuario_id nem PII)."""
    return {
        "id": occ.id,
        "protocolo": occ.protocolo,
        "tipo": occ.tipo,
        "descricao": occ.descricao,
        "latitude": occ.latitude,
        "longitude": occ.longitude,
        "status": occ.status,
        "bairro": occ.bairro.nome if occ.bairro else None,
        "prefeitura_bairro": occ.prefeitura_bairro.nome if occ.prefeitura_bairro else None,
        "total_apoios": len(occ.apoios) if occ.apoios is not None else 0,
        "tem_foto": bool(occ.foto_caminho),
        "data_criacao": occ.data_criacao.isoformat() if occ.data_criacao else None,
    }


def serializar_ocorrencia_corporativa(occ: Ocorrencia) -> dict:
    ultima_auditoria = occ.auditorias_ia[0] if occ.auditorias_ia else None
    return {
        "id": occ.id,
        "protocolo": occ.protocolo,
        "tipo": occ.tipo,
        "descricao": occ.descricao,
        "status": occ.status,
        "urgencia": occ.urgencia or "Não avaliada",
        "urgencia_ia": occ.urgencia_ia or occ.urgencia or "Não avaliada",
        "secretaria_sugerida": occ.secretaria_sugerida or "Triagem Manual",
        "secretaria_atribuida": _resolver_nome_secretaria(occ),
        "secretaria_id": occ.secretaria_id,
        "revisado_manual": occ.revisado_em is not None,
        "requer_revisao_humana": ultima_auditoria.requer_revisao_humana if ultima_auditoria else False,
        "confianca_ia": ultima_auditoria.confianca if ultima_auditoria else None,
        "origem_triagem": ultima_auditoria.origem_triagem if ultima_auditoria else None,
        "bairro": occ.bairro.nome if occ.bairro else None,
        "prefeitura_bairro": occ.prefeitura_bairro.nome if occ.prefeitura_bairro else None,
        "total_apoios": len(occ.apoios) if occ.apoios is not None else 0,
        "tem_foto": bool(occ.foto_caminho),
        "latitude": occ.latitude,
        "longitude": occ.longitude,
        "data_criacao": occ.data_criacao.isoformat() if occ.data_criacao else None,
        "data_criacao_formatada": occ.data_criacao.strftime("%d/%m/%Y %H:%M") if occ.data_criacao else "N/A",
        "atualizado_em": occ.atualizado_em.isoformat() if occ.atualizado_em else None,
        "resolvido_em": occ.resolvido_em.isoformat() if occ.resolvido_em else None,
    }


def criar_ocorrencia(usuario: Usuario, dados: RegistrarOcorrenciaSchema) -> tuple[Ocorrencia, list[dict]]:
    if current_app.config.get("ENFORCE_SALVADOR_BOUNDS", True):
        dentro, erro_geo = validar_ponto_em_salvador(dados.latitude, dados.longitude)
        if not dentro:
            raise ErroDominio(erro_geo)

    territorio = identificar_territorio(dados.latitude, dados.longitude)
    possiveis_duplicatas = buscar_ocorrencias_proximas(
        dados.latitude,
        dados.longitude,
        tipo=dados.tipo,
        raio_metros=50.0,
        dias=7,
    )

    timestamp_atual = int(time.time())
    protocolo_gerado = f"REP-{timestamp_atual}-{str(uuid.uuid4())[:4].upper()}"

    resultado_ia = analisar_ocorrencia_agente(dados.tipo, dados.descricao)
    sigla_sugerida = resultado_ia.get("secretaria", "Triagem Manual")
    urgencia_ia = resultado_ia.get("urgencia", "Não avaliada")

    categoria = CategoriaOcorrencia.query.filter_by(nome=dados.tipo).first()
    secretaria = Secretaria.query.filter_by(sigla=sigla_sugerida).first()
    if not secretaria and categoria and categoria.secretaria_padrao_id:
        secretaria = db.session.get(Secretaria, categoria.secretaria_padrao_id)

    agora = datetime.now(timezone.utc)
    nova_ocorrencia = Ocorrencia(
        protocolo=protocolo_gerado,
        usuario_id=usuario.id,
        secretaria_id=secretaria.id if secretaria else None,
        categoria_id=categoria.id if categoria else None,
        bairro_id=territorio["bairro_id"],
        prefeitura_bairro_id=territorio["prefeitura_bairro_id"],
        tipo=dados.tipo,
        descricao=dados.descricao,
        latitude=dados.latitude,
        longitude=dados.longitude,
        status="Aberto",
        data_criacao=agora,
        atualizado_em=agora,
        urgencia=urgencia_ia,
        urgencia_ia=urgencia_ia,
        secretaria_sugerida=sigla_sugerida,
    )

    db.session.add(nova_ocorrencia)
    db.session.flush()

    sincronizar_geom_ocorrencia_postgis(nova_ocorrencia)

    db.session.add(
        HistoricoStatus(
            ocorrencia_id=nova_ocorrencia.id,
            status_anterior=None,
            novo_status="Aberto",
            alterado_por_usuario_id=usuario.id,
            data_alteracao=agora,
            observacao="Solicitação registrada pelo cidadão.",
        )
    )

    db.session.add(
        AuditoriaTriagemIA(
            ocorrencia_id=nova_ocorrencia.id,
            prompt_version=resultado_ia.get("prompt_version", "v2.0.0"),
            model_name=resultado_ia.get("model_name", "desconhecido"),
            origem_triagem=resultado_ia.get("origem_triagem", "fallback_regras"),
            urgencia_ia=urgencia_ia,
            secretaria_ia=sigla_sugerida,
            confianca=float(resultado_ia.get("confianca", 0.0) or 0.0),
            justificativa=resultado_ia.get("justificativa"),
            requer_revisao_humana=bool(resultado_ia.get("requer_revisao_humana", False)),
            latencia_ms=int(resultado_ia.get("latencia_ms", 0) or 0),
            tokens_entrada=resultado_ia.get("tokens_entrada"),
            tokens_saida=resultado_ia.get("tokens_saida"),
            erro_detalhe=resultado_ia.get("erro_detalhe"),
            criado_em=agora,
        )
    )

    db.session.commit()

    try:
        enviar_email_confirmacao(
            destinatario=usuario.email,
            protocolo=protocolo_gerado,
            tipo=dados.tipo,
            descricao=dados.descricao,
        )
    except Exception:
        logger.exception("Falha ao enviar confirmação por e-mail para protocolo %s", protocolo_gerado)

    return nova_ocorrencia, possiveis_duplicatas


def listar_ocorrencias_publicas(page: int = 1, per_page: int = 100, bbox: str | None = None) -> list[dict]:
    page = max(1, page)
    per_page = max(1, min(per_page, 500))
    query = Ocorrencia.query.options(
        joinedload(Ocorrencia.bairro),
        joinedload(Ocorrencia.prefeitura_bairro),
        joinedload(Ocorrencia.apoios),
    )
    query = aplicar_filtro_bbox(query, bbox)
    ocorrencias = (
        query.order_by(Ocorrencia.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )
    return [serializar_ocorrencia_publica(occ) for occ in ocorrencias]


def listar_ocorrencias_cidadao(usuario_id: str) -> list[dict]:
    ocorrencias = (
        Ocorrencia.query.options(
            joinedload(Ocorrencia.secretaria),
            joinedload(Ocorrencia.bairro),
            joinedload(Ocorrencia.prefeitura_bairro),
            joinedload(Ocorrencia.apoios),
        )
        .filter_by(usuario_id=usuario_id)
        .order_by(Ocorrencia.id.desc())
        .all()
    )
    return [serializar_ocorrencia_publica(occ) for occ in ocorrencias]


def listar_historico_cidadao(usuario_id: str) -> list[dict]:
    ocorrencias = (
        Ocorrencia.query.options(
            joinedload(Ocorrencia.secretaria),
            joinedload(Ocorrencia.bairro),
            joinedload(Ocorrencia.prefeitura_bairro),
        )
        .filter_by(usuario_id=usuario_id)
        .order_by(Ocorrencia.id.desc())
        .all()
    )
    return [
        {
            "id": occ.id,
            "protocolo": occ.protocolo,
            "tipo": occ.tipo,
            "descricao": occ.descricao,
            "status": occ.status,
            "bairro": occ.bairro.nome if occ.bairro else None,
            "prefeitura_bairro": occ.prefeitura_bairro.nome if occ.prefeitura_bairro else None,
            "secretaria_responsavel": occ.secretaria.nome if occ.secretaria else (occ.secretaria_sugerida or "Aguardando triagem"),
            "data_solicitacao": occ.data_criacao.strftime("%d/%m/%Y às %H:%M") if occ.data_criacao else "N/A",
            "data_criacao": occ.data_criacao.isoformat() if occ.data_criacao else None,
            "resolvido_em": occ.resolvido_em.isoformat() if occ.resolvido_em else None,
        }
        for occ in ocorrencias
    ]


def _aplicar_escopo_rbac(query, gestor: Usuario | None):
    if not gestor:
        return query
    if gestor.tipo_perfil == "operador_secretaria" and gestor.secretaria_id:
        return query.filter(Ocorrencia.secretaria_id == gestor.secretaria_id)
    if gestor.tipo_perfil == "gestor_regional" and gestor.prefeitura_bairro_id:
        return query.filter(Ocorrencia.prefeitura_bairro_id == gestor.prefeitura_bairro_id)
    return query


def _verificar_acesso_ocorrencia(ocorrencia: Ocorrencia, gestor: Usuario | None) -> bool:
    if not gestor:
        return False
    if gestor.tipo_perfil in ("corporativo", "admin_central"):
        return True
    if gestor.tipo_perfil == "operador_secretaria":
        return bool(gestor.secretaria_id and ocorrencia.secretaria_id == gestor.secretaria_id)
    if gestor.tipo_perfil == "gestor_regional":
        return bool(gestor.prefeitura_bairro_id and ocorrencia.prefeitura_bairro_id == gestor.prefeitura_bairro_id)
    return False


def calcular_resumo_operacional(gestor: Usuario | None = None) -> dict:
    base_q = _aplicar_escopo_rbac(db.session.query(Ocorrencia), gestor)
    contagens = dict(
        base_q.with_entities(Ocorrencia.status, func.count(Ocorrencia.id))
        .group_by(Ocorrencia.status)
        .all()
    )
    abertos = int(contagens.get("Aberto", 0))
    em_andamento = int(contagens.get("Em Andamento", 0))
    resolvidos = int(contagens.get("Resolvido", 0))
    total = sum(int(v) for v in contagens.values())
    taxa_resolucao = round((resolvidos / total) * 100, 1) if total > 0 else 0.0

    resolvidas = (
        base_q.with_entities(Ocorrencia.data_criacao, Ocorrencia.resolvido_em)
        .filter(Ocorrencia.resolvido_em.isnot(None))
        .all()
    )
    duracoes_horas = []
    for inicio, fim in resolvidas:
        if inicio and fim:
            if inicio.tzinfo is None:
                inicio = inicio.replace(tzinfo=timezone.utc)
            if fim.tzinfo is None:
                fim = fim.replace(tzinfo=timezone.utc)
            delta = (fim - inicio).total_seconds() / 3600.0
            if delta >= 0:
                duracoes_horas.append(delta)

    mttr_horas = round(sum(duracoes_horas) / len(duracoes_horas), 2) if duracoes_horas else None

    # Taxa de concordância da IA (sobre ocorrências revisadas por humanos)
    revisadas = (
        base_q.options(joinedload(Ocorrencia.secretaria))
        .filter(Ocorrencia.revisado_em.isnot(None))
        .all()
    )
    if revisadas:
        concordancias = sum(
            1
            for occ in revisadas
            if (occ.urgencia_ia == occ.urgencia)
            and (occ.secretaria and occ.secretaria.sigla == occ.secretaria_sugerida)
        )
        taxa_concordancia_ia = round((concordancias / len(revisadas)) * 100, 1)
    else:
        taxa_concordancia_ia = None

    return {
        "total": total,
        "abertos": abertos,
        "em_andamento": em_andamento,
        "resolvidos": resolvidos,
        "taxa_resolucao_pct": taxa_resolucao,
        "tempo_medio_resolucao_horas": mttr_horas,
        "taxa_concordancia_ia_pct": taxa_concordancia_ia,
    }


def listar_ocorrencias_corporativo(
    gestor: Usuario | None = None,
    page: int = 1,
    per_page: int = 20,
    status: str | None = None,
    busca: str | None = None,
    urgencia: str | None = None,
    secretaria: str | None = None,
    prefeitura_bairro_id: int | None = None,
    bbox: str | None = None,
) -> dict:
    page = max(1, page)
    per_page = max(1, min(per_page, 100))

    query = Ocorrencia.query.options(
        joinedload(Ocorrencia.secretaria),
        joinedload(Ocorrencia.bairro),
        joinedload(Ocorrencia.prefeitura_bairro),
        joinedload(Ocorrencia.auditorias_ia),
        joinedload(Ocorrencia.apoios),
    )
    query = _aplicar_escopo_rbac(query, gestor)
    query = aplicar_filtro_bbox(query, bbox)

    if status and status != "Todos":
        query = query.filter(Ocorrencia.status == status)
    if urgencia and urgencia != "Todas":
        query = query.filter(Ocorrencia.urgencia == urgencia)
    if secretaria and secretaria != "Todas":
        query = query.filter(Ocorrencia.secretaria_sugerida == secretaria)
    if prefeitura_bairro_id:
        query = query.filter(Ocorrencia.prefeitura_bairro_id == prefeitura_bairro_id)
    if busca:
        termo = f"%{busca.strip()}%"
        query = query.filter(
            or_(
                Ocorrencia.protocolo.ilike(termo),
                Ocorrencia.tipo.ilike(termo),
                Ocorrencia.descricao.ilike(termo),
                Ocorrencia.secretaria_sugerida.ilike(termo),
            )
        )

    total_filtrado = query.count()
    itens = (
        query.order_by(Ocorrencia.data_criacao.desc(), Ocorrencia.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    total_paginas = max(1, (total_filtrado + per_page - 1) // per_page)

    return {
        "items": [serializar_ocorrencia_corporativa(occ) for occ in itens],
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": total_filtrado,
            "total_pages": total_paginas,
        },
        "resumo": calcular_resumo_operacional(gestor),
    }


def atualizar_status_ocorrencia(
    ocorrencia_id: int,
    novo_status: str,
    gestor: Usuario,
    observacao: str | None = None,
) -> tuple[Ocorrencia | None, str | None]:
    ocorrencia = db.session.get(Ocorrencia, ocorrencia_id)
    if not ocorrencia:
        return None, "not_found"
    if not _verificar_acesso_ocorrencia(ocorrencia, gestor):
        return None, "forbidden"

    agora = datetime.now(timezone.utc)
    status_anterior = ocorrencia.status
    ocorrencia.status = novo_status
    ocorrencia.atualizado_em = agora
    ocorrencia.resolvido_em = agora if novo_status == "Resolvido" else None

    db.session.add(
        HistoricoStatus(
            ocorrencia_id=ocorrencia.id,
            status_anterior=status_anterior,
            novo_status=novo_status,
            alterado_por_usuario_id=gestor.id,
            data_alteracao=agora,
            observacao=observacao,
        )
    )
    db.session.commit()
    return ocorrencia, None


def revisar_triagem_ocorrencia(
    ocorrencia_id: int,
    urgencia_final: str,
    secretaria_sigla: str,
    gestor: Usuario,
    observacao: str | None = None,
) -> tuple[Ocorrencia | None, str | None]:
    """Revisão Humana (HITL): confirma ou corrige classificação da IA preservando urgencia_ia/secretaria_sugerida."""
    ocorrencia = db.session.get(Ocorrencia, ocorrencia_id)
    if not ocorrencia:
        return None, "not_found"
    if not _verificar_acesso_ocorrencia(ocorrencia, gestor):
        return None, "forbidden"

    secretaria = Secretaria.query.filter_by(sigla=secretaria_sigla).first()
    if not secretaria:
        return None, "invalid_secretaria"

    agora = datetime.now(timezone.utc)
    ocorrencia.urgencia = urgencia_final
    ocorrencia.secretaria_id = secretaria.id
    ocorrencia.revisado_por_usuario_id = gestor.id
    ocorrencia.revisado_em = agora
    ocorrencia.atualizado_em = agora

    db.session.add(
        HistoricoStatus(
            ocorrencia_id=ocorrencia.id,
            status_anterior=ocorrencia.status,
            novo_status=ocorrencia.status,
            alterado_por_usuario_id=gestor.id,
            data_alteracao=agora,
            observacao=observacao or f"Revisão HITL: urgência={urgencia_final}, secretaria={secretaria.sigla}",
        )
    )
    db.session.commit()
    return ocorrencia, None


def apoiar_ocorrencia(ocorrencia_id: int, usuario_id: str) -> tuple[int | None, bool]:
    """Permite que outro cidadão confirme/apoie uma ocorrência existente (evita duplicatas)."""
    ocorrencia = db.session.get(Ocorrencia, ocorrencia_id)
    if not ocorrencia:
        return None, False

    apoio = ApoioOcorrencia(ocorrencia_id=ocorrencia_id, usuario_id=usuario_id)
    db.session.add(apoio)
    try:
        db.session.commit()
        ja_apoiava = False
    except IntegrityError:
        db.session.rollback()
        ja_apoiava = True

    total = ApoioOcorrencia.query.filter_by(ocorrencia_id=ocorrencia_id).count()
    return total, ja_apoiava


def obter_historico_status(ocorrencia_id: int) -> list[dict] | None:
    ocorrencia = db.session.get(Ocorrencia, ocorrencia_id)
    if not ocorrencia:
        return None

    eventos = (
        HistoricoStatus.query.options(joinedload(HistoricoStatus.alterado_por))
        .filter_by(ocorrencia_id=ocorrencia_id)
        .order_by(HistoricoStatus.id.asc())
        .all()
    )
    return [
        {
            "id": ev.id,
            "status_anterior": ev.status_anterior,
            "novo_status": ev.novo_status,
            "alterado_por": ev.alterado_por.nome_completo if ev.alterado_por else None,
            "data_alteracao": ev.data_alteracao.isoformat() if ev.data_alteracao else None,
            "observacao": ev.observacao,
        }
        for ev in eventos
    ]


def obter_auditoria_ia(ocorrencia_id: int) -> list[dict] | None:
    ocorrencia = db.session.get(Ocorrencia, ocorrencia_id)
    if not ocorrencia:
        return None

    registros = (
        AuditoriaTriagemIA.query.filter_by(ocorrencia_id=ocorrencia_id)
        .order_by(AuditoriaTriagemIA.id.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "prompt_version": r.prompt_version,
            "model_name": r.model_name,
            "origem_triagem": r.origem_triagem,
            "urgencia_ia": r.urgencia_ia,
            "secretaria_ia": r.secretaria_ia,
            "confianca": r.confianca,
            "justificativa": r.justificativa,
            "requer_revisao_humana": r.requer_revisao_humana,
            "latencia_ms": r.latencia_ms,
            "tokens_entrada": r.tokens_entrada,
            "tokens_saida": r.tokens_saida,
            "criado_em": r.criado_em.isoformat() if r.criado_em else None,
        }
        for r in registros
    ]
