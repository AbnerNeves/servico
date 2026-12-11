"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Lock } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { getFriendlyErrorMessage } from "@/lib/errors";
import { CadernoDetailOut, CategoriaApontamento, PostoOut, PrioridadePendencia } from "@/lib/types";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { ApontamentoForm } from "@/components/cadernos/ApontamentoForm";
import { ApontamentoList } from "@/components/cadernos/ApontamentoList";
import { CloseCadernoModal } from "@/components/cadernos/CloseCadernoModal";
import { CustodyHeader } from "@/components/cadernos/CustodyHeader";
import { SupervisorCadernoActions } from "@/components/cadernos/SupervisorCadernoActions";
import { PendenciasPanel } from "@/components/pendencias/PendenciasPanel";

function CadernoDetalheContent() {
  const params = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const cadernoId = params.id;
  const avisoInicial = searchParams.get("aviso");
  const { user } = useAuth();
  const queryClient = useQueryClient();

  const [closeOpen, setCloseOpen] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(avisoInicial);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const isSupervisor = user?.perfil === "SUPERVISOR";

  const {
    data: caderno,
    isLoading,
    error,
  } = useQuery({
    queryKey: ["caderno", cadernoId],
    queryFn: () => apiFetch<CadernoDetailOut>(`/cadernos/${cadernoId}`),
    enabled: Boolean(cadernoId),
  });

  const { data: postos = [] } = useQuery({
    queryKey: ["postos"],
    queryFn: () => apiFetch<PostoOut[]>("/postos"),
    enabled: isSupervisor,
  });

  const invalidateCaderno = () => {
    queryClient.invalidateQueries({ queryKey: ["caderno", cadernoId] });
    queryClient.invalidateQueries({ queryKey: ["cadernos-meus-abertos"] });
    queryClient.invalidateQueries({ queryKey: ["postos"] });
  };

  const receberMutation = useMutation({
    mutationFn: () =>
      apiFetch<CadernoDetailOut>(`/cadernos/${cadernoId}/receber`, { method: "POST" }),
    onSuccess: () => {
      setFeedback("Ciência registrada com sucesso.");
      setErrorMsg(null);
      invalidateCaderno();
    },
    onError: (err) => setErrorMsg(getFriendlyErrorMessage(err)),
  });

  if (isLoading) {
    return <p className="py-10 text-center text-sm text-neutral-muted">Carregando caderno...</p>;
  }

  if (error || !caderno) {
    return (
      <div className="space-y-4">
        <Alert variant="error">
          {error ? getFriendlyErrorMessage(error) : "Caderno não encontrado."}
        </Alert>
        <Link href="/cadernos">
          <Button variant="secondary">Voltar aos cadernos</Button>
        </Link>
      </div>
    );
  }

  const isOpen = caderno.status === "ABERTO";
  const isSupervisorClosedMode = !isOpen && isSupervisor;
  const canMutatePendencias = isSupervisor || user?.posto_id === caderno.posto_id;

  const handleCreateApontamento = async (payload: {
    categoria: CategoriaApontamento;
    ocorrido_em: string;
    descricao: string;
    link?: string | null;
    motivo?: string;
  }) => {
    await apiFetch(`/cadernos/${caderno.id}/apontamentos`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    invalidateCaderno();
  };

  const handleEditApontamento = async (
    apId: string,
    payload: {
      categoria: CategoriaApontamento;
      descricao: string;
      link?: string | null;
      limpar_link?: boolean;
      ocorrido_em: string;
      motivo?: string;
    }
  ) => {
    await apiFetch(`/apontamentos/${apId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
    invalidateCaderno();
  };

  const handleCancelApontamento = async (apId: string, motivo?: string) => {
    await apiFetch(`/apontamentos/${apId}/cancelar`, {
      method: "POST",
      body: JSON.stringify({ motivo: motivo ?? null }),
    });
    invalidateCaderno();
  };

  const handlePromoteApontamento = async (
    apId: string,
    payload: {
      titulo: string;
      descricao: string;
      prioridade: PrioridadePendencia;
      prazo: string | null;
    }
  ) => {
    await apiFetch(`/apontamentos/${apId}/transformar-em-pendencia`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setFeedback("Apontamento transformado em pendência do posto com sucesso.");
    invalidateCaderno();
  };

  const handleFechar = async (resumo: string) => {
    await apiFetch(`/cadernos/${caderno.id}/fechar`, {
      method: "POST",
      body: JSON.stringify({ resumo_fechamento: resumo }),
    });
    setFeedback("Caderno fechado com sucesso. Os usuários ativos do posto foram notificados.");
    invalidateCaderno();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          href={`/postos/${caderno.posto_id}`}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-neutral-muted hover:text-neutral-dark"
        >
          <ArrowLeft className="h-4 w-4" />
          Voltar ao posto {caderno.posto.nome}
        </Link>

        {isOpen && caderno.pode_editar && (
          <Button variant="accent" onClick={() => setCloseOpen(true)}>
            <Lock className="h-4 w-4" />
            Fechar caderno
          </Button>
        )}
      </div>

      {feedback && (
        <Alert variant="success" title="Aviso">
          {feedback}
        </Alert>
      )}
      {errorMsg && <Alert variant="error">{errorMsg}</Alert>}

      {!isOpen && !isSupervisor && (
        <Alert variant="info" title="Modo somente leitura">
          Este caderno está fechado e preservado para consulta histórica. Alterações só podem ser
          feitas por um Supervisor mediante justificativa auditada.
        </Alert>
      )}

      <CustodyHeader
        caderno={caderno}
        onReceber={() => receberMutation.mutate()}
        recebendo={receberMutation.isPending}
      />

      {isSupervisorClosedMode && (
        <SupervisorCadernoActions
          caderno={caderno}
          postos={postos}
          onCorrigirResumo={async (resumo, motivo) => {
            await apiFetch(`/cadernos/${caderno.id}`, {
              method: "PATCH",
              body: JSON.stringify({ resumo_fechamento: resumo, motivo }),
            });
            setFeedback("Resumo corrigido e registrado em auditoria.");
            invalidateCaderno();
          }}
          onRedirecionar={async (novoPostoId, motivo) => {
            await apiFetch(`/cadernos/${caderno.id}/redirecionar`, {
              method: "POST",
              body: JSON.stringify({ novo_posto_id: novoPostoId, motivo }),
            });
            setFeedback("Caderno redirecionado e registrado em auditoria.");
            invalidateCaderno();
          }}
          onReabrir={async (motivo) => {
            await apiFetch(`/cadernos/${caderno.id}/reabrir`, {
              method: "POST",
              body: JSON.stringify({ motivo }),
            });
            setFeedback("Caderno reaberto com sucesso e registrado em auditoria.");
            invalidateCaderno();
          }}
        />
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          {(caderno.pode_editar || isSupervisorClosedMode) && (
            <Card>
              <CardHeader
                title={
                  isSupervisorClosedMode
                    ? "Incluir apontamento corretivo (Supervisor)"
                    : "Novo apontamento"
                }
                subtitle={
                  isSupervisorClosedMode
                    ? "Inclusão corretiva em caderno fechado com motivo obrigatório para auditoria."
                    : "Registre atividades, ocorrências ou informações do turno."
                }
              />
              <CardBody>
                <ApontamentoForm
                  requireMotivo={isSupervisorClosedMode}
                  onSubmitApontamento={handleCreateApontamento}
                />
              </CardBody>
            </Card>
          )}

          <Card>
            <CardHeader
              title={`Apontamentos (${caderno.apontamentos.length})`}
              subtitle="Agrupados por dia e ordenados cronologicamente por horário da ocorrência."
            />
            <CardBody>
              <ApontamentoList
                apontamentos={caderno.apontamentos}
                canEdit={caderno.pode_editar}
                currentUserId={user?.id}
                isSupervisor={isSupervisor}
                isSupervisorCorrection={isSupervisorClosedMode}
                canPromoteToPendencia={
                  caderno.posto.ativo &&
                  (isSupervisor ||
                    (isOpen ? caderno.pode_editar : user?.posto_id === caderno.posto_id))
                }
                onEdit={handleEditApontamento}
                onCancel={handleCancelApontamento}
                onPromoteToPendencia={handlePromoteApontamento}
              />
            </CardBody>
          </Card>
        </div>

        <div className="space-y-6">
          <PendenciasPanel
            postoId={caderno.posto_id}
            postoNome={caderno.posto.nome}
            pendencias={isOpen ? caderno.pendencias_atuais : undefined}
            snapshot={isOpen ? undefined : caderno.pendencias_snapshot ?? []}
            canMutate={isOpen && canMutatePendencias}
            isSupervisor={isSupervisor}
            postos={postos}
            invalidateKeys={[["caderno", cadernoId]]}
          />
        </div>
      </div>

      <CloseCadernoModal
        open={closeOpen}
        onClose={() => setCloseOpen(false)}
        postoNome={caderno.posto.nome}
        pendenciasCount={caderno.pendencias_atuais.length}
        onConfirm={handleFechar}
      />
    </div>
  );
}

export default function CadernoDetalhePage() {
  return (
    <Suspense
      fallback={
        <p className="py-10 text-center text-sm text-neutral-muted">Carregando caderno...</p>
      }
    >
      <CadernoDetalheContent />
    </Suspense>
  );
}
