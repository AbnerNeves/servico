import { describe, expect, it } from "vitest";
import { ApiError, getFriendlyErrorMessage } from "@/lib/errors";

describe("getFriendlyErrorMessage", () => {
  it("mapeia códigos conhecidos da API para mensagens amigáveis em pt-BR", () => {
    const err = new ApiError(403, {
      codigo: "CADERNO_SOMENTE_LEITURA",
      mensagem: "raw",
    });
    expect(getFriendlyErrorMessage(err)).toContain("somente leitura");
  });

  it("preserva mensagem específica de conflito de caderno aberto (RN-01/RN-02)", () => {
    const err = new ApiError(409, {
      codigo: "CADERNO_ABERTO_NO_POSTO",
      mensagem: "Você já possui um caderno aberto neste posto.",
    });
    expect(getFriendlyErrorMessage(err)).toBe("Você já possui um caderno aberto neste posto.");
  });
});
