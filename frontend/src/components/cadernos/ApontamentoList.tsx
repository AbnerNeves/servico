"use client";

import React, { useMemo, useState } from "react";
import { ArrowUpRight, Ban, CalendarDays, ExternalLink, Pencil } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Modal } from "@/components/ui/Modal";
import {
  formatDateTime,
  formatDayGroupKey,
  formatDayGroupLabel,
  formatTime,
  fromDateTimeLocalToIso,
  toDateTimeLocalValue,
} from "@/lib/date";
import { getFriendlyErrorMessage } from "@/lib/errors";
import { ApontamentoOut, CategoriaApontamento, PrioridadePendencia } from "@/lib/types";

interface ApontamentoDayGroup {
  dayKey: string;
  dayLabel: string;
  items: ApontamentoOut[];
}

export function groupApontamentosByDay(apontamentos: ApontamentoOut[]): ApontamentoDayGroup[] {
  const groups: ApontamentoDayGroup[] = [];
  const map = new Map<string, ApontamentoDayGroup>();

  for (const ap of apontamentos) {
    const key = formatDayGroupKey(ap.ocorrido_em);
    let group = map.get(key);
    if (!group) {
      group = {
        dayKey: key,
        dayLabel: formatDayGroupLabel(ap.ocorrido_em),
        items: [],
      };
      map.set(key, group);
      groups.push(group);
    }
    group.items.push(ap);
  }
  return groups;
}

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
      link?: string | null;
      limpar_link?: boolean;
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
  const [link, setLink] = useState("");
  const [ocorridoLocal, setOcorridoLocal] = useState("");
  const [motivo, setMotivo] = useState("");
  const [pendTitulo, setPendTitulo] = useState("");
  const [pendPrioridade, setPendPrioridade] = useState<PrioridadePendencia>("MEDIA");
  const [pendPrazo, setPendPrazo] = useState("");
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const groupedByDay = useMemo(() => groupApontamentosByDay(apontamentos), [apontamentos]);

  const canEditApontamento = (ap: ApontamentoOut) => {
    if (isSupervisorCorrection) return true;
    if (!canEdit) return false;
    return isSupervisor || !currentUserId || ap.autor_id === currentUserId;
  };

  const startEdit = (ap: ApontamentoOut) => {
    setErrorMsg(null);
    setEditing(ap);
    setCategoria(ap.categoria);
    setDescricao(ap.descricao);
    setLink(ap.link ?? "");
    setOcorridoLocal(toDateTimeLocalValue(new Date(ap.ocorrido_em)));
    setMotivo("");
  };

  const startCancel = (ap: ApontamentoOut) => {
    setErrorMsg(null);
    setCanceling(ap);
    setMotivo("");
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

  const handleSaveEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editing) return;
    if (isSupervisorCorrection && motivo.trim().length < 10) {
      setErrorMsg("Informe um motivo com no mínimo 10 caracteres.");
      return;
    }
    const trimmedLink = link.trim();
    if (trimmedLink) {
      try {
        const parsed = new URL(trimmedLink);
        if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
          setErrorMsg("O link deve iniciar com http:// ou https://.");
          return;
        }
      } catch {
        setErrorMsg("Informe uma URL válida iniciando com http:// ou https://.");
        return;
      }
    }

    setBusy(true);
    setErrorMsg(null);
    try {
      await onEdit(editing.id, {
        categoria,
        descricao: descricao.trim(),
        link: trimmedLink || null,
        limpar_link: Boolean(editing.link && !trimmedLink),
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

  if (apontamentos.length === 0) {
    return (
      <p className="py-6 text-center text-sm text-neutral-muted">
        Nenhum apontamento registrado neste caderno até o momento.
      </p>
    );
  }

  return (
    <>
      <div className="space-y-6">
        {groupedByDay.map((group) => (
          <section key={group.dayKey} aria-label={group.dayLabel} className="space-y-3">
            <div className="flex items-center justify-between gap-2 rounded-lg border border-surface-border bg-surface-page px-3.5 py-2">
              <div className="flex items-center gap-2 text-xs font-semibold text-neutral-dark">
                <CalendarDays className="h-4 w-4 text-primary-dark" aria-hidden="true" />
                <span>{group.dayLabel}</span>
              </div>
              <span className="text-xs text-neutral-muted">
                {group.items.length} {group.items.length === 1 ? "apontamento" : "apontamentos"}
              </span>
            </div>

            <div className="divide-y divide-surface-border rounded-lg border border-surface-border bg-white px-4">
              {group.items.map((ap) => {
                const isCanceled = ap.status === "CANCELADO";
                const badgeKey = ap.categoria.toLowerCase() as
                  | "atividade"
                  | "ocorrencia"
                  | "informacao";

                return (
                  <div key={ap.id} className={`py-4 ${isCanceled ? "opacity-60" : ""}`}>
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant={badgeKey} />
                        {isCanceled && <Badge variant="cancelado" />}
                        <span className="text-xs font-semibold text-neutral-dark">
                          {formatTime(ap.ocorrido_em)}
                        </span>
                        <span className="text-xs text-neutral-muted">
                          • Registrado por {ap.autor.nome} em {formatDateTime(ap.registrado_em)}
                        </span>
                      </div>

                      {!isCanceled &&
                        (canEditApontamento(ap) ||
                          (canPromoteToPendencia && onPromoteToPendencia)) && (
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

                    {ap.link && (
                      <div className="mt-2">
                        <a
                          href={ap.link}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex max-w-full items-center gap-1.5 rounded-md border border-info/30 bg-info-soft px-2.5 py-1 text-xs font-medium text-info hover:underline"
                        >
                          <ExternalLink className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                          <span className="truncate">{ap.link}</span>
                        </a>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </section>
        ))}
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

          <div>
            <label className="mb-1 block text-xs font-medium">Link de referência (opcional)</label>
            <input
              type="url"
              value={link}
              onChange={(e) => setLink(e.target.value)}
              className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
              placeholder="https://exemplo.empresa.com/ordem-servico/123"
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
