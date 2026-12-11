import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ApontamentoList } from "@/components/cadernos/ApontamentoList";
import { ApontamentoOut } from "@/lib/types";

const baseAutor = {
  id: "u1",
  login: "joao",
  nome: "João CLP",
  perfil: "EMPREGADO" as const,
};

const mockApontamentos: ApontamentoOut[] = [
  {
    id: "a1",
    caderno_id: "c1",
    autor_id: "u1",
    autor: baseAutor,
    categoria: "ATIVIDADE",
    descricao: "Verificação de painel dia 04",
    link: "https://intranet.empresa.local/os/4821",
    ocorrido_em: "2026-12-04T23:15:00Z",
    registrado_em: "2026-12-04T23:16:00Z",
    status: "ATIVO",
    criado_em: "2026-12-04T23:16:00Z",
    atualizado_em: "2026-12-04T23:16:00Z",
  },
  {
    id: "a2",
    caderno_id: "c1",
    autor_id: "u1",
    autor: baseAutor,
    categoria: "OCORRENCIA",
    descricao: "Alarme de rede dia 05",
    link: null,
    ocorrido_em: "2026-12-05T14:30:00Z",
    registrado_em: "2026-12-05T14:31:00Z",
    status: "ATIVO",
    criado_em: "2026-12-05T14:31:00Z",
    atualizado_em: "2026-12-05T14:31:00Z",
  },
];

describe("ApontamentoList", () => {
  it("agrupa apontamentos por dia e renderiza link clicável", () => {
    render(
      <ApontamentoList
        apontamentos={mockApontamentos}
        canEdit={true}
        currentUserId="u1"
        isSupervisorCorrection={false}
        onEdit={vi.fn()}
        onCancel={vi.fn()}
      />
    );

    expect(screen.getByText(/04\/12\/2026/)).toBeInTheDocument();
    expect(screen.getByText(/05\/12\/2026/)).toBeInTheDocument();

    const linkEl = screen.getByRole("link", {
      name: /https:\/\/intranet\.empresa\.local\/os\/4821/i,
    });
    expect(linkEl).toHaveAttribute("href", "https://intranet.empresa.local/os/4821");
    expect(linkEl).toHaveAttribute("target", "_blank");
  });
});
