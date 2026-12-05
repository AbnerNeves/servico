"use client";

import React, { useState } from "react";
import { ArrowUpRight, Ban, Pencil } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Modal } from "@/components/ui/Modal";
import { formatDateTime, fromDateTimeLocalToIso, toDateTimeLocalValue } from "@/lib/date";
import { getFriendlyErrorMessage } from "@/lib/errors";
import { ApontamentoOut, CategoriaApontamento, PrioridadePendencia } from "@/lib/types";

export function ApontamentoList({
  apontamentos,
  canEdit,
  currentUserId,
  isSupervisor = false,
  isSupervisorCorrection,
  canPromoteToPendencia = false,
  onEdit,
  onCancel,
  onPromoteToPendencia,
}: {
  apontamentos: ApontamentoOut[];
  canEdit: boolean;
  currentUserId?: string;
  isSupervisor?: boolean;
  isSupervisorCorrection: boolean;
  canPromoteToPendencia?: boolean;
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
  onPromoteToPendencia?: (
    id: string,
    payload: {
      titulo: string;
      descricao: string;
      prioridade: PrioridadePendencia;
      prazo: string | null;
    }
  ) => Promise<void>;
}) {
  const [editing, setEditing] = useState<ApontamentoOut | null>(null);
  const [canceling, setCanceling] = useState<ApontamentoOut | null>(null);
  const [promoting, setPromoting] = useState<ApontamentoOut | null>(null);
  const [categoria, setCategoria] = useState<CategoriaApontamento>("ATIVIDADE");
  const [descricao, setDescricao] = useState("");
  const [ocorridoLocal, setOcorridoLocal] = useState("");
  const [motivo, setMotivo] = useState("");
  const [pendTitulo, setPendTitulo] = useState("");
  const [pendPrioridade, setPendPrioridade] = useState<PrioridadePendencia>("MEDIA");
  const [pendPrazo, setPendPrazo] = useState("");
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const canEditApontamento = (ap: ApontamentoOut) => {
    if (isSupervisorCorrection) return true;
    if (!canEdit) return false;
    return isSupervisor || !currentUserId || ap.autor_id === currentUserId;
  };

  const startPromote = (ap: ApontamentoOut) => {
    setErrorMsg(null);
    setPromoting(ap);
    const resumoTitulo = ap.descricao.trim().slice(0, 80);
    setPendTitulo(resumoTitulo.length >= 2 ? resumoTitulo : "Pendência do apontamento");
    setDescricao(ap.descricao);
    setPendPrioridade(ap.categoria === "OCORRENCIA" ? "ALTA" : "MEDIA");
    setPendPrazo("");
  };

  const handleConfirmPromote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!promoting || !onPromoteToPendencia) return;
    if (pendTitulo.trim().length < 2) {
      setErrorMsg("Informe um título com no mínimo 2 caracteres.");
      return;
    }
    setBusy(true);
    setErrorMsg(null);
    try {
      await onPromoteToPendencia(promoting.id, {
        titulo: pendTitulo.trim(),
        descricao: descricao.trim() || promoting.descricao,
        prioridade: pendPrioridade,
        prazo: pendPrazo ? fromDateTimeLocalToIso(pendPrazo) : null,
      });
      setPromoting(null);
    } catch (err) {
      setErrorMsg(getFriendlyErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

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

                {!isCanceled && (canEditApontamento(ap) || (canPromoteToPendencia && onPromoteToPendencia)) && (
                  <div className="flex flex-wrap items-center gap-1.5">
                    {canPromoteToPendencia && onPromoteToPendencia && (
                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() => startPromote(ap)}
                        title="Criar uma pendência do posto a partir deste apontamento"
                      >
                        <ArrowUpRight className="h-3.5 w-3.5" />
                        Virar pendência
                      </Button>
                    )}
                    {canEditApontamento(ap) && (
                      <>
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
                      </>
                    )}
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

      <Modal
        open={Boolean(promoting)}
        onClose={() => setPromoting(null)}
        title="Transformar apontamento em pendência"
        subtitle="Cria uma tarefa pendente no posto vinculada a este apontamento, preservando o registro original no caderno."
      >
        <form onSubmit={handleConfirmPromote} className="space-y-4">
          {errorMsg && <Alert variant="error">{errorMsg}</Alert>}

          <div>
            <label className="mb-1 block text-xs font-medium">Título da pendência *</label>
            <input
              type="text"
              value={pendTitulo}
              onChange={(e) => setPendTitulo(e.target.value)}
              className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
              required
              minLength={2}
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium">Prioridade</label>
              <select
                value={pendPrioridade}
                onChange={(e) => setPendPrioridade(e.target.value as PrioridadePendencia)}
                className="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-sm"
              >
                <option value="BAIXA">Baixa</option>
                <option value="MEDIA">Média</option>
                <option value="ALTA">Alta</option>
                <option value="CRITICA">Crítica</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Prazo (opcional)</label>
              <input
                type="datetime-local"
                value={pendPrazo}
                onChange={(e) => setPendPrazo(e.target.value)}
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

          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setPromoting(null)}>
              Cancelar
            </Button>
            <Button type="submit" loading={busy}>
              Criar pendência
            </Button>
          </div>
        </form>
      </Modal>
    </>
  );
}
