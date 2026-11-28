# P0 acceptance gaps — 2026-11-28 (branch eng/p0-gaps from 91a14f6cc)

The owner's P0 is the seven items below plus every mandatory D-OWNER-* ruling. The same items
are mapped to the acceptance tests in `spec/03_Acceptance_Tests_and_Autonomy_Gates.pdf` that
apply to them.

**What this is based on.** Every code path and test named here was checked on this branch, by
grep or by reading the code. I read no production rows, environment variables or Railway state.
Production facts are quoted from BUILD_STATE.md (the P0-PIPELINE readback of 2026-11-28T06:04Z
and the operator readback of 2026-11-22). They are marked *reported* and need re-reading on
production.

**Status values.**
- DONE: code and a test exist, and the test exercises the rule.
- CODE-GAP / TEST-GAP: a missing piece that is code-only. A "fixed" note gives the commit on this branch.
- OWNER-ACTION: only the owner can do it.
- PROD-EVIDENCE-NEEDED: the code is in place, but no production reading here shows it working.
- OTHER-LANE: image, photo or vision code. Another lane owns it, so it is not touched here.

Code paths are relative to `src/brambleloop/` unless they start with `tests/`, `ops/` or `../ops/`.

## 1. The seven P0 items

| # | P0 item | Code path | Test that proves it | Status |
|---|---|---|---|---|
| P0-1 | 9 competitor shops scanning | `intel/scan_evidence.py:OWNER_SHOPS` (9); `intel/watchlist.py` (`WATCHLIST`, `scan_member`, `_record_not_accessible`); cadences `watchlist_scan` every 6 h, `watchlist_compare` and `scan_evidence` daily (`runtime/worker.py`); overdue escalation is `ops.scheduler_readback.maybe_escalate`; readback is `ops/production_evidence.py:competitor_scans` and `../ops/readback.py:RESEARCH_SHOPS = 9` | `tests/test_ninth_shop.py` (all 9 in every registry; an unreachable shop never blocks the others); `tests/test_watchlist_cadence.py` (a silent mandatory shop raises a P1); `tests/test_ws2_r1_competitor_scans.py` (`RESEARCH_SHOPS == len(OWNER_SHOPS) == 9`) | DONE. *Reported* 9/9 scanned and 0 errors in 7 days (2026-11-28T06:04Z). |
| P0-2 | New products progressing through the sale pipeline | `publish/sale_pipeline.py` (`try_admit`, `run_stage`, `_next`: gallery → pdf_build → pdf_certify → attach → READY; `sweep` with `STALL_AFTER` and `MAX_REDRIVES`); `runtime/sale_pipeline_ops.py` (stall → P2 incident naming the blocker; resolved on READY, park or reject); `runtime/release.py` hands off to `SPL.start` after launch.plan; supply: `intel/watchlist.reopen_mismeasured_stops` (19i34) | `tests/test_sale_pipeline_e2e.py::test_the_release_reaches_ready_with_no_owner_step`; `tests/test_sale_pipeline.py::test_a_stalled_eligible_release_is_a_named_incident_with_bounded_redrives`, `::test_admission_is_in_value_order_core_first_and_bounded_by_the_ceiling`, `::test_wiring_is_registered_and_scheduled`; `tests/test_p0_mismeasured_stop.py` | Code DONE; PROD-EVIDENCE-NEEDED. *Reported*: 0 READY, 0 galleries; the 2 drafts from 2026-11-22 are certified with US+UK PDFs and held in images (FLUX 503, image lane). Small TEST-GAP, not fixed: the stall test passes a lambda as the incident writer, so the real `lifecycle.open_or_restate` call in `sale_pipeline_ops.handle_sale_pipeline_sweep` is untested. Judgement call, left as is: `AWAITING_PRE_IMAGE` has no stall bound, and `candidates()` sweeps only certified versions that have a `Listing` row. |
| P0-3 | Certified listings with complete galleries, mandatory Laura or model photography, a different outfit per listing, garments worn by Laura | `visual/shot_plans.py` (`CAMPAIGN_MIN_FRAMES` 7, `LIFESTYLE_BRIEF`, `plan_for_category`); `visual/image_production.py:readiness` (`laura_lifestyle_missing`); `visual/outfits.py` (`reserve`, `check_use`); `visual/styling.py:select` (styling/3, worn families); `runtime/etsy_ops.py:certified_frames` (`gallery incomplete`); `products/lifecycle.py:derive` | `tests/test_owner_gallery_complete.py`; `tests/test_v6_gallery_e2e.py`; `tests/test_owner_rulings_19i32.py` (outfit and worn-garment rules); `tests/test_no_pause.py`; `tests/test_vis_gallery_gates.py` | OTHER-LANE (not touched) and PROD-EVIDENCE-NEEDED. *Reported*: 0 galleries certified; FLUX 403/503; the Laura identity verifier is not production-qualified (`PRODUCTION_QUALIFICATIONS` empty), so Laura frames read UNKNOWN, which the amended ruling allows. |
| P0-4 | Authorized Etsy publication | Grant: `ops/publication_authority.py` (`approve`, `resolve`, `_check_one`), `core/owner_grant_keys.py` (Ed25519 `sign`/`verify`). Queue: `ops/owner_execution.py:queue_publication`, `publish/publication_scheduler.py:tick` (inside `store.draft_reconcile`, hourly). Draft and read-back: `runtime/pipeline.py:handle_store_publish` → `_publish_and_read_back` → `_read_back_and_record`. Activation: `runtime/pipeline.py:handle_store_activate` (activation authority, fee reserve, `effect_guard`, live `state == active` read-back). Gates: `publish/release_gates.py:for_publish` | `tests/test_first_listing_doors.py::test_the_grant_reaches_a_draft_and_then_a_public_listing_through_the_owner_doors`; `tests/test_draft_intent_precreate_refusal.py` (forged, expired, revoked and wrong-release grants; kill switch); `tests/test_etsy_publish_e2e.py`; `tests/test_draft_creation_durability.py` | Code DONE. **CODE-GAP fixed in 8dbd76a**: a company-wide halt never stopped `for_publish` (see Gate E). Then OWNER-ACTION: the per-release grant press (OA-3) and the phase out of SHADOW (OA-2). Not fixed: after activation the read-back checks only `state`; title, price, images and files are compared before activation, not after. |
| P0-5 | Real learning | `learning/commerce_lessons.py` (real sales → `commercial_demand` / `commercial_underperformance` on the lesson bus); `learning/pattern_lessons.py`, `learning/image_lessons.py`, `learning/benchmark_lessons.py`; job `learning.loops` daily (`runtime/learning_ops.py`); orders: `commerce/orders_ingest.py` (`getShopReceipts`, `transactions_r`); visits: `commerce/listing_outcomes.py` (the owner's Stats export is the only source of visits; API views are not visits, WS5 E7) | `tests/test_eng_learn_wiring.py`; `tests/test_eng_learn.py`; **new** `tests/test_eng_p0_gaps.py` section 1 | **CODE-GAP fixed in 5e0e66b.** Receipt orders carried no `provenance`, and `commerce_lessons` reads only `real` rows, so it could never learn from a single real Etsy sale. It also counted a refunded or cancelled order as an order. After the fix: PROD-EVIDENCE-NEEDED (0 real orders can exist while publication is closed), then OWNER-ACTION OA-5 for visits. *Reported*: benchmark lessons applied (MM-L1, MM-L3, HC-L2, MM-L7); real-outcome lessons 0. |
| P0-6 | Railway autonomous | `railway.json` (one service, uvicorn `--workers 1`); `app/main.py:_startup` → `app/runner.py:start` (worker loop, `Scheduler(db).tick()`, heartbeats, and a supervisor that `os._exit`s when the scheduler goes stale so the platform restarts it); `runtime/worker.py:CADENCES` (153) | `tests/test_cert_claude_independence.py::test_production_start_command_runs_kills_and_resumes_without_this_session`; `tests/test_cert_wiring.py` (a named subset); **new** `tests/test_eng_p0_gaps.py::test_4_every_cadence_is_handled_and_permitted` | **TEST-GAP fixed in 3d0fd9c** (all 153 cadences pass today; the test was checked against an injected bad cadence). Then PROD-EVIDENCE-NEEDED. *Reported*: 153 cadences, 0 blocked departments, 2 unexpected dead letters in 24 h. One, `creative.grid_tournament` AttributeError, is root-caused and fixed in 05f5df6 (`visual/hero_candidates.py:87-98`, `tests/test_w4_b2vision.py::test_a_disclosed_hero_drawn_for_an_unreleased_version_does_not_dead_letter_the_grid`); a weekly success after deploy is still needed. The other, `visual.image_production`, belongs to the image lane. |
| P0-7 | Production out of SHADOW: a release-eligible full-suite record, then the owner's phase transition | Record: `../ops/deploy_guard.py record` writes `release/RELEASE_*.json`; `ops/release_record.py` (`verify_build`, `apply_at_import` → `forced_shadow`, `record_incident` → P1 `release.unproven_build`). Transition: `core/phase.py:record_transition` (owner token, one step at a time, cited evidence, live `transition_verdict`, sealed chain) via `POST /api/owner/phase/transition` (`app/phase_api.py`); readback: `ops/production_evidence.py:runtime_phase`, `GET /api/owner/phase`, `/verdict` | `tests/test_rc1_own_release.py` (boot guard accepts a recorded build and rejects tampering; P1 opens and resolves); `tests/test_w4_fm2_lock_boot_guard.py`; `tests/test_audit_build_state_current.py`; `tests/test_w3_k4_launch_verdict.py` (F-300); `tests/test_audit_readback_phase.py`; **new** `tests/test_eng_p0_gaps.py` section 3 | **CODE-GAP fixed in 527a9e0.** `record_transition` recorded a move up on a build the boot guard had forced to SHADOW, so the move could never take effect and only opened a P1 mismatch without saying why. A move up is now refused with the guard's reasons and the exact next step; a move down is never refused. Then PROD-EVIDENCE-NEEDED: `release-record: NONE` (BUILD_STATE), and on this tree `verify_build` returns ok=False. Then OWNER-ACTION OA-1 and OA-2. Not fixed: there is no Command Center button for a move up (the bearer API only), and the readback reports `record_present` as a boolean, not the record file or SHA. |

## 2. Spec 03 acceptance tests that apply to the P0 items

| Gate / test | Applies to | Code path | Test | Status |
|---|---|---|---|---|
| A: a worker restart does not lose durable jobs | P0-6 | `queue/durable.py` (lease reclaim); `runtime/worker.py:_LeaseRenewal` | `tests/test_acceptance_gates.py::test_gate_a_worker_restart_does_not_lose_durable_jobs`; `tests/test_cert_claude_independence.py` (real kill and resume); `tests/test_chaos.py::test_expired_lease_is_reclaimed_and_eventually_dead_letters` | DONE |
| A: duplicate execution cannot duplicate publication, messages or spend | P0-4, P0-6 | idempotency keys → `DuplicateJob`; `publish/draft_intent.py` claim; `Listing.etsy_listing_id` short-circuit; activation `effect_guard` | `tests/test_acceptance_gates.py::test_gate_a_duplicate_execution_cannot_duplicate_publication_or_spend`; `tests/test_draft_creation_durability.py`; `tests/test_chaos.py::test_duplicate_spend_job_cannot_double_charge` | DONE |
| A: database backup and tested restore | P0-6 | `core/backup.py`; `core/continuity.py`; cadence `continuity_proof`; `../ops/db_backup/` | `tests/test_acceptance_gates.py::test_gate_a_backup_and_tested_restore_succeed`; `tests/test_continuity.py` | Code DONE; PROD-EVIDENCE-NEEDED (an off-host copy has not been read here) |
| A: dead-letter queue and retry/backoff | P0-6 | `queue/durable.py` (`fail`, `requeue_dead`) | `tests/test_cert_orchestration.py::test_retries_back_off_exponentially_then_dead_letter`; `tests/test_chaos.py::test_a_dead_letter_can_be_re_driven_after_its_defect_is_fixed` | DONE (the Gate A test file's own check is weaker; the timing is covered elsewhere) |
| A: audit logs identify actor, action and artifact | P0-4, P0-6 | `core/models.py:AuditLog` (append-only) | `tests/test_acceptance_gates.py::test_gate_a_audit_identifies_actor_action_and_artifact` | DONE (weak). TEST-GAP, not fixed: the test only checks rows that already have an artifact. |
| A (Railway): every scheduled cadence can run | P0-6 | `runtime/worker.py:CADENCES`, `handlers`, `agents/registry.authorize` | **new** `tests/test_eng_p0_gaps.py::test_4_every_cadence_is_handled_and_permitted` | TEST-GAP fixed in 3d0fd9c |
| C: an image with a motif or component absent from the CIR is rejected | P0-3 | `visual/` fidelity and product truth | `tests/test_v6_gallery_e2e.py`, `tests/test_eng_coaster_sides.py` | OTHER-LANE |
| C: unsupported size, material or difficulty claims are blocked | P0-3, P0-4 | `gates/estimate_claims.py` (D-OWNER-ESTIMATE-CLAIMS); `seo/truth.py` | `tests/test_estimate_claims.py`; `tests/test_w6_listing_chain_e2e.py` | DONE |
| C: asset provenance is stored | P0-3 | the certificate and audit carry generator, model and prompt hash (D-OWNER-PUBLISH-WITH-RENDERS) | `tests/test_publish_with_renders.py`; `tests/test_owner_gallery.py` | DONE |
| D: price and promotion changes pass policy rules | P0-4 | `gates/policy.py` | `tests/test_acceptance_gates.py` (Gate D) | DONE |
| D: ad budget breach prevented / agent API and token ceilings | P0-5, P0-6 | `finance/spend_policy.py` (CA$100/month ceiling); `gateway/paid_provider_gate.authorize`; per-agent daily ceilings | `tests/test_acceptance_gates.py` (Gate D); `tests/test_owner_directive_approve_all.py` | DONE; caps untouched here |
| D: contribution accounting reconciles to test transactions | P0-5 | `commerce/orders_ingest.py`; `finance/reconcile.py` | `tests/test_rc1_ord2.py`; `tests/test_rc1_order_truth.py`; `tests/test_finance.py` | DONE |
| E: a P0/P1 incident can halt the publication workflow | P0-4 | `gates/incidents.py:publication_halted`; `publish/release_gates.py:staleness`; **new** `release_gates.company_wide_halts` | `tests/test_cert_publish_gates.py::test_a_halting_incident_blocks_store_publish_before_any_upload`; `tests/test_acceptance_gates.py::test_gate_e_a_p1_incident_halts_the_publication_workflow`; **new** `tests/test_cert_publish_gates.py::test_a_company_wide_halting_incident_blocks_store_publish` | **CODE-GAP fixed in 8dbd76a.** An open halting incident bound to no product (for example the boot guard's `release.unproven_build`) was counted by the readback as `global_halting_incident` (audit F-02) but ignored by `for_publish`. Now only `for_publish` reads it; certification, supply and marketing are unchanged (ENG-SUPPLY-LANE). Open question, not changed: a P0/P1 incident halts only when `halts_publication` is set, and severity alone does not halt. For example, the P1 `phase_mismatch:runtime` does not halt. |
| F: one full simulated product completes Market Radar → … → simulated support with no routine human step | P0-2 | `runtime/pipeline.py` chain; `scripts/shadow_rehearsal.py` | `tests/test_acceptance.py`; `tests/test_sale_pipeline_e2e.py`; `tests/test_rehearsal_past_shadow_success.py` | DONE in code; PROD-EVIDENCE-NEEDED |
| Graduation SHADOW → STAGING → LIMITED → PRODUCTION only by passing the gates | P0-7 | `core/phase.py:record_transition` + `launch/readiness.transition_verdict` + boot guard | `tests/test_w3_k4_launch_verdict.py`; **new** `tests/test_eng_p0_gaps.py` section 3 | CODE-GAP fixed in 527a9e0, then OWNER-ACTION OA-2 |

Gate B (pattern safety) is not a P0 item. Its tests are `tests/test_compiler.py`, `tests/test_reverse.py`
and `tests/test_twin.py` (the CLAUDE.md core set); they are not re-mapped here.

## 3. Mandatory owner rulings (D-OWNER-*)

Excluded: the time-boxed deploy authorizations (D-OWNER-DEPLOY-*, AUTODEPLOY-*,
EXTENSION-24H). They authorize deploys and say nothing about what P0 must contain.

| Ruling | Enforcing code (symbol checked in code) | Test | Status |
|---|---|---|---|
| STANDING-INTERNAL | `authority/standing_internal.py` (`covers_job_type`, `classify`); `ops/owner_queue_consolidate.py`; `finance/listing_costs.py:OPENING_CATALOGUE_FEE_BUDGET_CAD` 6.00 | `tests/test_eng_approvals.py` | DONE |
| CORE-FAMILIES | a direction, not one symbol; families are routed by `construction_families`; MadelineMaeCo quota 5 in `intel/purchase_selection.py` | `tests/test_eng_demand_supply.py`; `tests/test_eng_plush.py` | PROD-EVIDENCE-NEEDED (output by family) |
| NINTH-SHOP | `intel/benchmarks.py:ARTLOVE_KEY`; `intel/watchlist.py:MONITORING_FOCUS`; `intel/scan_evidence.py:OWNER_SHOPS`; `../ops/readback.py:RESEARCH_SHOPS` | `tests/test_ninth_shop.py` | DONE |
| POLICY39-OVERRIDE | `gates/platform_policy.py:OWNER_DIRECTED_OVERRIDES` | `tests/test_owner_policy39_override.py` | DONE |
| BENCHBUY | `intel/purchase_selection.py:shopping_list`; `intel/benchmark_refresh.py:refresh_shopping` (no purchase path) | `tests/test_benchbuy.py` | DONE; purchases are the owner's (not P0) |
| FLUX-GALLERY | `publish/eligibility.py` (`GALLERY_ROUTE`, `gallery_exception`); `visual/gallery_budget.py` | `tests/test_vis_gallery_e2e.py`; `tests/test_w4_f852_amend.py` | OTHER-LANE. The record says the owner's own words were not seen, so it is open to owner veto (OA-7). |
| GALLERY-COMPLETE | `visual/shot_plans.py:CAMPAIGN_MIN_FRAMES`; `runtime/etsy_ops.py:certified_frames`; `products/lifecycle.py:derive` | `tests/test_owner_gallery_complete.py` | DONE (code); OTHER-LANE for producing the galleries |
| PDF-STANDARD | `publish/pdf_standard.py`; `publish/premium_standard.py` | `tests/test_pdf_standard.py`; `tests/test_sale_pipeline.py` | DONE. *Reported*: two releases certified with US and UK PDFs. |
| SPEND-ORDER | `publish/sale_pipeline.py` (`try_admit`, `PER_LISTING_IMAGE_CAP_CAD` 6.00) | `tests/test_sale_pipeline.py::test_admission_is_in_value_order_core_first_and_bounded_by_the_ceiling` | DONE |
| SALE-PIPELINE | `publish/sale_pipeline.py` (`ready_for_sale`, `package_ready_for_sale`, `sweep`); `runtime/sale_pipeline_ops.py` | `tests/test_sale_pipeline.py`; `tests/test_sale_pipeline_e2e.py` | DONE (code); PROD-EVIDENCE-NEEDED (0 READY reported) |
| PDF-LOGO | `publish/pdf.py:_cover_logo`; `publish/pdf_standard.py:logo_matches` | `tests/test_pdf_standard.py` | DONE |
| PDF-TEMPLATE | `publish/pdf_template.py` | `tests/test_pdf_template.py` | DONE |
| APPROVE-ALL | `ops/owner_directives.py` (`apply`, `ACTIVATIONS`); expires 30 days after 2026-11-20T13:20Z | `tests/test_owner_directive_approve_all.py` | DONE; lapses 2026-12-20T13:20Z |
| ESTIMATE-CLAIMS | `gates/estimate_claims.py` (`ESTIMATE_NOTE`) | `tests/test_estimate_claims.py` | DONE. The log's note that the template PDF is missing is stale: `spec/07_Brambleloop_Master_Pattern_Template.pdf` now exists. |
| AUTOCODER | `improve/autocoder.py` (`BRAMBLELOOP_AUTOCODER_ENABLED`, default OFF); `improve/autocoder_safety.py` | `tests/test_eng_autocoder.py` | OWNER-ACTION (enable and give it a token); not P0-blocking |
| ETSY-EXERCISE / -2 | `ops/owner_etsy_exercise.py`; `integrations/etsy_exercise.py:recover` | `tests/test_owner_etsy_exercise.py` | EXPIRED (windows closed 2026-11-22T02:20Z and 12:20Z); the record says the shop was "not clean". Superseded for P0 by the real publish path (P0-4). |
| PRIVATE-DRAFT-BEFORE-SAMPLE | `publish/release_gates.py` (`ACTIVATION_ONLY_CODES`, `activation_only_reasons`); `sale_pipeline.publication_blockers` | `tests/test_vis_gallery_e2e.py` | DONE |
| PUBLISH-WITH-RENDERS | `publish/sample_photo.py:publish_with_renders` (needs the `WAIVERS` entry AND the index heading); `app/command_center/approve_everything.py` | `tests/test_publish_with_renders.py`; `tests/test_audit_waiver_grant.py` | DONE. The relayed duplicate entry's "needs its own change" was later done by F-07 (D-OWNER-AUDIT-APPROVALS). |
| NO-SAMPLE | partly superseded by PUBLISH-WITH-RENDERS; "never present a render as a sample photo" is `sample_photo.copy_problems` | `tests/test_owner_no_sample_sizing.py`; `tests/test_publish_with_renders.py` | DONE |
| NO-RENDER-LABELS | `visual/owner_frames.py` (`buyer_text_problems`, `check_listing_copy`); `release_gates._gallery_alt_text` | `tests/test_owner_gallery.py` | DONE. The ruling left factory frames as "main's call"; in code, `_gallery_alt_text` drops the label whenever `publish_with_renders()` is true. |
| COMPETITIVE-BAR | `publish/release_gates.py:competitive_binding` | `tests/test_competitive_bar.py` | DONE |
| AUDIT-APPROVALS | `ops/owner_directives.py` (`WAIVERS`, `AUDIT_APPROVALS_ID`) | `tests/test_audit_waiver_grant.py` | F-07 DONE; F-01 (the SHADOW transition) is OWNER-ACTION OA-2; F-11 (a separate worker service) is approved, but I found no code and `railway.json` runs one service. Not P0-blocking. |
| APPROVE-ALL-3 | `ops/approve_all_directive.py` (until 2026-11-29T06:20Z); `approve_everything.execute_items`; `visual/laura_approval.py` | `tests/test_approve_all_3.py` | DONE; **lapses 2026-11-29T06:20Z** (OA-6). Per-release grants stay with the owner (OA-3). |
| RESEARCH-BAR | `runtime/pipeline.py:PROMOTION_THRESHOLD` 0.45; `ops/research_rescore.py` | `tests/test_catalogue_unblock.py`; `tests/test_w5_a7_supply_stall.py` | DONE |
| NO-SAMPLE-SIZING | no symbol named in the ruling; covered through the families' standard-gauge defaults | `tests/test_owner_no_sample_sizing.py`; `tests/test_eng_families.py` | DONE (by test; the code location is not named) |
| LAURA-MANDATORY (+amended) | `swarm/orchestrate.py:MANDATORY_JOB_TYPES`; `visual/image_production.py:readiness` (`laura_lifestyle_missing`) | `tests/test_no_pause.py`; `tests/test_v6_gallery_e2e.py` | DONE (code); OTHER-LANE |
| NO-PAUSE | `swarm/orchestrate.py` (`is_pipeline_job`, `clear_pipeline_backoffs`) | `tests/test_no_pause.py` | DONE |
| LAURA-ALL-FAMILIES | `visual/shot_plans.py` (`LIFESTYLE_BRIEF`, `DEFAULT_LIFESTYLE_BRIEF`, `plan_for_category`) | `tests/test_vis_gallery_gates.py`; `tests/test_w4_ownerimg.py` | DONE (code); OTHER-LANE |
| LIFESTYLE-GENERATED | `visual/candidate_gates.py` (`lifestyle_reading`, `LIFESTYLE_POLICY_VERSION`); `gates/policy.py:check_ai_disclosure` | `tests/test_owner_rulings_19i32.py`; `tests/test_verify_refs.py` | OTHER-LANE; PROD-EVIDENCE-NEEDED (the hexagon-coaster-set@1.2.1 reverify) |
| PHOTO-BUDGET | `visual/image_production.py` (`PHOTO_BUDGET_FACTOR`, `MAX_SPEND_CAD_PER_GALLERY`); `ops/owner_directives.py:AMENDMENTS` | `tests/test_owner_rulings_19i32.py` | OTHER-LANE; PROD-EVIDENCE-NEEDED (the live directive row amended) |
| LAURA-OUTFIT | `visual/outfits.py` (`reserve`, `check_use`); `visual/styling.py:select` | `tests/test_owner_rulings_19i32.py` | DONE (code); OTHER-LANE |

## 4. Fixes on this branch

| Commit | Gap | Change | Test (failed before, passes after) |
|---|---|---|---|
| 5e0e66b | P0-5 real learning: receipt orders never learned from | `commerce/orders_ingest.py` marks every receipt order `provenance: real`, both new rows and rows recorded before this fix (on re-read). `learning/commerce_lessons.readings` counts through `orders_ingest.standing`: countable = order, voided = refund, unreconciled or held = nothing. `commerce/evidence_provenance.py` doc updated. | `tests/test_eng_p0_gaps.py` section 1 (3 of 4 failed before; the fourth pins the unchanged "no provenance teaches nothing") |
| 8dbd76a | Gate E / P0-4: a company-wide halt did not stop publication | `publish/release_gates.company_wide_halts`, read by `for_publish` only; fails closed when the table is unreadable | `tests/test_cert_publish_gates.py::test_a_company_wide_halting_incident_blocks_store_publish` |
| 527a9e0 | P0-7: an upward transition on a forced-SHADOW build | `core/phase._refuse_on_forced_shadow`, called on upward moves in `record_transition`; downward moves are never refused | `tests/test_eng_p0_gaps.py` section 3 (the refusal test failed before) |
| 3d0fd9c | P0-6 test gap: no check that every cadence can run | test only | `tests/test_eng_p0_gaps.py::test_4_every_cadence_is_handled_and_permitted` (shown to catch an injected bad cadence) |

No gate, cap, budget or allowance was weakened. The two code changes each add a refusal.

## 5. OWNER ACTION REQUIRED

**OA-1. Approve the deploy of a build that has a release-eligible full-suite record.**
- *Exact action:* when main presents a SHA whose `release/RELEASE_*.json` names its tree (a full, clean `REQUIRE_CLEAN=1 bash run_tests.sh` run on that exact tree, recorded with `python3 ../ops/deploy_guard.py record`), answer "yes, deploy". Engineering produces the record; only the deploy approval is yours.
- *Why:* without the record the boot guard forces SHADOW and holds the P1 `release.unproven_build` open. Since 8dbd76a that P1 also blocks publication explicitly.
- *Maximum cost:* CA$0 (the deploy runs within the existing Railway plan).
- *Minutes:* 2.
- *Consequence of waiting:* production stays in SHADOW, so nothing can publish and no real sale or learning can exist.

**OA-2. Record the phase transition out of SHADOW, one step at a time.**
- *Exact action:* after OA-1 is deployed and `GET /api/owner/phase/verdict` reads ready, do two things:
  - call `POST /api/owner/phase/transition` with your operator credential, `{"to": "staging", "reason": "...", "evidence_refs": {"readiness": ..., "rollback": ...}}`;
  - set `BRAMBLELOOP_PHASE=staging` on the Railway service.

  Repeat for `limited_production` once its own verdict is ready. D-OWNER-AUDIT-APPROVALS F-01 keeps this your own act; the system does not record it for you. Since 527a9e0 the call refuses, with the reason, if OA-1 is not live yet.
- *Why:* graduation by gates is a spec 03 requirement, and every publishing phase must carry your credential.
- *Maximum cost:* CA$0.
- *Minutes:* 10 per step.
- *Consequence of waiting:* the same as OA-1.

**OA-3. Sign the per-release Etsy publication grant for each READY listing.**
- *Exact action:* in Command Center, approve publication for the release, with passphrase + TOTP. This is an Ed25519 grant through `core.owner_grant_keys`, valid 24 h. Do it once a listing reads READY, which needs a certified gallery (image lane).
- *Why:* D-OWNER-APPROVE-ALL-3 leaves per-release publication and activation grants to you. A background process cannot sign them.
- *Maximum cost:* the Etsy listing fee, US$0.20 per listing, inside the CA$6 opening-catalogue budget you already approved (D-OWNER-STANDING-INTERNAL).
- *Minutes:* about 2 per listing.
- *Consequence of waiting:* READY listings stay private drafts, and there are no sales.

**OA-4. Re-authorise the Etsy app if `transactions_r` is not granted on production.**
- *Exact action:* re-run Etsy OAuth consent from `GET /api/etsy/oauth/start` on the production service, granting the `transactions_r` scope. BUILD_STATE recorded the scope gate as OPEN in October, which is not re-read here. Check `commerce.orders_ingest.gate` on production first, and act only if it reads closed.
- *Why:* receipt orders are the only real sale signal the learning loop now consumes (5e0e66b).
- *Maximum cost:* CA$0.
- *Minutes:* 3.
- *Consequence of waiting:* no real order reaches learning, cohorts or the books.

**OA-5. Upload the Etsy Stats listing export weekly once listings are live.**
- *Exact action:* in Etsy Shop Manager → Stats, export listing-level stats as CSV and upload it in Command Center (`listing_outcomes.submit_export`). The API exposes views, not visits, and no impressions (WS5 E7).
- *Why:* commerce lessons need visits as the denominator, at least 200 per side. No API source exists for visits.
- *Maximum cost:* CA$0.
- *Minutes:* 5 a week.
- *Consequence of waiting:* commerce learning stays UNMEASURED even after sales start. Pattern, image and benchmark learning are unaffected.

**OA-6. Decide whether D-OWNER-APPROVE-ALL-3 should continue past 2026-11-29T06:20Z.**
- *Exact action:* answer "extend N days" or "let it lapse".
- *Why:* it lapses tomorrow. After that, routine owner cards return to your queue instead of being auto-approved.
- *Maximum cost:* CA$0. Spend caps are unchanged either way.
- *Minutes:* 1.
- *Consequence of waiting:* routine cards start piling up on the Approvals tab again, from tomorrow.

**OA-7. (Image lane, listed for completeness.)**
- *Exact action:* confirm a valid BFL (FLUX) API key on Railway. *Reported* 403 `not_authenticated` on 2026-11-22, and later 503s.
- *Second action:* confirm or veto D-OWNER-FLUX-GALLERY, which was recorded from a relayed brief.
- *Maximum cost:* within the existing CA$40/month FLUX activation.
- *Minutes:* 5.
- *Consequence of waiting:* no certified gallery, so no listing can reach READY.

## 6. Not done here, and why

- **Image, vision and fidelity code** (galleries, Laura identity qualification, outfit rendering): owned by other lanes, per the brief.
- **Post-activation read-back of title, price, images and files**: a real gap in depth. The pre-activation comparison already exists, and adding a post-activation one needs a decision on what a mismatch on a now-public listing should do (deactivate? an incident?). Left for main.
- **The sale-stall incident handler wiring test and the Gate A artifact assertion**: TEST-GAPs that are low-risk and still open.
- **Command Center button for an upward phase move**: tooling for the owner's own act. The bearer API works. Whether a button is wanted is a product decision.
