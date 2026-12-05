from datetime import datetime, timedelta, timezone


def test_rn03_rn04_pendencias_inheritance_ordering_and_snapshot(client_factory, seed_data):
    emp1 = client_factory("emp_clp_1", "Senha1234")
    emp2 = client_factory("emp_clp_2", "Senha1234")
    emp_other = client_factory("emp_sup_1", "Senha1234")
    posto_clp_id = str(seed_data["posto_clp"].id)

    # RN-03: Criar pendência sem nenhum caderno aberto no posto
    prazo_cedo = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    prazo_tarde = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()

    p_baixa = emp1.post(
        f"/api/postos/{posto_clp_id}/pendencias",
        json={"titulo": "Limpar painel", "descricao": "Preventiva", "prioridade": "BAIXA"},
    )
    assert p_baixa.status_code == 201

    p_alta_tarde = emp1.post(
        f"/api/postos/{posto_clp_id}/pendencias",
        json={
            "titulo": "Calibrar transmissor T2",
            "descricao": "Desvio de leitura",
            "prioridade": "ALTA",
            "prazo": prazo_tarde,
        },
    )
    assert p_alta_tarde.status_code == 201

    p_alta_cedo = emp1.post(
        f"/api/postos/{posto_clp_id}/pendencias",
        json={
            "titulo": "Trocar módulo AI-04",
            "descricao": "Canal 3 em falha",
            "prioridade": "ALTA",
            "prazo": prazo_cedo,
        },
    )
    assert p_alta_cedo.status_code == 201

    p_critica = emp1.post(
        f"/api/postos/{posto_clp_id}/pendencias",
        json={
            "titulo": "Falha redundância CLP-A",
            "descricao": "CPU backup em alarme",
            "prioridade": "CRITICA",
        },
    )
    assert p_critica.status_code == 201

    # Usuário de outro posto pode LER, mas NÃO pode alterar pendências do CLP
    assert emp_other.get(f"/api/postos/{posto_clp_id}/pendencias").status_code == 200
    assert (
        emp_other.post(
            f"/api/postos/{posto_clp_id}/pendencias",
            json={"titulo": "Intruso", "descricao": "Erro", "prioridade": "MEDIA"},
        ).status_code
        == 403
    )

    # RN-04: Abrir caderno herda visualmente as pendências PENDENTE ordenadas corretamente
    cad1 = emp1.post("/api/cadernos").json()
    titulos = [p["titulo"] for p in cad1["pendencias_atuais"]]
    assert titulos == [
        "Falha redundância CLP-A",
        "Trocar módulo AI-04",
        "Calibrar transmissor T2",
        "Limpar painel",
    ]

    # Comentar e concluir uma pendência a partir do caderno aberto (vincula concluido_caderno_id)
    critica_id = p_critica.json()["id"]
    assert (
        emp1.post(
            f"/api/pendencias/{critica_id}/comentar",
            json={"comentario": "Iniciando diagnóstico da CPU backup"},
        ).status_code
        == 201
    )

    r_done = emp1.post(
        f"/api/pendencias/{critica_id}/concluir",
        json={"comentario": "CPU reiniciada e sincronizada"},
    )
    assert r_done.status_code == 200
    assert r_done.json()["status"] == "CONCLUIDO"
    assert r_done.json()["concluido_caderno_id"] == cad1["id"]

    # Eventos da pendência registrados
    eventos = emp1.get(f"/api/pendencias/{critica_id}/eventos").json()
    assert [e["tipo"] for e in eventos] == ["CRIADA", "COMENTADA", "CONCLUIDA"]

    # Fechar cad1 grava snapshot das 3 pendências ainda ativas
    closed1 = emp1.post(
        f"/api/cadernos/{cad1['id']}/fechar",
        json={"resumo_fechamento": "CPU backup normalizada, 3 pendências seguem abertas."},
    ).json()
    assert len(closed1["pendencias_snapshot"]) == 3

    # Depois do fechamento, emp2 conclui outra pendência
    baixa_id = p_baixa.json()["id"]
    assert emp2.post(f"/api/pendencias/{baixa_id}/concluir").status_code == 200

    # Leitura histórica de cad1 continua exibindo o snapshot congelado de 3 pendências!
    cad1_hist = emp2.get(f"/api/cadernos/{cad1['id']}").json()
    assert len(cad1_hist["pendencias_snapshot"]) == 3

    # Novo caderno aberto por emp2 herda apenas as 2 pendências ainda abertas
    cad2 = emp2.post("/api/cadernos").json()
    assert len(cad2["pendencias_atuais"]) == 2


