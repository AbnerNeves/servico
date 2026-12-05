"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Eye, Search } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDateTime } from "@/lib/date";
import { CadernoListItem, PaginatedResponse, PostoOut } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Pagination } from "@/components/ui/Pagination";

export default function CadernosListPage() {
  const [postoId, setPostoId] = useState("");
  const [status, setStatus] = useState("FECHADO");
  const [dataInicio, setDataInicio] = useState("");
  const [dataFim, setDataFim] = useState("");
  const [page, setPage] = useState(1);

  const { data: postos = [] } = useQuery({
    queryKey: ["postos"],
    queryFn: () => apiFetch<PostoOut[]>("/postos"),
  });

  const params = new URLSearchParams();
  params.set("page", String(page));
  params.set("page_size", "20");
  if (postoId) params.set("posto_id", postoId);
  if (status) params.set("status", status);
  if (dataInicio) params.set("data_inicio", new Date(`${dataInicio}T00:00:00`).toISOString());
  if (dataFim) params.set("data_fim", new Date(`${dataFim}T23:59:59`).toISOString());

  const { data, isLoading } = useQuery({
    queryKey: ["cadernos-lista", postoId, status, dataInicio, dataFim, page],
    queryFn: () => apiFetch<PaginatedResponse<CadernoListItem>>(`/cadernos?${params.toString()}`),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-neutral-dark">Cadernos de Passagem</h1>
        <p className="text-sm text-neutral-muted">
          Consulte cadernos fechados e em andamento de todos os postos da equipe.
        </p>
      </div>

      <Card>
        <CardHeader title="Filtros de busca" action={<Search className="h-4 w-4 text-neutral-muted" />} />
        <CardBody className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="mb-1 block text-xs font-medium text-neutral-dark">Posto</label>
            <select
              value={postoId}
              onChange={(e) => {
                setPostoId(e.target.value);
                setPage(1);
              }}
              className="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-sm"
            >
              <option value="">Todos os postos</option>
              {postos.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.nome}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-neutral-dark">Status</label>
            <select
              value={status}
              onChange={(e) => {
                setStatus(e.target.value);
                setPage(1);
              }}
              className="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-sm"
            >
              <option value="">Todos</option>
              <option value="FECHADO">Fechados</option>
              <option value="ABERTO">Abertos</option>
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-neutral-dark">Aberto de</label>
            <input
              type="date"
              value={dataInicio}
              onChange={(e) => {
                setDataInicio(e.target.value);
                setPage(1);
              }}
              className="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-neutral-dark">Aberto até</label>
            <input
              type="date"
              value={dataFim}
              onChange={(e) => {
                setDataFim(e.target.value);
                setPage(1);
              }}
              className="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-sm"
            />
          </div>
        </CardBody>
      </Card>

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="sticky top-0 border-b border-surface-border bg-slate-50 text-xs uppercase text-neutral-muted">
              <tr>
                <th className="px-4 py-3">Posto</th>
                <th className="px-4 py-3">Autor</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Período</th>
                <th className="px-4 py-3">Ciência</th>
                <th className="px-4 py-3 text-right">Ação</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-border">
              {isLoading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-neutral-muted">
                    Carregando cadernos...
                  </td>
                </tr>
              ) : !data || data.items.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-neutral-muted">
                    Nenhum caderno encontrado com os filtros aplicados.
                  </td>
                </tr>
              ) : (
                data.items.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-neutral-dark">{c.posto.nome}</td>
                    <td className="px-4 py-3">{c.autor.nome}</td>
                    <td className="px-4 py-3">
                      <Badge variant={c.status === "ABERTO" ? "aberto" : "fechado"} />
                    </td>
                    <td className="px-4 py-3 text-xs text-neutral-muted">
                      <div>{formatDateTime(c.aberto_em)}</div>
                      {c.fechado_em && <div>→ {formatDateTime(c.fechado_em)}</div>}
                    </td>
                    <td className="px-4 py-3 text-xs">
                      {c.recebido_em ? (
                        <span className="font-medium text-primary-dark">
                          {c.usuario_recebimento?.nome} ({formatDateTime(c.recebido_em)})
                        </span>
                      ) : c.status === "FECHADO" ? (
                        <span className="text-amber-700">Aguardando</span>
                      ) : (
                        <span className="text-neutral-muted">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link href={`/cadernos/${c.id}`}>
                        <Button variant="secondary" size="sm">
                          <Eye className="h-3.5 w-3.5" />
                          Abrir
                        </Button>
                      </Link>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        {data && (
          <Pagination
            page={data.page}
            pageSize={data.page_size}
            total={data.total}
            onPageChange={setPage}
          />
        )}
      </Card>
    </div>
  );
}
