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

Main flow of backend

client generates qr code (store it in redis or memory as well) and server knows it
server will delay the response known as long polling
if the client scans the qr code, the iot device scanner will send a request to the server with that qr code and the server will respond to the client with the result of the scan.
server also verifies the qr code if it is valid and will respond to iot as well with multipart with the client's files to be printed
server will now deduct client's credit balance


## Development mode

Set `APP_ENV=development` in the root `.env`. It defaults to `production`, where
Swagger/OpenAPI and the `/dev` routes are disabled.

In development mode, Swagger is available at `/docs` and these routes are mounted
only in development:

- `GET/POST /dev/paper-sizes`, `PATCH /dev/paper-sizes/{id}`
- `GET/POST /dev/print-prices`, `PATCH/DELETE /dev/print-prices/{id}`
- `GET /dev/users`
- `POST /dev/users/{id}/credits` — signed `amount_centavos` adjustment, recorded as a `Wallet_Transactions` `ADJUSTMENT`
- `POST /dev/seed` — idempotently adds default paper sizes and print price bands when those tables are empty/missing

Print price bands are stored per `color_mode` and coverage range (`min_coverage`
inclusive, `max_coverage` exclusive; `max_coverage=null` is open-ended). Overlapping
bands for the same color mode are rejected.
