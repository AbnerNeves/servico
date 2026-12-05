"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, CheckCircle2, Clock, User } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardBody } from "@/components/ui/Card";
import { formatDateTime } from "@/lib/date";
import { CadernoDetailOut } from "@/lib/types";

export function CustodyHeader({
  caderno,
  onReceber,
  recebendo,
}: {
  caderno: CadernoDetailOut;
  onReceber?: () => void;
  recebendo?: boolean;
}) {
  return (
    <Card>
      <CardBody className="space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant={caderno.status === "ABERTO" ? "aberto" : "fechado"} />
              <Link
                href={`/postos/${caderno.posto_id}`}
                className="text-sm font-semibold text-primary-dark hover:underline"
              >
                Posto: {caderno.posto.nome}
              </Link>
            </div>
            <h1 className="mt-2 text-xl font-bold text-neutral-dark">
              Caderno de {caderno.autor.nome}
            </h1>
            <p className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-neutral-muted">
              <span className="inline-flex items-center gap-1">
                <Clock className="h-3.5 w-3.5" />
                Aberto em: <strong>{formatDateTime(caderno.aberto_em)}</strong>
              </span>
              {caderno.fechado_em && (
                <span>
                  Fechado em: <strong>{formatDateTime(caderno.fechado_em)}</strong>
                  {caderno.usuario_fechamento &&
                    caderno.usuario_fechamento.id !== caderno.autor_id &&
                    ` (por ${caderno.usuario_fechamento.nome})`}
                </span>
              )}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {caderno.pode_receber && onReceber && (
              <Button variant="accent" onClick={onReceber} loading={recebendo}>
                <CheckCircle2 className="h-4 w-4" />
                Confirmar recebimento (ciência)
              </Button>
            )}
          </div>
        </div>

        <div className="grid gap-3 border-t border-surface-border pt-3 text-xs sm:grid-cols-3">
          <div className="rounded-lg bg-surface-page p-3">
            <p className="font-semibold text-neutral-muted">Destinatários</p>
            <p className="mt-1 flex items-center gap-1.5 text-neutral-dark">
              <User className="h-3.5 w-3.5 text-primary-dark" />
              Todos os usuários ativos do posto {caderno.posto.nome}
            </p>
          </div>

          <div className="rounded-lg bg-surface-page p-3">
            <p className="font-semibold text-neutral-muted">Status de ciência / recebimento</p>
            {caderno.recebido_em ? (
              <p className="mt-1 text-primary-dark font-medium">
                Recebido por <strong>{caderno.usuario_recebimento?.nome ?? "—"}</strong> em{" "}
                {formatDateTime(caderno.recebido_em)}
              </p>
            ) : caderno.status === "FECHADO" ? (
              <p className="mt-1 font-medium text-amber-800">Aguardando ciência do próximo turno</p>
            ) : (
              <p className="mt-1 text-neutral-muted">Caderno em andamento</p>
            )}
          </div>

          <div className="rounded-lg bg-surface-page p-3">
            <p className="font-semibold text-neutral-muted">Cadeia de custódia</p>
            {caderno.caderno_anterior ? (
              <Link
                href={`/cadernos/${caderno.caderno_anterior.id}`}
                className="mt-1 inline-flex items-center gap-1 font-medium text-info hover:underline"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                Anterior: {caderno.caderno_anterior.autor_nome} (
                {formatDateTime(caderno.caderno_anterior.fechado_em)})
              </Link>
            ) : (
              <p className="mt-1 text-neutral-muted">Primeiro caderno registrado neste posto</p>
            )}
          </div>
        </div>

        {caderno.resumo_fechamento && (
          <div className="rounded-lg border border-surface-border bg-slate-50 p-3.5">
            <p className="text-xs font-semibold uppercase tracking-wide text-neutral-muted">
              Resumo de fechamento
            </p>
            <p className="mt-1 whitespace-pre-wrap text-sm text-neutral-dark">
              {caderno.resumo_fechamento}
            </p>
          </div>
        )}
      </CardBody>
    </Card>
  );
}
