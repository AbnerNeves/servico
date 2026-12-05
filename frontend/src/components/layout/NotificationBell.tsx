"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, CheckCheck, RefreshCw } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDateTime } from "@/lib/date";
import { NotificacaoOut, NotificacoesResponse } from "@/lib/types";

const ONE_HOUR_MS = 60 * 60 * 1000;

function getNotificationHref(n: NotificacaoOut): string | null {
  if (!n.referencia_id || !n.referencia_tipo) return null;
  if (n.referencia_tipo === "caderno") return `/cadernos/${n.referencia_id}`;
  if (n.referencia_tipo === "posto") return `/postos/${n.referencia_id}`;
  return null;
}

export function NotificationBell() {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const queryClient = useQueryClient();

  const { data, isFetching, refetch } = useQuery({
    queryKey: ["notificacoes"],
    queryFn: () => apiFetch<NotificacoesResponse>("/notificacoes?limit=30"),
    refetchInterval: ONE_HOUR_MS,
    refetchOnWindowFocus: true,
  });

  const markReadMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch<NotificacaoOut>(`/notificacoes/${id}/lida`, { method: "POST" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["notificacoes"] });
    },
  });

  const markAllReadMutation = useMutation({
    mutationFn: () => apiFetch("/notificacoes/lidas", { method: "POST" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["notificacoes"] });
    },
  });

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const unread = data?.nao_lidas_count ?? 0;
  const items = data?.items ?? [];

  const handleToggle = () => {
    const next = !open;
    setOpen(next);
    if (next) {
      refetch();
    }
  };

  return (
    <div className="relative" ref={containerRef}>
      <button
        type="button"
        onClick={handleToggle}
        aria-label={`Notificações${unread > 0 ? ` (${unread} não lidas)` : ""}`}
        aria-expanded={open}
        className="relative rounded-lg p-2 text-white/90 transition-colors hover:bg-white/10 hover:text-white"
      >
        <Bell className="h-5 w-5" />
        {unread > 0 && (
          <span className="absolute -right-0.5 -top-0.5 flex h-5 min-w-[20px] items-center justify-center rounded-full bg-accent px-1 text-[11px] font-bold text-neutral-dark shadow">
            {unread > 99 ? "99+" : unread}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 mt-2 w-80 sm:w-96 rounded-xl border border-surface-border bg-surface text-neutral-dark shadow-xl z-50">
          <div className="flex items-center justify-between border-b border-surface-border px-4 py-3">
            <div>
              <h3 className="text-sm font-semibold">Notificações</h3>
              <p className="text-[11px] text-neutral-muted">
                Atualização automática a cada 1 hora
              </p>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => refetch()}
                title="Atualizar agora"
                className="rounded-md p-1.5 text-neutral-muted hover:bg-slate-100 hover:text-neutral-dark"
              >
                <RefreshCw className={`h-4 w-4 ${isFetching ? "animate-spin" : ""}`} />
              </button>
              {unread > 0 && (
                <button
                  type="button"
                  onClick={() => markAllReadMutation.mutate()}
                  className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-primary-dark hover:bg-primary-soft"
                >
                  <CheckCheck className="h-3.5 w-3.5" />
                  Ler todas
                </button>
              )}
            </div>
          </div>

          <div className="max-h-96 divide-y divide-surface-border overflow-y-auto">
            {items.length === 0 ? (
              <p className="px-4 py-8 text-center text-sm text-neutral-muted">
                Nenhuma notificação no momento.
              </p>
            ) : (
              items.map((n) => {
                const href = getNotificationHref(n);
                const isUnread = !n.lida_em;
                const inner = (
                  <div
                    className={`px-4 py-3 transition-colors hover:bg-slate-50 ${
                      isUnread ? "bg-info-soft/40" : ""
                    }`}
                    onClick={() => {
                      if (isUnread) markReadMutation.mutate(n.id);
                      if (href) setOpen(false);
                    }}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <p className="text-xs font-semibold text-neutral-dark">{n.titulo}</p>
                      {isUnread && (
                        <span
                          className="mt-1 h-2 w-2 shrink-0 rounded-full bg-info"
                          title="Não lida"
                        />
                      )}
                    </div>
                    <p className="mt-0.5 text-xs text-neutral-muted">{n.mensagem}</p>
                    <p className="mt-1 text-[11px] text-slate-400">
                      {formatDateTime(n.criado_em)}
                    </p>
                  </div>
                );

                return href ? (
                  <Link key={n.id} href={href} className="block">
                    {inner}
                  </Link>
                ) : (
                  <div key={n.id} className="cursor-pointer">
                    {inner}
                  </div>
                );
              })
            )}
          </div>
        </div>
      )}
    </div>
  );
}
