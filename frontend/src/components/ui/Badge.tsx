"use client";

import React from "react";
import {
  AlertTriangle,
  Ban,
  BookOpen,
  CheckCircle2,
  Clock,
  Info,
  Lock,
  ShieldAlert,
  Wrench,
} from "lucide-react";

type BadgeVariant =
  | "aberto"
  | "fechado"
  | "pendente"
  | "concluido"
  | "cancelado"
  | "baixa"
  | "media"
  | "alta"
  | "critica"
  | "atividade"
  | "ocorrencia"
  | "informacao"
  | "manutencao"
  | "ativo"
  | "inativo"
  | "supervisor"
  | "empregado";

const STYLES: Record<BadgeVariant, { cls: string; label: string; icon?: React.ReactNode }> = {
  aberto: {
    cls: "bg-primary-soft text-primary-dark border-primary/30",
    label: "ABERTO",
    icon: <BookOpen className="h-3.5 w-3.5" aria-hidden="true" />,
  },
  fechado: {
    cls: "bg-slate-100 text-slate-700 border-slate-300",
    label: "FECHADO",
    icon: <Lock className="h-3.5 w-3.5" aria-hidden="true" />,
  },
  pendente: {
    cls: "bg-accent text-neutral-dark border-amber-400",
    label: "PENDENTE",
    icon: <Clock className="h-3.5 w-3.5" aria-hidden="true" />,
  },
  concluido: {
    cls: "bg-primary-soft text-primary-dark border-primary/30",
    label: "CONCLUÍDO",
    icon: <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />,
  },
  cancelado: {
    cls: "bg-slate-100 text-slate-600 border-slate-300",
    label: "CANCELADO",
    icon: <Ban className="h-3.5 w-3.5" aria-hidden="true" />,
  },
  baixa: {
    cls: "bg-slate-100 text-slate-700 border-slate-300",
    label: "Baixa",
  },
  media: {
    cls: "bg-info-soft text-info border-info/30",
    label: "Média",
  },
  alta: {
    cls: "bg-accent text-neutral-dark border-amber-400",
    label: "Alta",
    icon: <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />,
  },
  critica: {
    cls: "bg-danger text-white border-danger",
    label: "Crítica",
    icon: <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />,
  },
  atividade: {
    cls: "bg-primary-soft text-primary-dark border-primary/30",
    label: "Atividade",
  },
  ocorrencia: {
    cls: "bg-accent text-neutral-dark border-amber-400",
    label: "Ocorrência",
    icon: <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />,
  },
  informacao: {
    cls: "bg-info-soft text-info border-info/30",
    label: "Informação",
    icon: <Info className="h-3.5 w-3.5" aria-hidden="true" />,
  },
  manutencao: {
    cls: "bg-slate-100 text-slate-800 border-slate-300",
    label: "Manutenção",
    icon: <Wrench className="h-3.5 w-3.5" aria-hidden="true" />,
  },
  ativo: {
    cls: "bg-primary-soft text-primary-dark border-primary/30",
    label: "Ativo",
  },
  inativo: {
    cls: "bg-slate-100 text-slate-600 border-slate-300",
    label: "Inativo",
  },
  supervisor: {
    cls: "bg-info-soft text-info border-info/30",
    label: "Supervisor",
  },
  empregado: {
    cls: "bg-slate-100 text-slate-700 border-slate-300",
    label: "Empregado",
  },
};

export function Badge({
  variant,
  children,
}: {
  variant: BadgeVariant;
  children?: React.ReactNode;
}) {
  const cfg = STYLES[variant];
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cfg.cls}`}
    >
      {cfg.icon}
      <span>{children ?? cfg.label}</span>
    </span>
  );
}
