# Changelog

## [Unreleased] — Security audit remediation (August 2026)

A defensive review of the tree for hardcoded secrets, SQL injection,
unvalidated input, insecure dependencies, permissive CORS, exposed debug
endpoints and missing authentication checks. Full findings, including
the classes that needed no change, in
`docs/security/codebase-security-audit-2026-08.md`.

### Fixed

* All 4 high and 2 moderate `npm audit` findings — vulnerable `postcss`, `nanoid`, `sharp` and `esbuild`/`tsx` copies — cleared without the `next@16` major upgrade `npm audit fix --force` proposed, via workspace bumps plus root `overrides`.
* `pypdf` 6.14.2 → 6.15.0, patching PYSEC-2026-3655/-3656 (unbounded memory and runtime on crafted `/ToUnicode` streams and CID font width ranges) — reachable from operator-uploaded guideline PDFs. `PDF_EXTRACTOR_VERSION`, the extraction tests and the SQL identity fixtures move with the pin, per ADR 0010.
* `fastapi` 0.115.0 → 0.141.1 with an explicit `starlette==1.6.0` pin, patching PYSEC-2026-161/-248/-249/-1941/-1943 (Host validation, request path validation, form limits, multipart resource exhaustion) in the worker's ASGI layer.
* `apps/web/lib/auth/redirect.ts::sanitizeRouteId()` — workspace server actions interpolated form-supplied ids straight into the path they then `redirect()` to; those ids are now constrained to the UUID shape they always have, so a caller cannot reshape a same-origin destination with traversal or query/fragment characters.

### Changed

* `pytest` 8.3.3 → 9.0.3 (PYSEC-2026-1845, test tooling only).

### Added

* `docs/security/codebase-security-audit-2026-08.md` and new `sanitizeRouteId` regression cases in `apps/web/tests/redirect.test.ts`.

## [Unreleased] — LX-1.3: Production Hardening, Reliability, Accessibility, SEO, Performance, and Launch Readiness

The final technical hardening gate before a possible LX-1.4 launch.
Verdict: NO-GO — one real, honestly-measured mobile-performance gap
remains. Production continued serving the legacy landing throughout.

### Fixed

* **A real, active Production outage** — `/` and `/login` were returning HTTP 500 because Production's Vercel environment had zero variables configured (`NEXT_PUBLIC_SUPABASE_URL`/`NEXT_PUBLIC_SUPABASE_ANON_KEY` missing). Fixed by copying the correct values (already present in Preview) into the Production scope and redeploying, with explicit user approval before touching Production credentials.
* `apps/web/lib/auth/redirect.ts::sanitizeNextPath()` — a real open-redirect hardening gap: a backslash-prefixed `next` value resolved off-origin under WHATWG URL parsing. Rewritten to reject backslashes outright and resolve every candidate via the `URL` constructor against a fixed placeholder origin, instead of stacking string-prefix checks.
* `apps/web/next.config.mjs` — the LX-1.2 SEO metadata-streaming limitation (`<meta name="description">` rendering outside `<head>` on dynamic routes) is now genuinely fixed via Next's own officially-documented `htmlLimitedBots: /.*/ ` config switch, found through fresh official-documentation research. Lighthouse SEO now reads 1.00.

### Added

* `docs/launch/NOOR_LAUNCH_RISK_REGISTER.md`, `NOOR_CINEMATIC_GO_NO_GO.md`, `NOOR_CINEMATIC_LAUNCH_MONITORING.md`.
* `docs/landing/NOOR_NEXT_METADATA_STREAMING_ASSESSMENT.md`, `NOOR_CINEMATIC_BROWSER_HARDENING.md`, `NOOR_CINEMATIC_RUNTIME_RELIABILITY.md`, `NOOR_CINEMATIC_SECURITY_REVIEW.md`.
* `docs/verification/lx-1-3-baseline.md`, `lx-1-3-test-matrix.md`, `lx-1-3-hardening-report.md`, `lx-1-3-media-index.md`, `docs/verification/screenshots/lx-1-3/`, `docs/verification/videos/lx-1-3/` (7 clean recordings, including the authentication-journey video LX-1.2 was missing).
* Real Firefox and WebKit Playwright browser binaries (installed this mission via `npx playwright install firefox webkit`) — used for genuine cross-engine verification, not previously available.
* New regression test cases in `apps/web/tests/redirect.test.ts` (backslash/encoded-slash open-redirect variants) and `apps/web/tests/public-landing-feature-flag.test.ts` (expanded adversarial value matrix, incl. a documented `process.env` null-byte-truncation finding).

### Changed

* `docs/landing/NOOR_CINEMATIC_PERFORMANCE_BUDGET.md`, `NOOR_CINEMATIC_ACCESSIBILITY.md`, `NOOR_CINEMATIC_ROLLBACK_RUNBOOK.md`, `NOOR_CINEMATIC_SEO_METADATA.md`, `NOOR_CINEMATIC_AUTH_INTEGRATION.md`, `NOOR_LANDING_CAPABILITY_TRUTH_MATRIX.md` — updated with LX-1.3's real findings, prior content preserved as history.

### Known gap, honestly reported (not fixed this mission)

* Cinematic mobile Lighthouse Performance median (0.89, 3 real runs) falls short of the ≥90 target — legacy mobile (same auth-check code path, same machine/methodology) scored a comfortable median 0.96 in the same session, ruling out pure measurement noise. See `docs/launch/NOOR_LAUNCH_RISK_REGISTER.md` R-03.

## [Unreleased] — LX-1.2: Production Cinematic Landing Implementation and Controlled Integration

Promotes the approved LX-1.1.1 cinematic prototype into
production-integrated architecture behind a server-controlled feature
flag. Production continues to serve the legacy landing throughout —
the cinematic experience is not publicly enabled by this release.

### Added

* `apps/web/lib/publicLanding/getPublicLandingExperience.ts` — the `NOOR_PUBLIC_LANDING_EXPERIENCE` feature-flag resolver (server-only, fails closed to `legacy`).
* `apps/web/lib/publicLanding/resolveLandingCta.ts`, `PublicLandingCta.ts` — resolves the public landing's auth-aware primary CTA server-side per request.
* `apps/web/app/LegacyPublicLanding.tsx` — the pre-LX-1.2 landing, extracted verbatim out of `page.tsx` so `/` can select it explicitly.
* `apps/web/app/design/cinematic-landing/CinematicPublicLanding.tsx` — the approved LX-1.1.1 scene markup, extracted out of the internal design route's page file into a real, reusable production component shared by both the public root route and the internal route.
* `apps/web/app/robots.ts`, `apps/web/app/sitemap.ts` — the app's first `robots.txt`/`sitemap.xml`.
* `EvidenceCoreScene.getDiagnostics()` + `window.__noorCinematicDiagnostics` — real `renderer.info` counters for Scene 5 profiling, same exposure pattern as `timelineStore`'s existing test-safe global.
* `apps/web/tests/post-login-redirect.test.ts`, `public-landing-feature-flag.test.ts`, `public-root-integration.test.ts`.
* `docs/landing/NOOR_CINEMATIC_PRODUCTION_ARCHITECTURE.md`, `NOOR_PUBLIC_LANDING_FEATURE_FLAG.md`, `NOOR_CINEMATIC_ROLLBACK_RUNBOOK.md`, `NOOR_CINEMATIC_SEO_METADATA.md`, `NOOR_CINEMATIC_AUTH_INTEGRATION.md`, `NOOR_CINEMATIC_OBSERVABILITY.md`, `NOOR_CINEMATIC_BROWSER_COMPATIBILITY.md`.
* `docs/verification/lx-1-2-production-baseline.md`, `lx-1-2-production-integration.md`, `lx-1-2-media-index.md`, `docs/verification/screenshots/lx-1-2/`, `docs/verification/videos/lx-1-2/`.
* `NOOR_PUBLIC_LANDING_EXPERIENCE` environment variable (`.env.example`).

### Changed

* `apps/web/app/page.tsx` — now resolves the feature flag and an auth-aware CTA server-side, renders exactly one of `LegacyPublicLanding`/`CinematicPublicLanding`; added `generateMetadata()`.
* `apps/web/lib/auth/redirect.ts` — added `resolvePostLoginDestination()`, `resolveDefaultWorkspacePath()`; the canonical post-login/post-visit destination resolver, replacing the previous behavior of redirecting a successful sign-in to whatever `next` defaulted to (which defaulted to `/`).
* `apps/web/lib/auth/context.ts` — added `toPostLoginAccess()`; `getAuthenticatedContext()` now calls the free, local-only `getSession()` before the network-validated `getUser()`, avoiding a real, measured mobile-Lighthouse performance cost for anonymous visitors.
* `apps/web/lib/auth/actions.ts::signInWithPassword`, `apps/web/app/auth/callback/route.ts`, `apps/web/app/login/page.tsx` — all route through the new canonical resolver; the login page now redirects an already-authenticated visitor to their workspace instead of showing the credentials form.
* `apps/web/app/PublicShell.tsx` — `PublicHeader`/`PublicFooter`/`PublicShell` now accept an optional `cta: PublicLandingCta` prop instead of hardcoding `href="/login"`.
* `apps/web/app/AuthShell.tsx` — `AuthSplitShell`/`AuthCardShell` now wrap their content in `<main>`/`<header>` landmarks (fixes 2 real, pre-existing axe violations).
* `apps/web/app/design/cinematic-landing/page.tsx` — now a thin Preview-gate wrapper around `CinematicPublicLanding`; added `noindex`/`nofollow` metadata.
* `overlays/CinematicNav.tsx`, `overlays/FinalCta.tsx` — now accept `cta: PublicLandingCta` instead of hardcoding `href="/login"`.
* `EvidenceCoreScene.ts`, `provenanceThread.ts` — Scene 5 performance pass: eliminated 2 per-frame allocations, shared materials across the 5 structured blocks/threads, reduced provenance-tube segment counts ~45%, added targeted particle draw-range throttling during Scene 5, skipped redundant "settled" node writes.
* `docs/landing/NOOR_CINEMATIC_PERFORMANCE_BUDGET.md`, `NOOR_CINEMATIC_ACCESSIBILITY.md`, `NOOR_CINEMATIC_PREVIEW_DEPLOYMENT.md`, `NOOR_LANDING_CAPABILITY_TRUTH_MATRIX.md` — updated with LX-1.2's real numbers/findings, prior content preserved as history.
* `apps/web/tests/public-pages-content.test.ts`, `cinematic-preview-gate.test.ts` — updated to target the new `LegacyPublicLanding.tsx`/`CinematicPublicLanding.tsx` extraction.

### Fixed

* The reported post-login redirect defect — a successful sign-in with no `next` parameter no longer defaults to `/`; confirmed fixed via a real end-to-end run against the hosted Supabase project with a synthetic test account.
* Scene 5's real FPS outlier (40fps → 56-61fps on real GPU hardware, measured twice).
* A real mobile Lighthouse Performance regression introduced by this mission's own auth-aware CTA (0.87 → 0.94) via a `getSession()` fast path.
* `landmark-one-main`/`region` axe violations in `AuthShell.tsx`, pre-existing and unrelated to cinematic content.

### Known limitation, documented not fixed

* `<meta name="description">` renders as a child of `<body>`, not `<head>`, on every dynamically-rendered route in this Next.js 15.5.21 app (confirmed pre-existing on `/login`, not introduced by this release) — see `NOOR_CINEMATIC_SEO_METADATA.md` and `KNOWN_LIMITATIONS.md`.

## [Unreleased] — LX-1.1.1: Cinematic Art Direction, Mobile Choreography, and Motion Polish

A corrective pass on LX-1.1 after the user rejected its real
video/screenshot evidence. Same Development-only route, same plain-
imperative-Three.js architecture (React Three Fiber not retried, per
mission instruction). Does not replace the production `/` page, does
not begin production implementation, and touches no database/RLS/
permissions/Worker code.

### Added

