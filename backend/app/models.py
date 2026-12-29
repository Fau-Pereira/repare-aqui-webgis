from datetime import datetime, timezone
import uuid
from . import db


class UnidadeTerritorial(db.Model):
    __tablename__ = "unidades_territoriais"

    id = db.Column(db.Integer, primary_key=True)
    tipo = db.Column(db.String(30), nullable=False, index=True)  # 'municipio', 'prefeitura_bairro', 'bairro'
    nome = db.Column(db.String(120), nullable=False, index=True)
    codigo_ibge = db.Column(db.String(30), nullable=True, index=True)
    unidade_pai_id = db.Column(db.Integer, db.ForeignKey("unidades_territoriais.id"), nullable=True, index=True)
    geojson_geom = db.Column(db.Text, nullable=False)  # GeoJSON Polygon/MultiPolygon (SRID 4326)

    unidade_pai = db.relationship("UnidadeTerritorial", remote_side=[id], lazy="select")


class Usuario(db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    cpf = db.Column(db.String(11), unique=True, nullable=True)
    nome_completo = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    senha_hash = db.Column(db.String(255), nullable=True)
    # Perfis: 'cidadao', 'corporativo', 'admin_central', 'operador_secretaria', 'gestor_regional'
    tipo_perfil = db.Column(db.String(30), nullable=False, default="cidadao")
    secretaria_id = db.Column(db.Integer, db.ForeignKey("secretarias.id"), nullable=True, index=True)
    prefeitura_bairro_id = db.Column(db.Integer, db.ForeignKey("unidades_territoriais.id"), nullable=True, index=True)

    ocorrencias = db.relationship(
        "Ocorrencia",
        back_populates="usuario",
        foreign_keys="Ocorrencia.usuario_id",
        lazy="select",
    )
    secretaria = db.relationship("Secretaria", lazy="select")
    prefeitura_bairro = db.relationship("UnidadeTerritorial", lazy="select")


class Secretaria(db.Model):
    __tablename__ = "secretarias"

    id = db.Column(db.Integer, primary_key=True)
    sigla = db.Column(db.String(30), unique=True, nullable=False, index=True)
    nome = db.Column(db.String(150), nullable=False)
    email_contato = db.Column(db.String(150), nullable=True)

    ocorrencias = db.relationship("Ocorrencia", back_populates="secretaria", lazy="select")


class CategoriaOcorrencia(db.Model):
    __tablename__ = "categorias_ocorrencia"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), unique=True, nullable=False, index=True)
    ativa = db.Column(db.Boolean, nullable=False, default=True)
    secretaria_padrao_id = db.Column(db.Integer, db.ForeignKey("secretarias.id"), nullable=True)

    secretaria_padrao = db.relationship("Secretaria", lazy="select")


class Ocorrencia(db.Model):
    __tablename__ = "ocorrencias"

    id = db.Column(db.Integer, primary_key=True)
    protocolo = db.Column(db.String(50), unique=True, nullable=False, index=True)
    usuario_id = db.Column(db.String(36), db.ForeignKey("usuarios.id"), nullable=False, index=True)
    secretaria_id = db.Column(db.Integer, db.ForeignKey("secretarias.id"), nullable=True, index=True)
    categoria_id = db.Column(db.Integer, db.ForeignKey("categorias_ocorrencia.id"), nullable=True, index=True)
    bairro_id = db.Column(db.Integer, db.ForeignKey("unidades_territoriais.id"), nullable=True, index=True)
    prefeitura_bairro_id = db.Column(db.Integer, db.ForeignKey("unidades_territoriais.id"), nullable=True, index=True)
    tipo = db.Column(db.String(100), nullable=False, index=True)
    descricao = db.Column(db.Text, nullable=True)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    endereco_aproximado = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(30), nullable=False, default="Aberto", index=True)
    data_criacao = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    atualizado_em = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    resolvido_em = db.Column(db.DateTime(timezone=True), nullable=True)

    # Triagem IA (imutável) vs decisão final (Human-in-the-Loop)
    urgencia = db.Column(db.String(50), default="Pendente")
    urgencia_ia = db.Column(db.String(50), nullable=True)
    secretaria_sugerida = db.Column(db.String(100), nullable=True)
    revisado_por_usuario_id = db.Column(db.String(36), db.ForeignKey("usuarios.id"), nullable=True)
    revisado_em = db.Column(db.DateTime(timezone=True), nullable=True)

    # Evidência fotográfica (sem EXIF)
    foto_caminho = db.Column(db.String(255), nullable=True)

    usuario = db.relationship("Usuario", back_populates="ocorrencias", foreign_keys=[usuario_id], lazy="select")
    revisado_por = db.relationship("Usuario", foreign_keys=[revisado_por_usuario_id], lazy="select")
    secretaria = db.relationship("Secretaria", back_populates="ocorrencias", lazy="select")
    categoria = db.relationship("CategoriaOcorrencia", lazy="select")
    bairro = db.relationship("UnidadeTerritorial", foreign_keys=[bairro_id], lazy="select")
    prefeitura_bairro = db.relationship("UnidadeTerritorial", foreign_keys=[prefeitura_bairro_id], lazy="select")
    historico_status = db.relationship(
        "HistoricoStatus",
        back_populates="ocorrencia",
        order_by="HistoricoStatus.id.asc()",
        cascade="all, delete-orphan",
        lazy="select",
    )
    auditorias_ia = db.relationship(
        "AuditoriaTriagemIA",
        back_populates="ocorrencia",
        order_by="AuditoriaTriagemIA.id.desc()",
        cascade="all, delete-orphan",
        lazy="select",
    )
    apoios = db.relationship(
        "ApoioOcorrencia",
        back_populates="ocorrencia",
        cascade="all, delete-orphan",
        lazy="select",
    )


