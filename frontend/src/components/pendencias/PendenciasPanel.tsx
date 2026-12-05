"use client";

import React, { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  ArrowRightLeft,
  Ban,
  CheckCircle2,
  History,
  MessageSquare,
  Pencil,
  Plus,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDateTime } from "@/lib/date";
import { getFriendlyErrorMessage } from "@/lib/errors";
import {
  PendenciaOut,
  PendenciaSnapshotItem,
  PostoOut,
  PrioridadePendencia,
} from "@/lib/types";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Modal } from "@/components/ui/Modal";
import { PendenciaEventosModal } from "@/components/pendencias/PendenciaEventosModal";
import { PendenciaModal } from "@/components/pendencias/PendenciaModal";

export function PendenciasPanel({
  postoId,
  postoNome,
  pendencias,
  snapshot,
  canMutate,
  isSupervisor = false,
  postos = [],
  invalidateKeys = [],
}: {
  postoId: string;
  postoNome: string;
  pendencias?: PendenciaOut[];
  snapshot?: PendenciaSnapshotItem[] | null;
  canMutate: boolean;
  isSupervisor?: boolean;
  postos?: PostoOut[];
  invalidateKeys?: unknown[][];
}) {
  const queryClient = useQueryClient();
  const [createOpen, setCreateOpen] = useState(false);
  const [editing, setEditing] = useState<PendenciaOut | null>(null);
  const [viewingHistory, setViewingHistory] = useState<PendenciaOut | null>(null);
  const [actionModal, setActionModal] = useState<{
    kind: "comentar" | "concluir" | "cancelar" | "transferir";
    pendencia: PendenciaOut;
  } | null>(null);
  const [texto, setTexto] = useState("");
  const [novoPostoId, setNovoPostoId] = useState("");
  const [actionError, setActionError] = useState<string | null>(null);

  const invalidateAll = () => {
    queryClient.invalidateQueries({ queryKey: ["pendencias", postoId] });
    for (const key of invalidateKeys) {
      queryClient.invalidateQueries({ queryKey: key });
    }
  };

  const createMutation = useMutation({
    mutationFn: (payload: {
      titulo: string;
      descricao: string;
      prioridade: PrioridadePendencia;
      prazo: string | null;
    }) =>
      apiFetch<PendenciaOut>(`/postos/${postoId}/pendencias`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: invalidateAll,
  });

  const updateMutation = useMutation({
    mutationFn: ({
      id,
      payload,
    }: {
      id: string;
      payload: {
        titulo: string;
        descricao: string;
        prioridade: PrioridadePendencia;
        prazo: string | null;
        limpar_prazo?: boolean;
      };
    }) =>
      apiFetch<PendenciaOut>(`/pendencias/${id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    onSuccess: invalidateAll,
  });

  const executeActionMutation = useMutation({
    mutationFn: async () => {
      if (!actionModal) return;
      const { kind, pendencia } = actionModal;
      if (kind === "comentar") {
        await apiFetch(`/pendencias/${pendencia.id}/comentar`, {
          method: "POST",
          body: JSON.stringify({ comentario: texto.trim() }),
        });
      } else if (kind === "concluir") {
        await apiFetch(`/pendencias/${pendencia.id}/concluir`, {
          method: "POST",
          body: JSON.stringify({ comentario: texto.trim() || null }),
        });
      } else if (kind === "cancelar") {
        await apiFetch(`/pendencias/${pendencia.id}/cancelar`, {
          method: "POST",
          body: JSON.stringify({ comentario: texto.trim() || null }),
        });
      } else if (kind === "transferir") {
        await apiFetch(`/pendencias/${pendencia.id}/transferir`, {
          method: "POST",
          body: JSON.stringify({ novo_posto_id: novoPostoId, motivo: texto.trim() }),
        });
      }
    },
    onSuccess: () => {
      invalidateAll();
      setActionModal(null);
      setTexto("");
      setActionError(null);
    },
    onError: (err) => {
      setActionError(getFriendlyErrorMessage(err));
    },
  });

  const openAction = (
    kind: "comentar" | "concluir" | "cancelar" | "transferir",
    pendencia: PendenciaOut
  ) => {
    setActionError(null);
    setTexto("");
    if (kind === "transferir") {
      const firstOther = postos.find((p) => p.ativo && p.id !== pendencia.posto_id);
      setNovoPostoId(firstOther?.id ?? "");
    }
    setActionModal({ kind, pendencia });
  };

  // Modo snapshot histórico (caderno fechado)
  if (snapshot !== undefined && snapshot !== null) {
    return (
      <Card>
        <CardHeader
          title={`Snapshot de Pendências (${snapshot.length})`}
          subtitle="Registro congelado das pendências ativas do posto no momento do fechamento deste caderno."
        />
        <CardBody>
          {snapshot.length === 0 ? (
            <p className="py-4 text-center text-sm text-neutral-muted">
              Não havia pendências ativas no posto no momento do fechamento.
            </p>
          ) : (
            <div className="space-y-3">
              {snapshot.map((item) => (
                <div
                  key={item.id}
                  className="rounded-lg border border-surface-border bg-surface-page p-3.5"
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge
                      variant={
                        item.prioridade.toLowerCase() as "baixa" | "media" | "alta" | "critica"
                      }
                    />
                    <Badge variant="pendente" />
                    <span className="text-sm font-semibold text-neutral-dark">{item.titulo}</span>
                  </div>
                  <p className="mt-1.5 whitespace-pre-wrap text-xs text-neutral-muted">
                    {item.descricao}
                  </p>
                  <p className="mt-2 text-[11px] text-slate-500">
                    Criada por {item.criado_por_nome} em {formatDateTime(item.criado_em)}
                    {item.prazo ? ` • Prazo: ${formatDateTime(item.prazo)}` : ""}
                  </p>
                </div>
              ))}
            </div>
          )}
        </CardBody>
      </Card>
    );
  }

  const list = pendencias ?? [];

  return (
    <>
      <Card>
        <CardHeader
          title={`Pendências do Posto ${postoNome} (${list.length})`}
          subtitle="Ordenadas por prioridade, prazo mais próximo e data de criação."
          action={
            canMutate ? (
              <Button size="sm" onClick={() => setCreateOpen(true)}>
                <Plus className="h-4 w-4" />
                Nova pendência
              </Button>
            ) : undefined
          }
        />
        <CardBody>
          {list.length === 0 ? (
            <p className="py-6 text-center text-sm text-neutral-muted">
              Nenhuma pendência encontrada neste posto.
            </p>
          ) : (
            <div className="space-y-3">
              {list.map((p) => {
                const isOpen = p.status === "PENDENTE";
                return (
                  <div
                    key={p.id}
                    className="rounded-lg border border-surface-border bg-white p-4 transition-shadow hover:shadow-sm"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge
                            variant={
                              p.prioridade.toLowerCase() as
                                | "baixa"
                                | "media"
                                | "alta"
                                | "critica"
                            }
                          />
                          <Badge
                            variant={
                              p.status.toLowerCase() as "pendente" | "concluido" | "cancelado"
                            }
                          />
                          <h3 className="text-sm font-semibold text-neutral-dark">{p.titulo}</h3>
                        </div>
                        <p className="whitespace-pre-wrap text-xs text-neutral-muted">
                          {p.descricao}
                        </p>
                        <p className="text-[11px] text-slate-500">
                          Criada por <strong>{p.criador.nome}</strong> em{" "}
                          {formatDateTime(p.criado_em)}
                          {p.prazo ? ` • Prazo: ${formatDateTime(p.prazo)}` : ""}
                          {p.concluido_em
                            ? ` • Concluída por ${p.concluidor?.nome ?? "—"} em ${formatDateTime(
                                p.concluido_em
                              )}`
                            : ""}
                        </p>
                      </div>

                      <div className="flex flex-wrap items-center gap-1.5">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => setViewingHistory(p)}
                          title="Ver histórico de eventos"
                        >
                          <History className="h-3.5 w-3.5" />
                          Eventos
                        </Button>

                        {canMutate && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => openAction("comentar", p)}
                          >
                            <MessageSquare className="h-3.5 w-3.5" />
                            Comentar
                          </Button>
                        )}

                        {canMutate && isOpen && (
                          <>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => setEditing(p)}
                            >
                              <Pencil className="h-3.5 w-3.5" />
                              Editar
                            </Button>
                            <Button
                              variant="primary"
                              size="sm"
                              onClick={() => openAction("concluir", p)}
                            >
                              <CheckCircle2 className="h-3.5 w-3.5" />
                              Concluir
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              className="text-danger hover:bg-danger-soft"
                              onClick={() => openAction("cancelar", p)}
                            >
                              <Ban className="h-3.5 w-3.5" />
                              Cancelar
                            </Button>
                          </>
                        )}

                        {isSupervisor && isOpen && postos.length > 1 && (
                          <Button
                            variant="secondary"
                            size="sm"
                            onClick={() => openAction("transferir", p)}
                          >
                            <ArrowRightLeft className="h-3.5 w-3.5" />
                            Transferir
                          </Button>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </CardBody>
      </Card>

      <PendenciaModal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        onSave={async (payload) => {
          await createMutation.mutateAsync(payload);
        }}
      />

      <PendenciaModal
        open={Boolean(editing)}
        onClose={() => setEditing(null)}
        initial={editing}
        onSave={async (payload) => {
          if (!editing) return;
          await updateMutation.mutateAsync({ id: editing.id, payload });
        }}
      />

      <PendenciaEventosModal
        pendencia={viewingHistory}
        onClose={() => setViewingHistory(null)}
      />

      <Modal
        open={Boolean(actionModal)}
        onClose={() => setActionModal(null)}
        title={
          actionModal?.kind === "comentar"
            ? "Comentar pendência"
            : actionModal?.kind === "concluir"
            ? "Concluir pendência"
            : actionModal?.kind === "cancelar"
            ? "Cancelar pendência"
            : "Transferir pendência para outro posto"
        }
        subtitle={actionModal?.pendencia.titulo}
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (actionModal?.kind === "comentar" && texto.trim().length < 1) {
              setActionError("Escreva um comentário.");
              return;
            }
            if (actionModal?.kind === "transferir" && texto.trim().length < 10) {
              setActionError("Informe um motivo com no mínimo 10 caracteres.");
              return;
            }
            executeActionMutation.mutate();
          }}
          className="space-y-4"
        >
          {actionError && <Alert variant="error">{actionError}</Alert>}

          {actionModal?.kind === "transferir" && (
            <div>
              <label className="mb-1 block text-xs font-medium">Posto de destino</label>
              <select
                value={novoPostoId}
                onChange={(e) => setNovoPostoId(e.target.value)}
                className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
                required
              >
                {postos
                  .filter((p) => p.ativo && p.id !== actionModal.pendencia.posto_id)
                  .map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.nome}
                    </option>
                  ))}
              </select>
            </div>
          )}

          <div>
            <label className="mb-1 block text-xs font-medium">
              {actionModal?.kind === "transferir"
                ? "Motivo da transferência (mín. 10 caracteres) *"
                : actionModal?.kind === "comentar"
                ? "Comentário *"
                : "Observação (opcional)"}
            </label>
            <textarea
              rows={3}
              value={texto}
              onChange={(e) => setTexto(e.target.value)}
              className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
              placeholder="Registre detalhes relevantes..."
            />
          </div>

          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setActionModal(null)}>
              Voltar
            </Button>
            <Button
              type="submit"
              variant={actionModal?.kind === "cancelar" ? "danger" : "primary"}
              loading={executeActionMutation.isPending}
            >
              Confirmar
            </Button>
          </div>
        </form>
      </Modal>
    </>
  );
}
