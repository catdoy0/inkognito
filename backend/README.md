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

1. Client uploads files into a `DRAFT` print request.
2. Client calls `POST /print-requests/generate_qr/{print_request_id}`. The server
   checks the client's credit balance, marks the request `READY`, and returns a
   one-time `qr_token` (only its SHA-256 hash and expiry are stored).
3. Frontend renders `qr_token` as a QR code. Client long-polls
   `GET /print-requests/wait_for_claim/{print_request_id}` until the request is
   claimed, expires, or the poll times out.
4. Kiosk scans the QR code and sends the scanned token to the kiosk claim endpoint.
   The server verifies the token and expiry, deducts the client's credits, and
   returns the client's files for printing. (The kiosk claim endpoint is the next
   backend step.)


## Development mode

Set `APP_ENV=development` in the root `.env`. It defaults to `production`, where
Swagger/OpenAPI and the `/dev` routes are disabled.

In development mode, Swagger is available at `/docs` and these routes are mounted
only in development:

- `GET /dev/list_paper_sizes`, `POST /dev/create_paper_size`, `PATCH /dev/update_paper_size/{paper_size_id}`
- `GET /dev/list_print_prices`, `POST /dev/create_print_price`, `PATCH /dev/update_print_price/{price_id}`, `DELETE /dev/delete_print_price/{price_id}`
- `GET /dev/list_users`
- `GET /dev/list_printers`, `GET /dev/get_printer/{printer_id}` — read printer
  metadata (never the token or hash)
- `POST /dev/create_printer` — create a printer and return its device token once;
  the database stores only the token hash
- `PATCH /dev/update_printer/{printer_id}` — update printer metadata or activation
- `POST /dev/rotate_printer_device_token/{printer_id}` — invalidate the old token
  and return a new one once
- `DELETE /dev/delete_printer/{printer_id}` — deactivate the printer instead of
  physically deleting its row, preserving print-request references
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

There are no application or database locks around cart requests. Every
`generate_qr` call on a draft or an unclaimed `READY` request creates a fresh token and
resets its expiry; the previous token is invalidated. Claimed/used requests cannot be
regenerated. Repeated identical uploads are rejected by comparing the uploaded bytes
against active files in the draft (`CHECK_FOR_DUPLICATE_FILES`). Two QR-generation
requests arriving at exactly the same time can still race; this simple flow does not
promise exactly-once behavior for simultaneous requests.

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
  Cart responses include `total_file_size_bytes`, computed from the sizes of
  active file records; it is not separately stored on `Print_Requests`.
  The combined active-file size is limited to 25 MiB. An upload that would exceed
  the limit is rejected with `413`; the user must delete a file before adding another.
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
  it atomically changes the request to `PRINTING`, marks the QR claimed/used, deducts
  the request total, records a `PRINT_PAYMENT` wallet transaction, and returns an
  `application/zip` archive. The ZIP has a `manifest.json` with printer/request IDs,
  paper and file settings, and total size, plus the original files under `files/`.
  Invalid printer tokens return `401`; invalid QR tokens `404`; already-claimed or
  changed requests `409`; expired QR tokens `410`; insufficient credits `402`.
  File bytes are read from private storage; server storage paths are not exposed.
  The database claim/debit commits before the ZIP response is sent, so an interrupted
  download can leave a charged request in `PRINTING`; printer failure/refund recovery
  is still deferred.
- `GET /print-requests/wait_for_claim/{print_request_id}` — long-poll until the request
  is claimed, expires, changes status, or `timeout_seconds` (0–60, default 25) elapses.
  Returns `status`, `claimed`, `expired`, `timed_out`, and claim/printer metadata.
  Polling interval is 0.25s (`LONG_POLL_POLL_INTERVAL_SECONDS`). Waiting on a `DRAFT`
  returns `409`.

Only `DRAFT` requests can be modified. Missing/unsupported/corrupt files return `400`,
insufficient credits for QR generation returns `402`, identically duplicated content
already in the draft returns `409`, oversized-page PDFs return `413`,
invalid pricing/paper settings or an empty draft returns `422`, and requests outside
the user's ownership return `404`.

## Manual QR testing without a frontend

With `APP_ENV=development`, open Swagger at `http://localhost:8080/docs`:

1. Sign in with `POST /auth/signin` (Turnstile is bypassed in development) and
   authorize using the returned `access_token`.
2. Ensure the test user has enough credits with
   `POST /dev/adjust_user_credits/{user_id}`.
3. Create a test printer with `POST /dev/create_printer`; save the returned
   `device_token` because it is shown only once. If it is lost, call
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
   inspect `manifest.json` and the included print files. The long-poll reports the
   request as claimed. If the QR expires unused, it returns `expired: true` with
   `status: DRAFT` and clears the QR so it can be regenerated.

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