class HistoricoStatus(db.Model):
    __tablename__ = "historico_status"

    id = db.Column(db.Integer, primary_key=True)
    ocorrencia_id = db.Column(db.Integer, db.ForeignKey("ocorrencias.id"), nullable=False, index=True)
    status_anterior = db.Column(db.String(30), nullable=True)
    novo_status = db.Column(db.String(30), nullable=False)
    alterado_por_usuario_id = db.Column(db.String(36), db.ForeignKey("usuarios.id"), nullable=True, index=True)
    data_alteracao = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    observacao = db.Column(db.Text, nullable=True)

    ocorrencia = db.relationship("Ocorrencia", back_populates="historico_status")
    alterado_por = db.relationship("Usuario", lazy="select")


class AuditoriaTriagemIA(db.Model):
    __tablename__ = "auditoria_triagem_ia"

    id = db.Column(db.Integer, primary_key=True)
    ocorrencia_id = db.Column(db.Integer, db.ForeignKey("ocorrencias.id"), nullable=False, index=True)
    prompt_version = db.Column(db.String(30), nullable=False)
    model_name = db.Column(db.String(80), nullable=False)
    origem_triagem = db.Column(db.String(30), nullable=False)  # 'llm' ou 'fallback_regras'
    urgencia_ia = db.Column(db.String(50), nullable=False)
    secretaria_ia = db.Column(db.String(100), nullable=False)
    confianca = db.Column(db.Float, nullable=False, default=0.0)
    justificativa = db.Column(db.Text, nullable=True)
    requer_revisao_humana = db.Column(db.Boolean, nullable=False, default=False)
    latencia_ms = db.Column(db.Integer, nullable=False, default=0)
    tokens_entrada = db.Column(db.Integer, nullable=True)
    tokens_saida = db.Column(db.Integer, nullable=True)
    erro_detalhe = db.Column(db.Text, nullable=True)
    criado_em = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    ocorrencia = db.relationship("Ocorrencia", back_populates="auditorias_ia")


class ApoioOcorrencia(db.Model):
    __tablename__ = "apoios_ocorrencia"
    __table_args__ = (
        db.UniqueConstraint("ocorrencia_id", "usuario_id", name="uq_apoio_ocorrencia_usuario"),
    )

    id = db.Column(db.Integer, primary_key=True)
    ocorrencia_id = db.Column(db.Integer, db.ForeignKey("ocorrencias.id"), nullable=False, index=True)
    usuario_id = db.Column(db.String(36), db.ForeignKey("usuarios.id"), nullable=False, index=True)
    criado_em = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    ocorrencia = db.relationship("Ocorrencia", back_populates="apoios")
    usuario = db.relationship("Usuario", lazy="select")


class TokenAcesso(db.Model):
    __tablename__ = "tokens_acesso"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), nullable=False, index=True)
    codigo = db.Column(db.String(255), nullable=False)
    tentativas = db.Column(db.Integer, nullable=False, default=0)
    data_expiracao = db.Column(db.DateTime(timezone=True), nullable=False)


class MunicipioConfig(db.Model):
    __tablename__ = "municipio_config"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(80), unique=True, nullable=False, index=True)
    nome = db.Column(db.String(120), nullable=False)
    uf = db.Column(db.String(2), nullable=False)
    codigo_ibge = db.Column(db.String(20), nullable=True)
    subtitulo = db.Column(db.String(160), nullable=False, default="Ouvindo Nosso Bairro")
    centro_lat = db.Column(db.Float, nullable=False)
    centro_lng = db.Column(db.Float, nullable=False)
    zoom_inicial = db.Column(db.Integer, nullable=False, default=13)
    canais_atendimento_json = db.Column(db.Text, nullable=True)
    ativo = db.Column(db.Boolean, nullable=False, default=True)


class IntegracaoWebhook(db.Model):
    __tablename__ = "integracoes_webhook"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    evento = db.Column(db.String(60), nullable=False, index=True)  # 'ocorrencia.criada', 'ocorrencia.status_atualizado'
    url_destino = db.Column(db.String(300), nullable=False)
    ativo = db.Column(db.Boolean, nullable=False, default=True)
    criado_em = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
