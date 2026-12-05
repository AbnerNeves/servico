import enum


class PerfilUsuario(str, enum.Enum):
    EMPREGADO = "EMPREGADO"
    SUPERVISOR = "SUPERVISOR"


class StatusCaderno(str, enum.Enum):
    ABERTO = "ABERTO"
    FECHADO = "FECHADO"


class CategoriaApontamento(str, enum.Enum):
    ATIVIDADE = "ATIVIDADE"
    OCORRENCIA = "OCORRENCIA"
    INFORMACAO = "INFORMACAO"
    MANUTENCAO = "MANUTENCAO"


class StatusApontamento(str, enum.Enum):
    ATIVO = "ATIVO"
    CANCELADO = "CANCELADO"


class PrioridadePendencia(str, enum.Enum):
    BAIXA = "BAIXA"
    MEDIA = "MEDIA"
    ALTA = "ALTA"
    CRITICA = "CRITICA"


class StatusPendencia(str, enum.Enum):
    PENDENTE = "PENDENTE"
    CONCLUIDO = "CONCLUIDO"
    CANCELADO = "CANCELADO"


class TipoEventoPendencia(str, enum.Enum):
    CRIADA = "CRIADA"
    ATUALIZADA = "ATUALIZADA"
    COMENTADA = "COMENTADA"
    CONCLUIDA = "CONCLUIDA"
    CANCELADA = "CANCELADA"
    TRANSFERIDA = "TRANSFERIDA"


class TipoNotificacao(str, enum.Enum):
    CADERNO_FECHADO = "CADERNO_FECHADO"
    CADERNO_REDIRECIONADO = "CADERNO_REDIRECIONADO"
    CADERNO_REABERTO = "CADERNO_REABERTO"
    CADERNO_CORRIGIDO = "CADERNO_CORRIGIDO"
    PENDENCIA_CRITICA = "PENDENCIA_CRITICA"
    PENDENCIA_TRANSFERIDA = "PENDENCIA_TRANSFERIDA"


PRIORIDADE_PESO: dict[PrioridadePendencia, int] = {
    PrioridadePendencia.CRITICA: 4,
    PrioridadePendencia.ALTA: 3,
    PrioridadePendencia.MEDIA: 2,
    PrioridadePendencia.BAIXA: 1,
}
