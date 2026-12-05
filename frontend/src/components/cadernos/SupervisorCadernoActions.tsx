"use client";

import React, { useState } from "react";
import { ArrowRightLeft, FileEdit, RotateCcw, Shield } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Modal } from "@/components/ui/Modal";
import { getFriendlyErrorMessage } from "@/lib/errors";
import { CadernoDetailOut, PostoOut } from "@/lib/types";

export function SupervisorCadernoActions({
  caderno,
  postos,
  onCorrigirResumo,
  onRedirecionar,
  onReabrir,
}: {
  caderno: CadernoDetailOut;
  postos: PostoOut[];
  onCorrigirResumo: (resumo: string, motivo: string) => Promise<void>;
  onRedirecionar: (novoPostoId: string, motivo: string) => Promise<void>;
  onReabrir: (motivo: string) => Promise<void>;
}) {
  const [modal, setModal] = useState<"resumo" | "redirecionar" | "reabrir" | null>(null);
  const [resumo, setResumo] = useState(caderno.resumo_fechamento ?? "");
  const [novoPostoId, setNovoPostoId] = useState("");
  const [motivo, setMotivo] = useState("");
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const openModal = (kind: "resumo" | "redirecionar" | "reabrir") => {
    setErrorMsg(null);
    setMotivo("");
    setResumo(caderno.resumo_fechamento ?? "");
    const outros = postos.filter((p) => p.ativo && p.id !== caderno.posto_id);
    setNovoPostoId(outros[0]?.id ?? "");
    setModal(kind);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (motivo.trim().length < 10) {
      setErrorMsg("Informe um motivo com no mínimo 10 caracteres.");
      return;
    }
    setBusy(true);
    setErrorMsg(null);
    try {
      if (modal === "resumo") {
        await onCorrigirResumo(resumo.trim(), motivo.trim());
      } else if (modal === "redirecionar") {
        await onRedirecionar(novoPostoId, motivo.trim());
      } else if (modal === "reabrir") {
        await onReabrir(motivo.trim());
      }
      setModal(null);
    } catch (err) {
      setErrorMsg(getFriendlyErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <Card className="border-info/40">
        <CardHeader
          title="Ações de Supervisor (Auditoria Obrigatória)"
          subtitle="Todas as alterações em cadernos fechados exigem justificativa e são gravadas na auditoria."
          action={<Shield className="h-5 w-5 text-info" />}
        />
        <CardBody className="flex flex-wrap gap-2">
          <Button variant="secondary" size="sm" onClick={() => openModal("resumo")}>
            <FileEdit className="h-4 w-4" />
            Corrigir resumo
          </Button>
          <Button variant="secondary" size="sm" onClick={() => openModal("redirecionar")}>
            <ArrowRightLeft className="h-4 w-4" />
            Redirecionar posto
          </Button>
          <Button variant="accent" size="sm" onClick={() => openModal("reabrir")}>
            <RotateCcw className="h-4 w-4" />
            Reabrir caderno
          </Button>
        </CardBody>
      </Card>

      <Modal
        open={modal !== null}
        onClose={() => setModal(null)}
        title={
          modal === "resumo"
            ? "Corrigir resumo de fechamento"
            : modal === "redirecionar"
            ? "Redirecionar caderno fechado para outro posto"
            : "Reabrir caderno fechado"
        }
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          {errorMsg && <Alert variant="error">{errorMsg}</Alert>}

          {modal === "resumo" && (
            <div>
              <label className="mb-1 block text-xs font-medium">Resumo de fechamento</label>
              <textarea
                rows={4}
                value={resumo}
                onChange={(e) => setResumo(e.target.value)}
                className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
                required
              />
            </div>
          )}

          {modal === "redirecionar" && (
            <div>
              <label className="mb-1 block text-xs font-medium">Posto de destino</label>
              <select
                value={novoPostoId}
                onChange={(e) => setNovoPostoId(e.target.value)}
                className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
                required
              >
                {postos
                  .filter((p) => p.ativo && p.id !== caderno.posto_id)
                  .map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.nome}
                    </option>
                  ))}
              </select>
            </div>
          )}

          {modal === "reabrir" && (
            <Alert variant="warning">
              Ao reabrir, o fechamento, a ciência e o snapshot atual serão limpos (o estado
              anterior ficará preservado integralmente na auditoria).
            </Alert>
          )}

          <div>
            <label className="mb-1 block text-xs font-medium">
              Motivo (mín. 10 caracteres) <span className="text-danger">*</span>
            </label>
            <textarea
              rows={3}
              value={motivo}
              onChange={(e) => setMotivo(e.target.value)}
              className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
              placeholder="Descreva a justificativa operacional para registro de auditoria..."
              required
            />
          </div>

          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setModal(null)}>
              Cancelar
            </Button>
            <Button type="submit" loading={busy}>
              Confirmar
            </Button>
          </div>
        </form>
      </Modal>
    </>
  );
}
