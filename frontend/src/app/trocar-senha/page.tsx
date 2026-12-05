"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { KeyRound } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { getFriendlyErrorMessage } from "@/lib/errors";
import { AuthUser } from "@/lib/types";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card, CardBody } from "@/components/ui/Card";

const changePasswordSchema = z
  .object({
    senha_atual: z.string().min(1, "Informe sua senha atual."),
    nova_senha: z
      .string()
      .min(8, "A nova senha deve ter no mínimo 8 caracteres.")
      .regex(/[A-Za-z]/, "A nova senha deve conter pelo menos uma letra.")
      .regex(/[0-9]/, "A nova senha deve conter pelo menos um número."),
    confirmar_senha: z.string().min(1, "Confirme a nova senha."),
  })
  .refine((data) => data.nova_senha === data.confirmar_senha, {
    message: "As senhas não coincidem.",
    path: ["confirmar_senha"],
  });

type FormValues = z.infer<typeof changePasswordSchema>;

export default function TrocarSenhaPage() {
  const { user, loading, setUser, logout } = useAuth();
  const router = useRouter();
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(changePasswordSchema),
  });

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    }
  }, [user, loading, router]);

  if (loading || !user) {
    return null;
  }

  const onSubmit = async (values: FormValues) => {
    setErrorMsg(null);
    setSuccessMsg(null);
    try {
      const updated = await apiFetch<AuthUser>("/auth/trocar-senha", {
        method: "POST",
        body: JSON.stringify({
          senha_atual: values.senha_atual,
          nova_senha: values.nova_senha,
        }),
      });
      setUser(updated);
      setSuccessMsg("Senha atualizada com sucesso! Redirecionando...");
      setTimeout(() => router.replace("/"), 800);
    } catch (err) {
      setErrorMsg(getFriendlyErrorMessage(err));
    }
  };

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-surface-page px-4 py-12">
      <div className="w-full max-w-md">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-2xl bg-primary-dark text-white shadow-md">
            <KeyRound className="h-7 w-7 text-accent" />
          </div>
          <h1 className="text-2xl font-bold text-neutral-dark">Alterar Senha</h1>
          <p className="mt-1 text-sm text-neutral-muted">Usuário: {user.nome}</p>
        </div>

        <Card>
          <CardBody className="space-y-4 p-6">
            {user.deve_trocar_senha && (
              <Alert variant="warning" title="Troca obrigatória no primeiro acesso">
                Defina uma nova senha alfanumérica (mínimo 8 caracteres, letras e números)
                para liberar o acesso ao sistema.
              </Alert>
            )}

            {errorMsg && <Alert variant="error">{errorMsg}</Alert>}
            {successMsg && <Alert variant="success">{successMsg}</Alert>}

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
              <div>
                <label
                  htmlFor="senha_atual"
                  className="mb-1 block text-sm font-medium text-neutral-dark"
                >
                  Senha atual
                </label>
                <input
                  id="senha_atual"
                  type="password"
                  {...register("senha_atual")}
                  className="w-full rounded-lg border border-surface-border px-3.5 py-2 text-sm"
                />
                {errors.senha_atual && (
                  <p className="mt-1 text-xs text-danger">{errors.senha_atual.message}</p>
                )}
              </div>

              <div>
                <label
                  htmlFor="nova_senha"
                  className="mb-1 block text-sm font-medium text-neutral-dark"
                >
                  Nova senha
                </label>
                <input
                  id="nova_senha"
                  type="password"
                  {...register("nova_senha")}
                  className="w-full rounded-lg border border-surface-border px-3.5 py-2 text-sm"
                />
                {errors.nova_senha && (
                  <p className="mt-1 text-xs text-danger">{errors.nova_senha.message}</p>
                )}
              </div>

              <div>
                <label
                  htmlFor="confirmar_senha"
                  className="mb-1 block text-sm font-medium text-neutral-dark"
                >
                  Confirmar nova senha
                </label>
                <input
                  id="confirmar_senha"
                  type="password"
                  {...register("confirmar_senha")}
                  className="w-full rounded-lg border border-surface-border px-3.5 py-2 text-sm"
                />
                {errors.confirmar_senha && (
                  <p className="mt-1 text-xs text-danger">{errors.confirmar_senha.message}</p>
                )}
              </div>

              <div className="flex items-center justify-between gap-3 pt-2">
                {user.deve_trocar_senha ? (
                  <Button variant="secondary" onClick={logout}>
                    Sair
                  </Button>
                ) : (
                  <Link
                    href="/"
                    className="text-sm font-medium text-neutral-muted hover:text-neutral-dark"
                  >
                    Voltar ao início
                  </Link>
                )}
                <Button type="submit" loading={isSubmitting}>
                  Salvar nova senha
                </Button>
              </div>
            </form>
          </CardBody>
        </Card>
      </div>
    </div>
  );
}
