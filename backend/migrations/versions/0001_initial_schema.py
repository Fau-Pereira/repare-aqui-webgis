"""Schema inicial consolidado (P1: catalogos, rastreabilidade e indices)

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-29
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "usuarios",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("cpf", sa.String(length=11), nullable=True),
        sa.Column("nome_completo", sa.String(length=150), nullable=False),
        sa.Column("email", sa.String(length=150), nullable=False),
        sa.Column("senha_hash", sa.String(length=255), nullable=True),
        sa.Column("tipo_perfil", sa.String(length=20), nullable=False, server_default="cidadao"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cpf"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_usuarios_email", "usuarios", ["email"], unique=True)

    op.create_table(
        "secretarias",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("sigla", sa.String(length=30), nullable=False),
        sa.Column("nome", sa.String(length=150), nullable=False),
        sa.Column("email_contato", sa.String(length=150), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("sigla"),
    )
    op.create_index("ix_secretarias_sigla", "secretarias", ["sigla"], unique=True)

    op.create_table(
        "categorias_ocorrencia",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=100), nullable=False),
        sa.Column("ativa", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("secretaria_padrao_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["secretaria_padrao_id"], ["secretarias.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("nome"),
    )
    op.create_index("ix_categorias_ocorrencia_nome", "categorias_ocorrencia", ["nome"], unique=True)

    op.create_table(
        "ocorrencias",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("protocolo", sa.String(length=50), nullable=False),
        sa.Column("usuario_id", sa.String(length=36), nullable=False),
        sa.Column("secretaria_id", sa.Integer(), nullable=True),
        sa.Column("categoria_id", sa.Integer(), nullable=True),
        sa.Column("tipo", sa.String(length=100), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("endereco_aproximado", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="Aberto"),
        sa.Column("data_criacao", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolvido_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("urgencia", sa.String(length=50), nullable=True, server_default="Pendente"),
        sa.Column("secretaria_sugerida", sa.String(length=100), nullable=True),
        sa.ForeignKeyConstraint(["categoria_id"], ["categorias_ocorrencia.id"]),
        sa.ForeignKeyConstraint(["secretaria_id"], ["secretarias.id"]),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("protocolo"),
    )
    op.create_index("ix_ocorrencias_protocolo", "ocorrencias", ["protocolo"], unique=True)
    op.create_index("ix_ocorrencias_usuario_id", "ocorrencias", ["usuario_id"])
    op.create_index("ix_ocorrencias_secretaria_id", "ocorrencias", ["secretaria_id"])
    op.create_index("ix_ocorrencias_categoria_id", "ocorrencias", ["categoria_id"])
    op.create_index("ix_ocorrencias_tipo", "ocorrencias", ["tipo"])
    op.create_index("ix_ocorrencias_status", "ocorrencias", ["status"])
    op.create_index("ix_ocorrencias_data_criacao", "ocorrencias", ["data_criacao"])

    op.create_table(
        "historico_status",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ocorrencia_id", sa.Integer(), nullable=False),
        sa.Column("status_anterior", sa.String(length=30), nullable=True),
        sa.Column("novo_status", sa.String(length=30), nullable=False),
        sa.Column("alterado_por_usuario_id", sa.String(length=36), nullable=True),
        sa.Column("data_alteracao", sa.DateTime(timezone=True), nullable=False),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["alterado_por_usuario_id"], ["usuarios.id"]),
        sa.ForeignKeyConstraint(["ocorrencia_id"], ["ocorrencias.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_historico_status_ocorrencia_id", "historico_status", ["ocorrencia_id"])
    op.create_index("ix_historico_status_alterado_por", "historico_status", ["alterado_por_usuario_id"])

    op.create_table(
        "tokens_acesso",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=150), nullable=False),
        sa.Column("codigo", sa.String(length=255), nullable=False),
        sa.Column("tentativas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("data_expiracao", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_tokens_acesso_email", "tokens_acesso", ["email"])


def downgrade() -> None:
    op.drop_table("tokens_acesso")
    op.drop_table("historico_status")
    op.drop_table("ocorrencias")
    op.drop_table("categorias_ocorrencia")
    op.drop_table("secretarias")
    op.drop_table("usuarios")
