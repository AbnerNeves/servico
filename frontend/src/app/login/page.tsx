"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Lock } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { getFriendlyErrorMessage } from "@/lib/errors";
import { AuthUser } from "@/lib/types";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card, CardBody } from "@/components/ui/Card";

const loginSchema = z.object({
  login: z.string().trim().min(1, "Informe seu login."),
  senha: z.string().min(1, "Informe sua senha."),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export default function LoginPage() {
  const { user, loading, setUser } = useAuth();
  const router = useRouter();
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  });

  useEffect(() => {
    if (!loading && user) {
      router.replace(user.deve_trocar_senha ? "/trocar-senha" : "/");
    }
  }, [user, loading, router]);

  const onSubmit = async (values: LoginFormValues) => {
    setErrorMsg(null);
    try {
      const me = await apiFetch<AuthUser>("/auth/login", {
        method: "POST",
        body: JSON.stringify(values),
        skipAuthRefresh: true,
      });
      setUser(me);
      router.replace(me.deve_trocar_senha ? "/trocar-senha" : "/");
    } catch (err) {
      setErrorMsg(getFriendlyErrorMessage(err));
    }
  };

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-surface-page px-4 py-12">
      <div className="w-full max-w-md">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-2xl bg-primary-dark text-white shadow-md">
            <Lock className="h-7 w-7 text-accent" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-neutral-dark">
            Passagem de Serviço
          </h1>
          <p className="mt-1 text-sm text-neutral-muted">
            Cadernos de Automação — Acesso Restrito
          </p>
        </div>

        <Card>
          <CardBody className="space-y-5 p-6">
            {errorMsg && <Alert variant="error">{errorMsg}</Alert>}

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
              <div>
                <label
                  htmlFor="login"
                  className="mb-1 block text-sm font-medium text-neutral-dark"
                >
                  Login
                </label>
                <input
                  id="login"
                  type="text"
                  autoComplete="username"
                  {...register("login")}
                  className="w-full rounded-lg border border-surface-border bg-white px-3.5 py-2.5 text-sm text-neutral-dark focus:border-primary-dark focus:outline-none"
                  placeholder="seu.usuario"
                />
                {errors.login && (
                  <p className="mt-1 text-xs text-danger">{errors.login.message}</p>
                )}
              </div>

              <div>
                <label
                  htmlFor="senha"
                  className="mb-1 block text-sm font-medium text-neutral-dark"
                >
                  Senha
                </label>
                <input
                  id="senha"
                  type="password"
                  autoComplete="current-password"
                  {...register("senha")}
                  className="w-full rounded-lg border border-surface-border bg-white px-3.5 py-2.5 text-sm text-neutral-dark focus:border-primary-dark focus:outline-none"
                  placeholder="••••••••"
                />
                {errors.senha && (
                  <p className="mt-1 text-xs text-danger">{errors.senha.message}</p>
                )}
              </div>

              <Button type="submit" loading={isSubmitting} className="w-full" size="lg">
                Entrar
              </Button>
            </form>
          </CardBody>
        </Card>
      </div>
    </div>
  );
}
