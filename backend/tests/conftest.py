from collections.abc import Generator
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import get_db
from app.core.rate_limit import login_rate_limiter
from app.core.security import hash_password
from app.main import create_app
from app.models import Base, Posto, Usuario
from app.models.enums import PerfilUsuario


@pytest.fixture()
def engine(tmp_path):
    db_file = tmp_path / "test_passagem.db"
    eng = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False, "timeout": 15},
    )

    @event.listens_for(eng, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()

    Base.metadata.create_all(bind=eng)
    yield eng
    Base.metadata.drop_all(bind=eng)
    eng.dispose()


@pytest.fixture()
def db_session_factory(engine):
    return sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


@pytest.fixture()
def db(db_session_factory) -> Generator[Session, None, None]:
    session = db_session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def app(db_session_factory):
    login_rate_limiter.reset()
    application = create_app()

    def _override_get_db():
        session = db_session_factory()
        try:
            yield session
        finally:
            session.close()

    application.dependency_overrides[get_db] = _override_get_db
    return application


@pytest.fixture()
def seed_data(db: Session) -> dict:
    posto_clp = Posto(nome="CLP", ativo=True)
    posto_sup = Posto(nome="Supervisório", ativo=True)
    posto_inativo = Posto(nome="Sala Antiga", ativo=False)
    db.add_all([posto_clp, posto_sup, posto_inativo])
    db.flush()

    supervisor = Usuario(
        login="sup1",
        nome="Maria Supervisora",
        senha_hash=hash_password("Super1234"),
        perfil=PerfilUsuario.SUPERVISOR,
        posto_id=None,
        ativo=True,
        deve_trocar_senha=False,
    )
    emp_clp_1 = Usuario(
        login="emp_clp_1",
        nome="João CLP",
        senha_hash=hash_password("Senha1234"),
        perfil=PerfilUsuario.EMPREGADO,
        posto_id=posto_clp.id,
        ativo=True,
        deve_trocar_senha=False,
    )
    emp_clp_2 = Usuario(
        login="emp_clp_2",
        nome="Ana CLP",
        senha_hash=hash_password("Senha1234"),
        perfil=PerfilUsuario.EMPREGADO,
        posto_id=posto_clp.id,
        ativo=True,
        deve_trocar_senha=False,
    )
    emp_sup_1 = Usuario(
        login="emp_sup_1",
        nome="Carlos Supervisório",
        senha_hash=hash_password("Senha1234"),
        perfil=PerfilUsuario.EMPREGADO,
        posto_id=posto_sup.id,
        ativo=True,
        deve_trocar_senha=False,
    )
    db.add_all([supervisor, emp_clp_1, emp_clp_2, emp_sup_1])
    db.commit()

    return {
        "posto_clp": posto_clp,
        "posto_sup": posto_sup,
        "posto_inativo": posto_inativo,
        "supervisor": supervisor,
        "emp_clp_1": emp_clp_1,
        "emp_clp_2": emp_clp_2,
        "emp_sup_1": emp_sup_1,
    }


def make_client(app, login: str | None = None, senha: str | None = None) -> TestClient:
    client = TestClient(app)
    if login and senha:
        res = client.post("/api/auth/login", json={"login": login, "senha": senha})
        assert res.status_code == 200, f"Login failed: {res.status_code} {res.text}"
    return client


@pytest.fixture()
def client_factory(app):
    clients: list[TestClient] = []

    def _factory(login: str | None = None, senha: str | None = None) -> TestClient:
        c = make_client(app, login, senha)
        clients.append(c)
        return c

    yield _factory
    for c in clients:
        c.close()


def random_uuid() -> str:
    return str(uuid.uuid4())
