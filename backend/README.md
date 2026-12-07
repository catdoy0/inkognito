## REQUIREMENTS
- python
- uv

```sh
uv venv --python 3.14.7

source .venv/bin/activate # Linux (Bash)
.venv\Scripts\activate # Windows (PowerShell)

uv sync

alembic upgrade head

uv run python -m src.main
```

.env:
```sh
DATABASE_URL=

JWT_SECRET=super-secret-key

GOOGLE_CLIENT_ID=

PAYMONGO_SK_TEST=
PAYMONGO_PK_TEST=
PAYMONGO_API_BASE=https://api.paymongo.com/v1

PAYMONGO_RETURN_URL=
PAYMONGO_WEBHOOK_SECRET=

PAYMONGO_MODE=test

CORS_ORIGINS=
```

how to make local postgres db:
```
CREATE DATABASE inkoginto;
\c inkoginto
CREATE USER inkognito_user WITH PASSWORD 'your_password_here';
ALTER DATABASE drms OWNER TO inkognito_user;
ALTER ROLE inkognito_user CREATEDB;

put this into your .env
"DATABASE_URL=postgresql://inkognito_user:your_password_here@localhost:5432/inkognito"
```
