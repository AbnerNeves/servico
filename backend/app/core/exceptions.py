from typing import Any


class AppError(Exception):
    def __init__(
        self,
        status_code: int,
        codigo: str,
        mensagem: str,
        detalhes: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(mensagem)
        self.status_code = status_code
        self.codigo = codigo
        self.mensagem = mensagem
        self.detalhes = detalhes or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "codigo": self.codigo,
            "mensagem": self.mensagem,
            "detalhes": self.detalhes,
        }
