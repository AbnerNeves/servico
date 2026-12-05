import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Badge } from "@/components/ui/Badge";

describe("Badge", () => {
  it("renderiza texto acessível para status ABERTO e PENDENTE", () => {
    render(
      <div>
        <Badge variant="aberto" />
        <Badge variant="pendente" />
        <Badge variant="critica" />
      </div>
    );

    expect(screen.getByText("ABERTO")).toBeInTheDocument();
    expect(screen.getByText("PENDENTE")).toBeInTheDocument();
    expect(screen.getByText("Crítica")).toBeInTheDocument();
  });
});