def test_transformar_apontamento_em_pendencia_e_edicao_autor_caderno_aberto(
    client_factory, seed_data
):
    emp1 = client_factory("emp_clp_1", "Senha1234")
    emp2 = client_factory("emp_clp_2", "Senha1234")
    emp_other = client_factory("emp_sup_1", "Senha1234")

    cad = emp1.post("/api/cadernos").json()
    cid = cad["id"]
    now_iso = datetime.now(timezone.utc).isoformat()

    ap = emp1.post(
        f"/api/cadernos/{cid}/apontamentos",
        json={
            "categoria": "OCORRENCIA",
            "descricao": "Oscilação no transmissor PT-204",
            "ocorrido_em": now_iso,
        },
    ).json()
    ap_id = ap["id"]

    # Autor pode corrigir seu próprio apontamento enquanto o caderno está aberto
    r_edit_ok = emp1.patch(
        f"/api/apontamentos/{ap_id}",
        json={"descricao": "Oscilação no transmissor PT-204 — investigar borne"},
    )
    assert r_edit_ok.status_code == 200
    assert "investigar borne" in r_edit_ok.json()["descricao"]

    # Outro empregado não pode editar nem transformar apontamento de caderno aberto de terceiro
    assert emp2.patch(f"/api/apontamentos/{ap_id}", json={"descricao": "X"}).status_code == 403
    assert (
        emp2.post(
            f"/api/apontamentos/{ap_id}/transformar-em-pendencia",
            json={"titulo": "Inspecionar PT-204", "prioridade": "ALTA"},
        ).status_code
        == 403
    )
    assert (
        emp_other.post(
            f"/api/apontamentos/{ap_id}/transformar-em-pendencia",
            json={"titulo": "Inspecionar PT-204", "prioridade": "ALTA"},
        ).status_code
        == 403
    )

    # Autor transforma o apontamento em pendência crítica do posto
    r_prom = emp1.post(
        f"/api/apontamentos/{ap_id}/transformar-em-pendencia",
        json={"titulo": "Inspecionar transmissor PT-204", "prioridade": "CRITICA"},
    )
    assert r_prom.status_code == 201
    pend = r_prom.json()
    assert pend["origem_apontamento_id"] == ap_id
    assert pend["descricao"] == "Oscilação no transmissor PT-204 — investigar borne"
    assert pend["posto_id"] == str(seed_data["posto_clp"].id)

    # A pendência já aparece herdada no caderno aberto e gerou notificação crítica para colega do posto
    cad_atualizado = emp1.get(f"/api/cadernos/{cid}").json()
    assert any(p["id"] == pend["id"] for p in cad_atualizado["pendencias_atuais"])
    assert emp2.get("/api/notificacoes").json()["nao_lidas_count"] == 1

    # Apontamento cancelado não pode ser transformado em pendência
    assert emp1.post(f"/api/apontamentos/{ap_id}/cancelar").status_code == 200
    r_prom_canc = emp1.post(
        f"/api/apontamentos/{ap_id}/transformar-em-pendencia",
        json={"titulo": "Tentativa após cancelamento", "prioridade": "MEDIA"},
    )
    assert r_prom_canc.status_code == 409
    assert r_prom_canc.json()["codigo"] == "APONTAMENTO_JA_CANCELADO"
