"use client";

import React from "react";
import { useRouter } from "next/navigation";
import { AlertTriangle, BookOpen, Eye } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Modal } from "@/components/ui/Modal";

export interface OpenCadernoConflict {
  cadernoId: string;
  autorNome: string;
  ehProprioAutor: boolean;
  mensagem: string;
}

export function OpenCadernoConflictModal({
  conflict,
  onClose,
}: {
  conflict: OpenCadernoConflict | null;
  onClose: () => void;
}) {
  const router = useRouter();

  if (!conflict) return null;

  return (
    <Modal
      open={Boolean(conflict)}
      onClose={onClose}
      title="Já existe um caderno aberto neste posto"
      subtitle="Regra operacional: apenas um caderno pode permanecer aberto por posto."
    >
      <div className="space-y-4">
        <div className="flex items-start gap-3 rounded-lg border border-amber-400 bg-accent-soft p-4">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
          <div className="text-sm text-neutral-dark">
            <p className="font-semibold">{conflict.mensagem}</p>
            {conflict.autorNome && !conflict.ehProprioAutor && (
              <p className="mt-1 text-xs text-neutral-muted">
                Autor atual: <strong>{conflict.autorNome}</strong>
              </p>
            )}
          </div>
        </div>

        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose}>
            Cancelar
          </Button>
          <Button
            onClick={() => {
              onClose();
              router.push(`/cadernos/${conflict.cadernoId}`);
            }}
          >
            {conflict.ehProprioAutor ? (
              <>
                <BookOpen className="h-4 w-4" />
                Continuar caderno existente
              </>
            ) : (
              <>
                <Eye className="h-4 w-4" />
                Ver caderno (somente leitura)
              </>
            )}
          </Button>
        </div>
      </div>
    </Modal>
  );
}