* `apps/web/app/design/cinematic-landing/AnchorLabels.tsx`, `MotionActiveContext.tsx`, `ReducedMotionIllustrations.tsx`, `useActiveSceneIndex.ts`, `useVisibleSceneId.ts`.
* `apps/web/tests/cinematic-preview-gate.test.ts` — committed regression test for the Preview gate's production-404/preview-200 behavior and its `force-dynamic` requirement.
* `docs/landing/NOOR_CINEMATIC_ART_DIRECTION.md`, `NOOR_CINEMATIC_COMPOSITION_MAP.md`, `NOOR_CINEMATIC_MOBILE_CHOREOGRAPHY.md`, `NOOR_CINEMATIC_REDUCED_MOTION_SYSTEM.md`, `NOOR_CINEMATIC_PREVIEW_DEPLOYMENT.md`.
* `NOOR_CINEMATIC_PREVIEW_ENABLED` environment variable (`.env.example`) — a narrow, server-side-gated exception letting the route be reached on a real production build (e.g. a Vercel Preview) for honest performance measurement, orthogonal to Vercel Deployment Protection.
* `docs/verification/lx-1-1-1-cinematic-polish-verification.md`, `docs/verification/screenshots/lx-1-1-1/`, `docs/verification/videos/lx-1-1-1/` (7 clean recordings: full desktop journey, Human Review, Structured Knowledge, Reverse Traceability, mobile, reduced motion, static/WebGL fallback — none with `?debug=1`).

### Changed

* `EvidenceCoreScene.ts` — Evidence Core rebuilt as one persistent object: two page-layer towers forming the N-mark's two verticals, a diagonal evidence-bridge thread, a central aperture playing 3 narrative roles (review lock → query entry → workspace anchor), 4 sequential verification nodes, brighter lighting (ambient 0.55→0.85, key light 1.1→1.9, new fill light), a `traceabilityMarker` + `getScreenAnchors()` for Scene 7's 6 named layers.
* `sceneConfig.ts` — `holdThenMove()` camera pattern (~55% hold / ~45% move per scene); desktop scroll distance widened 6→8.5 viewport-heights; `MOBILE_CAMERA_PATHS` now hand-authored independently of desktop, not derived by scaling; new `TRACEABILITY_LAYERS`.
* `page.tsx` — added the `NOOR_CINEMATIC_PREVIEW_ENABLED` gate + `export const dynamic = "force-dynamic"`; removed the boxed/dashboard-style floating card in favor of fluid `clamp()` editorial typography and a directional gradient wash; `position: sticky` text wrapper replacing flex-centering; two-zone mobile layout (46vh visual zone + copy zone); Scene 1's headline is now the page's one `<h1>`.
* `overlays/SceneSectionReveal.tsx` — universal single-scene exclusivity (previously nonexistent), gated by the new `MotionActiveContext` so reduced motion is never affected; native `inert` DOM property set imperatively on hidden sections.
* `overlays/CinematicNav.tsx` — added a text wordmark + descriptor next to the logo, safe-area padding, and a `useVisibleSceneId()` fallback for reduced motion.
* `StaticPoster.tsx` — now renders a complete per-scene SVG illustration (`ReducedMotionIllustrations.tsx`) via `useVisibleSceneId()`, replacing the previous empty gradient.
* `timelineStore.ts` — exposes `window.__noorCinematicTimeline` unconditionally (harmless scroll-state numbers) so verification scripts can read real state against a production build where the `?debug=1` overlay is correctly hard-disabled.
* `docs/landing/NOOR_CINEMATIC_CAMERA_MAP.md`, `NOOR_CINEMATIC_SCENE_TIMELINE.md`, `NOOR_CINEMATIC_PERFORMANCE_BUDGET.md` — updated with the new hold-then-move keyframes/percentages and real-GPU/real-production-build performance numbers (Lighthouse 0.94 desktop/0.95 mobile, superseding the prior dev-mode/SwiftShader numbers, kept as a historical record).

### Fixed

* Text overlap/clipping on **desktop**, not just mobile — `items-center` centering inside an oversized section; fixed with `position: sticky`.
* `aria-hidden-focus` and `page-has-heading-one` axe violations (native `inert` property; Scene 1 promoted to `<h1>`).
* A real `next build` failure (`useSearchParams()` needs a Suspense boundary for static export) and a build-time-baked Preview env var, both fixed by `export const dynamic = "force-dynamic"`.
* A genuine Playwright bug: reusing one GPU-flagged `chromium.launch()` browser instance across sequential `recordVideo` contexts produced all-black video frames for 5 of 7 acceptance recordings, confirmed via `ffmpeg` frame extraction; fixed by giving each recording its own fresh browser launch.

## [Unreleased] — LX-1.1: High-Fidelity Cinematic Landing Prototype

Replaces LX-1.0's rejected card-based prototype gallery with a real,
continuous, scroll-driven cinematic 3D experience at a new
Development-only route. Does not replace the production `/` page, does
not begin production implementation, and touches no database/RLS/
permissions/Worker code.

### Added

* `apps/web/app/design/cinematic-landing/` — a new Development-only route (404s in production, same gating as `/design-system` and `/design/landing-experience`, which is preserved untouched): `EvidenceCoreScene.ts` (plain, imperative Three.js — geometry/materials/lighting/particles/camera, no custom React renderer), `CinematicCanvas.tsx` (ref+RAF-driven canvas host, dynamically imported), `CinematicExperience.tsx`, `useMasterTimeline.ts` (one GSAP `ScrollTrigger` bound to real content), `timelineStore.ts`/`useTimelineState.ts` (a small subscribable store bridging GSAP to React, no new state-management dependency), `useQualityTier.ts`, `webglSupport.ts`, `CanvasErrorBoundary.tsx`, `StaticPoster.tsx`, `DebugOverlay.tsx` (`?debug=1`, dev-only), and `overlays/` (`CinematicNav.tsx`, `StatusChip.tsx`, `FinalCta.tsx`, `SceneIllustration.tsx`, `SceneSectionReveal.tsx`).
* `docs/landing/NOOR_CINEMATIC_CONCEPT.md`, `NOOR_EVIDENCE_CORE_DESIGN.md`, `NOOR_CINEMATIC_CAMERA_MAP.md`, `NOOR_CINEMATIC_SCENE_TIMELINE.md`, `NOOR_CINEMATIC_TECHNICAL_ARCHITECTURE.md`, `NOOR_CINEMATIC_PERFORMANCE_BUDGET.md`, `NOOR_CINEMATIC_ACCESSIBILITY.md`, `NOOR_CINEMATIC_MOBILE_STRATEGY.md`, `NOOR_CINEMATIC_FALLBACK_STRATEGY.md`.
* `docs/verification/lx-1-1-cinematic-prototype-verification.md`, `docs/verification/screenshots/lx-1-1/` (14 screenshots), `docs/verification/videos/lx-1-1/` (3 real recordings: full desktop journey, mobile, reduced-motion).
* `three` (dependency), `@types/three` (devDependency).

### Removed

* `@react-three/fiber`, `@react-three/drei` — installed, fully integrated, and found genuinely non-functional in this exact stack (a confirmed, researched, currently-unresolved upstream incompatibility with Next.js 15 — see Fixed below). Removed in favor of plain, imperative Three.js.

### Fixed

