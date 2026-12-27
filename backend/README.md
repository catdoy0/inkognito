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
ALTER DATABASE inkoginto OWNER TO inkognito_user;
ALTER ROLE inkognito_user CREATEDB;

put this into your .env
"DATABASE_URL=postgresql://inkognito_user:your_password_here@localhost:5432/inkognito"
```

Main flow of backend

1. Client uploads files into a `DRAFT` print request.
2. Client calls `POST /print-requests/generate_qr/{print_request_id}`. The server
   checks the client's credit balance, marks the request `READY`, and returns a
   one-time `qr_token` (only its SHA-256 hash and expiry are stored).
3. Frontend renders `qr_token` as a QR code. Client long-polls
   `GET /print-requests/wait_for_claim/{print_request_id}` until the request is
   claimed, expires, or the poll times out.
4. Kiosk scans the QR code and calls `POST /printers/claim_print_request` with the
   scanned token and its own `device_token`. The server authenticates the printer,
   verifies the QR token and expiry, atomically marks the request `PRINTING`,
   deducts the client's credits, and returns a ZIP with `manifest.json` and the
   client's files for printing.
5. After the job finishes (or fails), the kiosk calls
   `POST /printers/report_print_result` to mark the request `COMPLETED` or
   `CANCELLED` and record the print-job outcome.


## Development mode

Set `APP_ENV=development` in the root `.env`. It defaults to `production`, where
Swagger/OpenAPI and the `/dev` routes are disabled.

In development mode, Swagger is available at `/docs` and these routes are mounted
only in development:

- `GET /dev/list_paper_sizes`, `POST /dev/create_paper_size`, `PATCH /dev/update_paper_size/{paper_size_id}`
- `GET /dev/list_print_prices`, `POST /dev/create_print_price`, `PATCH /dev/update_print_price/{price_id}`, `DELETE /dev/delete_print_price/{price_id}`
- `GET /dev/list_users`
- `GET /dev/list_printers`, `GET /dev/get_printer/{printer_id}` — read printer
  metadata including the raw `device_token` so a kiosk can be provisioned again;
  the token hash is never exposed
- `POST /dev/create_printer` — create a printer and return its raw `device_token`
- `PATCH /dev/update_printer/{printer_id}` — update printer metadata or activation
- `POST /dev/rotate_printer_device_token/{printer_id}` — invalidate the old token
  and return a new raw one; use this if a token is compromised or if an older
  printer row has no stored raw token yet
- `DELETE /dev/delete_printer/{printer_id}` — deactivate the printer instead of
  physically deleting its row, preserving print-request references
- `POST /dev/change_user_password/{user_id}` — set a password for a user, including Google OAuth accounts created without one
- `POST /dev/adjust_user_credits/{user_id}` — signed `amount_centavos` adjustment, recorded as a `Wallet_Transactions` `ADJUSTMENT`
- `POST /dev/seed_defaults` — idempotently adds default paper sizes and print price bands when those tables are empty/missing
- `POST /dev/preview_pricing` — multipart pricing preview (also limited to 10 MiB per file)

Development printer rows keep the raw `device_token` alongside its SHA-256 hash
so the token can be read again from the `/dev` routes. Claim authentication still
looks up printers by hash and never returns the raw token from non-dev endpoints.
Rotate a printer's token if it may have been exposed. If upgrading an existing
database, run `alembic upgrade head` to add the `printers.device_token` column;
existing printers return `device_token: null` until rotated.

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
`print_request_id` reuses the existing draft. If no draft exists but the user has a
`READY` request with an unclaimed QR code—whether still active or already expired—uploading
a new file reopens that request as `DRAFT`, clears its QR hash/timestamps/claim fields
so the old QR token is invalidated, and appends the new file. A failed upload does not
invalidate an active QR code. Requests that are already claimed/used or a `READY` request
without valid QR fields cannot be reopened (`409`). Duplicate content is rejected with
`409` if an identical file is already active in that draft, checked with
`filecmp.cmp(..., shallow=False)` after a file-size prefilter. Toggle this with the
`CHECK_FOR_DUPLICATE_FILES` boolean constant in `src/routes/print_requests.py` (not an
environment variable).

Expired, unclaimed `READY` requests are lazily returned to `DRAFT` (with QR fields
cleared) when checked by `get_print_request`, `list_print_requests`, `wait_for_claim`,
`generate_qr`, or when modified by upload/update/delete. The long-poll returns
`status: DRAFT`, `expired: true` the first time it notices expiry. Claimed requests
remain locked.

Cart mutations (`upload_file`, update/delete, `generate_qr`) and printer claims
lock the affected print-request row with `SELECT ... FOR UPDATE` before checking or
changing its state, so a claim cannot race with reopening or refreshing an unclaimed
`READY` request. Every `generate_qr` call on a draft or an unclaimed `READY` request
creates a fresh token and resets its expiry; the previous token is invalidated.
Claimed/used requests cannot be regenerated. Repeated identical uploads are rejected
by comparing the uploaded bytes against active files in the draft
(`CHECK_FOR_DUPLICATE_FILES`). Concurrent first uploads by the same user when no
draft exists can still race and create two draft rows because there is no unique
partial index on active drafts.

Cart endpoints (owner-authenticated with a registered bearer token):

- `GET /paper_sizes` — public list of active paper sizes
- `GET /print-requests/list_print_requests` — list the signed-in user's requests; optional `?status=DRAFT`
- `GET /print-requests/get_print_request/{print_request_id}` — get one request with active files and total
- `POST /print-requests/upload_file` — multipart upload for immediate
  verification/pricing/storage; creates a `DRAFT` when `print_request_id` is omitted,
  or appends to the caller's existing draft when supplied. Fields:
  - `file`: PDF, PNG, or JPEG, at most **10 MiB per file**
  - `print_request_id`: optional existing draft request id; when omitted, the caller's existing draft is reused or created
  - `paper_size_id`: optional; defaults to the first active paper size
  - `color_mode`: `BLACK_AND_WHITE` or `COLOR` (default `COLOR`)
  - `copies`: integer ≥ 1 (default `1`)

  The file is validated, priced, and stored immediately before the request
  succeeds, then added to `File_Records` and summed into
  `Print_Requests.total_cost_centavos`. A failed upload does not create a draft.
  Cart responses include `total_file_size_bytes`, computed from the sizes of
  active file records; it is not separately stored on `Print_Requests`.
  Each file is limited to **10 MiB** and the combined active-file size of a cart
  is limited to **25 MiB** (for example, five 5 MiB files are allowed). A single
  upload over 10 MiB, or an upload that would push the cart over 25 MiB, is
  rejected with `413`; for the cart limit the user must delete a file before
  adding another. The HTTP body limit allows multipart overhead above one 10 MiB
  file while still bounding request bodies.
- `PATCH /print-requests/update_print_request_file/{print_request_id}/{file_id}` — update `copies`, `color_mode`, or
  `paper_size_id` as JSON and reprice from the stored upload
- `DELETE /print-requests/delete_print_request_file/{print_request_id}/{file_id}` — soft-delete the record, remove the
  stored file, and recalculate the request total
- `POST /print-requests/generate_qr/{print_request_id}` — finalize a `DRAFT` (or refresh
  an unclaimed `READY` request), verify it has active files and the user has enough
  credits, and return a fresh raw `qr_token`, creation time, and expiry. Each call
  invalidates the previous unclaimed token and resets the 5-minute TTL. The database
  stores only the token's SHA-256 hash. A claimed/used request cannot be regenerated.
  Expiry is checked server-side against the stored `qr_expires_at`.
- `POST /printers/claim_print_request` — printer-authenticated claim. Send
  JSON `{"qr_token": "...", "device_token": "..."}`. On success,
  it atomically changes the request to `PRINTING`, creates a `Print_Jobs` row, marks
  the QR claimed/used, deducts the request total, records a `PRINT_PAYMENT` wallet
  transaction, and returns an `application/zip` archive. The ZIP is used instead of
  multipart because it carries an arbitrary file count, settings, and metadata in
  one response with a simple stdlib parser on the kiosk. It has a `manifest.json`
  with printer/request IDs, paper and file settings, total size, and per-file
  `sha256` checksums, plus the original files under `files/`.
  Invalid printer tokens return `401`; invalid QR tokens `404`; already-claimed or
  changed requests `409`; expired QR tokens `410` (including expiry while the archive
  is being built, with no debit); insufficient credits `402`.
  File bytes are read from private storage; server storage paths are not exposed.
  The database claim/debit commits before the ZIP response is sent, so an interrupted
  download can leave a charged request in `PRINTING`; the kiosk can report the job
  outcome with `report_print_result`, but automatic refunds are still deferred.
- `POST /printers/report_print_result` — printer-authenticated result report. Send
  JSON with `device_token`, `print_request_id`, `status` (`COMPLETED` or `FAILED`),
  and optional `cups_job_id`/`message`. Only the printer that claimed the request
  may report it. `COMPLETED` marks the request `COMPLETED`; `FAILED` marks it
  `CANCELLED` and the print job `FAILED`. Repeating the same result is idempotent;
  a conflicting terminal result returns `409`. No automatic credit refund is issued
  on failure yet.
- `GET /print-requests/wait_for_claim/{print_request_id}` — long-poll until the request
  is claimed, expires, changes status, or `timeout_seconds` (0–60, default 25) elapses.
  Returns `status`, `claimed`, `expired`, `timed_out`, and claim/printer metadata.
  Polling interval is 0.25s (`LONG_POLL_POLL_INTERVAL_SECONDS`). Waiting on a `DRAFT`
  returns `409`.

Only `DRAFT` requests can be modified (uploads may also reopen an unclaimed `READY`
request). Missing/unsupported/corrupt files return `400`, insufficient credits for
QR generation returns `402`, identically duplicated content already in the draft
returns `409`, oversized files, cart totals over 25 MiB, or oversized-page PDFs
return `413`, invalid pricing/paper settings or an empty draft returns `422`, and
requests outside the user's ownership return `404`.

## Manual QR testing without a frontend

With `APP_ENV=development`, open Swagger at `http://localhost:8080/docs`:

