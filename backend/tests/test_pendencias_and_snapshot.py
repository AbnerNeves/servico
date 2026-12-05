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
