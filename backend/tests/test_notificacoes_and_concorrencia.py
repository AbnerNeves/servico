from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient


def test_notifications_flow_and_mark_read(client_factory, seed_data):
    emp1 = client_factory("emp_clp_1", "Senha1234")
    emp2 = client_factory("emp_clp_2", "Senha1234")

    # Emp1 cria pendência crítica e fecha caderno -> emp2 deve receber 2 notificações
    posto_clp_id = str(seed_data["posto_clp"].id)
    emp1.post(
        f"/api/postos/{posto_clp_id}/pendencias",
        json={"titulo": "Alarme Geral", "descricao": "Verificar urgente", "prioridade": "CRITICA"},
    )
    cad = emp1.post("/api/cadernos").json()
    emp1.post(
        f"/api/cadernos/{cad['id']}/fechar",
        json={"resumo_fechamento": "Passagem com alarme crítico em aberto."},
    )

    notifs = emp2.get("/api/notificacoes").json()
    assert notifs["nao_lidas_count"] == 2
    tipos = {n["tipo"] for n in notifs["items"]}
    assert tipos == {"PENDENCIA_CRITICA", "CADERNO_FECHADO"}

    # Marcar uma como lida
    first_id = notifs["items"][0]["id"]
    r_one = emp2.post(f"/api/notificacoes/{first_id}/lida")
    assert r_one.status_code == 200
    assert r_one.json()["lida_em"] is not None

    assert emp2.get("/api/notificacoes").json()["nao_lidas_count"] == 1

    # Marcar todas como lidas
    assert emp2.post("/api/notificacoes/lidas").status_code == 200
    assert emp2.get("/api/notificacoes").json()["nao_lidas_count"] == 0


def test_concurrent_open_caderno_race_condition(app, seed_data):
    """Simula corrida de abertura simultânea no mesmo posto (RN-01 + índice único parcial)."""
    c1 = TestClient(app)
    c2 = TestClient(app)
    assert c1.post("/api/auth/login", json={"login": "emp_clp_1", "senha": "Senha1234"}).status_code == 200
    assert c2.post("/api/auth/login", json={"login": "emp_clp_2", "senha": "Senha1234"}).status_code == 200

    def _open(client: TestClient):
        return client.post("/api/cadernos")

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_open, c1)
        f2 = pool.submit(_open, c2)
        r1 = f1.result()
        r2 = f2.result()

    statuses = sorted([r1.status_code, r2.status_code])
    assert statuses == [201, 409], f"Esperado [201, 409], obtido {statuses}"

    conflict = r1 if r1.status_code == 409 else r2
    assert conflict.json()["codigo"] == "CADERNO_ABERTO_NO_POSTO"
    assert "caderno_id" in conflict.json()["detalhes"]

    c1.close()
    c2.close()


def test_partial_unique_index_converts_integrity_error_to_409(
    client_factory, seed_data, monkeypatch
):
    """Força a janela de corrida entre pré-validação e INSERT para testar o índice único parcial."""
    from app.repositories.caderno_repo import CadernoRepository

    emp1 = client_factory("emp_clp_1", "Senha1234")
    emp2 = client_factory("emp_clp_2", "Senha1234")

    cad1 = emp1.post("/api/cadernos").json()

    original_get = CadernoRepository.get_aberto_no_posto
    calls = {"n": 0}

    def _stale_first_read(self, posto_id):
        calls["n"] += 1
        if calls["n"] == 1:
            return None  # Simula leitura anterior ao commit concorrente
        return original_get(self, posto_id)

    monkeypatch.setattr(CadernoRepository, "get_aberto_no_posto", _stale_first_read)

    r_race = emp2.post("/api/cadernos")
    assert r_race.status_code == 409
    body = r_race.json()
    assert body["codigo"] == "CADERNO_ABERTO_NO_POSTO"
    assert body["detalhes"]["caderno_id"] == cad1["id"]
