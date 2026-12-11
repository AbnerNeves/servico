export interface ApiErrorPayload {
  codigo: string;
  mensagem: string;
  detalhes?: Record<string, unknown>;
}

export class ApiError extends Error {
  status: number;
  codigo: string;
  detalhes: Record<string, unknown>;

  constructor(status: number, payload: ApiErrorPayload) {
    super(payload.mensagem);
    this.name = "ApiError";
    this.status = status;
    this.codigo = payload.codigo;
    this.detalhes = payload.detalhes ?? {};
  }
}

const FRIENDLY_ERROR_MAP: Record<string, string> = {
  CREDENCIAIS_INVALIDAS: "Login ou senha incorretos. Verifique seus dados e tente novamente.",
  USUARIO_INATIVO: "Sua conta está desativada. Procure um Supervisor.",
  CONTA_BLOQUEADA:
    "Conta temporariamente bloqueada após múltiplas tentativas falhas. Aguarde 15 minutos ou procure um Supervisor.",
  LIMITE_REQUISICOES: "Muitas tentativas em sequência. Aguarde um minuto antes de tentar novamente.",
  NAO_AUTENTICADO: "Sua sessão expirou. Faça login novamente.",
  TOKEN_INVALIDO: "Sessão expirada ou inválida. Faça login novamente.",
  TROCA_SENHA_OBRIGATORIA: "Você precisa definir uma nova senha antes de continuar.",
  SENHA_FRACA: "A senha deve ter no mínimo 8 caracteres contendo letras e números.",
  SENHA_ATUAL_INCORRETA: "A senha atual informada não confere.",
  SENHA_IGUAL_ATUAL: "A nova senha precisa ser diferente da senha atual.",
  ACESSO_NEGADO: "Você não tem permissão para realizar esta operação.",
  POSTO_NAO_ENCONTRADO: "O posto selecionado não foi encontrado.",
  POSTO_NOME_DUPLICADO: "Já existe um posto cadastrado com este nome.",
  POSTO_INATIVO: "Este posto está inativo e não aceita novos registros.",
  POSTO_OBRIGATORIO: "Selecione um posto para continuar.",
  USUARIO_NAO_ENCONTRADO: "Usuário não encontrado.",
  LOGIN_DUPLICADO: "Este login já está em uso por outro usuário.",
  EMPREGADO_SEM_POSTO: "Usuários com perfil Empregado precisam estar vinculados a um posto.",
  AUTO_MODIFICACAO_PROIBIDA: "Você não pode desativar a si mesmo nem rebaixar seu próprio perfil.",
  CADERNO_NAO_ENCONTRADO: "Caderno não encontrado.",
  CADERNO_ABERTO_NO_POSTO: "Já existe um caderno aberto neste posto.",
  CADERNO_JA_FECHADO: "Este caderno já foi fechado anteriormente.",
  CADERNO_NAO_FECHADO: "Esta ação só é permitida em cadernos fechados.",
  CADERNO_SOMENTE_LEITURA: "Cadernos fechados são somente leitura para empregados.",
  RESUMO_FECHAMENTO_OBRIGATORIO:
    "Informe um resumo de fechamento com no mínimo 5 caracteres.",
  RECEBIMENTO_PROPRIO_AUTOR: "O autor não pode confirmar ciência do próprio caderno.",
  RECEBIMENTO_NAO_PERMITIDO:
    "Somente colegas ativos do mesmo posto ou um Supervisor podem confirmar ciência.",
  REDIRECIONAMENTO_MESMO_POSTO: "Escolha um posto diferente do posto atual.",
  MOTIVO_OBRIGATORIO: "Informe um motivo com no mínimo 10 caracteres para fins de auditoria.",
  APONTAMENTO_NAO_ENCONTRADO: "Apontamento não encontrado.",
  APONTAMENTO_JA_CANCELADO: "Este apontamento já está cancelado.",
  OCORRIDO_EM_FUTURO: "A data/hora da ocorrência não pode estar mais de 5 minutos no futuro.",
  LINK_INVALIDO: "O link informado deve começar com http:// ou https:// e ser uma URL válida.",
  PENDENCIA_NAO_ENCONTRADA: "Pendência não encontrada.",
  PENDENCIA_JA_FINALIZADA: "Esta pendência já foi concluída ou cancelada.",
  TRANSFERENCIA_MESMO_POSTO: "Selecione um posto diferente para transferir a pendência.",
  VALIDACAO_ERRO: "Alguns campos estão inválidos. Revise o formulário.",
  ERRO_INTERNO: "Erro interno no servidor. Tente novamente em instantes.",
};

export function getFriendlyErrorMessage(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.codigo === "CADERNO_ABERTO_NO_POSTO" && err.message) {
      return err.message;
    }
    return FRIENDLY_ERROR_MAP[err.codigo] || err.message || "Não foi possível concluir a operação.";
  }
  if (err instanceof Error && err.message) {
    return err.message;
  }
  return "Ocorreu um erro inesperado. Tente novamente.";
}
