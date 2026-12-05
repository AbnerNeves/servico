"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, Pencil, Plus, Power } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { getFriendlyErrorMessage } from "@/lib/errors";
import {
  PaginatedResponse,
  PerfilUsuario,
  PostoOut,
  UsuarioOut,
} from "@/lib/types";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardBody } from "@/components/ui/Card";
import { Modal } from "@/components/ui/Modal";
import { Pagination } from "@/components/ui/Pagination";

export default function AdminUsuariosPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [busca, setBusca] = useState("");
  const [page, setPage] = useState(1);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [modalMode, setModalMode] = useState<"create" | "edit" | "reset" | null>(null);
  const [selected, setSelected] = useState<UsuarioOut | null>(null);

  const [login, setLogin] = useState("");
  const [nome, setNome] = useState("");
  const [senha, setSenha] = useState("");
  const [perfil, setPerfil] = useState<PerfilUsuario>("EMPREGADO");
  const [postoId, setPostoId] = useState("");

  const { data: postos = [] } = useQuery({
    queryKey: ["postos"],
    queryFn: () => apiFetch<PostoOut[]>("/postos"),
    enabled: user?.perfil === "SUPERVISOR",
  });

  const params = new URLSearchParams({ page: String(page), page_size: "20" });
  if (busca.trim()) params.set("busca", busca.trim());

  const { data, isLoading } = useQuery({
    queryKey: ["admin-usuarios", busca, page],
    queryFn: () => apiFetch<PaginatedResponse<UsuarioOut>>(`/usuarios?${params.toString()}`),
    enabled: user?.perfil === "SUPERVISOR",
  });

  const refreshList = () => queryClient.invalidateQueries({ queryKey: ["admin-usuarios"] });

  const toggleMutation = useMutation({
    mutationFn: (u: UsuarioOut) =>
      apiFetch(`/usuarios/${u.id}/${u.ativo ? "desativar" : "ativar"}`, { method: "POST" }),
    onSuccess: refreshList,
    onError: (err) => setErrorMsg(getFriendlyErrorMessage(err)),
  });

  const saveMutation = useMutation({
    mutationFn: async () => {
      if (modalMode === "create") {
        await apiFetch("/usuarios", {
          method: "POST",
          body: JSON.stringify({
            login: login.trim(),
            nome: nome.trim(),
            senha,
            perfil,
            posto_id: perfil === "EMPREGADO" ? postoId || null : null,
          }),
        });
      } else if (modalMode === "edit" && selected) {
        await apiFetch(`/usuarios/${selected.id}`, {
          method: "PATCH",
          body: JSON.stringify({
            nome: nome.trim(),
            perfil,
            posto_id: perfil === "EMPREGADO" ? postoId || null : null,
          }),
        });
      } else if (modalMode === "reset" && selected) {
        await apiFetch(`/usuarios/${selected.id}/resetar-senha`, {
          method: "POST",
          body: JSON.stringify({ nova_senha: senha }),
        });
      }
    },
    onSuccess: () => {
      refreshList();
      setModalMode(null);
      setErrorMsg(null);
    },
    onError: (err) => setErrorMsg(getFriendlyErrorMessage(err)),
  });

  if (!user || user.perfil !== "SUPERVISOR") {
    return <Alert variant="error">Acesso restrito ao perfil SUPERVISOR.</Alert>;
  }

  const openCreate = () => {
    setErrorMsg(null);
    setSelected(null);
    setLogin("");
    setNome("");
    setSenha("");
    setPerfil("EMPREGADO");
    setPostoId(postos.find((p) => p.ativo)?.id ?? "");
    setModalMode("create");
  };

  const openEdit = (u: UsuarioOut) => {
    setErrorMsg(null);
    setSelected(u);
    setNome(u.nome);
    setPerfil(u.perfil);
    setPostoId(u.posto_id ?? postos.find((p) => p.ativo)?.id ?? "");
    setModalMode("edit");
  };

  const openReset = (u: UsuarioOut) => {
    setErrorMsg(null);
    setSelected(u);
    setSenha("");
    setModalMode("reset");
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-neutral-dark">Gerenciar Usuários</h1>
          <p className="text-sm text-neutral-muted">
            Cadastro de empregados e supervisores, redefinição de senhas e controle de acesso.
          </p>
        </div>
        <Button onClick={openCreate}>
          <Plus className="h-4 w-4" />
          Novo usuário
        </Button>
      </div>

      {errorMsg && <Alert variant="error">{errorMsg}</Alert>}

      <Card>
        <CardBody className="flex items-center gap-3 py-3">
          <input
            type="search"
            value={busca}
            onChange={(e) => {
              setBusca(e.target.value);
              setPage(1);
            }}
            placeholder="Buscar por nome ou login..."
            className="w-full max-w-sm rounded-lg border border-surface-border px-3 py-2 text-sm"
          />
        </CardBody>
      </Card>

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-surface-border bg-slate-50 text-xs uppercase text-neutral-muted">
              <tr>
                <th className="px-4 py-3">Nome / Login</th>
                <th className="px-4 py-3">Perfil</th>
                <th className="px-4 py-3">Posto</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Ações</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-border">
              {isLoading ? (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-neutral-muted">
                    Carregando usuários...
                  </td>
                </tr>
              ) : (
                data?.items.map((u) => (
                  <tr key={u.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <p className="font-medium text-neutral-dark">{u.nome}</p>
                      <p className="text-xs text-neutral-muted">@{u.login}</p>
                    </td>
                    <td className="px-4 py-3">
                      <Badge
                        variant={u.perfil === "SUPERVISOR" ? "supervisor" : "empregado"}
                      />
                    </td>
                    <td className="px-4 py-3 text-xs">{u.posto?.nome ?? "Todos (Supervisor)"}</td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge variant={u.ativo ? "ativo" : "inativo"} />
                        {u.deve_trocar_senha && <Badge variant="pendente">Trocar senha</Badge>}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1">
                        <Button variant="ghost" size="sm" onClick={() => openEdit(u)}>
                          <Pencil className="h-3.5 w-3.5" />
                          Editar
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => openReset(u)}>
                          <KeyRound className="h-3.5 w-3.5" />
                          Resetar senha
                        </Button>
                        {u.id !== user.id && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => toggleMutation.mutate(u)}
                          >
                            <Power className="h-3.5 w-3.5" />
                            {u.ativo ? "Desativar" : "Ativar"}
                          </Button>
                        )}
                      </div>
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
        open={modalMode !== null}
        onClose={() => setModalMode(null)}
        title={
          modalMode === "create"
            ? "Cadastrar novo usuário"
            : modalMode === "edit"
            ? `Editar usuário: ${selected?.nome}`
            : `Resetar senha: ${selected?.nome}`
        }
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            saveMutation.mutate();
          }}
          className="space-y-4"
        >
          {errorMsg && <Alert variant="error">{errorMsg}</Alert>}

          {modalMode === "create" && (
            <div>
              <label className="mb-1 block text-xs font-medium">Login</label>
              <input
                type="text"
                value={login}
                onChange={(e) => setLogin(e.target.value)}
                required
                className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
                placeholder="ex.: joao.silva"
              />
            </div>
          )}

          {(modalMode === "create" || modalMode === "edit") && (
            <>
              <div>
                <label className="mb-1 block text-xs font-medium">Nome completo</label>
                <input
                  type="text"
                  value={nome}
                  onChange={(e) => setNome(e.target.value)}
                  required
                  className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
                />
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-medium">Perfil</label>
                  <select
                    value={perfil}
                    onChange={(e) => setPerfil(e.target.value as PerfilUsuario)}
                    className="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-sm"
                  >
                    <option value="EMPREGADO">Empregado</option>
                    <option value="SUPERVISOR">Supervisor</option>
                  </select>
                </div>

                {perfil === "EMPREGADO" && (
                  <div>
                    <label className="mb-1 block text-xs font-medium">Posto vinculado</label>
                    <select
                      value={postoId}
                      onChange={(e) => setPostoId(e.target.value)}
                      required
                      className="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-sm"
                    >
                      <option value="">Selecione...</option>
                      {postos
                        .filter((p) => p.ativo)
                        .map((p) => (
                          <option key={p.id} value={p.id}>
                            {p.nome}
                          </option>
                        ))}
                    </select>
                  </div>
                )}
              </div>
            </>
          )}

          {(modalMode === "create" || modalMode === "reset") && (
            <div>
              <label className="mb-1 block text-xs font-medium">
                {modalMode === "create" ? "Senha inicial" : "Nova senha temporária"} (mín. 8
                caracteres, letras e números)
              </label>
              <input
                type="password"
                value={senha}
                onChange={(e) => setSenha(e.target.value)}
                required
                minLength={8}
                className="w-full rounded-lg border border-surface-border px-3 py-2 text-sm"
              />
              <p className="mt-1 text-[11px] text-neutral-muted">
                O usuário será obrigado a trocar esta senha no próximo login.
              </p>
            </div>
          )}

          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setModalMode(null)}>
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
