"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Building2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { PostoOut } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { Card, CardBody } from "@/components/ui/Card";

export default function PostosListPage() {
  const { data: postos = [], isLoading } = useQuery({
    queryKey: ["postos"],
    queryFn: () => apiFetch<PostoOut[]>("/postos"),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-neutral-dark">Postos de Trabalho</h1>
        <p className="text-sm text-neutral-muted">
          Selecione um posto para acompanhar sua linha do tempo de cadernos e pendências.
        </p>
      </div>

      {isLoading ? (
        <p className="py-10 text-center text-sm text-neutral-muted">Carregando postos...</p>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {postos.map((p) => (
            <Link key={p.id} href={`/postos/${p.id}`} className="group block">
              <Card className="h-full transition-shadow group-hover:shadow-md">
                <CardBody className="flex h-full flex-col justify-between space-y-4">
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <Building2 className="h-5 w-5 text-primary-dark" />
                        <h2 className="text-base font-semibold text-neutral-dark">{p.nome}</h2>
                      </div>
                      <Badge variant={p.ativo ? "ativo" : "inativo"} />
                    </div>

                    <div className="mt-4 space-y-1.5 text-xs text-neutral-muted">
                      <p>
                        Caderno aberto:{" "}
                        {p.caderno_aberto_id ? (
                          <strong className="text-primary-dark">
                            {p.caderno_aberto_autor_nome}
                          </strong>
                        ) : (
                          <span>Nenhum no momento</span>
                        )}
                      </p>
                      <p>
                        Pendências ativas:{" "}
                        <strong className="text-neutral-dark">
                          {p.pendencias_abertas_count}
                        </strong>
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center justify-end text-xs font-semibold text-primary-dark">
                    <span>Abrir linha do tempo</span>
                    <ArrowRight className="ml-1 h-4 w-4 transition-transform group-hover:translate-x-0.5" />
                  </div>
                </CardBody>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