* A genuine upstream `@react-three/fiber` v8 + Next.js 15 incompatibility (`TypeError: Cannot read properties of undefined (reading 'ReactCurrentOwner')`), root-caused through 6 documented attempts and confirmed via multiple independent GitHub issues on the exact same dependency combination — resolved by rebuilding the Evidence Core with imperative Three.js instead of a custom React renderer.
* Three hydration mismatches (`CinematicNav.tsx`, `CinematicExperience.tsx`, `SceneSectionReveal.tsx`), all caused by `useReducedMotion()` resolving synchronously on the client's first render while SSR assumes no preference — fixed with a `mounted`-gate pattern in each.
* A missing `priority` hint on the nav logo (the route's actual LCP element).

## [Unreleased] — LX-1.0: Immersive Landing Narrative and Motion Blueprint

A separate, dedicated landing-experience workstream (not a platform
sprint): a Capability Truth Matrix, narrative, information
architecture, content system, storyboard, and motion system for a
*future* landing redesign, plus a Development-only browser-verified
prototype gallery. Does not replace the production `/` page, does not
begin production implementation, and touches no database/RLS/
permissions/Worker code.

### Added

* `docs/landing/LX-1-0_BASELINE.md`, `NOOR_LANDING_CAPABILITY_TRUTH_MATRIX.md`,
  `NOOR_LANDING_NARRATIVE.md`, `NOOR_LANDING_INFORMATION_ARCHITECTURE.md`,
  `NOOR_LANDING_CONTENT_SYSTEM.md`, `NOOR_LANDING_STORYBOARD.md`,
  `NOOR_LANDING_MOTION_SYSTEM.md`, `NOOR_LANDING_VISUAL_LANGUAGE.md`,
  `NOOR_LANDING_THREEJS_DECISION.md`, `NOOR_LANDING_TECHNICAL_ARCHITECTURE.md`,
  `NOOR_LANDING_PERFORMANCE_BUDGET.md`, `NOOR_LANDING_ACCESSIBILITY_PLAN.md`,
  `NOOR_LANDING_SEO_AND_METADATA.md`, `NOOR_LANDING_PRODUCTION_PLAN.md` —
  the full narrative/design/technical-prototyping package.
* `docs/verification/lx-1-0-narrative-motion-prototype.md` and
  `docs/verification/screenshots/lx-1-0/` (15 real Playwright screenshots).
* `apps/web/app/design/landing-experience/` — a Development-only
  prototype gallery (404s in production, same gating pattern as
  `/design-system`): `HeroEvidenceFlowScene`, `SourceVerificationScene`,
  `HumanReviewScene`, `StructuredKnowledgeScene`, `RetrievalScene`,
  `TraceabilityTimelineScene` (the signature reverse-traceability scene,
  GSAP + ScrollTrigger, dynamically imported), `RtlStructuralPreview`,
  plus shared `PrototypeFrame`/`useEffectiveReducedMotion`/`useStepSequence`
  infrastructure.
* `framer-motion`, `gsap` (dependencies), `@axe-core/playwright`
  (devDependency) added to `apps/web`. `three` was evaluated and
  explicitly **not** installed — see `NOOR_LANDING_THREEJS_DECISION.md`.
* A baseline reduced-motion CSS rule in `apps/web/app/globals.css`
  (`@media (prefers-reduced-motion: reduce)`).

### Fixed

* Four prototype scenes dimmed "unresolved" state text via `opacity`
  on a wrapping element that also contained the label, dropping WCAG
  contrast as low as 1.36:1 against a 4.5:1 requirement — caught by a
  real `@axe-core/playwright` scan. Fixed by animating only decorative
  elements, never text.
* `text-muted` failed contrast (4.31:1) against the teal-tinted
  `accent-soft` background used for "active" states in two scenes —
  fixed by switching those labels to `text-body`.
* Two scrollable prototype containers were not keyboard-focusable
  (`scrollable-region-focusable`) — fixed with `tabIndex`/`role`/
  `aria-label`.
* The signature traceability scene branched only on the reduced-motion
  preference, not viewport width, contradicting this workstream's own
  documented rule that mobile never gets the pinned/scrubbed timeline —
  caught by a mobile accessibility scan, fixed with a real `matchMedia`
  viewport check.

## [Unreleased] — Sprint 1-E2: Embedding and Vector Index Foundation

Turns Sprint 1-D3's accepted, embedding-ready chunks into immutable,
checksum-verified vectors under one approved, self-hosted embedding
configuration (`noor-multilingual-e5-base-v1`), stores them in
tenant-scoped `pgvector` tables, builds one approved HNSW index
validated against an exact sequential-scan reference path, adds a
second `Retriever` implementation to Sprint 1-E1's existing evaluation
framework, and compares it honestly against the lexical baseline. No
hybrid retrieval, reranking, or LLM calls anywhere in this workstream —
see ADR 0016.

### Added

* `supabase/migrations/0016_embedding_and_pgvector_foundation.sql` —
  `pgvector` extension (schema-qualified consistently across local and
  hosted), `embedding_configurations` (one seeded, approved row:
  self-hosted `intfloat/multilingual-e5-base`, MIT-licensed, 768
  dimensions, cosine distance), `document_embedding_runs`,
  `document_chunk_embeddings` (fixed `vector(768)` column, HNSW index),
  Worker-only chunk-embedding functions, 5 new `embedding_configurations.*`/
  `document_embeddings.*` permissions, RLS.
* `supabase/migrations/0017_vector_retrieval_evaluation.sql` —
  `retrieval_evaluation_query_embeddings`, `get_vector_search_candidates`
  (one function, exact/indexed modes sharing all tenant/dataset-boundary
  logic), `create_vector_evaluation_run`/`create_query_embeddings_for_dataset`,
  extended `retrieval_evaluation_runs`/`_metrics`/`_failures` for the
  vector baseline.
* `apps/worker/app/embedding/*` — provider adapter wrapping the real
  pinned model (`SentenceTransformerProvider`), identity computation,
  checksums (`vector_serialization_v1`), chunk manifest, batching
  pipeline, and both the chunk-embedding and query-embedding processors.
* `apps/worker/app/retrieval/vector_pipeline.py` — the exact-vs-indexed
  comparison pipeline, reusing Sprint 1-E1's metrics/failure-analysis/
  artifact code completely unmodified.
* `apps/web/lib/embeddings/*`, `/quality/embeddings`,
  `/quality/embeddings/configuration`, `/quality/embeddings/runs/[runId]`,
  plus vector-aware extensions to the existing Sprint 1-E1 dataset/run/
  failure pages and a new lexical-vs-vector comparison page.
* ADR 0016 and 7 new documentation files (2 domain, 1 database, 1
  security, 2 operations, 1 verification).

### Fixed

* A missing CHECK-constraint branch for the new `document_embedding`
  job type in migration 0016's first draft.
* A `real`/`numeric` return-type mismatch in `get_vector_search_candidates`.
* A pre-existing (Sprint 1-E1) unpopulated `retrieval_evaluation_queries.query_sha256`
  column, worked around by computing the checksum fresh from canonical
  text rather than editing the already-shipped migration.
* A CSS overlap bug on the embedding-run detail page (two checksum
  values colliding in a 2-column grid).

## [Unreleased] — Sprint 1-E1: Retrieval Preparation and Evaluation Foundation

Builds the reproducible foundation every future retrieval approach
(lexical, embedding, hybrid, reranked) will be measured against: frozen
evaluation corpora, a versioned 17-category query taxonomy, graded (0-3)
relevance judgments, a two-person dataset review/freeze lifecycle, one
deterministic lexical baseline, versioned metrics, deterministic + human
failure analysis, provider-independent `Retriever` contracts, and an
internal Quality workspace UI. No embeddings, vector storage, external AI
calls, or production search anywhere in this workstream — see ADR 0015.

### Added

* `supabase/migrations/0014_retrieval_evaluation_foundation.sql` —
  `retrieval_evaluation_datasets`/`_corpus_items`/`_queries`,
  `retrieval_relevance_judgments`, `retrieval_evaluation_search_documents`,
  `normalize_retrieval_text()` (the single implementation of
  `retrieval_text_normalization_v1`), the full
  draft→ready_for_review→frozen→archived dataset lifecycle with
  two-person review (a dataset's own creator cannot mark it reviewed),
  deterministic SQL-computed freeze checksums, 11 new
  `retrieval_evaluation.*` permissions, RLS.
* `supabase/migrations/0015_lexical_baseline_and_evaluation_runs.sql` —
  `retrieval_evaluation_runs`/`_results`/`_metrics`/`_failures`,
  `document_processing_jobs` extended with a nullable `dataset_id` (the
  first job type scoped to something other than one document) and a
  re-declared `claim_next_document_processing_job` adding the
  dataset/frozen eligibility branch, the client-facing run/cancel/
  failure-annotation functions, and the Worker-only context/candidate-
  recall (`ts_rank_cd`/`websearch_to_tsquery('simple', ...)`)/finalize/
  fail functions.
* `apps/worker/app/retrieval/*` — `noor-lexical-baseline-v1`: pure-Python
  scoring (`final_score = w_full_text * full_text_rank + w_coverage *
  token_coverage + exact_phrase_bonus`) and deterministic tie-breaking
  (score → matched-token-count → display-order → checksum), Precision/
  Recall/Hit-Rate/MRR/nDCG metrics (negative controls always excluded
  from aggregates), a 12-category deterministic failure-detection
  pipeline, a provider-independent `Retriever` Protocol (`LexicalRetriever`
  the only implementation; `VectorRetriever`/`HybridRetriever`/
  `RerankerRetriever` declared as stubs only), canonical artifact
  construction/upload, and the `retrieval_evaluation` processor mode.
* `apps/web/lib/retrieval-evaluation/{queries,schemas,errors,actions,ui}.ts(x)`
  and `apps/web/app/quality/retrieval-evaluation/*` — a dataset queue,
  dataset detail (corpus/query authoring, lifecycle actions), a
  relevance-judgment workspace, a run dashboard (metrics broken out by
  scope), and a failure-analysis view (system + human annotations).
* `docs/architecture/adr/0015-retrieval-evaluation-before-embeddings.md`,
  `docs/domain/retrieval-evaluation-dataset-lifecycle.md`,
  `docs/domain/relevance-judgments-and-query-taxonomy.md`,
  `docs/domain/retrieval-metrics.md`,
  `docs/domain/retrieval-failure-analysis.md`,
  `docs/database/retrieval-evaluation-schema.md`,
  `docs/security/retrieval-evaluation-authorization.md`,
  `docs/operations/retrieval-evaluation-worker-runbook.md`,
  `docs/operations/evaluation-dataset-versioning.md`,
  `docs/verification/sprint-1-e1-retrieval-evaluation-verification.md`.

### Fixed (found during this sprint's own development, not pre-existing)

* `claim_next_document_processing_job` could never claim a dataset-scoped
  `retrieval_evaluation` job — migration 0007's original eligibility
  check assumed every job resolves to a `source_document_id`. Caught by
  the local RLS suite before any hosted attempt.
* `get_retrieval_candidates` had a `real`/`numeric` return-type mismatch
  (`ts_rank_cd()` returns `real`).
* Two hosted-only `search_path` bugs: `freeze_retrieval_evaluation_dataset`
  and `create_retrieval_evaluation_run` both call `digest()` directly but
  were missing `extensions` in their `search_path` — invisible locally
  (pgcrypto lives in `public` there), real on hosted Supabase (pgcrypto
  lives in `extensions`). Caught by the first real hosted freeze/run
  attempt.
* A real ordering bug in `toRetrievalEvaluationError` — a generic
  `"immutable"` catch-all shadowed a more specific failure-annotation
  check below it, making the specific case unreachable.
* A real logic-inversion bug in the Worker's `_non_relevant_ranked_high`
  failure detector, caught before any test ran.
* Two synthetic-fixture SHA-256 collisions with prior test files' own
  fixture hashes, while writing the new local RLS test file.

## [Unreleased] — Sprint 1-D3: Deterministic Page-Aware Chunking

Turns canonical, accepted per-page text into deterministic, page-aware
chunks with exact provenance, immutable chunk records, a private
canonical JSON artifact, human technical chunk review, and a derived
`eligible_for_embedding` boolean. No embeddings, vector storage,
retrieval, or LLM calls anywhere in this workstream — see ADR 0014.

### Added

* `supabase/migrations/0012_deterministic_page_aware_chunking.sql` —
  `document_chunking_runs`/`document_chunks`/
  `document_chunk_source_spans`, `create_document_chunking_job`,
  Worker-only `get_document_chunking_job_context`/
  `create_document_chunking_run`/`finalize_document_chunking_run`/
  `fail_document_chunking_run`, the mandatory 100%-coverage/
  0%-duplication finalization gate, a real `page_end = page_start`
  database constraint enforcing the V1 hard-page-boundary policy, seven
  new `guideline_chunking.*` permissions, RLS.
* `supabase/migrations/0013_chunking_technical_review.sql` —
  `document_chunking_reviews`/`document_chunk_reviews`/
  `document_chunk_findings`/`document_chunking_review_events`, the full
  chunk review lifecycle, `get_document_embedding_readiness()`, and an
  extension of `reopen_extraction_review` (built as a superset of
  migration 0011's own OCR-cascade version, not migration 0009's
  original) to also invalidate a dependent succeeded chunking run.
* `apps/worker/app/chunking/*` — `noor-simple-tokenizer` v1 (a
  deterministic, dependency-free technical size proxy, never a real
  embedding model's token count), deterministic block segmentation with
  a full-text tiling guarantee, a strict sentence → line → punctuation →
  tokenizer-window oversized-block fallback cascade, greedy chunk
  bin-packing, independent coverage/duplication verification, canonical
  artifact construction/upload, and the `document_chunking` processor
  mode.
* `apps/web/lib/chunking/{queries,schemas,errors,actions,ui}.ts(x)` and
  `apps/web/app/reviewer/chunking/*` — a chunking review queue, a
  chunk-by-chunk review workspace, and a "Chunking:" status row on the
  guideline detail page.
* `docs/architecture/adr/0014-deterministic-page-aware-chunking.md`,
  `docs/domain/chunking-eligibility-and-lifecycle.md`,
  `docs/domain/chunk-provenance-and-source-spans.md`,
  `docs/domain/chunking-technical-review.md`,
  `docs/database/deterministic-chunking-schema.md`,
  `docs/security/chunking-authorization.md`,
  `docs/operations/chunking-worker-runbook.md`,
  `docs/operations/chunking-failure-and-rechunking.md`,
  `docs/verification/sprint-1-d3-chunking-verification.md`.

### Fixed (found during this sprint's own development, not pre-existing)

* A Worker-only function would have called permission-gated helper
  functions that always reject `service_role`'s `auth.uid()`-less JWT —
  caught before any test ran, fixed with a dedicated Worker-only context
  function (`get_document_chunking_job_context`).
* Migration 0013's `reopen_extraction_review` override was initially
  drafted from the wrong base (migration 0009's original, not migration
  0011's already-cascade-extended version) — would have silently
  reverted the OCR-request invalidation cascade. Caught only by a full,
  fresh-container 001–013 suite run.
* `information_schema.roles` (nonexistent as a simple lookup on plain
  Postgres) replaced with the established `pg_roles` pattern in both new
  migrations.
* A chunking-run-creation parameter ordering bug that would have broken
  every native-only (non-OCR) chunking run via PostgREST's named-
  parameter calling convention.
* A block-boundary-tiling bug (each side of an inter-block boundary was
  computed independently, producing overlapping spans) and a
  chunk-grouping bug (oversized-block fallback fragments were forced
  into their own standalone chunk regardless of size) in the Worker's
  segmentation/bin-packing logic — both caught by the Worker's own unit
  tests.

## [Unreleased] — UX-1.1: Visual Acceptance and Public Surface Redesign

Corrective workstream. UX-1's tokens were real, but the actual rendered
public/auth pages failed visual acceptance — this fixes the pages
themselves and the root cause underneath them.

### Fixed (root causes, not symptoms)

* **The "full dark background" on `/login`** was a real, pre-existing
  bug, not a design choice: `apps/web/app/layout.tsx`'s `<html>`
  carried no `data-theme`, so `packages/ui/tokens/index.ts`'s
  `@media (prefers-color-scheme: dark)` rule silently applied the dark
  palette for any visitor on a dark-mode OS. Fixed by pinning
  `data-theme="light"` on `<html>` — Noor has no user-facing dark-mode
  toggle, so nothing was removed.
* **The lower-left black "N"** — confirmed (not assumed) to be Next.js's
  own built-in development-mode indicator; never present in production
  or a deployed Vercel Preview. Disabled locally via `devIndicators: false`.
* A real RTL bug: the new public footer's `sm:text-left` did not flip
  under `dir="rtl"` — corrected to the logical `sm:text-start`.

### Added

* `apps/web/app/PublicShell.tsx` — shared header/footer for `/`,
  `/403`, `/access-denied`, `/not-found`, `/error`.
* `apps/web/app/AuthShell.tsx` — `AuthSplitShell` (two-column, `/login`)
  and `AuthCardShell` (centered, the secondary auth/error pages).
* `apps/web/app/not-found.tsx`, `apps/web/app/error.tsx` — neither
  existed before; Next.js was serving unstyled defaults.
* `apps/web/tests/public-pages-content.test.ts` — bans retired Sprint
  0.5 phrases, enforces exactly one `<h1>` on `/` and `/login`, guards
  the `data-theme="light"` fix and the shared-shell usage against
  regression.
* `@playwright/test` (new dev dependency of `apps/web`) — used to
  capture 22 real screenshots (desktop/tablet/mobile × `/`/`/login`,
  desktop+mobile × `/forgot-password`/`/403`/`/access-denied`, 3
  RTL-simulated captures). See
  `docs/verification/ux-1-1-visual-acceptance.md`.

### Changed

* `apps/web/app/page.tsx` — completely replaced. The Sprint 0.5
  placeholder copy and the four raw public workspace links are gone;
  real landing-page structure with accurate current-capability claims.
* `apps/web/app/login/page.tsx` — two-column layout via `AuthSplitShell`.
* `apps/web/app/{forgot-password,update-password,403,access-denied}/page.tsx`
  — moved onto the shared `AuthCardShell`; 403/access-denied gained a
  "Return to home" recovery action.
* `apps/web/next.config.mjs` — `devIndicators: false`.

### Verified this session (real, not assumed)

* `apps/web`: `tsc --noEmit`, `next lint`, `next build` all clean (0
  warnings, 23 routes); all 15 unit-test files pass individually.
* `packages/ui`: `tsc --noEmit` clean. `packages/clinical-schemas`:
  typecheck + 6/6 tests pass. `apps/worker`: full 79-assertion suite
  unchanged — zero backend regression from this frontend-only mission.

### Known, not done this session (see KNOWN_LIMITATIONS.md, PROJECT_STATE.md)

* **User visual acceptance of the screenshot evidence** — this
  mission's final status intentionally remains "Implementation
  Complete, Pending User Visual Acceptance," not self-declared done.
* A real Vercel Preview browser-rendered check — blocked by this
  team's own SSO Deployment Protection (same pre-existing constraint as
  UX-1).
* No automated accessibility (axe/Lighthouse) or standing Playwright
  visual-regression suite — the 22 screenshots are one-time acceptance
  evidence for this mission, not a repeatable regression suite.

## [Unreleased] — UX-1: NOOR Brand and Design System Alignment

### Added

* The official, user-approved NOOR logo, preserved byte-for-byte
  (`apps/web/public/brand/source/noor-logo-original.jpeg`) and derived
  into five real crops — never redrawn: `noor-logo-primary.png` (full
  lockup), `noor-logo-navigation.png` (mark + wordmark), `noor-symbol.png`
  (+ sized variants), `favicon.ico`, `social-preview.png`.
* Favicon, Apple touch icon, Open Graph/Twitter card metadata, and
  `themeColor` — none existed anywhere in the repository before this
  sprint.
* Four full brand color scales (`brandNavy`/`brandBlue`/`brandTeal`/
  `brandEmerald`, 50–950) plus two support scales (`brandCyan`/
  `brandSlate`) and one official gradient token
  (`packages/ui/tokens/colors.ts`).
* A new `accent` (Primary Teal) semantic slot, split out from `primary`
  (Clinical Blue) — navigation-active state and the focus ring now use
  `accent`, matching the logo's own blue-interaction/teal-wayfinding
  split.
* Five new, visually distinct status states —
  `queued`/`retryScheduled`/`ocrRequired`/`reprocessingRequired`/
  `deadLettered` — closing a real, found gap: `ocr_required` and
  `reprocessing_required` were previously visually identical (same
  color and icon, differing only in label text).
* An "Official brand" section on the Development-only design-system
  page (`/design-system`).
* `docs/architecture/adr/0013-noor-brand-and-design-system-alignment.md`,
  `docs/brand/{NOOR_BRAND,noor-logo-usage}.md`,
  `docs/design/{noor-color-system,noor-component-theme,
  noor-accessibility-review}.md`,
  `docs/verification/ux-1-brand-alignment-verification.md`.

### Changed

* `packages/ui/components/{Button,Checkbox,Select,TextInput,
  WorkspaceNav}.tsx` — focus rings and nav-active styling moved from
  `primary` (blue) to the new `accent` (teal).
* `apps/web/lib/{documents,extraction-review,ocr}/ui.tsx` — status
  mappings for `queued`/`retry_scheduled`/`dead_lettered`/
  `ocr_required`/`reprocessing_required` moved off the generic
  `inactive`/`underReview`/`critical` buckets onto the five new,
  distinct states.
* `apps/web/app/WorkspaceHeader.tsx` — gained the navigation-crop logo
  (the shared top nav every workspace layout renders; the app has no
  sidebar, so none was invented).
* `apps/web/app/login/page.tsx` — gained the primary logo and a
  restrained gradient accent line; a real accessibility regression
  (losing the page's only `<h1>` when the old `PageHeader` was removed)
  was caught and fixed in the same edit.
* `apps/web/app/layout.tsx` — added `metadataBase` (fixing a real
  `next build` warning), icons, and Open Graph/Twitter metadata.

### Verified this session (real, not assumed)

* `apps/web`: `tsc --noEmit`, `next lint`, `next build` all clean (0
  warnings); all 14 unit-test files pass individually.
* `packages/ui`: `tsc --noEmit` clean.
* `packages/clinical-schemas`: typecheck + all 6 tests pass.
* `apps/worker`: the full pre-existing 79-assertion pytest suite still
  passes unchanged — confirms this frontend-only sprint introduced zero
  backend regression.
* Every new color pairing checked against WCAG 2.2 (computed from real
  hex values): all pass AA, most pass AAA — see
  `docs/design/noor-accessibility-review.md`.

### A real environmental issue, surfaced not hidden

* Mid-session, this machine's `C:` drive was found at 99% capacity (0
  bytes free at one measurement), making Docker unresponsive. Reported
  to the user immediately rather than worked around silently; resumed
  once minimal space was freed.

### Known, not done this session (see KNOWN_LIMITATIONS.md, PROJECT_STATE.md)

* **A real Vercel Preview deployment and browser-driven smoke test** —
  not performed in this session segment.
* No automated accessibility (axe/Lighthouse) or Playwright visual
  regression tooling exists in this repository (pre-existing gap,
  unchanged by this sprint).

## [Unreleased] — Sprint 1-D2: Controlled Page-Scoped OCR

### Added

* `supabase/migrations/0010_permission_scoped_storage_access.sql` —
  closes the residual risk Sprint 1-D1 documented: `storage.objects`
  `SELECT` for `guideline-originals`/`guideline-processed` now requires
  an explicit permission (`guideline_documents.read` /
  `guideline_extractions.read_artifacts` / `guideline_ocr.read_artifacts`),
  not mere organization membership. No `authenticated` `INSERT` policy
  exists for `guideline-processed` at all — only `service_role` writes
  there.
* `supabase/migrations/0011_controlled_page_scoped_ocr.sql` — six new
  tables (`document_ocr_requests`, `document_ocr_request_pages`,
  `document_ocr_runs`, `document_ocr_reviews`, `document_ocr_page_reviews`,
  `document_ocr_findings`), a page-scoped extension of
  `document_processing_jobs`, 9 new permissions, twelve client-facing
  `SECURITY DEFINER` functions, three Worker-only functions
  (`create_document_ocr_run`/`finalize_document_ocr_page`/`fail_document_ocr_run`),
  a read-only `get_document_page_text_readiness()` derivation function,
  and `create or replace` extensions of three Sprint 1-D1 functions
  (`get_document_extraction_review_eligibility`,
  `submit_document_extraction_review`, `reopen_extraction_review` — the
  last now cascades into any still-active dependent OCR request).
* `docs/architecture/adr/0012-controlled-page-scoped-ocr.md` — the
  page-scoping rationale, provider/renderer selection (self-hosted
  Tesseract + `pypdfium2`, not a cloud API), OCR identity/versioning, and
  why chunking remains out of scope.
* `apps/worker/app/ocr/{models,errors,config,checksums,renderer,provider,
  artifact,artifact_storage,pipeline,processor}.py` — the full OCR
  pipeline: a render-then-create-run-then-recognize three-phase design
  (the run's identity depends on the rendered image's checksum, which is
  only known after rendering), self-hosted Tesseract via `pytesseract`,
  `pypdfium2` page rasterization, canonical artifact construction, and
  `make_ocr_processor()` wired into the existing, unchanged
  Sprint 1.2A `WorkerLoop` via a new `WORKER_PROCESSING_MODE=ocr`.
* `apps/worker/scripts/fetch_tessdata_models.py` — fetches and
  checksum-verifies the pinned `tessdata_fast` English/Arabic language
  models from one specific upstream commit.
* `supabase/tests/rls/011_controlled_ocr.sql` — 25 real assertions
  covering request/page/run/review lifecycle, idempotent identity-based
  reuse (both the partial-unique-index defense and the real
  function-level reuse path across two different requests), `fail_document_ocr_run`
  + retry-produces-a-fresh-run, the extraction-review-reopen cascade with
  proof that succeeded pages are left historically untouched, self-review
  blocking, cancellation, findings CRUD, and RLS/trust-boundary denial —
  verified against three genuinely fresh `postgres:16` containers.
* `apps/worker/tests/test_ocr_processor.py` (12 assertions) and
  `test_ocr_renderer_and_provider.py` (8 assertions, **real** — non-mocked
  — rendering and Tesseract recognition against the existing synthetic
  fixtures, including real mixed Arabic/English recognition).
* `docs/domain/{ocr-eligibility-and-lifecycle,ocr-page-representations}.md`,
  `docs/database/controlled-ocr-schema.md`,
  `docs/security/ocr-and-storage-authorization.md`,
  `docs/operations/{ocr-worker-runbook,ocr-failure-recovery,ocr-model-upgrade}.md`,
  `docs/verification/sprint-1-d2-controlled-ocr-verification.md`.
* `apps/web/lib/ocr/{config,queries,schemas,errors,actions,ui}.ts(x)` —
  the full application layer, mirroring `apps/web/lib/extraction-review/*`
  one layer deeper: pinned OCR identity constants (kept in sync with
  `apps/worker/app/ocr/config.py` by convention, not by shared code —
  see the file's own doc comment), explicit-column queries, Zod
  validation, safe error mapping, a Server Action per RPC including a
  dedicated `createOcrReviewSourceAccessAction` gated by the new
  `guideline_ocr.read_source` permission. 9 new `GUIDELINE_OCR_*`
  constants added to `apps/web/lib/auth/permissions.ts`.
* OCR review queue (`/reviewer/ocr`) and side-by-side review workspace
  (`/reviewer/ocr/[ocrReviewId]`) — original page (signed URL,
  auto-refreshed before expiry), native extraction text, and OCR
  recognition result (character/word counts, average confidence
  explicitly labeled as provider-specific technical metadata, text
  checksum, warnings) shown together, findings panel, and the decision
  submission form. An OCR section was added to the guideline detail
  page's extraction summary card ("Start OCR request" → request status →
  "Open OCR review").
* `apps/web/tests/{ocr-schemas,ocr-errors}.test.ts` — 33 new assertions.

### Fixed

* **Five real bugs, found while making a prior session's uncommitted,
  undocumented OCR work actually functional** — not assumed correct
  because it existed: (1) `app/ocr/processor.py` called a function
  (`run_ocr_pipeline`) that did not exist in `pipeline.py` — a plain
  `ImportError`, found by actually trying to import the module inside a
  built Docker image. (2) The Worker called `create_ocr_run` *before*
  rendering, permanently recording every succeeded run's image checksum
  as an empty string — fixed by restructuring into the documented
  three-phase sequence. (3) `create_document_ocr_run`'s reused branch
  never marked its request page terminal, which would have permanently
  blocked opening a review for any reused identity — found while
  designing the reuse test, not by reading the SQL. (4) Missing
  `pytesseract`/`pypdfium2` in `requirements.txt` and a missing
  `tesseract-ocr` apt install / tessdata fetch step in the Dockerfile —
  confirmed fixed by an actual `docker build` and a real render+OCR run
  inside the built image. (5) A Windows-specific Tesseract config-string
  quoting bug (`pytesseract` splits its config with
  `shlex.split(..., posix=not is_windows)`, which does not strip quotes
  on Windows) — fixed by using the `TESSDATA_PREFIX` environment
  variable instead, confirmed identical behavior on Linux afterward.
* Two schema-level gaps against the mission's own invalidation rules and
  established self-review policy, found by reading migration 0011
  against the mission text directly: reopening the extraction review
  never cascaded into an already-created OCR request, and
  `start_document_ocr_review` had no self-review block (unlike its
  Sprint 1-D1 extraction-review analogue). Both fixed inside migration
  0011.
* A real ordering bug in the new test file itself, found by the first
  genuinely fresh container run: TEST 17's two throwaway, unlinked
  `document_ocr` jobs were never cleaned up, so a later test claimed one
  of them instead of the real job it depended on.
* A real TypeScript bug in the new `apps/web/lib/ocr/queries.ts`, found
  by `tsc --noEmit`, not by reading the code: `listOcrReviewQueue`
  accessed a column directly on a `.select()` result built from a
  non-literal string constant, which Supabase's generated types cannot
  infer — fixed by following the `(row as unknown as RowType).field`
  cast convention `apps/web/lib/extraction-review/queries.ts` already
  established for exactly this reason.

### Verified this session (not assumed)

* Database: full 001–011 RLS suite green across three genuinely fresh
  `postgres:16` containers (25 new OCR assertions).
* Worker: `python -m compileall` clean; 79/79 pytest assertions (71
  pre-existing/unaffected + 8 new real-engine tests); a real
  `docker build` confirmed the pinned `tesseract-ocr` apt version
  (`5.5.0-1+b1`) matches the code's pinned constant on the actual base
  image, and a real render+OCR run inside the built image correctly
  recognized English and mixed Arabic/English fixture text.
* Web: lint/typecheck/production build all clean, including the two new
  `/reviewer/ocr` routes (present in the build's route table); all 14
  test files pass (136 assertions total, 33 new).
* CI (`.github/workflows/pr.yml`) updated to install `tesseract-ocr` and
  fetch tessdata before running Worker pytest — **not yet exercised on
  GitHub Actions this session**.

### Hosted Development verification (real, completed in a later continuation of this session)

* Migrations `0010_permission_scoped_storage_access.sql` and
  `0011_controlled_page_scoped_ocr.sql` applied to the real "Noor
  Development" Supabase project.
* A full real end-to-end run: real GoTrue JWTs, a real PDF upload, the
  actual unmodified Worker code claiming and processing both a real
  extraction job and a real OCR job (real pypdfium2 rendering, real
  Tesseract recognition, a real Storage artifact upload independently
  re-verified), and a real flip of `eligible_for_chunking` from `false`
  to `true` once the OCR review was accepted.
* A real permission-scoped Storage RLS proof against migration 0010
  (zero local coverage by design) — a clinician denied, an
  organization_admin and a clinical_reviewer both permitted, against the
  same real Storage object with real JWTs.
* All synthetic hosted data (organization, users, documents, extraction/
  OCR rows, Storage objects, GoTrue accounts) deleted and verified back
  to zero.

### Vercel Preview deployment (real, completed in the same continuation)

* Pushed to `main`, confirmed real GitHub Actions CI green, then a real
  `vercel deploy` — status `Ready`, build log confirms both new routes
  (`/reviewer/ocr`, `/reviewer/ocr/[ocrReviewId]`) in the production
  route table.

### Known, not done this session (see KNOWN_LIMITATIONS.md, PROJECT_STATE.md)

* **A real browser-rendered check of the Preview URL** — this Vercel
  team's own SSO Deployment Protection returns a `302` to every headless
  request, including the site root, so no curl/Playwright check from
  this environment can render the page past it. The build succeeded and
  both routes are present in the real route table, which is strong but
  not equivalent evidence.

## [Unreleased] — Sprint 1-D1: Extraction Review and Technical Quality Gate

### Added

* `supabase/migrations/0009_extraction_review_quality_gate.sql` — four new
  tables (`document_extraction_reviews`, `document_extraction_review_findings`,
  `document_extraction_page_reviews`, `document_extraction_review_events`),
  a separate 8-status review lifecycle
  (`pending_review/in_review/accepted/accepted_with_warnings/ocr_required/
  reprocessing_required/rejected/invalidated`) fully independent from
  migration 0008's execution status, a partial unique index guaranteeing
  at most one active review round per extraction run, a controlled
  23-value finding taxonomy with 4 severities, and eleven Worker-agnostic
  client-facing `SECURITY DEFINER` functions (`create_document_extraction_review`,
  `assign_extraction_reviewer`, `claim_extraction_review`,
  `start_document_extraction_review`, `mark_extraction_page_reviewed`,
  `create_extraction_finding`, `update_extraction_finding_status`,
  `submit_document_extraction_review`, `reopen_extraction_review`,
  `invalidate_extraction_review`, `get_document_extraction_review_eligibility`).
* `docs/architecture/adr/0011-extraction-review-quality-gate.md` — the
  review/execution architecture-boundary decision and the full
  repository-pattern audit that produced it.
* 9 new permissions in a deliberately separate namespace
  (`guideline_extraction_reviews.*`, `guideline_extraction_findings.*`,
  `guideline_extraction_source.*`) — never `guideline_extractions.*`
  (execution-read-only), reinforcing the architecture boundary from the
  permission model too.
* `supabase/tests/rls/009_extraction_review.sql` — 39 real assertions
  covering the full review lifecycle, all 5 terminal decision rules,
  self-review blocking, reopening, invalidation, eligibility, findings
  CRUD/immutability, append-only events, and RLS/trust-boundary
  denial — verified against multiple genuinely fresh `postgres:16`
  containers from the start (applying Sprint 1.2B's real CI-only
  grant-timing lesson proactively).
* `apps/web/lib/extraction-review/{queries,actions,schemas,errors,ui}.tsx` —
  the full application layer: explicit-column queries, server actions for
  every lifecycle operation, a signed-source-PDF-access action (no
  service-role key, session-bound client, same principle as the Sprint
  1.1 upload flow), zod validation, and status/severity badges.
* Review queue (`/reviewer/extractions`) and side-by-side review
  workspace (`/reviewer/extractions/[reviewId]`) — original PDF panel
  (browser-native rendering, signed URL, auto-refreshed before expiry),
  extracted-text panel, page navigation, findings panel, and the decision
  submission form. An "Open review" / "Start technical review" link was
  added to the guideline detail page's Extraction Summary Card.
* `docs/domain/{extraction-review-lifecycle,extraction-quality-findings}.md`,
  `docs/database/extraction-review-schema.md`,
  `docs/security/extraction-review-authorization.md`,
  `docs/operations/{extraction-review-runbook,extraction-review-reopening-and-invalidation}.md`,
  `docs/verification/sprint-1-d1-extraction-review-verification.md`.

### Fixed

* **A real bug, found only while cleaning up synthetic hosted test
  data**: `prevent_extraction_finding_delete()` raised unconditionally,
  with no maintenance-override escape hatch — inconsistent with every
  other append-only table in this codebase, and it meant synthetic test
  findings could never be removed again, not even by the connecting
  superuser. Fixed by adding the same `noor.allow_audit_maintenance`
  override GUC every other append-only table already honors; hotfixed
  directly on hosted (idempotent `CREATE OR REPLACE FUNCTION`) so cleanup
  could proceed, then corrected in the migration file and re-verified
  against a fresh local container.

### Verified this session (not assumed)

* Database: multiple genuinely fresh `postgres:16` Docker containers (not
  a reused one — Sprint 1.2B's CI-only bug was masked by exactly that
  mistake) had all 9 migrations + seed + the full RLS suite (001–009)
  run against them, 100% green.
* Web: lint/typecheck/build/test all clean, including the new review
  queue and side-by-side review workspace routes.
* Other workspaces unaffected: Worker (`python -m compileall`, pytest),
  `clinical-schemas`, `ui` re-verified clean.
* Hosted "Noor Development" and Vercel Preview — see
  `docs/verification/sprint-1-d1-extraction-review-verification.md` for
  the full record.

## [Unreleased] — Sprint 1.2B: Deterministic PDF Page and Text Extraction

### Added

* `supabase/migrations/0008_deterministic_pdf_extraction.sql` — two new
  tables (`document_extraction_runs`, `document_extraction_pages`), 5
  permissions, 3 Worker-only functions
  (`create_document_extraction_run`/`finalize_document_extraction_run`/
  `fail_document_extraction_run`), a partial unique index guaranteeing at
  most one succeeded extraction run per deterministic identity
  (`organization_id + source_sha256 + pipeline_version +
  configuration_version + extractor_name + extractor_version`),
  conditional immutability on succeeded runs, unconditional immutability
  on page rows. All three new functions hardened from their first version
  (never granted to `authenticated`/`anon`) rather than needing a
  follow-up fix like migration 0007 did.
* `docs/architecture/adr/0010-deterministic-pdf-extractor.md` — `pypdf`
  (BSD-3-Clause) selected over the mission's suggested `PyMuPDF`
  (AGPL-3.0 since v1.24.1 — a real licensing risk for a commercial SaaS,
  rejected specifically for that reason, not capability).
* `apps/worker/app/pdf_extraction/` — the full extraction pipeline:
  `extractor.py` (the `PdfExtractor` protocol + `PyPdfExtractor`),
  `normalization.py` (deterministic text normalization), `checksums.py`
  (canonical JSON serialization + page/artifact SHA-256),
  `artifact.py` (canonical artifact construction), `source_download.py`
  (streaming source revalidation into a secure temp file),
  `artifact_storage.py` (upload + independent re-download-and-verify),
  `errors.py` (17 named failure codes with retryable/terminal
  classification), `processor.py` (the real `Processor` wired into the
  existing, unchanged Sprint 1.2A `WorkerLoop`), `config.py` (pinned
  version constants + a startup assertion that the installed `pypdf`
  matches).
* `apps/worker/tests/fixtures/pdf/` — 11 synthetic, programmatically
  generated PDF fixtures (one-page, multi-page, Arabic+English Unicode,
  empty page, rotated page, mixed blank/text, image-only/no-text-layer,
  corrupt, encrypted, invalid-signature, unusual-metadata) plus the
  generator script that produced them.
* `apps/worker/tests/test_pdf_extraction_{fixtures,determinism,
  source_integrity,processor}.py` — 32 new assertions: extractor
  behavior against every fixture; same-input-twice byte-identical
  artifacts/checksums/metrics; source checksum/size/signature
  revalidation via `httpx.MockTransport`; end-to-end processor
  orchestration (reuse, failure classification, idempotent replay,
  lease-loss tolerance) against a fake in-memory `OrchestrationClient`
  and mocked Storage HTTP layer.
* `supabase/tests/rls/007_security_hardening_review.sql` — a permanent
  regression suite for the exact hosted-only bug found and fixed in
  Sprint 1.2A (schema `CREATE` privileges, narrow `search_path`, and the
  `authenticated`/`anon` EXECUTE-grant gap on all six migration-0007
  Worker-only functions).
* `supabase/tests/rls/008_pdf_extraction.sql` — 19 real assertions
  covering the full extraction lifecycle, idempotent identity reuse,
  stale-attempt supersession, immutability, RLS, and the
  `authenticated`/`anon` trust boundary for the three new functions.
* `supabase/tests/concurrency/verify_concurrent_extraction_identity.sh` —
  a genuine dual-OS-process proof that two independent Postgres backends
  racing the exact same deterministic extraction identity always resolve
  to exactly one succeeded run, never a raw/unclassified database error.
* Minimal extraction UI: an Extraction Summary Card (status, versions,
  checksums, technical metrics) and a permission-gated page list on the
  guideline detail page, plus a minimal read-only page-detail route
  (`/knowledge/guidelines/[guidelineId]/extractions/[runId]/pages/[pageNumber]`)
  — no editing, no clinical-approval controls, no fabricated progress
  percentages.
* `docs/domain/{document-extraction-lifecycle,document-extraction-artifacts}.md`,
  `docs/database/deterministic-pdf-extraction-schema.md`,
  `docs/security/pdf-extraction-security.md`,
  `docs/operations/{pdf-extraction-worker-runbook,extraction-failure-recovery}.md`,
  `docs/verification/sprint-1.2b-pdf-extraction-verification.md`.

### Fixed

* **Two real concurrency bugs found by actually racing two independent
  processes at the same extraction identity, not by reading the SQL**:
  (1) `finalize_document_extraction_run()` raised a raw `unique_violation`
  when two genuinely simultaneous attempts both tried to succeed at the
  same identity — fixed with an exception handler that gracefully adopts
  the winning run. (2) A second race then surfaced: a job superseded
  mid-flight (between its own `create` call and reaching `finalize`)
  raised a raw "not running" error — fixed by explicitly detecting
  supersession and either adopting an already-succeeded winner or raising
  a clear, retryable, classifiable error. Both re-verified together: 5
  consecutive concurrency-script runs, all 4 possible race outcomes
  observed, zero unexpected errors.
* A test-fixture bug in the extractor's own "suspected scanned"
  fixture: the first draft drew a vector rectangle (no image XObject),
  which never triggers the image-XObject-based heuristic being tested —
  fixed to embed an actual raster image.
* **A real CI failure, found only against a genuinely fresh container**:
  `008_pdf_extraction.sql` was missing its own explicit
  `grant select on document_extraction_runs, document_extraction_pages to
  authenticated` — on CI's plain-Postgres container the `authenticated`
  role doesn't exist until the RLS suite's first file creates it, so
  migration 0008's own guarded grant is a documented no-op there, exactly
  like migrations 0005/0006, whose test files already carry this same
  explicit grant. A reused local container had been silently masking this.
  Fixed and re-verified against multiple fresh `postgres:16` containers.

### Verified this session (not assumed)

* Database: a fresh `postgres:16` Docker container had all 8 migrations +
  seed + the full RLS suite (001–008) run against it — 100% green,
  including 001–007 unmodified on top of migration 0008's schema. Two
  genuine dual-process concurrency proofs (claim-race, unchanged from
  1.2A; extraction-identity-race, new) both passing.
* Web: lint/typecheck/build clean; extraction UI route compiles and
  renders in the production build.
* Worker: `python -m compileall` clean; 91/91 pytest assertions (59
  pre-existing + 32 new).
* Other workspaces unaffected: `clinical-schemas`, `ui` re-verified clean.
* Hosted "Noor Development": migration 0008 applied; the corrected
  007+008 SQL suite (24 assertions) green against real Postgres 17; a
  real end-to-end flow exercised the unmodified production Worker code
  (real GoTrue JWT, real RLS-authorized Storage upload, real
  `service_role` claim/extract/upload/finalize) — 5/5 pages extracted
  from a real PDF, artifact independently re-downloaded and re-hashed,
  idempotent reprocessing proven, trust boundary and RLS confirmed for
  both an org_admin and a clinician JWT, a genuine
  `source_object_missing` failure correctly classified; all synthetic
  data cleaned up and confirmed zero-residual. Vercel Preview redeployed
  and healthy. See
  `docs/verification/sprint-1.2b-pdf-extraction-verification.md` for the
  full record.

## [Unreleased] — Sprint 1.2A: Durable Processing Orchestration

### Added

* `supabase/migrations/0007_durable_processing_orchestration.sql` — 6 new
  Worker-only functions (`claim_next_document_processing_job`,
  `start_document_processing_job`, `heartbeat_document_processing_job`,
  `complete_document_processing_job`, `fail_document_processing_job`,
  `recover_expired_document_processing_jobs`), never granted to
  `authenticated` (a stricter trust boundary than any prior migration —
  only `service_role` can call them). Atomic claim via
  `FOR UPDATE SKIP LOCKED`; hashed lease-token ownership; exponential
  backoff retry (30s/60s/120s/.../900s cap, `max_attempts=3`, one
  canonical `compute_retry_delay_seconds()` shared by both the
  failure-reporting and crash-recovery code paths); lease-expiry crash
  recovery; `cancel_processing_job` widened to allow `retry_scheduled` as
  a cancellable source status alongside `queued`.
* `docs/architecture/adr/0009-durable-processing-orchestration.md` — the
  database-as-source-of-truth decision, Mode A (polling) over introducing
  a queue this sprint, the hashed-lease design, the `authenticated`-vs-
  `service_role` trust boundary, and the `out_`-prefix output-column
  convention adopted to structurally eliminate the `RETURNS TABLE`
  shadowing bug class hit twice in migration 0006.
* `supabase/tests/rls/006_processing_orchestration.sql` — 27 real
  assertions: atomic claim, sequential-claim distinctness, wrong-worker/
  wrong-token denial for heartbeat/start/complete, idempotent replay of
  completion and failure reporting, retry-exhaustion → dead-letter,
  lease-expiry recovery (with stale-worker lockout), safe concurrent
  recovery, cancellation (queued/retry_scheduled allowed,
  dead_lettered/others rejected, idempotent repeat, unauthorized denied),
  forbidden-transition rejection, and unchanged RLS read restriction.
* `supabase/tests/concurrency/verify_concurrent_claim.sh` +
  `setup_concurrent_claim_fixture.sql` — a genuine dual-OS-process
  concurrency proof: two independent `psql` connections (separate
  Postgres backends) race to drain a shared pool of queued jobs; verifies
  zero overlap, zero lost jobs, and total claimed equals the actual
  claimable count (robust to leftover state from earlier test suites in
  the same database).
* `apps/worker/app/{orchestration_client,worker_loop,processing}.py` — a
  typed httpx PostgREST RPC client for the six new functions; a claim →
  start → heartbeat-loop → complete/fail polling loop with graceful
  shutdown (`WorkerLoop`); a controlled no-op processor
  (`noop_processor`) that proves the lifecycle without parsing any real
  document content. Wired into `app/main.py` via a FastAPI `lifespan`
  handler, gated by `WORKER_PROCESSING_MODE` (`disabled` by default —
  every existing deployment/test run unaffected until set to `noop`
  explicitly).
* `apps/worker/tests/{test_orchestration_client,test_worker_loop}.py` —
  18 new assertions: PostgREST request/response shape and safe error
  handling (`httpx.MockTransport`, no real network) and the full claim/
  start/heartbeat/complete/fail cycle including processor-exception
  containment, heartbeat-failure tolerance, and graceful shutdown
  (a fake in-memory `OrchestrationClient` — no real Supabase project;
  test-only failure-injection processors defined only in the test file).
* `apps/web/lib/documents/streamVerification.ts` — genuine incremental
  streaming file verification (size/PDF-signature/SHA-256 via
  `ReadableStream`, early-abort on oversized files), replacing the
  Sprint 1.1 full-buffer `.download().arrayBuffer()` approach found
  during this sprint's mandatory review. 5 new unit tests, including an
  explicit proof of early abort under a chunk-pull-count assertion.
* `apps/web/lib/documents/{queries,ui}.ts` extended:
  `listDocumentProcessingAttempts`, widened `ProcessingJobStatus`/new
  `ProcessingAttemptStatus` types, `AttemptStatusBadge`,
  `isJobCancellable`. Guideline detail page gained a Job Status Card
  (attempt count, next-retry/dead-letter timestamps, safe error text,
  result summary) and permission-gated Attempt History — no lease
  tokens, secrets, stack traces, or signed URLs anywhere in the UI; no
  fabricated progress percentages.
* `docs/domain/{document-processing-orchestration,document-processing-lifecycle}.md`,
  `docs/database/document-processing-orchestration-schema.md`,
  `docs/security/worker-orchestration-authorization.md`,
  `docs/operations/{worker-processing-runbook,job-recovery-and-dead-letter}.md`,
  `docs/verification/sprint-1.2a-processing-orchestration-verification.md`.

### Fixed

* **Sprint 1.1's mandatory-review finding**: `completeGuidelineUploadAction`
  fully buffered the uploaded file into memory before computing its
  facts. Refactored to real streaming — same trust model, same 50 MB
  limit, provably early-aborts on oversized input.
* A real bug found by actually running the new orchestration test file,
  not by reading it: the first draft's fixture pool was sized for fewer
  fresh claims than the test sequence actually needed, and separately
  asserted the shared Docker test database's claim queue would become
  globally empty — both wrong once run against cumulative state left by
  prior test suites. Fixed by sizing the fixture pool correctly and
  scoping assertions to the file's own fixture ids/distinctness rather
  than a global count.

### Verified this session (not assumed)

* Database: a fresh `postgres:16` Docker container had all 7 migrations +
  seed + the full RLS suite (001–006) run against it — 100% green,
  including the pre-existing 001–005 suites unmodified on top of
  migration 0007's schema changes. A genuine two-process concurrency
  race (80 jobs) — zero double-claims, zero lost jobs.
* Web: lint/typecheck/build clean; new `documents-orchestration-ui.test.ts`
  assertions added to the suite.
* Worker: `python -m compileall` clean; 27/27 pytest assertions (9
  pre-existing `/jobs`-contract + 18 new orchestration assertions).
* Other workspaces unaffected: `clinical-schemas` (6/6), `ui` (typecheck)
  re-verified clean.
* Hosted "Noor Development" and Vercel Preview — see
  `docs/verification/sprint-1.2a-processing-orchestration-verification.md`
  for the full record.

## [Unreleased] — Sprint 1.1: Secure Guideline Source Document Intake

### Added

* `supabase/migrations/0006_secure_guideline_document_intake.sql` — 5 new
  tables (`guideline_source_documents`, `document_upload_sessions`,
  `document_processing_jobs`, `document_processing_attempts`,
  `document_intake_events`), 8 permissions, 5 SECURITY DEFINER functions.
  Server-generated tenant-scoped Storage paths, signed direct upload
  authorization, post-upload object verification (existence, size, PDF
  signature, SHA-256 — computed server-side, never trusted from the
  browser), duplicate detection (same-version rejected, same-org
  other-version allowed and recorded, cross-org non-leaking), idempotent
  upload-session/completion/job-creation, released-version source
  immutability, and a manual quarantine override that cascades to cancel
  any active processing job.
* `docs/architecture/adr/0008-secure-document-intake-and-processing-boundary.md`
  — three separate state machines (clinical publication, upload session,
  processing job), and why file-identity facts are computed by the
  Next.js server (which cannot avoid it — Postgres cannot read Storage
  object bytes) rather than by SQL.
* `supabase/tests/rls/005_document_intake.sql` — 19 real assertions:
  eligibility, one-primary-per-version, cross-tenant denial, idempotent
  session/completion/job creation, duplicate detection (both allowed and
  rejected paths), RLS read restriction (clinicians see nothing),
  suspended/removed denial, verified-document immutability, quarantine
  cascade, retry-after-rejection, cancel-session, unauthorized
  job-cancellation denial, append-only intake events, audit trail.
* `supabase/tests/rls/004_g12_self_approval_regression.sql` — closes G-12
  (see "Fixed" below).
* `apps/web/lib/documents/{config,schemas,errors,queries,actions,ui}.ts` —
  canonical upload-size constant (kept in sync with the SQL-side guard via
  a dedicated test), Zod validation, safe error mapping, RLS-trusting
  reads, and the real upload orchestration: create session (RPC + signed
  Storage authorization) → direct browser-to-Storage PUT → complete
  (server re-downloads the object, computes size/signature/checksum,
  calls the RPC that atomically records the decision and queues a job).
  No service-role key or arbitrary Storage path/bucket ever reaches the
  browser.
* Minimal UI: an interactive upload panel
  (`apps/web/app/knowledge/guidelines/[guidelineId]/UploadPanel.tsx`,
  "use client") and a Source Documents section on the guideline detail
  page showing status, size, checksum fingerprint, and processing-job
  status, with permission-aware quarantine/cancel-job actions.
* `apps/web/tests/{documents-schemas,documents-errors,documents-config}.test.ts`
  — 22 new assertions. `tests/permissions.test.ts` extended with an
  8-permission document-intake role-mapping check.
* `docs/domain/{guideline-source-documents,document-intake-lifecycle}.md`,
  `docs/database/secure-document-intake-schema.md`,
  `docs/security/document-intake-authorization.md`,
  `docs/operations/guideline-document-upload.md`,
  `docs/verification/sprint-1.1-document-intake-verification.md`.

### Fixed

* **G-12 closed**: a guideline-version creator who also holds
  `guidelines.approve` still cannot approve their own version — the one
  gap the prior Sprint 1 report left open (blocked by real code, but never
  exercised end-to-end since no seeded role combined both). A dedicated
  regression test (a synthetic role holding `guidelines.create` +
  `guidelines.approve` on one user) passes against plain Postgres 16
  **and** hosted Development with a real GoTrue JWT.
* A real, two-part bug found by actually running migration 0006, not by
  reading it: `create_guideline_upload_session()` and
  `complete_guideline_upload()` both use `RETURNS TABLE`, whose output
  column names (`status`, `source_document_id`) silently shadowed real
  table columns referenced later in the same function bodies, producing
  `column reference "..." is ambiguous` only when actually executed.
  Fixed by table-qualifying both references.

### Backlog reconciliation

* `MASTER_BACKLOG.md`'s Sprint 1 section restructured from the original
  flat `S1-NN` guess into coherent workstreams (`S1-A` Guideline Registry
  — done, `S1-B` Secure Document Intake — now also done, `S1-C`/`S1-D`/
  `S1-E` — future) — the prior report undercounted what the S1-A vertical
  slice had actually delivered (application layer, UI, hosted
  verification), not just the schema migration.

### Verified this session (not assumed)

* Web: lint/typecheck/build clean; 63/63 test assertions.
* Database: 60/60 real assertions (cumulative across all 5 RLS/regression
  suites) against a real, freshly created `postgres:16` Docker container.
* Hosted "Noor Development": migration 0006 applied
  (`supabase db push --linked`, confirmed `local==remote`); **16/16 real
  assertions including actual Supabase Storage upload/download I/O** — a
  synthetic `%PDF-`-signed fixture file was really uploaded via an
  RLS-authorized (non-service-role) request, really re-downloaded, really
  hashed; plus the hosted G-12 run. All synthetic data (2 orgs, 6 users,
  the temporary G-12 test role, both uploaded Storage objects) deleted and
  confirmed via a zero-count query.
* Vercel Preview redeployed with the new code (`target: preview`,
  `status: Ready`), stable alias re-pointed, Deployment Protection
  re-confirmed enabled and correctly enforced (unchanged from Sprint 1).
* Other workspaces unaffected: `clinical-schemas` (6/6), `ui` (typecheck),
  `worker` (9/9 + compileall) all re-verified clean.

## [Unreleased] — Sprint 1: Guideline Registry Schema and Lifecycle

### Added

* `supabase/migrations/0005_guideline_registry_and_lifecycle.sql` — the
  controlled clinical guideline registry: 6 tables (`clinical_domains`,
  `guideline_authorities`, `guidelines`, `guideline_versions`,
  `guideline_reviews`, `guideline_lifecycle_events`), 12 permissions, 10
  SECURITY DEFINER functions mediating every write (create/update/review/
  transition, each atomically paired with an `audit_events` row), a single
  canonical `transition_guideline_version()` lifecycle engine enforcing
  draft → ready_for_review → approved → active → superseded → withdrawn,
  a partial unique index guaranteeing one active version per guideline,
  composite foreign keys enforcing tenant/guideline integrity declaratively,
  and append-only enforcement on review/lifecycle-history tables mirroring
  the `audit_events` pattern from migration 0002.
* `docs/architecture/adr/0007-separate-clinical-and-processing-lifecycles.md`
  — the clinical publication lifecycle (this migration) and the future
  document-processing lifecycle (upload/OCR/parsing/chunking) are two
  separate state machines, never merged.
* `supabase/tests/rls/003_guideline_registry.sql` — 26 real assertions
  covering uniqueness constraints, date-ordering, cross-tenant denial,
  clinician visibility (active-only), every legal/illegal lifecycle
  transition, self-review/self-approval blocking, transactional
  supersession, released-version immutability, append-only history, and
  audit-event creation.
* `apps/web/lib/guidelines/{schemas,actions,queries,errors,ui}.ts` — Zod
  validation authoritative at the server boundary, Server Actions wrapping
  every RPC with `requirePermission` + correlation IDs + safe error
  mapping (raw Postgres error text never reaches the client), RLS-trusting
  read queries.
* Minimal UI: `/knowledge/guidelines` (Admin Registry: list/filter, new
  guideline with inline domain/authority quick-add, detail page with
  permission-aware lifecycle action buttons and inline review/status
  history), `/reviewer/guidelines` (Reviewer Queue), `/clinician/knowledge`
  (read-only, structurally can only ever show `active` versions).
* `apps/web/tests/{guidelines-schemas,guidelines-errors}.test.ts` — 21 new
  assertions (Zod validation edge cases; Postgres-error → safe-message
  mapping).
* `docs/domain/{guideline-registry,guideline-lifecycle}.md`,
  `docs/database/guideline-registry-schema.md`,
  `docs/security/guideline-registry-authorization.md`,
  `docs/verification/sprint-1-guideline-registry-verification.md`.

### Changed

* `apps/web/tests/permissions.test.ts` — was hardcoded to check permission
  seeding against migration 0002 only; now scans every
  `supabase/migrations/*.sql` file, since permissions now legitimately span
  0002 and 0005 (and will span future migrations too).
* Admin/Reviewer/Quality/Clinician workspace stub pages
  (`apps/web/app/{admin,reviewer,quality,clinician}/page.tsx`) updated to
  link into the now-real guideline registry, and `WorkspaceHeader`'s nav
  gained two permission-gated items ("Guideline Registry",
  "Clinical Knowledge").

### Fixed

* A real, non-hypothetical bug found by actually running the new RLS test
  file against a fresh Postgres 16 Docker container (not just reading the
  SQL): psql's `:'var'` fixture-substitution silently does not interpolate
  inside dollar-quoted `DO $$ ... $$` PL/pgSQL blocks — which is where
  nearly every assertion lives — producing a bare syntax error on first
  run. Fixed by threading fixture IDs through a session-scoped temp table
  plus two `SECURITY DEFINER` SQL helper functions instead, which work
  identically inside and outside `DO` blocks.

### Architecture decision made mid-session

* The Admin Guideline Registry pages were initially built under
  `/admin/knowledge/guidelines/*`, matching the mission's literal suggested
  routes — but `quality_manager` (who holds `guidelines.approve`/
  `activate`/`supersede`/`withdraw`) only has `workspace.quality.access`,
  not `workspace.admin.access`, so nesting under `/admin/*` would have made
  the entire approval/activation workflow unreachable by the one role meant
  to perform it. Moved to a neutral `/knowledge/guidelines/*` route
  (its own minimal layout resolving only the session, not a specific
  workspace), with each page gating itself by the specific `guidelines.*`
  permission it needs.

### Verified this session (not assumed)

* Web: lint/typecheck/build clean; 34/34 test assertions.
* Database: 41/41 real assertions (11 Sprint-0 RLS + 4 auth-hardening + 26
  new guideline-registry) against a real, freshly created `postgres:16`
  Docker container matching CI's `database` job exactly.
* Hosted "Noor Development": migration 0005 applied
  (`supabase db push --linked`, confirmed `local==remote`); schema
  confirmed via Management API queries (RLS enabled on all 6 tables, 12
  permissions, 24 role mappings, all functions, the one-active-version
  index); **18/18 real GoTrue-JWT assertions** exercising the registry
  entirely over HTTP with 4 synthetic users; all synthetic test data (2
  orgs, 4 users) deleted and confirmed via a zero-count query.
* Vercel Preview redeployed with the new code (`target: preview`,
  `status: Ready`), stable alias re-pointed, Deployment Protection
  re-confirmed enabled and correctly enforced (unprotected smoke test
  correctly detects and reports the protection wall, unchanged from
  Sprint 0.5).
* Other workspaces unaffected: `clinical-schemas` (6/6), `ui` (typecheck),
  `worker` (9/9) all re-verified clean.

## [Unreleased] — Sprint 0.5 final closure

### Closed

* **Sprint 0.5 status: Complete and Hosted-Verified.** The one remaining
  dashboard-only action — Vercel "Protection Bypass for Automation" — was
  configured by the user directly in the Vercel dashboard (no CLI/API path
  exists for this step; confirmed in the prior session). The user then ran
  the unmodified `scripts/smoke-test-web.mjs` against the protected Preview
  with the bypass token set locally: **10/10 checks passed**, including all
  6 body-content checks (`/login`, `/forgot-password`, `/403`,
  `/access-denied`, `/`, `/design-system`) confirming real Noor content was
  served — not the Vercel SSO interstitial. The bypass token was never
  handled by this session; it was generated, used, and removed from the
  user's own shell afterward, never printed, persisted, or committed.
* `docs/verification/sprint-0.5-hosted-verification.md` updated with the
  full protected-run evidence and an explanation of why the `isVercelSso`
  structural check (added in the prior session specifically to fix a
  false-positive bug) makes a `PASS` here trustworthy rather than a
  status-code coincidence.
* `PROJECT_STATE.md`, `SPRINT_CURRENT.md`, `MASTER_BACKLOG.md` (S1-11),
  `KNOWN_LIMITATIONS.md` updated to reflect closure.
* This is an HTTP-level, body-content-aware smoke test — **not** browser-
  driven E2E. Playwright form-submission testing (login, password reset)
  remains a documented pre-Controlled-Beta requirement
  (`KNOWN_LIMITATIONS.md` item 8), not a Sprint 1 blocker.

## [Unreleased] — Hosted Supabase Development Setup & Sprint 0.5 Closure

### Added

* `supabase/migrations/0004_revoke_anon_table_grants.sql` — fixes a real
  finding from hosted verification: `anon` held full CRUD grants on every
  public table (a legacy Supabase project-creation default). RLS already
  blocked practical access; this closes the grant-layer gap too. Guarded
  to no-op on the plain-Postgres CI container (no `anon` role there).
* `docs/verification/sprint-0.5-hosted-verification.md` — complete,
  command-by-command hosted verification record: 26 Auth/RLS/
  Authorization/Feature-flag/Audit assertions + 8 Storage assertions, all
  executed with real GoTrue-issued JWTs, all passed.
* A stable Vercel Preview alias, `noor-preview-dev.vercel.app`, re-pointed
  to the latest Preview deployment after every deploy — needed because
  Vercel's per-deployment URLs are ephemeral and Supabase's Auth redirect
  allowlist needs a fixed target.
* Supabase Auth site URL + explicit redirect allowlist configured (no
  wildcards) against that stable alias.
* Vercel Preview environment variables (6, Preview-scoped, encrypted)
  pointing at the hosted "Noor Development" project.
* `scripts/smoke-test-web.mjs` rewritten to inspect response **bodies**
  for every check, not just status codes — explicitly detects and reports
  Vercel's SSO interstitial rather than mistaking it for a pass (fixes a
  real false-positive bug from a prior session) and accepts an optional
  `BYPASS_TOKEN` for authenticated Preview testing once configured.

### Fixed

* Hosted "Noor Development" project connected (it already existed,
  created between sessions) and all migrations applied to a genuinely
  green-field remote database (confirmed via `supabase migration list`
  before/after).
* The `anon`-grants finding above.

### Investigated and documented (not a defect)

* A password-reset status-code difference (429 vs 200 for existing vs
  non-existent addresses) turned out to be GoTrue's own default
  email-send rate limit on an SMTP-less Development project — root-caused
  with a clean two-fresh-address test rather than assumed. Noor's own
  `requestPasswordReset()` server action never branches on this response,
  so the product surface remains non-enumerating regardless.

### Verified this session (not assumed)

* All hosted checks above, with real JWTs, against the real project —
  not superuser-only SQL queries.
* A genuine, unplanned proof of the audit append-only trigger: cleaning up
  a test audit row was *rejected* by `prevent_audit_event_mutation()` on
  the hosted project, exactly as designed; cleanup only succeeded via the
  documented `noor.allow_audit_maintenance` override.
* Local re-verification (lint/typecheck/test/build for Web; typecheck/test
  for clinical-schemas and ui; compile/pytest for Worker; full RLS suite
  against plain Postgres, both before and after migration 0004) — all
  green.
* All synthetic hosted test data (2 orgs, 8 users) deleted after
  verification, confirmed via a zero-count query.

### Known, not fixed this session

* Vercel "Protection Bypass for Automation" requires a dashboard action —
  confirmed no CLI command exists and the REST API rejects the plausible
  field names/endpoints (400/404) for enabling it programmatically.
* No custom SMTP on the hosted Development project — acceptable pre-Beta,
  should be configured before real password-reset email volume matters.

## [Unreleased] — Environment Variables Audit, Standardization, and Security Hardening

### Added

* `apps/web/lib/env/{public,server,serverSchema}.ts` — centralized,
  zod-validated environment access. `public.ts`/`server.ts` are lazy
  functions (not pre-parsed constants) so the existing "static routes
  build without any Supabase config" property is preserved (re-verified —
  same route split as before). `server.ts` imports the `server-only` npm
  package; `serverSchema.ts` deliberately doesn't, so it stays unit-testable
  outside Next's bundler (`server-only` throws unconditionally in a plain
  Node/tsx process, discovered this session).
* `apps/worker/app/settings.py` — pydantic-settings `Settings` model.
  `WORKER_INTERNAL_TOKEN` has no default: the process now refuses to start
  at all if it's missing or under 32 characters (a real
  `pydantic.ValidationError` at import time, not a hypothetical — verified
  three ways: missing, too-short, and valid).
