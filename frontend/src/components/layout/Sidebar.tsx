"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BookOpen,
  Building2,
  ClipboardList,
  Home,
  ShieldCheck,
  Users,
  X,
} from "lucide-react";
import { AuthUser } from "@/lib/types";

interface NavItem {
  href: string;
  label: string;
  icon: React.ReactNode;
  exact?: boolean;
}

export function Sidebar({
  user,
  mobileOpen,
  onCloseMobile,
}: {
  user: AuthUser;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}) {
  const pathname = usePathname();

  const mainNav: NavItem[] = [
    { href: "/", label: "Início", icon: <Home className="h-4 w-4" />, exact: true },
    { href: "/cadernos", label: "Cadernos", icon: <BookOpen className="h-4 w-4" /> },
    { href: "/postos", label: "Postos", icon: <Building2 className="h-4 w-4" /> },
  ];

  const adminNav: NavItem[] = [
    { href: "/admin/usuarios", label: "Usuários", icon: <Users className="h-4 w-4" /> },
    { href: "/admin/postos", label: "Gerenciar Postos", icon: <ClipboardList className="h-4 w-4" /> },
    { href: "/admin/auditoria", label: "Auditoria", icon: <ShieldCheck className="h-4 w-4" /> },
  ];

  const isActive = (item: NavItem) =>
    item.exact ? pathname === item.href : pathname.startsWith(item.href);

  const renderLinks = (items: NavItem[]) =>
    items.map((item) => {
      const active = isActive(item);
      return (
        <Link
          key={item.href}
          href={item.href}
          onClick={onCloseMobile}
          className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
            active
              ? "bg-primary text-white shadow-sm"
              : "text-slate-300 hover:bg-white/10 hover:text-white"
          }`}
        >
          {item.icon}
          <span>{item.label}</span>
        </Link>
      );
    });

  const content = (
    <div className="flex h-full flex-col bg-neutral-dark text-white">
      <div className="flex h-16 items-center justify-between border-b border-white/10 px-4">
        <Link href="/" onClick={onCloseMobile} className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-white font-bold shadow">
            PS
          </div>
          <div className="leading-tight">
            <p className="text-sm font-bold tracking-tight">Passagem de Serviço</p>
            <p className="text-[11px] text-accent">Cadernos de Automação</p>
          </div>
        </Link>
        <button
          type="button"
          onClick={onCloseMobile}
          aria-label="Fechar menu"
          className="rounded-lg p-1 text-slate-300 hover:bg-white/10 lg:hidden"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 space-y-6 overflow-y-auto px-3 py-4" aria-label="Navegação principal">
        <div className="space-y-1">
          <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Operação
          </p>
          {renderLinks(mainNav)}
        </div>

        {user.perfil === "SUPERVISOR" && (
          <div className="space-y-1">
            <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Administração
            </p>
            {renderLinks(adminNav)}
          </div>
        )}
      </nav>

      <div className="border-t border-white/10 p-4 text-xs text-slate-300">
        <p className="font-semibold text-white truncate">{user.nome}</p>
        <p className="mt-0.5 text-slate-400">
          {user.perfil === "SUPERVISOR"
            ? "Perfil: Supervisor"
            : `Posto: ${user.posto?.nome ?? "—"}`}
        </p>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden w-64 shrink-0 lg:block">{content}</aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/50"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <aside className="relative z-50 w-64 max-w-[80vw]">{content}</aside>
        </div>
      )}
    </>
  );
}
