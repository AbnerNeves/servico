import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { OpenCadernoConflictModal } from "@/components/cadernos/OpenCadernoConflictModal";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

describe("OpenCadernoConflictModal", () => {
  it("mostra 'Continuar caderno existente' quando o autor é o próprio usuário", () => {
    render(
      <OpenCadernoConflictModal
        conflict={{
          cadernoId: "123",
          autorNome: "João",
          ehProprioAutor: true,
          mensagem: "Você já possui um caderno aberto neste posto.",
        }}
        onClose={vi.fn()}
      />
    );

    expect(screen.getByText(/Continuar caderno existente/i)).toBeInTheDocument();
  });

  it("mostra 'Ver caderno (somente leitura)' quando o autor é outro usuário", () => {
    render(
      <OpenCadernoConflictModal
        conflict={{
          cadernoId: "123",
          autorNome: "Ana",
          ehProprioAutor: false,
          mensagem: "Já existe um caderno aberto neste posto.",
        }}
        onClose={vi.fn()}
      />
    );

    expect(screen.getByText(/Ver caderno \(somente leitura\)/i)).toBeInTheDocument();
  });
});