* `apps/worker/app/auth.py` — **`POST /jobs` now actually requires
  authentication.** The environment audit found `WORKER_INTERNAL_TOKEN`
  had been declared in every `.env.example` since Sprint 0 but never
  implemented anywhere — the endpoint accepted any request, unauthenticated,
  this whole time. Fixed: `Authorization: Bearer <token>`, constant-time
  comparison, 401 on missing/malformed header, 403 on wrong token, neither
  response leaks the expected value.
* CORS middleware wired into the Worker using the previously
  declared-but-unused `ALLOWED_ORIGINS` setting.
* `apps/worker/.env.example` — didn't exist before this session.
* `apps/web/tests/env.test.ts` (9 assertions) — valid/missing/malformed
  public and server env, optional-vs-required field behavior.
* Worker tests expanded from 5 to 9: missing token, malformed
  `Authorization` header, wrong token, and a check that error responses
  never leak the expected token value.
* `docs/operations/environment-variables.md` (full inventory,
  classification, rotation, incident-response guidance),
  `docs/operations/worker-deployment.md` (new).

### Fixed

* Real, once-thought-benign gap closed: the Worker's only real endpoint
  had no authentication at all. Found via a systematic audit
  (`grep -R "process\.env"` / `os.getenv` across the whole repo), not
  assumed — the audit table is in this session's conversation record.
