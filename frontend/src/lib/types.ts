export type PerfilUsuario = "EMPREGADO" | "SUPERVISOR";
export type StatusCaderno = "ABERTO" | "FECHADO";
export type CategoriaApontamento = "ATIVIDADE" | "OCORRENCIA" | "INFORMACAO";
export type StatusApontamento = "ATIVO" | "CANCELADO";
export type PrioridadePendencia = "BAIXA" | "MEDIA" | "ALTA" | "CRITICA";
export type StatusPendencia = "PENDENTE" | "CONCLUIDO" | "CANCELADO";
export type TipoEventoPendencia =
  | "CRIADA"
  | "ATUALIZADA"
  | "COMENTADA"
  | "CONCLUIDA"
  | "CANCELADA"
  | "TRANSFERIDA";

export interface PostoResumo {
  id: string;
  nome: string;
  ativo: boolean;
}

export interface UsuarioResumo {
  id: string;
  login: string;
  nome: string;
  perfil: PerfilUsuario;
}

export interface AuthUser {
  id: string;
  login: string;
  nome: string;
  perfil: PerfilUsuario;
  posto_id: string | null;
  posto: PostoResumo | null;
  ativo: boolean;
  deve_trocar_senha: boolean;
  criado_em: string;
}

export interface PostoOut {
  id: string;
  nome: string;
  ativo: boolean;
  criado_em: string;
  atualizado_em: string;
  caderno_aberto_id: string | null;
  caderno_aberto_autor_nome: string | null;
  pendencias_abertas_count: number;
}

export interface UsuarioOut {
  id: string;
  login: string;
  nome: string;
  perfil: PerfilUsuario;
  posto_id: string | null;
  posto: PostoResumo | null;
  ativo: boolean;
  deve_trocar_senha: boolean;
  tentativas_falhas: number;
  bloqueado_ate: string | null;
  criado_em: string;
  atualizado_em: string;
}

export interface ApontamentoOut {
  id: string;
  caderno_id: string;
  autor_id: string;
  autor: UsuarioResumo;
  categoria: CategoriaApontamento;
  descricao: string;
  link: string | null;
  ocorrido_em: string;
  registrado_em: string;
  status: StatusApontamento;
  criado_em: string;
  atualizado_em: string;
}

export interface PendenciaOut {
  id: string;
  posto_id: string;
  posto: PostoResumo;
  titulo: string;
  descricao: string;
  prioridade: PrioridadePendencia;
  prazo: string | null;
  status: StatusPendencia;
  criado_por: string;
  criador: UsuarioResumo;
  concluido_em: string | null;
  concluido_por: string | null;
  concluidor: UsuarioResumo | null;
  concluido_caderno_id: string | null;
  origem_apontamento_id?: string | null;
  criado_em: string;
  atualizado_em: string;
}

export interface PendenciaSnapshotItem {
  id: string;
  titulo: string;
  descricao: string;
  prioridade: PrioridadePendencia;
  prazo: string | null;
  status: StatusPendencia;
  criado_por: string;
  criado_por_nome: string;
  criado_em: string;
}

export interface PendenciaEventoOut {
  id: string;
  pendencia_id: string;
  usuario_id: string;
  usuario: UsuarioResumo;
  tipo: TipoEventoPendencia;
  comentario: string | null;
  dados: Record<string, unknown> | null;
  criado_em: string;
}

export interface CadernoAnteriorResumo {
  id: string;
  autor_nome: string;
  aberto_em: string;
  fechado_em: string | null;
}

export interface CadernoListItem {
  id: string;
  posto_id: string;
  posto: PostoResumo;
  autor_id: string;
  autor: UsuarioResumo;
  status: StatusCaderno;
  aberto_em: string;
  fechado_em: string | null;
  fechado_por: string | null;
  usuario_fechamento: UsuarioResumo | null;
  resumo_fechamento: string | null;
  recebido_em: string | null;
  recebido_por: string | null;
  usuario_recebimento: UsuarioResumo | null;
  criado_em: string;
  atualizado_em: string;
}

export interface CadernoDetailOut extends CadernoListItem {
  apontamentos: ApontamentoOut[];
  pendencias_atuais: PendenciaOut[];
  pendencias_snapshot: PendenciaSnapshotItem[] | null;
  caderno_anterior: CadernoAnteriorResumo | null;
  pode_editar: boolean;
  pode_receber: boolean;
  aviso_recebimento: string | null;
  caderno_recebido_id: string | null;
}

export interface NotificacaoOut {
  id: string;
  usuario_id: string;
  tipo: string;
  titulo: string;
  mensagem: string;
  referencia_tipo: string | null;
  referencia_id: string | null;
  lida_em: string | null;
  criado_em: string;
}

export interface NotificacoesResponse {
  items: NotificacaoOut[];
  nao_lidas_count: number;
}

export interface AuditoriaOut {
  id: string;
  usuario_id: string;
  usuario: UsuarioResumo;
  acao: string;
  entidade: string;
  entidade_id: string;
  motivo: string | null;
  dados_antes: Record<string, unknown> | null;
  dados_depois: Record<string, unknown> | null;
  criado_em: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}
