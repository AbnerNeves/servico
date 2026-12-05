from datetime import datetime, timezone

import pytest

from app.services.auditoria_service import AuditoriaService


def test_rn09_rn10_supervisor_corrections_redirect_reopen_and_transfer(
    client_factory, seed_data
):
    emp1 = client_factory("emp_clp_1", "Senha1234")
    sup = client_factory("sup1", "Super1234")

    # Emp1 abre, cria apontamento e fecha caderno
    cad = emp1.post("/api/cadernos").json()
    cid = cad["id"]
    now_iso = datetime.now(timezone.utc).isoformat()
    ap = emp1.post(
        f"/api/cadernos/{cid}/apontamentos",
        json={"categoria": "ATIVIDADE", "descricao": "Inspeção bomba B1", "ocorrido_em": now_iso},
    ).json()
    ap_id = ap["id"]

    emp1.post(
        f"/api/cadernos/{cid}/fechar",
        json={"resumo_fechamento": "Turno concluído normalmente."},
    )

    # Supervisor tenta corrigir apontamento em caderno fechado sem motivo >= 10 chars -> 422
    r_no_motivo = sup.patch(
        f"/api/apontamentos/{ap_id}",
        json={"descricao": "Inspeção bomba B2", "motivo": "curto"},
    )
    assert r_no_motivo.status_code == 422
    assert r_no_motivo.json()["codigo"] == "MOTIVO_OBRIGATORIO"

    # Supervisor corrige apontamento com motivo válido -> 200 + auditoria + notificação ao autor
    r_fix = sup.patch(
        f"/api/apontamentos/{ap_id}",
        json={
            "descricao": "Inspeção bomba B2 (corrigido)",
            "motivo": "Operador informou bomba B1 por engano na passagem",
        },
    )
    assert r_fix.status_code == 200
    assert r_fix.json()["autor_id"] == ap["autor_id"]
    assert r_fix.json()["criado_em"] == ap["criado_em"]

    # Supervisor inclui apontamento corretivo em caderno fechado
    r_add_fix = sup.post(
        f"/api/cadernos/{cid}/apontamentos",
        json={
            "categoria": "INFORMACAO",
            "descricao": "Registro complementar de calibração",
            "ocorrido_em": now_iso,
            "motivo": "Necessário registrar calibração omitida no fechamento",
        },
    )
    assert r_add_fix.status_code == 201

    # Supervisor redireciona caderno fechado para outro posto ativo (Supervisório)
    r_redir = sup.post(
        f"/api/cadernos/{cid}/redirecionar",
        json={
            "novo_posto_id": str(seed_data["posto_sup"].id),
            "motivo": "Caderno registrado no posto errado pelo turno anterior",
        },
    )
    assert r_redir.status_code == 200
    assert r_redir.json()["posto_id"] == str(seed_data["posto_sup"].id)

    # Supervisor reabre o caderno fechado
    r_reopen = sup.post(
        f"/api/cadernos/{cid}/reabrir",
        json={"motivo": "Necessário complementar registros do turno encerrado"},
    )
    assert r_reopen.status_code == 200
    assert r_reopen.json()["status"] == "ABERTO"
    assert r_reopen.json()["fechado_em"] is None
    assert r_reopen.json()["pendencias_snapshot"] is None

    # Pendência transferida para outro posto (RN-09/RN-10)
    p = emp1.post(
        f"/api/postos/{seed_data['posto_clp'].id}/pendencias",
        json={"titulo": "Ajustar tela SCADA", "descricao": "Tag incorreta", "prioridade": "MEDIA"},
    ).json()
    r_transf = sup.post(
        f"/api/pendencias/{p['id']}/transferir",
        json={
            "novo_posto_id": str(seed_data["posto_sup"].id),
            "motivo": "Escopo pertence à equipe do posto Supervisório",
        },
    )
    assert r_transf.status_code == 200
    assert r_transf.json()["posto_id"] == str(seed_data["posto_sup"].id)

    # Consulta de auditoria apenas por Supervisor
    assert emp1.get("/api/auditoria").status_code == 403
    audit = sup.get("/api/auditoria").json()
    acoes = {item["acao"] for item in audit["items"]}
    assert {
        "FECHAR_CADERNO",
        "CORRIGIR_APONTAMENTO",
        "INCLUIR_APONTAMENTO_CORRETIVO",
        "REDIRECIONAR_CADERNO",
        "REABRIR_CADERNO",
        "TRANSFERIR_PENDENCIA",
    }.issubset(acoes)


def test_rn16_audit_failure_rolls_back_operation(client_factory, seed_data, monkeypatch):
    emp1 = client_factory("emp_clp_1", "Senha1234")
    cad = emp1.post("/api/cadernos").json()
    cid = cad["id"]

    def _boom(*args, **kwargs):
        raise RuntimeError("Falha simulada na gravação de auditoria")

    monkeypatch.setattr(AuditoriaService, "registrar", _boom)

    with pytest.raises(RuntimeError):
        emp1.post(
            f"/api/cadernos/{cid}/fechar",
            json={"resumo_fechamento": "Tentando fechar com auditoria falhando"},
        )

    # Como a auditoria falhou, toda a transação sofreu rollback: caderno continua ABERTO!
    cad_check = emp1.get(f"/api/cadernos/{cid}").json()
    assert cad_check["status"] == "ABERTO"
    assert cad_check["fechado_em"] is None