* `.env.example` files (root, `apps/web`, new `apps/worker`) rewritten to
  an accurate, consistent, documented template — the root file previously
  listed `SUPABASE_ANON_KEY` without the `NEXT_PUBLIC_` prefix actually
  required by the code that reads it.

### Verified this session (not assumed)

* Boundary enforcement is real, not just documented: a throwaway `"use
  client"` component was made to import `lib/env/server.ts`; `next build`
  failed with an actual webpack error; the test file was then removed and
  a clean build reconfirmed.
* No secret leakage into the browser bundle: built `apps/web` with
  canary values for every server secret
  (`CANARY-SERVICE-ROLE-SECRET-...`, `CANARY-WORKER-TOKEN-...`), grepped
  the entire `.next/static` output — none appeared. Noted, not a defect:
  `lib/supabase/client.ts` (browser client) has no call sites yet, so
  `NEXT_PUBLIC_SUPABASE_ANON_KEY` doesn't currently reach the client
  bundle either — simply because nothing client-side reads it yet.
* `git grep` across tracked files for `sb_secret_`, real-looking
  `SUPABASE_SERVICE_ROLE_KEY=`/`WORKER_INTERNAL_TOKEN=`/
  `AI_GATEWAY_API_KEY=`/`SUPABASE_DB_PASSWORD=` values, and dangerous
  `NEXT_PUBLIC_`-prefixed secret names — all clean.
