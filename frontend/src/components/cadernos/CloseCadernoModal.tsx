"use client";

import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Lock } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Modal } from "@/components/ui/Modal";
import { getFriendlyErrorMessage } from "@/lib/errors";

const closeSchema = z.object({
  resumo_fechamento: z
    .string()
    .trim()
    .min(5, "O resumo de fechamento é obrigatório (mínimo 5 caracteres)."),
});

type CloseFormValues = z.infer<typeof closeSchema>;

export function CloseCadernoModal({
  open,
  onClose,
  postoNome,
  pendenciasCount,
  onConfirm,
}: {
  open: boolean;
  onClose: () => void;
  postoNome: string;
  pendenciasCount: number;
  onConfirm: (resumo: string) => Promise<void>;
}) {
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<CloseFormValues>({
    resolver: zodResolver(closeSchema),
  });

  const handleClose = () => {
    setErrorMsg(null);
    reset();
    onClose();
  };

  const onSubmit = async (values: CloseFormValues) => {
    setErrorMsg(null);
    try {
      await onConfirm(values.resumo_fechamento);
      reset();
      onClose();
    } catch (err) {
      setErrorMsg(getFriendlyErrorMessage(err));
    }
  };

  return (
    <Modal
      open={open}
      onClose={handleClose}
      title="Fechar caderno de passagem de serviço"
      subtitle={`Posto: ${postoNome}`}
    >
      <div className="space-y-4">
        <Alert variant="warning" title="Ação irreversível para empregados">
          Após o fechamento, o caderno entra em modo somente leitura, todos os usuários ativos
          do posto <strong>{postoNome}</strong> serão notificados e será gravado um snapshot
          das <strong>{pendenciasCount}</strong> pendência(s) ativa(s) neste instante.
        </Alert>

        {errorMsg && <Alert variant="error">{errorMsg}</Alert>}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div>
            <label
              htmlFor="resumo_fechamento"
              className="mb-1 block text-sm font-medium text-neutral-dark"
            >
              Resumo de fechamento <span className="text-danger">*</span>
            </label>
            <textarea
              id="resumo_fechamento"
              rows={4}
              {...register("resumo_fechamento")}
              className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
              placeholder="Descreva o estado geral do posto ao final do turno (ex.: Sistemas operando normalmente; verificar pendência do CLP-02)."
            />
            {errors.resumo_fechamento && (
              <p className="mt-1 text-xs text-danger">{errors.resumo_fechamento.message}</p>
            )}
          </div>

          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={handleClose}>
              Cancelar
            </Button>
            <Button type="submit" loading={isSubmitting}>
              <Lock className="h-4 w-4" />
              Confirmar fechamento
            </Button>
          </div>
        </form>
      </div>
    </Modal>
  );
}
