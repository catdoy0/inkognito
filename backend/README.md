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

- `GET /dev/list_paper_sizes`, `POST /dev/create_paper_size`, `PATCH /dev/update_paper_size/{paper_size_id}`
- `GET /dev/list_print_prices`, `POST /dev/create_print_price`, `PATCH /dev/update_print_price/{price_id}`, `DELETE /dev/delete_print_price/{price_id}`
- `GET /dev/list_users`
- `POST /dev/change_user_password/{user_id}` — set a password for a user, including Google OAuth accounts created without one
- `POST /dev/adjust_user_credits/{user_id}` — signed `amount_centavos` adjustment, recorded as a `Wallet_Transactions` `ADJUSTMENT`
- `POST /dev/seed_defaults` — idempotently adds default paper sizes and print price bands when those tables are empty/missing
- `POST /dev/preview_pricing` — multipart pricing preview

Print price bands are stored per `color_mode` and coverage range (`min_coverage`
inclusive, `max_coverage` exclusive; `max_coverage=null` is open-ended). Overlapping
bands for the same color mode are rejected.


## Pricing service

`src/modules/pricing` analyzes uploads and calculates per-page pricing:

- Supported formats for pricing: PDF (rendered page-by-page with PyMuPDF), PNG, and JPEG.
- PDF rendering uses `PRICING_DPI` (default `67`) and enforces `PRICING_MAX_PAGES`
  (default `20`).
- Each page is analyzed individually:
  - B&W: `coverage = (pixels * 255 - sum(L)) / (pixels * 255) * 100`
  - Color: `coverage = sum(C + M + Y + K) / (pixels * 4 * 255) * 100`
- Coverage is looked up in active `Print_Prices` bands for the file's `color_mode`.
- Per-page price = matching band price per page + `Paper_Sizes.price_increase_centavos`;
  file subtotal = sum of per-page prices × copies.

## Uploads and cart

Uploaded files are stored on disk under `FILE_STORAGE_DIR` (default: `backend/uploads`);
relative paths are resolved from the `backend/` directory. Stored filenames use a
UTC timestamp plus a generated UUID (`{YYYYMMDDTHHMMSSZ}_{uuid}{extension}`), so
uploading with the same original filename does not overwrite an existing upload;
duplicate `original_filename` values are allowed in `File_Records`.
`File_Records` stores the original filename, detected type/MIME, file size, copy
settings, page count, and priced subtotal. Internal storage paths are never returned
by the API.

Each user has at most one active `DRAFT` request: calling `upload_file` without
`print_request_id` reuses the existing draft or creates one if none exists. Duplicate
content is rejected with `409` if an identical file is already active in that draft,
checked with `filecmp.cmp(..., shallow=False)` after a file-size prefilter. Toggle this
with the `CHECK_FOR_DUPLICATE_FILES` boolean constant in `src/routes/print_requests.py`
(not an environment variable).

Cart endpoints (owner-authenticated with a registered bearer token):

- `GET /paper_sizes` — public list of active paper sizes
- `GET /print-requests/list_print_requests` — list the signed-in user's requests; optional `?status=DRAFT`
- `GET /print-requests/get_print_request/{print_request_id}` — get one request with active files and total
- `POST /print-requests/upload_file` — multipart upload for immediate
  verification/pricing/storage; creates a `DRAFT` when `print_request_id` is omitted,
  or appends to the caller's existing draft when supplied. Fields:
  - `file`: PDF, PNG, or JPEG
  - `print_request_id`: optional existing draft request id; when omitted, the caller's existing draft is reused or created
  - `paper_size_id`: optional; defaults to the first active paper size
  - `color_mode`: `BLACK_AND_WHITE` or `COLOR` (default `COLOR`)
  - `copies`: integer ≥ 1 (default `1`)

  The file is validated, priced, and stored immediately before the request
  succeeds, then added to `File_Records` and summed into
  `Print_Requests.total_cost_centavos`. A failed upload does not create a draft.
- `PATCH /print-requests/update_print_request_file/{print_request_id}/{file_id}` — update `copies`, `color_mode`, or
  `paper_size_id` as JSON and reprice from the stored upload
- `DELETE /print-requests/delete_print_request_file/{print_request_id}/{file_id}` — soft-delete the record, remove the
  stored file, and recalculate the request total

Only `DRAFT` requests can be modified. Missing/unsupported/corrupt files return `400`,
identical content already in the draft returns `409`, oversized-page PDFs return `413`,
invalid pricing/paper settings return `422`, and requests outside the user's ownership
return `404`.

Run the test suite with:

```sh
uv run pytest -q
```