* Full local verification suite (lint/typecheck/test/build for Web;
  compile/pytest for Worker) re-run clean after every change in this
  session, not just once at the end.

## [Unreleased] — Sprint 0.5: Hosted Infrastructure & Design System Activation

### Added

* **`packages/ui`** (new workspace): canonical design tokens (colors,
  typography, spacing, radius, shadows — 16 clinical/system semantic states
  with icon + label + accessible description each), 22 generic primitives,
  10 Noor clinical components, `TokensStyleTag` (single-source CSS-variable
  injector). Tailwind CSS 3.4 added to `apps/web` as the utility layer,
  configured to import these tokens directly (`tailwind.config.ts`).
* `/design-system` showcase route (dev-only — 404s when
  `NODE_ENV=production`, verified via a real build).
* ADR 0005 (design-system composition) and ADR 0006 (Next.js
  security-version strategy).
* Password reset flow: `/forgot-password`, `/update-password`, wired
  through the existing `/auth/callback` route. Public signup stays
  disabled — documented as an intentional invite-only V1 Controlled Beta
  policy.
* `docs/design-system/{NOOR_DESIGN_SYSTEM,ACCESSIBILITY,SEMANTIC_STATES}.md`,
  `docs/operations/{hosted-supabase-setup,vercel-preview-deployment,github-ci}.md`.
