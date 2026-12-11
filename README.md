# Sistema de Passagem de Serviço (Cadernos)

Aplicação web desenvolvida para equipes de automação manterem o histórico contínuo de atividades, ocorrências e pendências entre turnos, com cadeia de custódia, snapshot histórico de pendências e trilha completa de auditoria.

## Arquitetura e Stack

- **Frontend (`/frontend`)**: Next.js 15 (App Router, TypeScript, `output: 'standalone'`), Tailwind CSS, TanStack Query, React Hook Form + Zod, Lucide Icons. Interface em português do Brasil, responsiva e acessível (WCAG AA).
- **Backend (`/backend`)**: FastAPI (Python 3.12), SQLAlchemy 2.x, Alembic, Pydantic v2, Uvicorn, Argon2, JWT em cookies `httpOnly` (`access_token` + `refresh_token` rotativo e revogável).
- **Banco de Dados**: PostgreSQL 16 com índice único parcial garantindo 1 caderno aberto por posto (`uq_cadernos_posto_aberto`) e `JSONB` para snapshots e auditoria.
- **Deploy**: Docker Compose em VPS Linux atrás do **Traefik** com TLS automático, domínio único (`APP_DOMAIN`) e banco isolado na rede interna.

## Pré-requisitos (VPS Linux)

- Docker Engine 24+ e Docker Compose Plugin (`docker compose version`)
- Traefik já em execução no VPS conectado a uma rede Docker externa (ex.: `proxy` ou `traefik_net`) com `certresolver` configurado (ex.: `letsencrypt`)
- Registro DNS (`A` / `AAAA`) apontando `APP_DOMAIN` para o IP do VPS

## Deploy em Produção (VPS Linux com Traefik)

### 1. Criar a rede externa do proxy (caso ainda não exista)

```bash
docker network create proxy
```

> Se o seu Traefik usar outro nome de rede (por exemplo, `traefik_net`), informe esse nome em `PROXY_NETWORK` no arquivo `.env`.

### 2. Clonar o repositório e configurar variáveis de ambiente

```bash
git clone <URL_DO_REPOSITORIO> passagem-servico
cd passagem-servico
cp .env.example .env
```

Edite `.env` com valores seguros:
- `APP_DOMAIN`: domínio da aplicação (ex.: `passagem.suaempresa.com.br`)
- `PROXY_NETWORK`: nome da rede externa do Traefik (ex.: `proxy`)
- `TRAEFIK_CERTRESOLVER`: nome do resolver TLS do seu Traefik (ex.: `letsencrypt`)
- `POSTGRES_PASSWORD` e `DATABASE_URL`: senha forte e URL correspondente
- `JWT_SECRET`: gere com `openssl rand -hex 64`
- `COOKIE_SECURE=true` (obrigatório atrás de HTTPS)
- `ENABLE_DOCS=false` (desabilita Swagger/OpenAPI em produção)
- `SEED_SUPERVISOR_LOGIN`, `SEED_SUPERVISOR_SENHA`, `SEED_POSTO_NOME`: credenciais iniciais do usuário `admin` (perfil `SUPERVISOR`). Se `SEED_SUPERVISOR_SENHA` ficar vazia, o sistema gera automaticamente uma senha aleatória segura no primeiro boot e a exibe uma única vez em `docker compose logs api`. Em ambos os casos, a troca de senha é obrigatória no primeiro acesso (`deve_trocar_senha=true`).

### 3. Subir a aplicação

```bash
docker compose up -d --build
```

Na inicialização, o serviço `api` executa automaticamente:
1. `alembic upgrade head` (migrations no PostgreSQL)
2. `python -m app.seed` (seed idempotente do posto inicial e do primeiro Supervisor)
3. `uvicorn` com `--proxy-headers` e `--forwarded-allow-ips`

### 4. Verificar saúde dos serviços

```bash
docker compose ps
docker compose logs -f api web
curl -fsS https://${APP_DOMAIN}/api/health
```

## Desenvolvimento Local (sem Traefik)

Para testar localmente via HTTP (`http://localhost:3000`):

```bash
docker compose -f docker-compose.dev.yml up --build
```

- Frontend: `http://localhost:3000`
- API + Swagger: `http://localhost:8000/api/docs`
- Login inicial: `admin` com a senha aleatória exibida no primeiro boot em `docker compose -f docker-compose.dev.yml logs api` (troca de senha obrigatória no primeiro acesso)

## Backup e Restore do PostgreSQL

### Gerar backup lógico (`.dump` comprimido)

```bash
mkdir -p backups
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' \
  > "backups/passagem_$(date +%Y%m%d_%H%M%S).dump"
```

### Restaurar a partir de um backup

```bash
# 1. Pare a API para evitar escritas concorrentes durante o restore
docker compose stop api

# 2. Restaure o arquivo .dump no banco
cat backups/passagem_YYYYMMDD_HHMMSS.dump | \
  docker compose exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner'

# 3. Suba a API novamente (executa migrations se houver)
docker compose start api
```

## Atualização da Aplicação em Produção

```bash
# 1. Faça um backup antes de atualizar
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' \
  > "backups/pre_update_$(date +%Y%m%d_%H%M%S).dump"

# 2. Baixe a nova versão
git pull origin main

# 3. Reconstrua e reinicie os containers sem apagar o volume pgdata
docker compose up -d --build

# 4. Confira logs e healthcheck
docker compose ps
docker compose logs --tail=100 api
```

## Testes Automatizados

### Backend (pytest)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Linux/macOS (ou .venv\Scripts\activate no Windows)
pip install -r requirements.txt
pytest -v
```

### Frontend (Vitest + Typecheck)

```bash
cd frontend
npm install
npm run typecheck
npm test
npm run build
```
