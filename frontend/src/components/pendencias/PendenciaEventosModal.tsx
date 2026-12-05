"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { formatDateTime } from "@/lib/date";
import { PendenciaEventoOut, PendenciaOut } from "@/lib/types";
import { Modal } from "@/components/ui/Modal";

const TIPO_LABEL: Record<string, string> = {
  CRIADA: "Criada",
  ATUALIZADA: "Atualizada",
  COMENTADA: "Comentário",
  CONCLUIDA: "Concluída",
  CANCELADA: "Cancelada",
  TRANSFERIDA: "Transferida",
};

export function PendenciaEventosModal({
  pendencia,
  onClose,
}: {
  pendencia: PendenciaOut | null;
  onClose: () => void;
}) {
  const { data: eventos, isLoading } = useQuery({
    queryKey: ["pendencia-eventos", pendencia?.id],
    queryFn: () => apiFetch<PendenciaEventoOut[]>(`/pendencias/${pendencia?.id}/eventos`),
    enabled: Boolean(pendencia),
  });

  if (!pendencia) return null;

  return (
    <Modal
      open={Boolean(pendencia)}
      onClose={onClose}
      title={`Histórico: ${pendencia.titulo}`}
      subtitle={`Posto: ${pendencia.posto.nome}`}
      maxWidth="max-w-2xl"
    >
      {isLoading ? (
        <p className="py-6 text-center text-sm text-neutral-muted">Carregando eventos...</p>
      ) : !eventos || eventos.length === 0 ? (
        <p className="py-6 text-center text-sm text-neutral-muted">Nenhum evento registrado.</p>
      ) : (
        <ol className="relative space-y-4 border-l-2 border-surface-border pl-5">
          {eventos.map((ev) => (
            <li key={ev.id} className="relative">
              <span className="absolute -left-[27px] top-1 h-3 w-3 rounded-full border-2 border-primary bg-white" />
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="font-semibold text-neutral-dark">
                  {TIPO_LABEL[ev.tipo] ?? ev.tipo}
                </span>
                <span className="text-neutral-muted">por {ev.usuario.nome}</span>
                <span className="text-slate-400">• {formatDateTime(ev.criado_em)}</span>
              </div>
              {ev.comentario && (
                <p className="mt-1 whitespace-pre-wrap rounded-md bg-surface-page px-3 py-2 text-sm text-neutral-dark">
                  {ev.comentario}
                </p>
              )}
              {ev.tipo === "TRANSFERIDA" && ev.dados && (
                <p className="mt-1 text-xs text-info">
                  De <strong>{String(ev.dados.posto_anterior_nome ?? "")}</strong> para{" "}
                  <strong>{String(ev.dados.posto_novo_nome ?? "")}</strong>
                </p>
              )}
            </li>
          ))}
        </ol>
      )}
    </Modal>
  );
}
