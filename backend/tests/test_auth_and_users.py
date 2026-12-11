from app.core.security import verify_password
from app.seed import run_seed


def test_seed_is_idempotent(db):
    generated = run_seed(db)
    second = run_seed(db)
    from sqlalchemy import func, select
    from app.models import Posto, Usuario

    assert generated is not None
    assert len(generated) >= 16
    assert second is None
    assert db.scalar(select(func.count(Posto.id))) == 1
    assert db.scalar(select(func.count(Usuario.id))) == 1
    sup = db.scalar(select(Usuario))
    assert sup is not None
    assert sup.login == "admin"
    assert sup.deve_trocar_senha is True
    assert verify_password(generated, sup.senha_hash) is True


def test_login_logout_refresh_rotation_and_reuse_detection(client_factory, seed_data):
    c = client_factory()

    res = c.post("/api/auth/login", json={"login": "emp_clp_1", "senha": "Senha1234"})
    assert res.status_code == 200
    assert res.json()["login"] == "emp_clp_1"

    old_refresh = c.cookies.get("ps_refresh_token")
    assert old_refresh is not None

    # Rotaciona o refresh token
    res_ref = c.post("/api/auth/refresh")
    assert res_ref.status_code == 200
    new_refresh = c.cookies.get("ps_refresh_token")
    assert new_refresh != old_refresh

    # Reutilização de token antigo revogado deve falhar e revogar sessões
    c2 = client_factory()
    c2.cookies.set("ps_refresh_token", old_refresh)
    res_reuse = c2.post("/api/auth/refresh")
    assert res_reuse.status_code == 401
    assert res_reuse.json()["codigo"] == "TOKEN_INVALIDO"

    # Agora até o novo refresh foi revogado por segurança
    res_after_reuse = c.post("/api/auth/refresh")
    assert res_after_reuse.status_code == 401


def test_brute_force_lockout_after_5_attempts(client_factory, seed_data):
    c = client_factory()
    for i in range(4):
        res = c.post("/api/auth/login", json={"login": "emp_clp_1", "senha": "Errada999"})
        assert res.status_code == 401
        assert res.json()["codigo"] == "CREDENCIAIS_INVALIDAS"

    res5 = c.post("/api/auth/login", json={"login": "emp_clp_1", "senha": "Errada999"})
    assert res5.status_code == 423
    assert res5.json()["codigo"] == "CONTA_BLOQUEADA"

    # Mesmo com a senha correta, continua bloqueado
    res_ok = c.post("/api/auth/login", json={"login": "emp_clp_1", "senha": "Senha1234"})
    assert res_ok.status_code == 423


def test_rn13_user_creation_forced_password_change_and_self_protection(
    client_factory, seed_data
):
    sup_client = client_factory("sup1", "Super1234")
    posto_id = str(seed_data["posto_clp"].id)

    # Empregado sem posto -> 422
    r_no_posto = sup_client.post(
        "/api/usuarios",
        json={
            "login": "novo_sem_posto",
            "nome": "Sem Posto",
            "senha": "Inicial123",
            "perfil": "EMPREGADO",
        },
    )
    assert r_no_posto.status_code == 422
    assert r_no_posto.json()["codigo"] == "EMPREGADO_SEM_POSTO"

    # Senha fraca (só letras) -> 422
    r_weak = sup_client.post(
        "/api/usuarios",
        json={
            "login": "novo_fraco",
            "nome": "Fraco",
            "senha": "apenasletras",
            "perfil": "EMPREGADO",
            "posto_id": posto_id,
        },
    )
    assert r_weak.status_code == 422
    assert r_weak.json()["codigo"] == "SENHA_FRACA"

    # Criação válida -> deve_trocar_senha=True
    r_ok = sup_client.post(
        "/api/usuarios",
        json={
            "login": "novo_emp",
            "nome": "Pedro Novo",
            "senha": "Inicial123",
            "perfil": "EMPREGADO",
            "posto_id": posto_id,
        },
    )
    assert r_ok.status_code == 201
    novo_id = r_ok.json()["id"]
    assert r_ok.json()["deve_trocar_senha"] is True

    # Primeiro login bloqueia rotas de negócio até trocar senha
    emp_client = client_factory("novo_emp", "Inicial123")
    r_blocked = emp_client.get("/api/postos")
    assert r_blocked.status_code == 403
    assert r_blocked.json()["codigo"] == "TROCA_SENHA_OBRIGATORIA"

    # Troca a senha e libera acesso
    r_change = emp_client.post(
        "/api/auth/trocar-senha",
        json={"senha_atual": "Inicial123", "nova_senha": "NovaSenha99"},
    )
    assert r_change.status_code == 200
    assert r_change.json()["deve_trocar_senha"] is False

    assert emp_client.get("/api/postos").status_code == 200

    # Supervisor não pode desativar a si mesmo nem rebaixar o próprio perfil
    sup_id = str(seed_data["supervisor"].id)
    r_self_deact = sup_client.post(f"/api/usuarios/{sup_id}/desativar")
    assert r_self_deact.status_code == 422
    assert r_self_deact.json()["codigo"] == "AUTO_MODIFICACAO_PROIBIDA"

    r_self_down = sup_client.patch(
        f"/api/usuarios/{sup_id}",
        json={"perfil": "EMPREGADO", "posto_id": posto_id},
    )
    assert r_self_down.status_code == 422
    assert r_self_down.json()["codigo"] == "AUTO_MODIFICACAO_PROIBIDA"

    # Desativar usuário bloqueia login (401)
    assert sup_client.post(f"/api/usuarios/{novo_id}/desativar").status_code == 200
    c_inativo = client_factory()
    r_login_inativo = c_inativo.post(
        "/api/auth/login",
        json={"login": "novo_emp", "senha": "NovaSenha99"},
    )
    assert r_login_inativo.status_code == 401
    assert r_login_inativo.json()["codigo"] == "USUARIO_INATIVO"

    # Empregado não pode criar usuários
    emp1 = client_factory("emp_clp_1", "Senha1234")
    assert emp1.get("/api/usuarios").status_code == 403
