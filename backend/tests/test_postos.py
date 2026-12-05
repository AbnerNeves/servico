def test_postos_crud_duplicate_and_inactive_history(client_factory, seed_data):
    sup = client_factory("sup1", "Super1234")
    emp1 = client_factory("emp_clp_1", "Senha1234")

    # Empregado não pode criar posto
    assert emp1.post("/api/postos", json={"nome": "Instrumentação"}).status_code == 403

    # Supervisor cria posto
    r_new = sup.post("/api/postos", json={"nome": "Instrumentação"})
    assert r_new.status_code == 201
    novo_id = r_new.json()["id"]

    # Nome duplicado (case-insensitive) -> 409
    r_dup = sup.post("/api/postos", json={"nome": "instrumentação"})
    assert r_dup.status_code == 409
    assert r_dup.json()["codigo"] == "POSTO_NOME_DUPLICADO"

    # Abre e fecha um caderno no novo posto
    cad = sup.post("/api/cadernos", json={"posto_id": novo_id}).json()
    sup.post(
        f"/api/cadernos/{cad['id']}/fechar",
        json={"resumo_fechamento": "Encerramento antes da desativação."},
    )

    # Desativa posto -> novos cadernos falham com 422 POSTO_INATIVO, mas histórico segue legível (RN-14)
    r_off = sup.patch(f"/api/postos/{novo_id}", json={"ativo": False})
    assert r_off.status_code == 200
    assert r_off.json()["ativo"] is False

    r_open_off = sup.post("/api/cadernos", json={"posto_id": novo_id})
    assert r_open_off.status_code == 422
    assert r_open_off.json()["codigo"] == "POSTO_INATIVO"

    timeline = emp1.get(f"/api/postos/{novo_id}/cadernos").json()
    assert timeline["total"] == 1
    assert timeline["items"][0]["id"] == cad["id"]
