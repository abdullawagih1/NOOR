# Codebase security audit — August 2026

Scope: the seven weakness classes requested for this review — hardcoded
secrets, SQL injection, unvalidated user input, insecure dependencies,
permissive CORS, exposed debug endpoints, and missing authentication
checks — across `apps/web`, `apps/worker`, `packages/*`, and
`supabase/`.

Method: static review of every server action, route handler, worker
endpoint and migration in the tree, plus `npm audit` (root lockfile,
which governs all workspaces) and `pip-audit -r
apps/worker/requirements.txt`. Findings below distinguish *verified by
reading the code or a tool result* from *inference*.

## Fixed in this review

### 1. Vulnerable transitive npm dependencies (high)

`npm audit` reported 6 vulnerabilities (4 high, 2 moderate) on the
pre-existing lockfile:

| Package | Severity | Advisory |
| --- | --- | --- |
| `postcss` <=8.5.22 | high | GHSA-6g55-p6wh-862q, GHSA-r28c-9q8g-f849 (arbitrary `.map` file read via attacker-controlled `sourceMappingURL`), GHSA-qx2v-qp2m-jg93, GHSA-fxqj-rqcc-2cmp |
| `nanoid` <3.3.18 | high | GHSA-2v37-7h3g-55p8 (infinite loop with zero size) |
| `sharp` <0.35.0 | high | GHSA-f88m-g3jw-g9cj (inherited libvips CVE-2026-33327/33328/35590/35591) |
| `esbuild` <=0.24.2, via `tsx` <=4.19.2 | moderate | GHSA-67mh-4wv8-2f99 (dev server responds to any website) |

`next` was itself flagged only *because of* its `postcss` and `sharp`
subtrees — it has no advisory of its own in this range, which is why
`npm audit fix --force`'s proposed `next@16.3.1` major upgrade was not
required and was deliberately not taken.

Fix: `postcss`/`tsx` bumped in the workspaces that declare them, and
root `overrides` added to lift the transitive `postcss`, `nanoid` and
`sharp` copies that `next` pulls in. `npm audit` now reports 0
vulnerabilities with `next` still on 15.5.21.

### 2. Vulnerable worker dependencies, including two reachable from uploaded PDFs (high)

`pip-audit` findings and their disposition:

* `pypdf==6.14.2` — PYSEC-2026-3655 and PYSEC-2026-3656: unbounded
  memory/runtime on crafted `/ToUnicode` streams and CID font width
  ranges. **Reachable input**: `app/pdf_extraction` runs this parser
  over operator-uploaded guideline PDFs, so a malicious upload is a
  worker denial-of-service. Fixed by pinning `pypdf==6.15.0`.
* `fastapi==0.115.0` resolved `starlette==0.38.6`, carrying
  PYSEC-2026-161 (Host validation / request-URL poisoning),
  PYSEC-2026-248 (request path validation), PYSEC-2026-249 (form
  limits) and PYSEC-2026-1941/-1943 (multipart resource exhaustion).
  Fixed by `fastapi==0.141.1` plus an explicit `starlette==1.6.0` pin
  so the patched ASGI layer is deterministic rather than dependent on
  whatever FastAPI's range resolves to at install time.
* `pytest==8.3.3` — PYSEC-2026-1845, test-tooling only. Bumped to
  `9.0.3`; the worker suite passes unchanged on it.
* `torch==2.13.0+cpu` cannot be audited by `pip-audit` (the `+cpu`
  local version is hosted by download.pytorch.org, not PyPI). This is
  a tooling gap, not a clean result.

`pypdf` is a *pinned identity* dependency (ADR 0010): the version is
asserted at worker startup and recorded in every extraction artifact,
so `PDF_EXTRACTOR_VERSION`, the extraction tests, and the SQL
identity fixtures were updated together with the pin.

### 3. Server-built redirect paths interpolated caller-controlled ids (low, defense in depth)

The workspace server actions build their post-action destination by
interpolating a form-supplied id — `/knowledge/guidelines/${guidelineId}`,
`reviewDetailPath(reviewId)` and friends — and passed the raw value
straight through to `redirect()`/`revalidatePath()`.

Not an open redirect (the value cannot introduce a scheme or authority
that Next would treat as external, and every one of these actions runs
behind `requirePermission(...)`), but it let a caller reshape a
same-origin path with traversal or query/fragment characters. Every
such id is a database UUID, so `sanitizeRouteId()` (in
`apps/web/lib/auth/redirect.ts`, alongside the existing
`sanitizeNextPath()`) now constrains them to that shape at the point
they are read from the form, with regression tests in
`apps/web/tests/redirect.test.ts`.

## Reviewed, no change needed

* **Hardcoded secrets** — no committed credential found. Only
  `.env.example` templates are tracked; the sole matches for
  key-shaped strings are test placeholders (`test-service-role-key`,
  `test-key`). The service-role key stays server-side; the browser
  receives only `NEXT_PUBLIC_SUPABASE_URL` / `..._ANON_KEY`. CI
  already runs a Gitleaks scan.
* **SQL injection** — no string-built SQL in application code. Web
  code reaches Postgres only through `supabase.rpc(...)` with named
  parameters and `.eq(...)` filters; the SQL that exists lives in
  migrations as `SECURITY DEFINER` functions with an explicit
  `search_path`.
* **Unvalidated user input** — server actions parse input through Zod
  schemas before any database call, and upload completion re-derives
  the truth server-side (downloads the object, checks the PDF
  signature, size and SHA-256) instead of trusting the browser's
  claims. The worker's `POST /jobs` body is a Pydantic model with
  UUID-typed ids, an enum operation and bounded `idempotency_key`.
* **CORS** — the worker's `CORSMiddleware` uses an allowlist from
  `ALLOWED_ORIGINS` (default `http://localhost:3000`), restricted
  methods and restricted headers. No wildcard.
* **Debug endpoints** — no debug/introspection API route exists.
  `/health` and `/ready` are intentionally unauthenticated liveness
  and readiness probes and expose no configuration or credentials; the
  design routes are environment-gated (`/design/cinematic-landing`
  checks for production, the landing prototype is development-only).
* **Authentication / authorization** — protected workspaces are gated
  twice: `middleware.ts` for the coarse redirect (failing closed to
  `/login` even on misconfiguration) and a server-side
  `requirePermission(...)` in each workspace layout and action, with
  Postgres RLS as the final boundary. Every application table in
  `supabase/migrations` enables RLS, and storage buckets are private
  with organization-scoped policies. The worker's only mutating
  endpoint requires a >=32-character bearer token compared with
  `secrets.compare_digest`.

## Verification

* `npm audit` → 0 vulnerabilities (was 4 high / 2 moderate).
* `pip-audit -r apps/worker/requirements.txt` → no known
  vulnerability, with `torch` skipped as described above.
* `npm run lint|typecheck|test|build --workspace=apps/web` → pass;
  `typecheck`/`test` for `packages/clinical-schemas` → pass.
* Worker `python -m py_compile app/main.py` and `pytest tests/` →
  201 passed, 4 skipped, 1 failure that is an artifact of this
  machine's `tesseract 4.1.1` rather than the pinned
  `OCR_PROVIDER_VERSION` 5.5.0
  (`test_empty_image_page_produces_no_text_warning` expects zero
  characters; tesseract 4 returns a lone form feed). Unrelated to
  every dependency changed here — it touches neither `pypdf` nor
  FastAPI — and CI installs a matching engine.
