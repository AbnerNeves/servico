"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pencil, Plus, Power } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { getFriendlyErrorMessage } from "@/lib/errors";
import { PostoOut } from "@/lib/types";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Modal } from "@/components/ui/Modal";

export default function AdminPostosPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<PostoOut | null>(null);
  const [nome, setNome] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: postos = [], isLoading } = useQuery({
    queryKey: ["postos"],
    queryFn: () => apiFetch<PostoOut[]>("/postos"),
    enabled: user?.perfil === "SUPERVISOR",
  });

  const saveMutation = useMutation({
    mutationFn: async () => {
      if (editing) {
        await apiFetch(`/postos/${editing.id}`, {
          method: "PATCH",
          body: JSON.stringify({ nome: nome.trim() }),
        });
      } else {
        await apiFetch("/postos", {
          method: "POST",
          body: JSON.stringify({ nome: nome.trim(), ativo: true }),
        });
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["postos"] });
      setModalOpen(false);
      setErrorMsg(null);
    },
    onError: (err) => setErrorMsg(getFriendlyErrorMessage(err)),
  });

  const toggleMutation = useMutation({
    mutationFn: (p: PostoOut) =>
      apiFetch(`/postos/${p.id}`, {
        method: "PATCH",
        body: JSON.stringify({ ativo: !p.ativo }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["postos"] }),
    onError: (err) => setErrorMsg(getFriendlyErrorMessage(err)),
  });

  if (user?.perfil !== "SUPERVISOR") {
    return <Alert variant="error">Acesso restrito ao perfil SUPERVISOR.</Alert>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-neutral-dark">Gerenciar Postos</h1>
          <p className="text-sm text-neutral-muted">
            Postos inativos não aceitam novos cadernos, mas mantêm todo o histórico legível.
          </p>
        </div>
        <Button
          onClick={() => {
            setEditing(null);
            setNome("");
            setErrorMsg(null);
            setModalOpen(true);
          }}
        >
          <Plus className="h-4 w-4" />
          Novo posto
        </Button>
      </div>

      {errorMsg && <Alert variant="error">{errorMsg}</Alert>}

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-surface-border bg-slate-50 text-xs uppercase text-neutral-muted">
              <tr>
                <th className="px-4 py-3">Posto</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Caderno em andamento</th>
                <th className="px-4 py-3">Pendências ativas</th>
                <th className="px-4 py-3 text-right">Ações</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-border">
              {isLoading ? (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-neutral-muted">
                    Carregando postos...
                  </td>
                </tr>
              ) : (
                postos.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-neutral-dark">{p.nome}</td>
                    <td className="px-4 py-3">
                      <Badge variant={p.ativo ? "ativo" : "inativo"} />
                    </td>
                    <td className="px-4 py-3 text-xs text-neutral-muted">
                      {p.caderno_aberto_autor_nome ?? "—"}
                    </td>
                    <td className="px-4 py-3 text-xs font-semibold">
                      {p.pendencias_abertas_count}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => {
                            setEditing(p);
                            setNome(p.nome);
                            setErrorMsg(null);
                            setModalOpen(true);
                          }}
                        >
                          <Pencil className="h-3.5 w-3.5" />
                          Renomear
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => toggleMutation.mutate(p)}
                        >
                          <Power className="h-3.5 w-3.5" />
                          {p.ativo ? "Desativar" : "Ativar"}
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? "Editar posto" : "Cadastrar novo posto"}
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            saveMutation.mutate();
          }}
          className="space-y-4"
        >
          {errorMsg && <Alert variant="error">{errorMsg}</Alert>}
          <div>
            <label className="mb-1 block text-xs font-medium">Nome do posto</label>
            <input
              type="text"
              value={nome}
              onChange={(e) => setNome(e.target.value)}
              required
              minLength={2}
              className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
              placeholder="Ex.: CLP, Supervisório, Redes Industriais"
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setModalOpen(false)}>
              Cancelar
            </Button>
            <Button type="submit" loading={saveMutation.isPending}>
              Salvar
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
