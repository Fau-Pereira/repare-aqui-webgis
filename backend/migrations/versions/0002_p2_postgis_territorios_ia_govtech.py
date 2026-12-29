"""P2: PostGIS (geom + GiST), unidades territoriais, auditoria IA, HITL, RBAC e apoios

Revision ID: 0002_p2_postgis_territorios_ia_govtech
Revises: 0001_initial_schema
Create Date: 2026-12-29
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_p2_postgis_territorios_ia_govtech"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    is_postgres = bind.dialect.name == "postgresql"

    if is_postgres:
        op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.create_table(
        "unidades_territoriais",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tipo", sa.String(length=30), nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("codigo_ibge", sa.String(length=30), nullable=True),
        sa.Column("unidade_pai_id", sa.Integer(), nullable=True),
        sa.Column("geojson_geom", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["unidade_pai_id"], ["unidades_territoriais.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_unidades_territoriais_tipo", "unidades_territoriais", ["tipo"])
    op.create_index("ix_unidades_territoriais_nome", "unidades_territoriais", ["nome"])
    op.create_index("ix_unidades_territoriais_codigo_ibge", "unidades_territoriais", ["codigo_ibge"])
    op.create_index("ix_unidades_territoriais_pai", "unidades_territoriais", ["unidade_pai_id"])

    with op.batch_alter_table("usuarios") as batch_op:
        batch_op.add_column(sa.Column("secretaria_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("prefeitura_bairro_id", sa.Integer(), nullable=True))

    with op.batch_alter_table("ocorrencias") as batch_op:
        batch_op.add_column(sa.Column("bairro_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("prefeitura_bairro_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("urgencia_ia", sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column("revisado_por_usuario_id", sa.String(length=36), nullable=True))
        batch_op.add_column(sa.Column("revisado_em", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("foto_caminho", sa.String(length=255), nullable=True))

    op.create_index("ix_ocorrencias_bairro_id", "ocorrencias", ["bairro_id"])
    op.create_index("ix_ocorrencias_prefeitura_bairro_id", "ocorrencias", ["prefeitura_bairro_id"])

    op.create_table(
        "auditoria_triagem_ia",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ocorrencia_id", sa.Integer(), nullable=False),
        sa.Column("prompt_version", sa.String(length=30), nullable=False),
        sa.Column("model_name", sa.String(length=80), nullable=False),
        sa.Column("origem_triagem", sa.String(length=30), nullable=False),
        sa.Column("urgencia_ia", sa.String(length=50), nullable=False),
        sa.Column("secretaria_ia", sa.String(length=100), nullable=False),
        sa.Column("confianca", sa.Float(), nullable=False, server_default="0"),
        sa.Column("justificativa", sa.Text(), nullable=True),
        sa.Column("requer_revisao_humana", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("latencia_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("tokens_entrada", sa.Integer(), nullable=True),
        sa.Column("tokens_saida", sa.Integer(), nullable=True),
        sa.Column("erro_detalhe", sa.Text(), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["ocorrencia_id"], ["ocorrencias.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_auditoria_triagem_ia_ocorrencia_id", "auditoria_triagem_ia", ["ocorrencia_id"])

    op.create_table(
        "apoios_ocorrencia",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ocorrencia_id", sa.Integer(), nullable=False),
        sa.Column("usuario_id", sa.String(length=36), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["ocorrencia_id"], ["ocorrencias.id"]),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ocorrencia_id", "usuario_id", name="uq_apoio_ocorrencia_usuario"),
    )
    op.create_index("ix_apoios_ocorrencia_ocorrencia_id", "apoios_ocorrencia", ["ocorrencia_id"])
    op.create_index("ix_apoios_ocorrencia_usuario_id", "apoios_ocorrencia", ["usuario_id"])

    # Colunas geométricas nativas PostGIS (SRID 4326) + índices espaciais GiST
    if is_postgres:
        op.execute("ALTER TABLE unidades_territoriais ADD COLUMN IF NOT EXISTS geom geometry(MultiPolygon, 4326)")
        op.execute("CREATE INDEX IF NOT EXISTS idx_unidades_territoriais_geom ON unidades_territoriais USING GIST (geom)")
        op.execute("ALTER TABLE ocorrencias ADD COLUMN IF NOT EXISTS geom geometry(Point, 4326)")
        op.execute(
            "UPDATE ocorrencias SET geom = ST_SetSRID(ST_MakePoint(longitude, latitude), 4326) "
            "WHERE geom IS NULL AND longitude IS NOT NULL AND latitude IS NOT NULL"
        )
        op.execute("CREATE INDEX IF NOT EXISTS idx_ocorrencias_geom ON ocorrencias USING GIST (geom)")


def downgrade() -> None:
    op.drop_table("apoios_ocorrencia")
    op.drop_table("auditoria_triagem_ia")

    with op.batch_alter_table("ocorrencias") as batch_op:
        batch_op.drop_column("foto_caminho")
        batch_op.drop_column("revisado_em")
        batch_op.drop_column("revisado_por_usuario_id")
        batch_op.drop_column("urgencia_ia")
        batch_op.drop_column("prefeitura_bairro_id")
        batch_op.drop_column("bairro_id")

    with op.batch_alter_table("usuarios") as batch_op:
        batch_op.drop_column("prefeitura_bairro_id")
        batch_op.drop_column("secretaria_id")

    op.drop_table("unidades_territoriais")
