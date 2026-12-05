"use client";

import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Plus } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { fromDateTimeLocalToIso, toDateTimeLocalValue } from "@/lib/date";
import { getFriendlyErrorMessage } from "@/lib/errors";
import { CategoriaApontamento } from "@/lib/types";

const apontamentoSchema = z.object({
  categoria: z.enum(["ATIVIDADE", "OCORRENCIA", "INFORMACAO", "MANUTENCAO"]),
  ocorrido_em: z.string().min(1, "Informe a data/hora da ocorrência."),
  descricao: z.string().trim().min(1, "A descrição é obrigatória."),
  motivo: z.string().optional(),
});

type FormValues = z.infer<typeof apontamentoSchema>;

export function ApontamentoForm({
  requireMotivo = false,
  onSubmitApontamento,
}: {
  requireMotivo?: boolean;
  onSubmitApontamento: (payload: {
    categoria: CategoriaApontamento;
    ocorrido_em: string;
    descricao: string;
    motivo?: string;
  }) => Promise<void>;
}) {
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(apontamentoSchema),
    defaultValues: {
      categoria: "ATIVIDADE",
      ocorrido_em: toDateTimeLocalValue(new Date()),
      descricao: "",
      motivo: "",
    },
  });

  const onSubmit = async (values: FormValues) => {
    setErrorMsg(null);
    if (requireMotivo && (values.motivo ?? "").trim().length < 10) {
      setErrorMsg("Informe um motivo com no mínimo 10 caracteres para inclusão corretiva.");
      return;
    }
    try {
      await onSubmitApontamento({
        categoria: values.categoria,
        ocorrido_em: fromDateTimeLocalToIso(values.ocorrido_em),
        descricao: values.descricao,
        motivo: requireMotivo ? values.motivo?.trim() : undefined,
      });
      reset({
        categoria: values.categoria,
        ocorrido_em: toDateTimeLocalValue(new Date()),
        descricao: "",
        motivo: "",
      });
    } catch (err) {
      setErrorMsg(getFriendlyErrorMessage(err));
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-3">
      {errorMsg && <Alert variant="error">{errorMsg}</Alert>}

      <div className="grid gap-3 sm:grid-cols-2">
        <div>
          <label className="mb-1 block text-xs font-medium text-neutral-dark">Categoria</label>
          <select
            {...register("categoria")}
            className="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-sm"
          >
            <option value="ATIVIDADE">Atividade</option>
            <option value="OCORRENCIA">Ocorrência</option>
            <option value="INFORMACAO">Informação</option>
            <option value="MANUTENCAO">Manutenção</option>
          </select>
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-neutral-dark">
            Ocorrido em
          </label>
          <input
            type="datetime-local"
            {...register("ocorrido_em")}
            className="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-sm"
          />
          {errors.ocorrido_em && (
            <p className="mt-1 text-xs text-danger">{errors.ocorrido_em.message}</p>
          )}
        </div>
      </div>

      <div>
        <label className="mb-1 block text-xs font-medium text-neutral-dark">Descrição</label>
        <textarea
          rows={3}
          {...register("descricao")}
          className="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-sm"
          placeholder="Descreva a atividade executada, ocorrência observada ou informação relevante..."
        />
        {errors.descricao && (
          <p className="mt-1 text-xs text-danger">{errors.descricao.message}</p>
        )}
      </div>

      {requireMotivo && (
        <div>
          <label className="mb-1 block text-xs font-medium text-neutral-dark">
            Motivo da inclusão corretiva (auditoria, mín. 10 caracteres){" "}
            <span className="text-danger">*</span>
          </label>
          <input
            type="text"
            {...register("motivo")}
            className="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-sm"
            placeholder="Justificativa detalhada para auditoria..."
          />
        </div>
      )}

      <div className="flex justify-end">
        <Button type="submit" loading={isSubmitting}>
          <Plus className="h-4 w-4" />
          {requireMotivo ? "Incluir apontamento corretivo" : "Registrar apontamento"}
        </Button>
      </div>
    </form>
  );
}
