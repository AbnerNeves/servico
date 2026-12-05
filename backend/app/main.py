import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.routers import (
    apontamentos,
    auditoria,
    auth,
    cadernos,
    health,
    notificacoes,
    pendencias,
    postos,
    usuarios,
)

logger = logging.getLogger("passagem_servico")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="Sistema de Passagem de Serviço (Cadernos)",
        version="1.0.0",
        docs_url="/api/docs" if settings.enable_docs else None,
        redoc_url="/api/redoc" if settings.enable_docs else None,
        openapi_url="/api/openapi.json" if settings.enable_docs else None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-Requested-With"],
    )

    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=exc.to_dict())

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        campos = [
            {
                "campo": ".".join(str(p) for p in err.get("loc", []) if p != "body"),
                "mensagem": err.get("msg", "Valor inválido"),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "codigo": "VALIDACAO_ERRO",
                "mensagem": "Dados inválidos na requisição. Verifique os campos informados.",
                "detalhes": {"campos": campos},
            },
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Erro interno inesperado: %s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={
                "codigo": "ERRO_INTERNO",
                "mensagem": "Ocorreu um erro interno no servidor. Tente novamente.",
                "detalhes": {},
            },
        )

    api_prefix = "/api"
    app.include_router(health.router, prefix=api_prefix)
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(usuarios.router, prefix=api_prefix)
    app.include_router(postos.router, prefix=api_prefix)
    app.include_router(cadernos.router, prefix=api_prefix)
    app.include_router(apontamentos.router, prefix=api_prefix)
    app.include_router(pendencias.router, prefix=api_prefix)
    app.include_router(notificacoes.router, prefix=api_prefix)
    app.include_router(auditoria.router, prefix=api_prefix)

    return app


app = create_app()
