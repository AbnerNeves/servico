"""Schema inicial do Sistema de Passagem de Serviço (Cadernos)

Revision ID: 20261204_0001
Revises:
Create Date: 2026-12-04 21:50:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261204_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

json_type = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    op.create_table(
        "postos",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("nome", name="uq_postos_nome"),
    )
    op.create_index("ix_postos_nome", "postos", ["nome"], unique=True)

    op.create_table(
        "usuarios",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("login", sa.String(length=64), nullable=False),
        sa.Column("nome", sa.String(length=150), nullable=False),
        sa.Column("senha_hash", sa.String(length=255), nullable=False),
        sa.Column("perfil", sa.String(length=20), nullable=False),
        sa.Column("posto_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("deve_trocar_senha", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("tentativas_falhas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("bloqueado_ate", sa.DateTime(timezone=True), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["posto_id"], ["postos.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("login", name="uq_usuarios_login"),
        sa.CheckConstraint(
            "(perfil = 'SUPERVISOR') OR (posto_id IS NOT NULL)",
            name="ck_usuarios_empregado_posto",
        ),
    )
    op.create_index("ix_usuarios_login", "usuarios", ["login"], unique=True)
    op.create_index("ix_usuarios_posto_id", "usuarios", ["posto_id"])

    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("usuario_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revogado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("substituido_por", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("token_hash", name="uq_refresh_tokens_hash"),
    )
    op.create_index("ix_refresh_tokens_usuario_id", "refresh_tokens", ["usuario_id"])
    op.create_index("ix_refresh_tokens_token_hash", "refresh_tokens", ["token_hash"], unique=True)

    op.create_table(
        "cadernos",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("posto_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("autor_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="ABERTO"),
        sa.Column("aberto_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fechado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fechado_por", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("resumo_fechamento", sa.Text(), nullable=True),
        sa.Column("recebido_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("recebido_por", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("pendencias_snapshot", json_type, nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["posto_id"], ["postos.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["autor_id"], ["usuarios.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["fechado_por"], ["usuarios.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["recebido_por"], ["usuarios.id"], ondelete="RESTRICT"),
    )
    op.create_index("ix_cadernos_posto_id", "cadernos", ["posto_id"])
    op.create_index("ix_cadernos_autor_id", "cadernos", ["autor_id"])
    op.create_index("ix_cadernos_status", "cadernos", ["status"])
    op.create_index("ix_cadernos_posto_fechado_em", "cadernos", ["posto_id", "fechado_em"])
    op.create_index(
        "uq_cadernos_posto_aberto",
        "cadernos",
        ["posto_id"],
        unique=True,
        postgresql_where=sa.text("status = 'ABERTO'"),
        sqlite_where=sa.text("status = 'ABERTO'"),
    )

    op.create_table(
        "apontamentos",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("caderno_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("autor_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("categoria", sa.String(length=20), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=False),
        sa.Column("link", sa.String(length=2048), nullable=True),
        sa.Column("ocorrido_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("registrado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="ATIVO"),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["caderno_id"], ["cadernos.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["autor_id"], ["usuarios.id"], ondelete="RESTRICT"),
    )
    op.create_index("ix_apontamentos_caderno_id", "apontamentos", ["caderno_id"])
    op.create_index("ix_apontamentos_autor_id", "apontamentos", ["autor_id"])

    op.create_table(
        "pendencias",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("posto_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("titulo", sa.String(length=200), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=False),
        sa.Column("prioridade", sa.String(length=20), nullable=False, server_default="MEDIA"),
        sa.Column("prazo", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="PENDENTE"),
        sa.Column("criado_por", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("concluido_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("concluido_por", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("concluido_caderno_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("origem_apontamento_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["posto_id"], ["postos.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["criado_por"], ["usuarios.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["concluido_por"], ["usuarios.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["concluido_caderno_id"], ["cadernos.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["origem_apontamento_id"], ["apontamentos.id"], ondelete="RESTRICT"),
    )
    op.create_index("ix_pendencias_posto_id", "pendencias", ["posto_id"])
    op.create_index("ix_pendencias_status", "pendencias", ["status"])
    op.create_index("ix_pendencias_posto_status", "pendencias", ["posto_id", "status"])
    op.create_index("ix_pendencias_origem_apontamento_id", "pendencias", ["origem_apontamento_id"])

    op.create_table(
        "pendencia_eventos",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("pendencia_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("usuario_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("tipo", sa.String(length=20), nullable=False),
        sa.Column("comentario", sa.Text(), nullable=True),
        sa.Column("dados", json_type, nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["pendencia_id"], ["pendencias.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"], ondelete="RESTRICT"),
    )
    op.create_index("ix_pendencia_eventos_pendencia_id", "pendencia_eventos", ["pendencia_id"])

    op.create_table(
        "notificacoes",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("usuario_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("tipo", sa.String(length=32), nullable=False),
        sa.Column("titulo", sa.String(length=200), nullable=False),
        sa.Column("mensagem", sa.Text(), nullable=False),
        sa.Column("referencia_tipo", sa.String(length=40), nullable=True),
        sa.Column("referencia_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("lida_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_notificacoes_usuario_id", "notificacoes", ["usuario_id"])
    op.create_index("ix_notificacoes_usuario_lida", "notificacoes", ["usuario_id", "lida_em"])

    op.create_table(
        "auditoria",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("usuario_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("acao", sa.String(length=64), nullable=False),
        sa.Column("entidade", sa.String(length=64), nullable=False),
        sa.Column("entidade_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("motivo", sa.Text(), nullable=True),
        sa.Column("dados_antes", json_type, nullable=True),
        sa.Column("dados_depois", json_type, nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"], ondelete="RESTRICT"),
    )
    op.create_index("ix_auditoria_usuario_id", "auditoria", ["usuario_id"])
    op.create_index("ix_auditoria_acao", "auditoria", ["acao"])
    op.create_index("ix_auditoria_entidade", "auditoria", ["entidade"])
    op.create_index("ix_auditoria_entidade_id", "auditoria", ["entidade", "entidade_id"])
    op.create_index("ix_auditoria_criado_em", "auditoria", ["criado_em"])


def downgrade() -> None:
    op.drop_table("auditoria")
    op.drop_table("notificacoes")
    op.drop_table("pendencia_eventos")
    op.drop_table("pendencias")
    op.drop_table("apontamentos")
    op.drop_index("uq_cadernos_posto_aberto", table_name="cadernos")
    op.drop_table("cadernos")
    op.drop_table("refresh_tokens")
    op.drop_table("usuarios")
    op.drop_table("postos")