* `scripts/smoke-test-web.mjs`: real HTTP smoke test (route protection,
  page availability, dev-only-route enforcement) — run against a local
  `next start` + real local Supabase this session, 10/10 passed.
* `apps/web/tests/{redirect,permissions}.test.ts`: open-redirect coverage
  for `sanitizeNextPath`, and a consistency check that every permission key
  referenced in code is actually seeded by migration 0002.
* CI: push-to-`main` trigger (previously PR-only) and a `gitleaks`
  secret-scan job.

### Changed

* **Next.js 14.2.35 → 15.5.21.** `npm audit` flagged ~19 advisories against
  14.2.35 with no non-breaking fix available; several were genuinely
  reachable through this app's actual Server Action / Middleware usage.
  Spiked the upgrade in an isolated git worktree first, hit and fixed Next
  15's "Async Request APIs" breaking change (`cookies()`/`searchParams` are
  now Promises — 7 files touched), fully re-verified, then applied to
  `main`. See ADR 0006 for the complete advisory list and exposure
  analysis.
* Every existing route (login, 403, access-denied, all 4 workspace shells)
  restyled onto `packages/ui` components; workspace navigation is now
  derived from the signed-in user's actual permissions, not hardcoded by
  route name.

### Fixed

* This is genuinely the first session the repository was pushed to GitHub
  (`git ls-remote` had confirmed the remote existed but was empty). CI now
  has two real, green GitHub Actions runs to point to, not just local
  YAML validation.
