"use client";

import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Modal } from "@/components/ui/Modal";
import { fromDateTimeLocalToIso, toDateTimeLocalValue } from "@/lib/date";
import { getFriendlyErrorMessage } from "@/lib/errors";
import { PendenciaOut, PrioridadePendencia } from "@/lib/types";

const schema = z.object({
  titulo: z.string().trim().min(2, "Informe um título com no mínimo 2 caracteres."),
  descricao: z.string().trim().min(1, "Informe a descrição da pendência."),
  prioridade: z.enum(["BAIXA", "MEDIA", "ALTA", "CRITICA"]),
  prazo: z.string().optional(),
});

type FormValues = z.infer<typeof schema>;

export function PendenciaModal({
  open,
  onClose,
  initial,
  onSave,
}: {
  open: boolean;
  onClose: () => void;
  initial?: PendenciaOut | null;
  onSave: (payload: {
    titulo: string;
    descricao: string;
    prioridade: PrioridadePendencia;
    prazo: string | null;
    limpar_prazo?: boolean;
  }) => Promise<void>;
}) {
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    values: {
      titulo: initial?.titulo ?? "",
      descricao: initial?.descricao ?? "",
      prioridade: initial?.prioridade ?? "MEDIA",
      prazo: initial?.prazo ? toDateTimeLocalValue(new Date(initial.prazo)) : "",
    },
  });

  const onSubmit = async (values: FormValues) => {
    setErrorMsg(null);
    try {
      await onSave({
        titulo: values.titulo,
        descricao: values.descricao,
        prioridade: values.prioridade,
        prazo: values.prazo ? fromDateTimeLocalToIso(values.prazo) : null,
        limpar_prazo: Boolean(initial && !values.prazo),
      });
      onClose();
    } catch (err) {
      setErrorMsg(getFriendlyErrorMessage(err));
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={initial ? "Editar pendência" : "Nova pendência do posto"}
    >
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        {errorMsg && <Alert variant="error">{errorMsg}</Alert>}

        <div>
          <label className="mb-1 block text-xs font-medium">Título</label>
          <input
            type="text"
            {...register("titulo")}
            className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
            placeholder="Ex.: Substituir cartão de entrada analógica AI-02"
          />
          {errors.titulo && <p className="mt-1 text-xs text-danger">{errors.titulo.message}</p>}
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium">Prioridade</label>
            <select
              {...register("prioridade")}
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
              {...register("prazo")}
              className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium">Descrição</label>
          <textarea
            rows={4}
            {...register("descricao")}
            className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
            placeholder="Detalhe o contexto técnico e o que precisa ser executado..."
          />
          {errors.descricao && (
            <p className="mt-1 text-xs text-danger">{errors.descricao.message}</p>
          )}
        </div>

        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose}>
            Cancelar
          </Button>
          <Button type="submit" loading={isSubmitting}>
            Salvar pendência
          </Button>
        </div>
      </form>
    </Modal>
  );
}
