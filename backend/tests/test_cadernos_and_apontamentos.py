from datetime import datetime, timedelta, timezone


def test_rn01_rn02_open_caderno_exclusivity_and_rn14_inactive_posto(
    client_factory, seed_data
):
    emp1 = client_factory("emp_clp_1", "Senha1234")
    emp2 = client_factory("emp_clp_2", "Senha1234")
    sup = client_factory("sup1", "Super1234")

    # RN-14: Posto inativo não aceita novos cadernos
    r_inativo = sup.post("/api/cadernos", json={"posto_id": str(seed_data["posto_inativo"].id)})
    assert r_inativo.status_code == 422
    assert r_inativo.json()["codigo"] == "POSTO_INATIVO"

    # Emp1 não pode abrir em outro posto
    r_outro = emp1.post("/api/cadernos", json={"posto_id": str(seed_data["posto_sup"].id)})
    assert r_outro.status_code == 403

    # Emp1 abre caderno no CLP
    r_open = emp1.post("/api/cadernos")
    assert r_open.status_code == 201
    caderno_id = r_open.json()["id"]

    # RN-02: Mesmo autor tentando abrir novamente -> 409 com mensagem específica
    r_dup_self = emp1.post("/api/cadernos")
    assert r_dup_self.status_code == 409
    body_self = r_dup_self.json()
    assert body_self["codigo"] == "CADERNO_ABERTO_NO_POSTO"
    assert body_self["detalhes"]["caderno_id"] == caderno_id
    assert body_self["detalhes"]["eh_proprio_autor"] is True
    assert "Você já possui um caderno aberto" in body_self["mensagem"]

    # RN-01: Outro empregado do mesmo posto -> 409 com caderno_id
    r_dup_other = emp2.post("/api/cadernos")
    assert r_dup_other.status_code == 409
    assert r_dup_other.json()["detalhes"]["caderno_id"] == caderno_id
    assert r_dup_other.json()["detalhes"]["eh_proprio_autor"] is False

    # RN-01: Supervisor também não pode abrir segundo caderno no mesmo posto
    r_dup_sup = sup.post("/api/cadernos", json={"posto_id": str(seed_data["posto_clp"].id)})
    assert r_dup_sup.status_code == 409
    assert r_dup_sup.json()["codigo"] == "CADERNO_ABERTO_NO_POSTO"

    # Supervisor pode abrir simultaneamente em OUTRO posto ativo (Supervisório)
    r_sup_other = sup.post("/api/cadernos", json={"posto_id": str(seed_data["posto_sup"].id)})
    assert r_sup_other.status_code == 201


