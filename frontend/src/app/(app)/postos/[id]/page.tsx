"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Eye } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { formatDateTime } from "@/lib/date";
import {
  CadernoListItem,
  PaginatedResponse,
  PendenciaOut,
  PostoOut,
} from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Pagination } from "@/components/ui/Pagination";
import { PendenciasPanel } from "@/components/pendencias/PendenciasPanel";

export default function PostoDetalhePage() {
  const params = useParams<{ id: string }>();
  const postoId = params.id;
  const { user } = useAuth();
  const [page, setPage] = useState(1);
  const [filtroPendencia, setFiltroPendencia] = useState<string>("PENDENTE");

  const isSupervisor = user?.perfil === "SUPERVISOR";

  const { data: posto } = useQuery({
    queryKey: ["posto", postoId],
    queryFn: () => apiFetch<PostoOut>(`/postos/${postoId}`),
    enabled: Boolean(postoId),
  });

  const { data: postos = [] } = useQuery({
    queryKey: ["postos"],
    queryFn: () => apiFetch<PostoOut[]>("/postos"),
    enabled: isSupervisor,
  });

  const { data: timeline } = useQuery({
    queryKey: ["posto-cadernos", postoId, page],
    queryFn: () =>
      apiFetch<PaginatedResponse<CadernoListItem>>(
        `/postos/${postoId}/cadernos?page=${page}&page_size=20`
      ),
    enabled: Boolean(postoId),
  });

  const statusQuery = filtroPendencia ? `?status=${filtroPendencia}` : "";
  const { data: pendencias = [] } = useQuery({
    queryKey: ["pendencias", postoId, filtroPendencia],
    queryFn: () => apiFetch<PendenciaOut[]>(`/postos/${postoId}/pendencias${statusQuery}`),
    enabled: Boolean(postoId),
  });

  const canMutate = Boolean(posto?.ativo) && (isSupervisor || user?.posto_id === postoId);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link
            href="/postos"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-neutral-muted hover:text-neutral-dark"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Todos os postos
          </Link>
          <div className="mt-1 flex items-center gap-3">
            <h1 className="text-2xl font-bold text-neutral-dark">
              {posto?.nome ?? "Carregando..."}
            </h1>
            {posto && <Badge variant={posto.ativo ? "ativo" : "inativo"} />}
          </div>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <Card>
            <CardHeader
              title="Linha do tempo de cadernos"
              subtitle="Cadeia cronológica das passagens de serviço realizadas neste posto."
            />
            <CardBody>
              {!timeline || timeline.items.length === 0 ? (
                <p className="py-8 text-center text-sm text-neutral-muted">
                  Nenhum caderno registrado neste posto.
                </p>
              ) : (
                <ol className="relative space-y-6 border-l-2 border-primary/40 pl-6">
                  {timeline.items.map((c) => (
                    <li key={c.id} className="relative">
                      <span
                        className={`absolute -left-[31px] top-1.5 h-3.5 w-3.5 rounded-full border-2 ${
                          c.status === "ABERTO"
                            ? "border-primary bg-primary"
                            : "border-primary-dark bg-white"
                        }`}
                      />
                      <div className="rounded-lg border border-surface-border bg-white p-4 shadow-sm">
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div>
                            <div className="flex items-center gap-2">
                              <Badge variant={c.status === "ABERTO" ? "aberto" : "fechado"} />
                              <span className="font-semibold text-neutral-dark">
                                {c.autor.nome}
                              </span>
                            </div>
                            <p className="mt-1 text-xs text-neutral-muted">
                              {formatDateTime(c.aberto_em)}
                              {c.fechado_em ? ` → ${formatDateTime(c.fechado_em)}` : " (em aberto)"}
                            </p>
                          </div>
                          <Link href={`/cadernos/${c.id}`}>
                            <Button variant="secondary" size="sm">
                              <Eye className="h-3.5 w-3.5" />
                              Abrir
                            </Button>
                          </Link>
                        </div>

                        {c.resumo_fechamento && (
                          <p className="mt-2.5 line-clamp-3 text-xs text-neutral-dark">
                            {c.resumo_fechamento}
                          </p>
                        )}

                        {c.status === "FECHADO" && (
                          <p className="mt-2 text-[11px] text-neutral-muted">
                            Ciência:{" "}
                            {c.recebido_em ? (
                              <span className="font-medium text-primary-dark">
                                {c.usuario_recebimento?.nome} em {formatDateTime(c.recebido_em)}
                              </span>
                            ) : (
                              <span className="font-medium text-amber-700">Aguardando</span>
                            )}
                          </p>
                        )}
                      </div>
                    </li>
                  ))}
                </ol>
              )}
            </CardBody>
            {timeline && (
              <Pagination
                page={timeline.page}
                pageSize={timeline.page_size}
                total={timeline.total}
                onPageChange={setPage}
              />
            )}
          </Card>
        </div>

        <div className="space-y-3">
          <div className="flex items-center justify-end gap-2">
            <label className="text-xs font-medium text-neutral-muted">Status:</label>
            <select
              value={filtroPendencia}
              onChange={(e) => setFiltroPendencia(e.target.value)}
              className="rounded-lg border border-surface-border bg-white px-2.5 py-1.5 text-xs"
            >
              <option value="PENDENTE">Pendentes</option>
              <option value="CONCLUIDO">Concluídas</option>
              <option value="CANCELADO">Canceladas</option>
              <option value="">Todas</option>
            </select>
          </div>

          <PendenciasPanel
            postoId={postoId}
            postoNome={posto?.nome ?? ""}
            pendencias={pendencias}
            canMutate={canMutate}
            isSupervisor={isSupervisor}
            postos={postos}
            invalidateKeys={[
              ["pendencias", postoId, filtroPendencia],
              ["posto", postoId],
            ]}
          />
        </div>
      </div>
    </div>
  );
}
