import React from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { CloseCadernoModal } from "@/components/cadernos/CloseCadernoModal";

describe("CloseCadernoModal", () => {
  it("valida resumo de fechamento mínimo de 5 caracteres e chama onConfirm", async () => {
    const user = userEvent.setup();
    const onConfirm = vi.fn().mockResolvedValue(undefined);
    const onClose = vi.fn();

    render(
      <CloseCadernoModal
        open={true}
        onClose={onClose}
        postoNome="CLP"
        pendenciasCount={2}
        onConfirm={onConfirm}
      />
    );

    await user.click(screen.getByRole("button", { name: /Confirmar fechamento/i }));
    expect(await screen.findByText(/mínimo 5 caracteres/i)).toBeInTheDocument();
    expect(onConfirm).not.toHaveBeenCalled();

    const textarea = screen.getByLabelText(/Resumo de fechamento/i);
    await user.type(textarea, "Turno encerrado sem alterações críticas.");
    await user.click(screen.getByRole("button", { name: /Confirmar fechamento/i }));

    expect(onConfirm).toHaveBeenCalledWith("Turno encerrado sem alterações críticas.");
  });
});