def test_rn05_rn06_rn07_rn08_rn11_rn12_full_lifecycle(client_factory, seed_data):
    emp1 = client_factory("emp_clp_1", "Senha1234")
    emp2 = client_factory("emp_clp_2", "Senha1234")
    emp_other_posto = client_factory("emp_sup_1", "Senha1234")

    caderno = emp1.post("/api/cadernos").json()
    cid = caderno["id"]

    # Leitura de caderno aberto permitida (somente leitura) para todos autenticados
    r_read_other = emp_other_posto.get(f"/api/cadernos/{cid}")
    assert r_read_other.status_code == 200
    assert r_read_other.json()["pode_editar"] is False

    # Mas outro empregado NÃO pode adicionar apontamento no caderno aberto de emp1
    now_iso = datetime.now(timezone.utc).isoformat()
    r_forbid_ap = emp2.post(
        f"/api/cadernos/{cid}/apontamentos",
        json={"categoria": "ATIVIDADE", "descricao": "Tentativa", "ocorrido_em": now_iso},
    )
    assert r_forbid_ap.status_code == 403

    # RN-05: ocorrido_em futuro > 5 min é rejeitado (422)
    future_iso = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()
    r_future = emp1.post(
        f"/api/cadernos/{cid}/apontamentos",
        json={"categoria": "OCORRENCIA", "descricao": "Futuro", "ocorrido_em": future_iso},
    )
    assert r_future.status_code == 422
    assert r_future.json()["codigo"] == "OCORRIDO_EM_FUTURO"

    # Criação, edição e cancelamento lógico de apontamento
    r_ap = emp1.post(
        f"/api/cadernos/{cid}/apontamentos",
        json={"categoria": "ATIVIDADE", "descricao": "Verificação de CLP 01", "ocorrido_em": now_iso},
    )
    assert r_ap.status_code == 201
    ap_id = r_ap.json()["id"]

    r_edit = emp1.patch(
        f"/api/apontamentos/{ap_id}",
        json={"descricao": "Verificação de CLP 01 concluída"},
    )
    assert r_edit.status_code == 200
    assert r_edit.json()["descricao"] == "Verificação de CLP 01 concluída"

    r_cancel = emp1.post(f"/api/apontamentos/{ap_id}/cancelar")
    assert r_cancel.status_code == 200
    assert r_cancel.json()["status"] == "CANCELADO"

    # RN-06: Fechar sem resumo adequado (< 5 chars) -> 422
    r_close_short = emp1.post(f"/api/cadernos/{cid}/fechar", json={"resumo_fechamento": "ok"})
    assert r_close_short.status_code == 422

    # RN-06: Fechar com resumo válido (mesmo com 0 apontamentos ativos)
    r_close = emp1.post(
        f"/api/cadernos/{cid}/fechar",
        json={"resumo_fechamento": "Turno encerrado sem pendências críticas."},
    )
    assert r_close.status_code == 200
    assert r_close.json()["status"] == "FECHADO"
    assert r_close.json()["fechado_em"] is not None

    # Fechar novamente -> 409 CADERNO_JA_FECHADO
    r_close_again = emp1.post(
        f"/api/cadernos/{cid}/fechar",
        json={"resumo_fechamento": "Tentando fechar de novo"},
    )
    assert r_close_again.status_code == 409
    assert r_close_again.json()["codigo"] == "CADERNO_JA_FECHADO"

    # RN-07: Somente leitura após fechamento para EMPREGADO
    r_ro_patch = emp1.patch(f"/api/cadernos/{cid}", json={"resumo_fechamento": "Editando"})
    assert r_ro_patch.status_code == 403
    assert r_ro_patch.json()["codigo"] == "CADERNO_SOMENTE_LEITURA"

    r_ro_ap = emp1.post(
        f"/api/cadernos/{cid}/apontamentos",
        json={"categoria": "INFORMACAO", "descricao": "Tarde demais", "ocorrido_em": now_iso},
    )
    assert r_ro_ap.status_code == 403
    assert r_ro_ap.json()["codigo"] == "CADERNO_SOMENTE_LEITURA"

    # RN-11: Autor não pode receber o próprio caderno; empregado de outro posto não pode receber
    assert emp1.post(f"/api/cadernos/{cid}/receber").status_code == 422
    assert emp_other_posto.post(f"/api/cadernos/{cid}/receber").status_code == 403

    # RN-11: Emp2 abre próximo caderno no CLP -> ciência automática + aviso
    r_open2 = emp2.post("/api/cadernos")
    assert r_open2.status_code == 201
    open2_data = r_open2.json()
    assert open2_data["caderno_recebido_id"] == cid
    assert "Você assumiu o serviço do caderno de João CLP" == open2_data["aviso_recebimento"]

    # RN-12: Cadeia de custódia aponta para o caderno anterior
    assert open2_data["caderno_anterior"]["id"] == cid

    # RN-11: Receber novamente é idempotente (200 sem alterar recebido_em)
    cad1_after = emp2.get(f"/api/cadernos/{cid}").json()
    first_recebido_em = cad1_after["recebido_em"]
    assert first_recebido_em is not None

    r_idem = emp2.post(f"/api/cadernos/{cid}/receber")
    assert r_idem.status_code == 200
    assert r_idem.json()["recebido_em"] == first_recebido_em


def test_apontamento_link_validation_and_manutencao_removed(client_factory, seed_data):
    emp1 = client_factory("emp_clp_1", "Senha1234")
    cid = emp1.post("/api/cadernos").json()["id"]
    now_iso = datetime.now(timezone.utc).isoformat()

    # Categoria MANUTENCAO removida -> 422
    r_manut = emp1.post(
        f"/api/cadernos/{cid}/apontamentos",
        json={"categoria": "MANUTENCAO", "descricao": "Troca de placa", "ocorrido_em": now_iso},
    )
    assert r_manut.status_code == 422
    assert r_manut.json()["codigo"] == "VALIDACAO_ERRO"

    # Link inválido / esquema não permitido -> 422 LINK_INVALIDO
    r_bad_link = emp1.post(
        f"/api/cadernos/{cid}/apontamentos",
        json={
            "categoria": "INFORMACAO",
            "descricao": "Manual do CLP",
            "link": "javascript:alert(1)",
            "ocorrido_em": now_iso,
        },
    )
    assert r_bad_link.status_code == 422
    assert r_bad_link.json()["codigo"] == "LINK_INVALIDO"

    # Link válido (https) é salvo, editado e pode ser limpo
    r_ok = emp1.post(
        f"/api/cadernos/{cid}/apontamentos",
        json={
            "categoria": "ATIVIDADE",
            "descricao": "Ordem de serviço aberta",
            "link": "https://intranet.empresa.local/os/4821",
            "ocorrido_em": now_iso,
        },
    )
    assert r_ok.status_code == 201
    ap_id = r_ok.json()["id"]
    assert r_ok.json()["link"] == "https://intranet.empresa.local/os/4821"

    r_upd = emp1.patch(
        f"/api/apontamentos/{ap_id}",
        json={"link": "https://intranet.empresa.local/os/9999"},
    )
    assert r_upd.status_code == 200
    assert r_upd.json()["link"] == "https://intranet.empresa.local/os/9999"

    r_clear = emp1.patch(f"/api/apontamentos/{ap_id}", json={"limpar_link": True})
    assert r_clear.status_code == 200
    assert r_clear.json()["link"] is None