1. Sign in with `POST /auth/signin` (Turnstile is bypassed in development) and
   authorize using the returned `access_token`.
2. Ensure the test user has enough credits with
   `POST /dev/adjust_user_credits/{user_id}`.
3. Create a test printer with `POST /dev/create_printer`, or read an existing one
   with `GET /dev/list_printers` / `GET /dev/get_printer/{printer_id}` to copy its
   `device_token`. If the token is compromised or missing on an older row, call
   `POST /dev/rotate_printer_device_token/{printer_id}` to invalidate it and get a
   replacement.
4. Upload a file with `POST /print-requests/upload_file` and note the request `id`.
5. Call `POST /print-requests/generate_qr/{print_request_id}` and copy `qr_token`.
6. Encode that exact token string as a QR code on your phone (do not wrap it in JSON)
   and point the kiosk camera at it.
7. Open `GET /print-requests/wait_for_claim/{print_request_id}` in another request,
   then claim from the kiosk using `POST /printers/claim_print_request` with JSON
   `{"qr_token": "<scanned token>", "device_token": "<saved printer token>"}`.
   The response is a ZIP;
   inspect `manifest.json` and the included print files (each entry includes a
   `sha256` checksum). The long-poll reports the request as claimed. If the QR
   expires unused, it returns `expired: true` with `status: DRAFT` and clears the
   QR so it can be regenerated. After printing, call
   `POST /printers/report_print_result` with the same `device_token` and
   `print_request_id` to move the request to `COMPLETED` or `CANCELLED`.

Example long-poll from a terminal:

```sh
curl -N -H "Authorization: Bearer $ACCESS_TOKEN" \
  "http://localhost:8080/print-requests/wait_for_claim/1?timeout_seconds=25"
```

Example printer claim:

```sh
curl -o print-request.zip \
  -H "Content-Type: application/json" \
  -d "{\"qr_token\":\"<scanned-token>\",\"device_token\":\"$PRINTER_DEVICE_TOKEN\"}" \
  http://localhost:8080/printers/claim_print_request
```

Run the test suite with:

```sh
uv run pytest -q
```
