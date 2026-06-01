# Alvo Certo

Aplicacao de prospeccao comercial para operacoes logisticas.

## Estrutura

- `backend/`: API FastAPI, modelos, seguranca, scripts e dados locais de desenvolvimento.
- `application/`: servicos de negocio reutilizaveis.
- `domain/`: entidades e objetos de valor.
- `adapters/`: integracoes externas e repositorios legados.
- `frontend/`: base do frontend Vite.
- `infra/`: Docker Compose, Nginx e migracoes.
- `docs/`: contratos e documentacao de seguranca.

## Desenvolvimento local

Criar as tabelas SQLite usadas pela API:

```bash
python backend/app/db.py
```

Subir a API:

```bash
uvicorn backend.api.app:app --reload
```

Criar ou atualizar o usuário admin usando seed padrão:

```bash
cd backend
..\venv\Scripts\python -m backend.scripts.seed_auth
```

Ou com credenciais explícitas:

```bash
cd backend
..\venv\Scripts\python -m backend.scripts.seed_auth --admin-email comercial@mercam.com.br --admin-password Victor147
```

As credenciais de login do admin podem ser usadas no frontend:
- email: `comercial@mercam.com.br`
- senha: `Victor147`

Subir o frontend localmente:

```bash
cd frontend
npm install
npm run dev
```

O frontend local espera a API em `http://localhost:8000` e o Vite roda por padrão em `http://localhost:5173`.
> Use `npm install` no diretório `frontend` antes do primeiro `npm run dev`.
Aplicar a migracao inicial em PostgreSQL:

```bash
psql $DATABASE_URL -f infra/migrations/001_init_schema.sql
```

## Dados sensiveis

Arquivos `.env`, bancos locais, caches, exports e bases de leads nao devem ir para o Git.
