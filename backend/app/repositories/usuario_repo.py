import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import PerfilUsuario
from app.models.usuario import Usuario


class UsuarioRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, usuario_id: uuid.UUID) -> Usuario | None:
        return self.db.get(Usuario, usuario_id)

    def get_by_login(self, login: str) -> Usuario | None:
        return self.db.scalar(
            select(Usuario).where(func.lower(Usuario.login) == login.lower().strip())
        )

    def list_filtered(
        self,
        *,
        posto_id: uuid.UUID | None = None,
        perfil: PerfilUsuario | None = None,
        ativo: bool | None = None,
        busca: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Usuario], int]:
        stmt = select(Usuario)
        if posto_id is not None:
            stmt = stmt.where(Usuario.posto_id == posto_id)
        if perfil is not None:
            stmt = stmt.where(Usuario.perfil == perfil)
        if ativo is not None:
            stmt = stmt.where(Usuario.ativo.is_(ativo))
        if busca:
            pattern = f"%{busca.strip().lower()}%"
            stmt = stmt.where(
                func.lower(Usuario.nome).like(pattern) | func.lower(Usuario.login).like(pattern)
            )

        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        items = list(
            self.db.scalars(
                stmt.order_by(Usuario.nome.asc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
        )
        return items, total

    def list_ativos_do_posto(
        self,
        posto_id: uuid.UUID,
        *,
        excluir_usuario_id: uuid.UUID | None = None,
    ) -> list[Usuario]:
        stmt = select(Usuario).where(
            Usuario.posto_id == posto_id,
            Usuario.ativo.is_(True),
        )
        if excluir_usuario_id is not None:
            stmt = stmt.where(Usuario.id != excluir_usuario_id)
        return list(self.db.scalars(stmt).all())

    def add(self, usuario: Usuario) -> Usuario:
        self.db.add(usuario)
        self.db.flush()
        return usuario