* Vercel project misconfiguration: the first `vercel link`/`deploy` (run
  from `apps/web`) scoped the upload to that directory alone, so the build
  failed trying to fetch the private `@noor/ui` workspace package from the
  public npm registry. Fixed by setting the project's Root Directory to
  `apps/web` via the Vercel API (no CLI subcommand exists for this) and
  re-linking from the repository root.

### Known, not fixed this session (see KNOWN_LIMITATIONS.md, PROJECT_STATE.md)

* No hosted Supabase project — blocked on credentials
  (`SUPABASE_ACCESS_TOKEN` or an interactive `supabase login`, neither
  available in this headless session).
* Vercel's default Deployment Protection ("Vercel Authentication") gates
  every route on the deployed Preview behind Vercel's own SSO — blocks
  automated HTTP verification of the live deployment. A caught, corrected
  false-positive: an early smoke-test pass against the Preview URL reported
  "200 OK" for several routes that were actually Vercel's SSO interstitial
  page, not Noor's app — `fetch()` had auto-followed the redirect. Fixed by
  inspecting response bodies, not just status codes; documented so it
  isn't repeated.
* No Playwright/browser-driven E2E of the login/password-reset forms —
  Next's Server Action wire protocol isn't a stable plain-`fetch` target;
  documented as a Sprint 1 gap rather than faked.

## [Unreleased] — Sprint 0 remediation (Claude Code, prior session)

An independent review of the prior sandbox delivery found the repository
had no `.git`, a stubbed auth middleware, an unseeded permissions table, a
tracked build artifact, and RLS claims verified only against plain
Postgres. This session reproduced every existing claim independently before
changing anything, then closed the real gaps.

### Added

* `git init -b main` — this is now an actual, real Git repository (it was
  not one before this session; see "Git status" in `PROJECT_STATE.md` for
  the current commit).
* Real Supabase SSR integration: `apps/web/lib/supabase/{client,server,
  middleware,service-role}.ts` using `@supabase/ssr` + `@supabase/supabase-js`
  (previously `server.ts` only read env vars — no SSR client, no cookies,
  no session at all).
* Real authentication flow: `/login` (email+password, safe-redirect only),
  `/auth/callback` (code exchange for magic-link/reset flows), a `signOut`
  server action, and `middleware.ts` now actually refreshes the session and
  redirects unauthenticated requests away from `/admin`, `/clinician`,
  `/reviewer`, `/quality` (previously a documented pass-through stub).
* `apps/web/lib/auth/context.ts`: `getAuthenticatedContext` /
  `requireActiveMembership` / `requirePermission` / `requireRole`, resolving
  identity, profile, active organization membership, and permissions from
  the database under RLS — never from client-supplied IDs. Each workspace
  now has a layout that calls `requirePermission(...)` before rendering.
  Controlled `/403` and `/access-denied` pages replace unhandled errors for
  permission-denied and no-active-membership cases.
* Migration `0002_sprint0_auth_hardening.sql`: seeds `permissions` and
  `role_permissions` (declared in 0001, never populated — no route could
  actually be authorized against a permission key before this), adds
  `has_permission_in_organization()`, a trigger preventing
  `organization_memberships.organization_id` reassignment, and a trigger
  making `audit_events` append-only for every runtime role (not just
  `public`) with a documented, narrow maintenance override.
* Migration `0003_storage_foundation.sql`: 5 private buckets
  (`guideline-originals`, `guideline-processed`, `evaluation-assets`,
  `generated-reports`, `temporary-uploads`) with organization-scoped RLS on
  `storage.objects`. Guarded to no-op against the plain-Postgres CI
  container (no `storage` schema there); verified for real against a local
  Supabase stack.
* `supabase/tests/rls/002_auth_hardening.sql`: 6 new assertions for the
  above. Both RLS test files were extended to set `request.jwt.claims`
  (real Supabase's actual `auth.uid()` source) alongside the existing
  `request.jwt.claim.sub` shim, so the same files now verify against both
  plain Postgres and real Supabase without duplication.
* `supabase/config.toml` (via `supabase init`) for local Supabase CLI
  development.

### Fixed

* Removed tracked build artifact `apps/web/tsconfig.tsbuildinfo`; expanded
  `.gitignore` to the full baseline (`coverage/`, `dist/`, `build/`,
  `*.tsbuildinfo`, `.env.*`, `.vscode/`, `.idea/`, Supabase CLI local state).
* Removed `apps/web/package-lock.json` and
  `packages/clinical-schemas/package-lock.json` — this is an npm workspaces
  monorepo (root `package.json`), and `npm ci`/`npm install` run from a
  workspace member directory silently resolves to the **root**
  `package-lock.json` regardless; the nested lockfiles were never actually
  read by npm and were misleading to keep. `.github/workflows/pr.yml`
  updated to `npm ci` once at the root per job and target each workspace
  with `--workspace=`, and `cache-dependency-path` corrected to point at the
  root lockfile that npm actually uses.
* Fixed a real production-build failure: the new permission-gated layouts
  read cookies via the Supabase server client, but Next.js still attempted
  to statically prerender `/admin`, `/clinician`, `/reviewer`, `/quality` at
  build time and failed on the (correct) missing-env-var error before it
  could opt into dynamic rendering. Added `export const dynamic =
  "force-dynamic"` to each workspace layout — the standard fix for
  session-dependent App Router routes.

### Verified this session (see PROJECT_STATE.md for full evidence)

* Worker: `compileall` + 5/5 pytest, from a clean venv.
* Web: `npm ci`, lint, typecheck, and production build all pass from the
  repository root using the corrected workspace-scoped commands; 10 routes
  generated (up from the previously reported 6 — 4 new: `/login`,
  `/auth/callback`, `/403`, `/access-denied`).
* clinical-schemas: typecheck + 6/6 tests, from a clean install.
* RLS: 11/11 assertions pass against plain Postgres 16 (matches CI), **and**
  11/11 pass again against a real local Supabase stack (`supabase start`,
  CLI v2.109.1) with the real `authenticated` role and real GoTrue
  `auth.uid()`. A real end-to-end request (GoTrue user → password sign-in →
  JWT → PostgREST `/rest/v1/organizations`) confirmed RLS-filtered results
  over actual HTTP; an anonymous request to the same endpoint was correctly
  rejected (401).
* Storage buckets and their RLS policies confirmed present in the real
  Supabase stack.

### Known, not fixed this session (see KNOWN_LIMITATIONS.md)

* `next@14.2.35` carries several disclosed advisories whose only fix is
  `next@16` — a breaking major-version upgrade, treated as an architecture
  decision requiring sign-off rather than a silent forced upgrade.
* No hosted Supabase project, no GitHub push, no Vercel deployment, no CI
  execution on GitHub Actions — all require credentials/access this session
  does not have.

## [Unreleased] — Sprint 0 initial delivery (prior sandbox session)

### Added

* Monorepo scaffold: `apps/web`, `apps/worker`, `packages/clinical-schemas`,
  `supabase/`, `clinical/`, `docs/`, `infrastructure/`, `.github/workflows/`.
* Migration `0001_identity_and_rls.sql`: organizations, organization_settings,
  profiles, roles/permissions/role_permissions, organization_memberships,
  access_reviews, audit_events, feature_flags, RLS policies and helper
  functions (`current_active_organization_ids`, `has_role_in_organization`).
* Synthetic seed data (`supabase/seed.sql`) covering active, suspended, and
  removed membership states across two organizations.
* RLS test suite (`supabase/tests/rls/001_tenant_isolation.sql`) — 7 tests,
  all passing: same-tenant access, cross-tenant denial, suspended-membership
  denial, removed-membership denial, non-admin privileged-write denial,
  unauthorized audit-read denial, audit-log append-only enforcement.
* Worker service scaffold (FastAPI): `/health`, `/ready`, `POST /jobs` with
  a typed, validated job contract. 5 tests passing.
* Web app scaffold (Next.js 14 App Router): landing page + 4 role-based
  workspace stubs (`/clinician`, `/admin`, `/reviewer`, `/quality`), server-
  only Supabase config accessor, auth middleware stub. Lint, typecheck, and
  production build all pass.
* `packages/clinical-schemas`: zod schema + safety invariants for the
  structured clinical answer contract. 6 tests passing.
* CI pipeline definition (`.github/workflows/pr.yml`) covering web, worker,
  clinical-schemas, and database/RLS jobs. YAML-validated; not yet executed
  on GitHub Actions (no remote push access in this environment).
* Governance docs: `INTENDED_USE.md` (draft), `RISK_REGISTER.md` (10 initial
  risks), 4 ADRs, database/API/operations documentation.

### Changed

* `next` pinned to `14.2.35` (not the originally scaffolded `14.2.15`) after
  `npm install` flagged a known security advisory in `14.2.15` — see
  SECURITY.md.

### Known limitations

See `KNOWN_LIMITATIONS.md`.
