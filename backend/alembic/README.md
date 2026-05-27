Alembic configuration for Alvo Certo backend.

Usage:

1. Install alembic in your environment: `pip install alembic`
2. Set `DATABASE_URL` environment variable to your database.
3. Run migrations:

```bash
alembic -c backend/alembic.ini upgrade head
```

Note: you may need to create a minimal `backend/alembic.ini` pointing to this `env.py`.
