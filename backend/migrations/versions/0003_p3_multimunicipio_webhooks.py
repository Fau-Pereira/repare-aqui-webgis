"""P3: Parametrização multi-município e integrações webhook (Central 156 / OS)

Revision ID: 0003_p3_multimunicipio_webhooks
Revises: 0002_p2_postgis_territorios_ia_govtech
Create Date: 2026-12-29
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_p3_multimunicipio_webhooks"
down_revision = "0002_p2_postgis_territorios_ia_govtech"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "municipio_config",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("uf", sa.String(length=2), nullable=False),
        sa.Column("codigo_ibge", sa.String(length=20), nullable=True),
        sa.Column("subtitulo", sa.String(length=160), nullable=False, server_default="Ouvindo Nosso Bairro"),
        sa.Column("centro_lat", sa.Float(), nullable=False),
        sa.Column("centro_lng", sa.Float(), nullable=False),
        sa.Column("zoom_inicial", sa.Integer(), nullable=False, server_default="13"),
        sa.Column("canais_atendimento_json", sa.Text(), nullable=True),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_municipio_config_slug", "municipio_config", ["slug"], unique=True)

    op.create_table(
        "integracoes_webhook",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=100), nullable=False),
        sa.Column("evento", sa.String(length=60), nullable=False),
        sa.Column("url_destino", sa.String(length=300), nullable=False),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_integracoes_webhook_evento", "integracoes_webhook", ["evento"])


def downgrade() -> None:
    op.drop_table("integracoes_webhook")
    op.drop_table("municipio_config")
