"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, Bell, BookOpen, PlusCircle } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { formatDateTime } from "@/lib/date";
import { ApiError, getFriendlyErrorMessage } from "@/lib/errors";
import {
  CadernoDetailOut,
  CadernoListItem,
  NotificacoesResponse,
  PendenciaOut,
  PostoOut,
} from "@/lib/types";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import {
  OpenCadernoConflict,
  OpenCadernoConflictModal,
} from "@/components/cadernos/OpenCadernoConflictModal";
import { PendenciasPanel } from "@/components/pendencias/PendenciasPanel";

export default function InicioPage() {
  const { user } = useAuth();
  const router = useRouter();
  const queryClient = useQueryClient();
  const [selectedPostoId, setSelectedPostoId] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [conflict, setConflict] = useState<OpenCadernoConflict | null>(null);

  const isSupervisor = user?.perfil === "SUPERVISOR";

  const { data: postos = [] } = useQuery({
    queryKey: ["postos"],
    queryFn: () => apiFetch<PostoOut[]>("/postos"),
  });

  const { data: meusAbertos = [] } = useQuery({
    queryKey: ["cadernos-meus-abertos"],
    queryFn: () => apiFetch<CadernoListItem[]>("/cadernos/meus-abertos"),
  });

  const activePostos = postos.filter((p) => p.ativo);
  const postoAtualId = isSupervisor
    ? selectedPostoId || activePostos[0]?.id || ""
    : user?.posto_id || "";
  const postoAtualNome =
    postos.find((p) => p.id === postoAtualId)?.nome ?? user?.posto?.nome ?? "";

  const { data: pendencias = [] } = useQuery({
    queryKey: ["pendencias", postoAtualId, "PENDENTE"],
    queryFn: () =>
      apiFetch<PendenciaOut[]>(`/postos/${postoAtualId}/pendencias?status=PENDENTE`),
    enabled: Boolean(postoAtualId),
  });

  const { data: notificacoes } = useQuery({
    queryKey: ["notificacoes"],
    queryFn: () => apiFetch<NotificacoesResponse>("/notificacoes?limit=10"),
  });

  const abrirMutation = useMutation({
    mutationFn: (postoId?: string) =>
      apiFetch<CadernoDetailOut>("/cadernos", {
        method: "POST",
        body: JSON.stringify(postoId ? { posto_id: postoId } : {}),
      }),
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: ["cadernos-meus-abertos"] });
      queryClient.invalidateQueries({ queryKey: ["postos"] });
      const query = created.aviso_recebimento
        ? `?aviso=${encodeURIComponent(created.aviso_recebimento)}`
        : "";
      router.push(`/cadernos/${created.id}${query}`);
    },
    onError: (err) => {
      if (err instanceof ApiError && err.codigo === "CADERNO_ABERTO_NO_POSTO") {
        setConflict({
          cadernoId: String(err.detalhes.caderno_id ?? ""),
          autorNome: String(err.detalhes.autor_nome ?? ""),
          ehProprioAutor: Boolean(err.detalhes.eh_proprio_autor),
          mensagem: err.message,
        });
      } else {
        setErrorMsg(getFriendlyErrorMessage(err));
      }
    },
  });

  const handleAbrir = () => {
    setErrorMsg(null);
    if (isSupervisor) {
      if (!postoAtualId) {
        setErrorMsg("Selecione um posto ativo para abrir um caderno.");
        return;
      }
      abrirMutation.mutate(postoAtualId);
    } else {
      abrirMutation.mutate(undefined);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-neutral-dark">
            Olá, {user?.nome}
          </h1>
          <p className="text-sm text-neutral-muted">
            {isSupervisor
              ? "Visão de Supervisão — acompanhe todos os postos, cadernos e auditoria."
              : `Posto vinculado: ${user?.posto?.nome ?? "—"}`}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {isSupervisor && activePostos.length > 0 && (
            <select
              aria-label="Selecionar posto"
              value={postoAtualId}
              onChange={(e) => setSelectedPostoId(e.target.value)}
              className="rounded-lg border border-surface-border bg-white px-3 py-2 text-sm"
            >
              {activePostos.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.nome}
                </option>
              ))}
            </select>
          )}
          <Button onClick={handleAbrir} loading={abrirMutation.isPending}>
            <PlusCircle className="h-4 w-4" />
            Abrir caderno
          </Button>
        </div>
      </div>

      {errorMsg && <Alert variant="error">{errorMsg}</Alert>}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <Card>
            <CardHeader
              title="Seu(s) caderno(s) em andamento"
              subtitle="Continue registrando atividades do turno atual ou abra um novo caderno."
            />
            <CardBody>
              {meusAbertos.length === 0 ? (
                <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-surface-border bg-surface-page py-8 text-center">
                  <BookOpen className="h-8 w-8 text-neutral-muted" />
                  <p className="mt-2 text-sm font-medium text-neutral-dark">
                    Você não possui caderno aberto no momento
                  </p>
                  <p className="mt-1 text-xs text-neutral-muted">
                    Clique em &quot;Abrir caderno&quot; para iniciar a passagem de serviço do seu
                    turno.
                  </p>
                  <Button
                    className="mt-4"
                    size="sm"
                    onClick={handleAbrir}
                    loading={abrirMutation.isPending}
                  >
                    <PlusCircle className="h-4 w-4" />
                    Abrir caderno agora
                  </Button>
                </div>
              ) : (
                <div className="space-y-3">
                  {meusAbertos.map((c) => (
                    <div
                      key={c.id}
                      className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-primary/30 bg-primary-soft/50 p-4"
                    >
                      <div>
                        <div className="flex items-center gap-2">
                          <Badge variant="aberto" />
                          <span className="font-semibold text-neutral-dark">
                            Posto: {c.posto.nome}
                          </span>
                        </div>
                        <p className="mt-1 text-xs text-neutral-muted">
                          Aberto em {formatDateTime(c.aberto_em)}
                        </p>
                      </div>
                      <Link href={`/cadernos/${c.id}`}>
                        <Button size="sm">
                          Continuar caderno
                          <ArrowRight className="h-4 w-4" />
                        </Button>
                      </Link>
                    </div>
                  ))}
                </div>
              )}
            </CardBody>
          </Card>

          {postoAtualId && (
            <PendenciasPanel
              postoId={postoAtualId}
              postoNome={postoAtualNome}
              pendencias={pendencias}
              canMutate={isSupervisor || user?.posto_id === postoAtualId}
              isSupervisor={isSupervisor}
              postos={postos}
              invalidateKeys={[["pendencias", postoAtualId, "PENDENTE"]]}
            />
          )}
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader
              title="Notificações recentes"
              subtitle={`${notificacoes?.nao_lidas_count ?? 0} não lida(s)`}
              action={<Bell className="h-4 w-4 text-info" />}
            />
            <CardBody className="p-0">
              {!notificacoes || notificacoes.items.length === 0 ? (
                <p className="px-5 py-6 text-center text-sm text-neutral-muted">
                  Nenhuma notificação recente.
                </p>
              ) : (
                <div className="divide-y divide-surface-border">
                  {notificacoes.items.slice(0, 6).map((n) => (
                    <div
                      key={n.id}
                      className={`px-5 py-3 text-xs ${!n.lida_em ? "bg-info-soft/40" : ""}`}
                    >
                      <p className="font-semibold text-neutral-dark">{n.titulo}</p>
                      <p className="mt-0.5 text-neutral-muted">{n.mensagem}</p>
                      <p className="mt-1 text-[11px] text-slate-400">
                        {formatDateTime(n.criado_em)}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </CardBody>
          </Card>

          <Card>
            <CardHeader title="Situação dos Postos" />
            <CardBody className="space-y-2.5">
              {postos.map((p) => (
                <Link
                  key={p.id}
                  href={`/postos/${p.id}`}
                  className="flex items-center justify-between rounded-lg border border-surface-border px-3 py-2.5 text-xs transition-colors hover:bg-slate-50"
                >
                  <div>
                    <p className="font-semibold text-neutral-dark">{p.nome}</p>
                    <p className="text-neutral-muted">
                      {p.caderno_aberto_id
                        ? `Aberto por ${p.caderno_aberto_autor_nome}`
                        : "Sem caderno aberto"}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    {p.pendencias_abertas_count > 0 && (
                      <Badge variant="pendente">{p.pendencias_abertas_count}</Badge>
                    )}
                    <Badge variant={p.ativo ? "ativo" : "inativo"} />
                  </div>
                </Link>
              ))}
            </CardBody>
          </Card>
        </div>
      </div>

      <OpenCadernoConflictModal
        conflict={conflict}
        onClose={() => setConflict(null)}
      />
    </div>
  );
}
