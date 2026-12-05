"use client";

import React, { useState } from "react";
import { Ban, Pencil } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Modal } from "@/components/ui/Modal";
import { formatDateTime, fromDateTimeLocalToIso, toDateTimeLocalValue } from "@/lib/date";
import { getFriendlyErrorMessage } from "@/lib/errors";
import { ApontamentoOut, CategoriaApontamento } from "@/lib/types";

export function ApontamentoList({
  apontamentos,
  canEdit,
  isSupervisorCorrection,
  onEdit,
  onCancel,
}: {
  apontamentos: ApontamentoOut[];
  canEdit: boolean;
  isSupervisorCorrection: boolean;
  onEdit: (
    id: string,
    payload: {
      categoria: CategoriaApontamento;
      descricao: string;
      ocorrido_em: string;
      motivo?: string;
    }
  ) => Promise<void>;
  onCancel: (id: string, motivo?: string) => Promise<void>;
}) {
  const [editing, setEditing] = useState<ApontamentoOut | null>(null);
  const [canceling, setCanceling] = useState<ApontamentoOut | null>(null);
  const [categoria, setCategoria] = useState<CategoriaApontamento>("ATIVIDADE");
  const [descricao, setDescricao] = useState("");
  const [ocorridoLocal, setOcorridoLocal] = useState("");
  const [motivo, setMotivo] = useState("");
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const allowActions = canEdit || isSupervisorCorrection;

  const startEdit = (ap: ApontamentoOut) => {
    setErrorMsg(null);
    setEditing(ap);
    setCategoria(ap.categoria);
    setDescricao(ap.descricao);
    setOcorridoLocal(toDateTimeLocalValue(new Date(ap.ocorrido_em)));
    setMotivo("");
  };

  const startCancel = (ap: ApontamentoOut) => {
    setErrorMsg(null);
    setCanceling(ap);
    setMotivo("");
  };

  const handleSaveEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editing) return;
    if (isSupervisorCorrection && motivo.trim().length < 10) {
      setErrorMsg("Informe um motivo com no mínimo 10 caracteres.");
      return;
    }
    setBusy(true);
    setErrorMsg(null);
    try {
      await onEdit(editing.id, {
        categoria,
        descricao: descricao.trim(),
        ocorrido_em: fromDateTimeLocalToIso(ocorridoLocal),
        motivo: isSupervisorCorrection ? motivo.trim() : undefined,
      });
      setEditing(null);
    } catch (err) {
      setErrorMsg(getFriendlyErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleConfirmCancel = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!canceling) return;
    if (isSupervisorCorrection && motivo.trim().length < 10) {
      setErrorMsg("Informe um motivo com no mínimo 10 caracteres.");
      return;
    }
    setBusy(true);
    setErrorMsg(null);
    try {
      await onCancel(canceling.id, isSupervisorCorrection ? motivo.trim() : undefined);
      setCanceling(null);
    } catch (err) {
      setErrorMsg(getFriendlyErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (apontamentos.length === 0) {
    return (
      <p className="py-6 text-center text-sm text-neutral-muted">
        Nenhum apontamento registrado neste caderno até o momento.
      </p>
    );
  }

  return (
    <>
      <div className="divide-y divide-surface-border">
        {apontamentos.map((ap) => {
          const isCanceled = ap.status === "CANCELADO";
          const badgeKey = ap.categoria.toLowerCase() as
            | "atividade"
            | "ocorrencia"
            | "informacao"
            | "manutencao";

          return (
            <div
              key={ap.id}
              className={`py-4 first:pt-0 last:pb-0 ${isCanceled ? "opacity-60" : ""}`}
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant={badgeKey} />
                  {isCanceled && <Badge variant="cancelado" />}
                  <span className="text-xs font-medium text-neutral-dark">
                    Ocorrido em: {formatDateTime(ap.ocorrido_em)}
                  </span>
                  <span className="text-xs text-neutral-muted">
                    • Registrado por {ap.autor.nome} em {formatDateTime(ap.registrado_em)}
                  </span>
                </div>

                {allowActions && !isCanceled && (
                  <div className="flex items-center gap-1.5">
                    <Button variant="ghost" size="sm" onClick={() => startEdit(ap)}>
                      <Pencil className="h-3.5 w-3.5" />
                      {isSupervisorCorrection ? "Corrigir" : "Editar"}
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-danger hover:bg-danger-soft"
                      onClick={() => startCancel(ap)}
                    >
                      <Ban className="h-3.5 w-3.5" />
                      Cancelar
                    </Button>
                  </div>
                )}
              </div>

              <p
                className={`mt-2 whitespace-pre-wrap text-sm text-neutral-dark ${
                  isCanceled ? "line-through" : ""
                }`}
              >
                {ap.descricao}
              </p>
            </div>
          );
        })}
      </div>

      <Modal
        open={Boolean(editing)}
        onClose={() => setEditing(null)}
        title={isSupervisorCorrection ? "Corrigir apontamento (Supervisor)" : "Editar apontamento"}
      >
        <form onSubmit={handleSaveEdit} className="space-y-4">
          {errorMsg && <Alert variant="error">{errorMsg}</Alert>}

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium">Categoria</label>
              <select
                value={categoria}
                onChange={(e) => setCategoria(e.target.value as CategoriaApontamento)}
                className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
              >
                <option value="ATIVIDADE">Atividade</option>
                <option value="OCORRENCIA">Ocorrência</option>
                <option value="INFORMACAO">Informação</option>
                <option value="MANUTENCAO">Manutenção</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Ocorrido em</label>
              <input
                type="datetime-local"
                value={ocorridoLocal}
                onChange={(e) => setOcorridoLocal(e.target.value)}
                className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium">Descrição</label>
            <textarea
              rows={3}
              value={descricao}
              onChange={(e) => setDescricao(e.target.value)}
              className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
              required
            />
          </div>

          {isSupervisorCorrection && (
            <div>
              <label className="mb-1 block text-xs font-medium">
                Motivo da correção (mín. 10 caracteres) <span className="text-danger">*</span>
              </label>
              <textarea
                rows={2}
                value={motivo}
                onChange={(e) => setMotivo(e.target.value)}
                className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
                required
              />
            </div>
          )}

          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setEditing(null)}>
              Fechar
            </Button>
            <Button type="submit" loading={busy}>
              Salvar alterações
            </Button>
          </div>
        </form>
      </Modal>

      <Modal
        open={Boolean(canceling)}
        onClose={() => setCanceling(null)}
        title="Cancelar apontamento"
        subtitle="O registro permanece no histórico com status CANCELADO (sem exclusão física)."
      >
        <form onSubmit={handleConfirmCancel} className="space-y-4">
          {errorMsg && <Alert variant="error">{errorMsg}</Alert>}

          <p className="text-sm text-neutral-dark">
            Tem certeza de que deseja cancelar este apontamento?
          </p>

          {isSupervisorCorrection && (
            <div>
              <label className="mb-1 block text-xs font-medium">
                Motivo do cancelamento (mín. 10 caracteres) <span className="text-danger">*</span>
              </label>
              <textarea
                rows={2}
                value={motivo}
                onChange={(e) => setMotivo(e.target.value)}
                className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
                required
              />
            </div>
          )}

          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setCanceling(null)}>
              Voltar
            </Button>
            <Button type="submit" variant="danger" loading={busy}>
              Confirmar cancelamento
            </Button>
          </div>
        </form>
      </Modal>
    </>
  );
}
