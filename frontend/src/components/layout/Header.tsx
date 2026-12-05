"use client";

import React from "react";
import Link from "next/link";
import { KeyRound, LogOut, Menu } from "lucide-react";
import { AuthUser } from "@/lib/types";
import { NotificationBell } from "@/components/layout/NotificationBell";

export function Header({
  user,
  onOpenMobileMenu,
  onLogout,
}: {
  user: AuthUser;
  onOpenMobileMenu: () => void;
  onLogout: () => void;
}) {
  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-primary-dark/40 bg-primary-dark px-4 text-white shadow-sm sm:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          aria-label="Abrir menu de navegação"
          className="rounded-lg p-2 text-white/90 hover:bg-white/10 lg:hidden"
        >
          <Menu className="h-5 w-5" />
        </button>
        <div className="hidden sm:block">
          <p className="text-sm font-semibold">
            {user.posto ? `Posto ${user.posto.nome}` : "Supervisão Geral"}
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2 sm:gap-3">
        <NotificationBell />
        <Link
          href="/trocar-senha"
          title="Alterar senha"
          className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-medium text-white/90 transition-colors hover:bg-white/10 hover:text-white"
        >
          <KeyRound className="h-4 w-4" />
          <span className="hidden sm:inline">Senha</span>
        </Link>
        <button
          type="button"
          onClick={onLogout}
          className="inline-flex items-center gap-1.5 rounded-lg bg-white/10 px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-white/20"
        >
          <LogOut className="h-4 w-4" />
          <span>Sair</span>
        </button>
      </div>
    </header>
  );
}
