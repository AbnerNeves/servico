"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { formatDateTime } from "@/lib/date";
import { AuditoriaOut, PaginatedResponse } from "@/lib/types";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Modal } from "@/components/ui/Modal";
import { Pagination } from "@/components/ui/Pagination";

export default function AdminAuditoriaPage() {
  const { user } = useAuth();
  const [entidade, setEntidade] = useState("");
  const [acao, setAcao] = useState("");
  const [page, setPage] = useState(1);
  const [detail, setDetail] = useState<AuditoriaOut | null>(null);

  const params = new URLSearchParams({ page: String(page), page_size: "30" });
  if (entidade) params.set("entidade", entidade);
  if (acao) params.set("acao", acao);

  const { data, isLoading } = useQuery({
    queryKey: ["auditoria", entidade, acao, page],
    queryFn: () => apiFetch<PaginatedResponse<AuditoriaOut>>(`/auditoria?${params.toString()}`),
    enabled: user?.perfil === "SUPERVISOR",
  });

  if (user?.perfil !== "SUPERVISOR") {
    return <Alert variant="error">Acesso restrito ao perfil SUPERVISOR.</Alert>;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <ShieldCheck className="h-7 w-7 text-primary-dark" />
        <div>
          <h1 className="text-2xl font-bold text-neutral-dark">Trilha de Auditoria</h1>
          <p className="text-sm text-neutral-muted">
            Registro transacional e imutável de fechamentos, correções, redirecionamentos e ações
            administrativas.
          </p>
        </div>
      </div>

      <Card>
        <CardHeader title="Filtros" />
        <CardBody className="grid gap-3 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium">Entidade</label>
            <select
              value={entidade}
              onChange={(e) => {
                setEntidade(e.target.value);
                setPage(1);
              }}
              className="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-sm"
            >
              <option value="">Todas</option>
              <option value="caderno">Caderno</option>
              <option value="apontamento">Apontamento</option>
              <option value="pendencia">Pendência</option>
              <option value="usuario">Usuário</option>
              <option value="posto">Posto</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Ação</label>
            <select
              value={acao}
              onChange={(e) => {
                setAcao(e.target.value);
                setPage(1);
              }}
              className="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-sm"
            >
              <option value="">Todas</option>
              <option value="FECHAR_CADERNO">FECHAR_CADERNO</option>
              <option value="REABRIR_CADERNO">REABRIR_CADERNO</option>
              <option value="REDIRECIONAR_CADERNO">REDIRECIONAR_CADERNO</option>
              <option value="CORRIGIR_CADERNO">CORRIGIR_CADERNO</option>
              <option value="CORRIGIR_APONTAMENTO">CORRIGIR_APONTAMENTO</option>
              <option value="INCLUIR_APONTAMENTO_CORRETIVO">INCLUIR_APONTAMENTO_CORRETIVO</option>
              <option value="CANCELAR_APONTAMENTO_CORRETIVO">
                CANCELAR_APONTAMENTO_CORRETIVO
              </option>
              <option value="TRANSFERIR_PENDENCIA">TRANSFERIR_PENDENCIA</option>
            </select>
          </div>
        </CardBody>
      </Card>

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-surface-border bg-slate-50 text-xs uppercase text-neutral-muted">
              <tr>
                <th className="px-4 py-3">Data/Hora</th>
                <th className="px-4 py-3">Usuário</th>
                <th className="px-4 py-3">Ação</th>
                <th className="px-4 py-3">Entidade</th>
                <th className="px-4 py-3">Motivo</th>
                <th className="px-4 py-3 text-right">Detalhes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-border">
              {isLoading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-neutral-muted">
                    Carregando registros...
                  </td>
                </tr>
              ) : !data || data.items.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-neutral-muted">
                    Nenhum evento de auditoria encontrado.
                  </td>
                </tr>
              ) : (
                data.items.map((a) => (
                  <tr key={a.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 text-xs whitespace-nowrap">
                      {formatDateTime(a.criado_em)}
                    </td>
                    <td className="px-4 py-3 text-xs font-medium">{a.usuario.nome}</td>
                    <td className="px-4 py-3 font-mono text-xs text-primary-dark">{a.acao}</td>
                    <td className="px-4 py-3 text-xs">{a.entidade}</td>
                    <td className="px-4 py-3 max-w-xs truncate text-xs text-neutral-muted">
                      {a.motivo ?? "—"}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button variant="secondary" size="sm" onClick={() => setDetail(a)}>
                        Antes / Depois
                      </Button>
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

      <Modal
        open={Boolean(detail)}
        onClose={() => setDetail(null)}
        title={detail?.acao ?? ""}
        subtitle={detail ? `${detail.entidade} • ${formatDateTime(detail.criado_em)}` : ""}
        maxWidth="max-w-2xl"
      >
        {detail && (
          <div className="space-y-4 text-xs">
            <p>
              <strong>Responsável:</strong> {detail.usuario.nome} (@{detail.usuario.login})
            </p>
            {detail.motivo && (
              <div className="rounded-lg bg-accent-soft p-3 text-neutral-dark">
                <strong>Motivo:</strong> {detail.motivo}
              </div>
            )}
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <p className="mb-1 font-semibold text-neutral-muted">Dados antes</p>
                <pre className="max-h-64 overflow-auto rounded-lg bg-slate-900 p-3 text-[11px] text-slate-100">
                  {JSON.stringify(detail.dados_antes, null, 2)}
                </pre>
              </div>
              <div>
                <p className="mb-1 font-semibold text-neutral-muted">Dados depois</p>
                <pre className="max-h-64 overflow-auto rounded-lg bg-slate-900 p-3 text-[11px] text-slate-100">
                  {JSON.stringify(detail.dados_depois, null, 2)}
                </pre>
              </div>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
