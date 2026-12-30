# Frontend

Next.js App Router frontend for the Inkognito printing flow.

## Getting Started

Run the development server from `frontend/`:

```bash
npm install
npm run dev
```

Run Storybook:

```bash
npm run storybook
```

Open [http://localhost:3000](http://localhost:3000).

The root `.env` file is loaded by `next.config.ts`. Relevant environment variables:

| Variable | Purpose |
|---|---|
| `NEXT_PUBLIC_API_URL` | Backend base URL. Defaults to `http://localhost:8080`. |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID; passed through `next.config.ts` for client auth components. |
| `TURNSTILE_SITE_KEY` | Cloudflare Turnstile site key; passed through `next.config.ts` for auth forms. |

## Frontend API layer

All API helpers live under `frontend/api/`:

| File | Purpose |
|---|---|
| `api/config.ts` | Exports `API_URL`, `GOOGLE_CLIENT_ID`, and `TURNSTILE_SITE_KEY`. |
| `api/api-client.ts` | Shared Axios instance with `baseURL`, `withCredentials: true`, the browser `fetch` adapter, and `validateStatus: () => true`. |
| `api/api-fetch.ts` | Installs Redux-backed auth interceptors and exports `apiFetch(path, options)`. |
| `api/auth-api.ts` | Raw `fetch` helpers for sign-up, sign-in, Google sign-in, refresh, logout, and email availability. |

Define response/payload types based on the backend schemas in `backend/src/schemas/`.

### Authentication flow

- The access token is kept in Redux memory at `state.auth.session.access_token`, not in local storage.
- `reduxStore/ReduxProvider.tsx` installs the Axios interceptors and dispatches `refreshSession()` on mount.
- `refreshSession()` calls `POST /auth/refresh` with `credentials: "include"`. The backend reads the HttpOnly `refresh_token` cookie, rotates it, and returns a new access token and user.
- `ProtectedRoute` in `app/dashboard/layout.tsx` waits for the initial refresh check (`sessionChecked`) and redirects unauthenticated users.
- Dashboard pages that call the API or read Redux state should be client components (`"use client"`).

The interceptors in `api/api-fetch.ts` handle auth automatically:

1. **Request interceptor:** reads the current access token from Redux and adds:
   ```http
   Authorization: Bearer <access_token>
   ```
   unless an `Authorization` header is already present.
2. **Response interceptor:** on a `401`, calls `POST /auth/refresh` once, updates Redux with the refreshed session, and retries the original request. If refresh fails, it clears the session and returns the original `401`.

Do not manually read the access token or add the `Authorization` header when using `apiFetch()`.

### Calling authenticated endpoints with `apiFetch()`

Use `apiFetch()` for authenticated endpoints. It uses the shared Axios instance, so requests get the bearer token and silent-refresh retry behavior. It returns a standard browser `Response`.

Pass paths relative to the backend base URL — do not prepend `API_URL`:

```ts
import { apiFetch } from "@/api/api-fetch";

async function readError(response: Response, fallback: string): Promise<string> {
  try {
    const body: { detail?: unknown } = await response.json();
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) {
      return (
        body.detail
          .map((item: { msg?: unknown }) =>
            typeof item?.msg === "string" ? item.msg : "",
          )
          .filter(Boolean)
          .join(" ") || fallback
      );
    }
  } catch {
    // Use the fallback when the response is not JSON.
  }
  return fallback;
}

// GET
const response = await apiFetch("/print-requests/list_print_requests");
if (!response.ok) {
  throw new Error(await readError(response, "Could not load print requests."));
}
const printRequests = await response.json();
```

`apiClient` sets `validateStatus: () => true`, so Axios does not throw on HTTP errors. Always check `response.ok` before parsing success data.

#### Multipart uploads

For `FormData`, **do not set the `Content-Type` header manually**. The browser must add the multipart boundary.

```ts
async function uploadPrintFile(file: File, copies = 1) {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("copies", String(copies));
  formData.append("color_mode", "COLOR");

  const response = await apiFetch("/print-requests/upload_file", {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(await readError(response, "Upload failed."));
  }

  return response.json();
}
```

#### JSON requests

Set `Content-Type: application/json` and serialize the body yourself:

```ts
const response = await apiFetch(
  `/print-requests/update_print_request_file/${requestId}/${fileId}`,
  {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ copies: 2 }),
  },
);
```

### Auth API helpers

Use `api/auth-api.ts` (raw `fetch`) only for auth endpoints that do not use the bearer token:

- `signIn()`
- `signUp()`
- `signInWithGoogle()`
- `refreshSession()` — deduplicates concurrent refreshes; used by both initial auth restore and the 401 interceptor
- `logout()`
- `checkEmailTaken()`

These requests include `credentials: "include"` so the refresh cookie is sent. Raw `fetch()` bypasses the interceptors and does not get automatic token attachment or 401 refresh behavior, so do not use raw `fetch()` for authenticated API calls.

Use the Redux thunks in `reduxStore/authSlice.ts` (`signIn`, `signUp`, `signInWithGoogle`, `refreshSession`) from components.

## Print flow API endpoints

All `/print-requests/*` endpoints require a registered user (`USER` or `ADMIN`) bearer token, handled by `apiFetch()`.

| Method | Endpoint | Notes |
|---|---|---|
| `GET` | `/paper_sizes` | Public catalog of active paper sizes. |
| `POST` | `/print-requests/upload_file` | Multipart form: `file`, optional `print_request_id`, `paper_size_id`, `color_mode` (`COLOR` or `BLACK_AND_WHITE`), `copies` (default `1`). Without `print_request_id`, uses/reopens the user's active draft. Returns `201` with a print request. |
| `GET` | `/print-requests/list_print_requests` | List the signed-in user's requests. Optional `?status=DRAFT`. |
| `GET` | `/print-requests/get_print_request/{id}` | Get one request with active files and total. |
| `PATCH` | `/print-requests/update_print_request_file/{request_id}/{file_id}` | JSON body with any of `copies`, `color_mode`, `paper_size_id`. Reprices the file. |
| `DELETE` | `/print-requests/delete_print_request_file/{request_id}/{file_id}` | Remove a file from the draft. |
| `POST` | `/print-requests/generate_qr/{print_request_id}` | Finalize/refresh an unclaimed request, check credits, and return `qr_token`, `qr_created_at`, `qr_expires_at`. The raw token must be rendered as a QR code; only its hash is stored server-side. Each call invalidates the previous unclaimed token. |
| `GET` | `/print-requests/wait_for_claim/{print_request_id}?timeout_seconds=25` | Long-poll until claimed, expired, changed, or timed out. `timeout_seconds` is `0`–`60`, default `25`. |

Typical client flow:

1. Upload file(s) and show the returned request/files/total.
2. Optionally update copies/color/paper or delete files while the request is a draft.
3. Generate the QR token and render it as a QR code. A QR rendering library is **not installed yet**; add one (for example `react-qr-code` or `qrcode.react`) or temporarily display the token as text.
4. Long-poll `wait_for_claim`. While the response has `timed_out: true`, keep polling. Stop when:
   - `claimed: true` — the kiosk claimed the request and it is `PRINTING`; optionally poll `get_print_request` until `COMPLETED` or `CANCELLED`.
   - `expired: true` — the QR expired and the request returned to `DRAFT`; allow the user to generate a new QR.
5. Errors such as insufficient credits (`402`), validation issues (`400`/`409`/`413`/`422`), or expired/invalid QRs include a `detail` message in the JSON response.

Uploads accept PDF, PNG, and JPEG, with a 10 MiB per-file limit and 25 MiB per-request limit.

## Notes and gotchas

- **No generated API client:** handwrite API modules under `frontend/api/` and types under `frontend/types/`.
- **No data-fetching library:** the frontend currently uses React state and Redux, not React Query/SWR.
- **Client components only for API calls:** the access token is only available in browser Redux state; API calls cannot be made from server components as currently designed.
- **Response body handling:** `apiFetch()` requests `arraybuffer` from Axios and wraps it in a `Response`, so `.json()`, `.text()`, and `.arrayBuffer()` work normally. If you eventually need upload progress events, use the shared `apiClient` directly; the interceptors still apply.
- **Stale credits in UI:** `state.auth.session.user.credits_centavos` is returned by sign-in/refresh and is not automatically updated after a print or top-up. Dispatch the `refreshSession` thunk if the dashboard balance should refresh.
- **CORS and cookies:** backend `CORS_ORIGINS` must include the frontend origin, and the browser must allow credentials so the refresh cookie is sent.
