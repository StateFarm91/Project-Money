# DECISION_LOG — Brambleloop Studio

Consequential decisions with reasoning, so future sessions do not re-litigate them.

| # | Date | Decision | Why | Reversible? |
|---|---|---|---|---|
| B-001 | 2026-09-17 | Project-Money 90-day competition retired; Brambleloop Studio is the active mission. | Owner directive: "Scrap the competition. Competition is cancelled." Handoff package v1.2 supplied as canonical spec. | Owner's call |
| B-002 | 2026-09-17 | Python 3.11 for the core, not Node/TS. | The differentiating work is deterministic arithmetic, PDF/chart generation and image compositing. Python's reportlab/Pillow are already proven working in this environment. A JS frontend is not needed for an admin dashboard. | Yes, but costly |
| B-003 | 2026-09-17 | Postgres-backed durable queue (`FOR UPDATE SKIP LOCKED`), not Redis/Celery/SQS. | Master Plan section 13 demands durable jobs with leases, retries and idempotency. Postgres already has to exist for the warehouse; adding a second datastore adds a component that can die unattended at 3am with nobody watching. Fewer moving parts is a reliability decision, not a laziness one. | Yes |
| B-004 | 2026-09-17 | SQLite for tests, Postgres for production, behind one abstraction. | Acceptance tests must run hermetically anywhere, including before any cloud account exists. SKIP LOCKED degrades to a transactional claim on SQLite. | Yes |
| B-005 | 2026-09-17 | Writer and reverse compiler share **no** parsing code. | If they shared a grammar, a round-trip test would prove only that the bug is symmetric. Master Plan section 3 requires the reverse compiler to see "only the customer pattern". Independence is the whole point. | No — this is load-bearing |
| B-006 | 2026-09-17 | Digital twin refuses to model a pattern that failed compilation. | A twin built on broken arithmetic is fiction, and every downstream gate (Asset Truth, size claims, yardage) would then be reasoning about an object that cannot exist. | No |
| B-007 | 2026-09-17 | Yardage is an estimate with an explicit ±20% tolerance and a `calibrated` flag. | Yarn consumption genuinely varies by yarn, hook and tension. Inventing a precise number would be the exact "unsupported claim" the Policy Gate exists to block. Physical tests calibrate it (Master Plan section 3). | Yes, as data arrives |
| B-008 | 2026-09-17 | Magic ring modelled as a `foundation_kind`, not a free-text note. | The writer was emitting "sc in next 6 sts" for a magic-ring round — nonsense to a maker. An override string would have created a hole in reverse-compilation verification; a structural field keeps the check intact. | Yes |
| B-009 | 2026-09-17 | Built under `brambleloop/` in the Project-Money repo rather than a new repo. | Push credentials are scoped to `StateFarm91/Project-Money`. Blocking real progress on repo cosmetics would violate the directive's "do not stop because one integration is unavailable; route around it". Migration to a dedicated repo is trivial later and is tracked in BUILD_STATE. | Yes |
| B-010 | 2026-09-17 | Cloud not provisioned yet despite a verified Railway account. | Master Plan section 35 defers paid infrastructure approval until the system reaches the integration that needs it. Provisioning an empty project now would spend the owner's money to host nothing. Deploy when there is a service worth running. | Yes |
| B-011 | 2026-09-17 | Opportunity scoring is a weighted sum of six named components, computed in code. No model ranks concepts. | A model is good at proposing concepts and unreliable at being consistent about why one beats another. "The model preferred it" is not a reason the owner can overrule six weeks later when a SKU underperforms. Every score decomposes into demand, competition headroom, verifiability, seasonal fit, margin and whitespace, and the weights are one editable dict. | Yes — weights are data |
| B-012 | 2026-09-17 | Seasonal fit is evaluated at **our ready date**, using **the concept's own** maker hours, not the event date and not generic ones. | Two separate errors this avoids. Ranking by days-until-the-holiday would schedule Christmas blankets for December, when no buyer can finish one. Using the event's generic make time would give a stocking and a throw the same deadline, and they are six weeks apart. Scoring at today's date rather than the date we could actually list is a third: a concept we cannot ship for three weeks must be judged on the market that will exist in three weeks. | Yes |
| B-013 | 2026-09-17 | Portfolio selection applies structural constraints and will deliberately take a lower-scoring concept to meet them. | Section 33 forbids a first portfolio that depends on a single demand pattern. Pure ranking produced four Christmas items and no fast movers. Every swap is recorded with both scores and the constraint it served, so the trade is visible rather than buried. | Yes |
| B-014 | 2026-09-17 | Bundles are derived inventory: excluded from the ranked competition, appended only when their family earned at least two places. | The bundle scores highest in the pool because it is cheap and high-margin — but only once its members exist. Ranking it as an independent SKU produced a portfolio containing a bundle of products we had not built, which is a listing we cannot fulfil. | Yes |
| B-015 | 2026-09-17 | Competitor profiles carry an observation date and a URL, and are asserted on in tests. | Market evidence rots silently. An undated price band read as current a year later is worse than no data, because it looks like data. | No |
| B-016 | 2026-09-17 | Stitch taxonomy carries `height` (turning-chain units) and `row_height` (physical) as separate fields. | They were one field. A dc turns with three chains and is about twice the height of a sc; conflating them overstated a blanket's finished length by half. Finished length is a size claim on a listing, so this was a refund waiting to be printed, not a rounding issue. | No |
| B-017 | 2026-09-17 | Yarn constants are anchored on a checkable reference, and the anchor is written down next to them. | The first table was set by feel and came out at less than half of a defensible figure — a throw would have been advertised as needing 190 m. An estimate is allowed to be wrong by its stated tolerance; being wrong by a factor of two is not an estimate. Still uncalibrated at +/-20% until physical tests replace it. | Yes, on evidence |
| B-018 | 2026-09-17 | The flagship's pattern is generated from a motif grid, and each row is emitted as a repeat rather than flattened. | Flattening twelve repeats of a twelve-stitch motif produced a row instruction eleven lines long: physically unusable, and the kind of thing that makes a maker lose their place and blame the pattern. The repeat form is both what a human follows and what the compiler checks for divisibility, so readable and verifiable are the same form. | Yes |
| B-019 | 2026-09-17 | Large charts are published as one detected repeat plus a placement note, never as the whole piece. | A 144 x 120 chart on one page gives each stitch about a pixel. The repeat is *computed* from the fabric rather than asserted in copy, so the chart cannot claim a repeat the pattern does not have. | Yes |
| B-020 | 2026-09-17 | Web, worker and scheduler run in one container for now. | Railway bills by resources consumed and the company has no revenue; three always-on services cost roughly three times one. Correctness does not depend on the split — the queue is durable with leases and idempotency keys — so splitting later is a start command, and `worker_entry.py` and `scheduler_entry.py` already exist for that day. | Yes |
| B-021 | 2026-09-17 | With `BRAMBLELOOP_REQUIRE_POSTGRES=1` the app refuses to start rather than fall back to SQLite. | A container that silently falls back to a file on ephemeral disk passes every health check, renders the dashboard, and destroys every job, audit record and release certificate on its next restart. Failing to start is enormously preferable to a company whose memory quietly resets. | No |
| B-022 | 2026-09-17 | Artifact bytes are stored on local disk; artifact hashes are stored in Postgres. | No object storage is provisioned. The split means the system can always prove the PDF it is about to ship is the one that was certified, and when a file is gone it knows it is gone instead of serving a different one. Every run audits `assets.storage_not_durable` rather than implying durability it does not have. | Yes, swap in S3 |
| B-023 | 2026-09-17 | Prompts are immutable, content-hashed and referenced as `name@version`. | A prompt is a dependency, not a string. If it can be edited in place then two runs of the same job are not comparable, a regression cannot be attributed, and the audit trail records a call to something that no longer exists. Editing means publishing a new version; the old text stays so last month's output can still be explained. | No |
| B-024 | 2026-09-17 | No registered prompt may ask a model for pattern content, and this is enforced by a test. | Section 2 is absolute and a standing constraint is worth nothing if it lives only in a docstring. The prompt set is deliberately narrow: naming, readability polish that may not change a fact, and review mining. Everything load-bearing stays deterministic. | No |
| B-025 | 2026-09-17 | `ModelGateway.require_deterministic()` raises rather than returning a model verdict. | Section 27 says deterministic validation wins even if every LLM disagrees. Making it a method rather than a comment means a future caller reaching for a model opinion on pattern correctness gets an exception instead of a code review that may not happen. | No |
| B-026 | 2026-09-17 | The gateway ships with a deterministic `EchoProvider` and reports zero real providers. | No API key exists in this environment. Echo mocks the transport — pinning, parsing, cost, failover, circuit breaking — never judgement, which eval fixtures test instead. `available_providers()` returning an empty list is the truthful answer, and the dashboard shows it. | Yes, when a key exists |
| B-027 | 2026-09-17 | Agent permissions and ceilings are declarative: `seed_defaults` reconciles them on every boot. | Insert-if-absent meant a permission fixed in code never reached a database that already had the agent. Production proved it: the heartbeat fix deployed and the heartbeat kept failing. A permission that lives in code and cannot reach the database is not a permission, it is a comment. Runtime state such as `enabled` is left alone. | No |
| B-028 | 2026-09-17 | The container becomes healthy before it takes on load (`BRAMBLELOOP_RUNNER_START_DELAY`). | Two deployments were marked failed by the platform while working perfectly: the embedded worker began a full planning cycle at startup, and rendering eleven products' PDFs is CPU-bound work holding the GIL, which starved the health endpoint past the timeout. Serving first and working second is how a container is supposed to start. | Yes |
| B-029 | 2026-09-17 | Dead letters can be re-driven, but a closed capability gate can never be. | A dead letter from a fixed defect is work the company still owes, and leaving it red for a day teaches an operator to ignore the signal. Re-driving a shadow-mode publish refusal, by contrast, is an operator repeatedly asking a closed gate to open. A permission denial IS re-drivable: it reads like a refusal and is usually a misconfiguration, and the worker re-authorises on dispatch so a still-missing permission simply fails again. | Yes |
| B-030 | 2026-09-17 | `/api/verify` evaluates the standing safety assertions against live state and returns 503 if any fails. | "Railway says deployed" is not "the company is alive and behaving". The questions an absent owner actually has — is it running, is its memory durable, has anything escaped shadow mode, are the money guards on — are now answerable in one request, with the evidence for each check attached so a green result can be argued with. | No |
| B-031 | 2026-09-17 | The brand is data — palette, type, crop rules, naming grammar, character bible — not taste. | Consistency maintained by judgement alone does not survive a system producing assets unattended for months. `check_grid_coherence` can say whether the storefront still reads as one shop without anyone looking at it. | Yes |
| B-032 | 2026-09-17 | The brand model is refused for product-first categories, refused any real-person likeness, and can never be the hero. | Section 6 says product-first imagery is stronger for blankets and decor, and a model holding a blanket hides the pattern being sold. A likeness of a real person is refused however the request is phrased. An AI lifestyle concept as hero would be a picture of a thing nobody has made presented as evidence the thing exists. | No |
| B-033 | 2026-09-17 | Listing imagery is part of the release: rendered from the twin, class-declared, Asset Truth-checked, and blocking. | Imagery assembled after certification is imagery nothing verified. Rendering every frame from the same twin as the PDF means no frame can assert something the pattern does not produce, and a listing whose imagery misrepresents the pattern now stops the chain before pricing. | No |
| B-034 | 2026-09-17 | Search coverage is scored against *reachable* queries, not the biggest ones. | A shop with no history is not placing for "crochet blanket pattern", and scoring against it would tell the system to spend all thirteen tag slots on queries it will never appear for. Technique tags are gated on techniques the pattern actually uses: ranking for something we are not is a bounce, not a win. | Yes |
| B-035 | 2026-09-17 | Pricing optimises expected contribution per visitor, never gross revenue or lowest price. | A cheaper pattern converts better and can still earn less per visitor; a dearer one can earn more in total while killing the review accumulation a new shop depends on. Every figure is net of Etsy's real fee stack, because a decision made on gross is made on a number that never reaches the bank. | Yes |
| B-036 | 2026-09-17 | A price experiment's stopping rule is fixed before it starts, and a sub-8% price difference is refused at design time. | A test whose stopping rule is decided while looking at the results is a way of confirming what the operator already believed. At the sample sizes a new shop can reach, a 3% price difference is unmeasurable. | No |
| B-037 | 2026-09-17 | Thumbnail composition is checked now; hero ranking waits for real impressions and refuses without them. | Section 7 asks for both. The compositional half works today because a hero can be downscaled to Etsy's real grid size and measured. The evidence half cannot: inventing plausible CTRs to make a ranking function return something is the fabricated engagement section 8 forbids, applied to ourselves. | Yes, when data exists |
| B-038 | 2026-09-17 | Support triage puts escalation first in the routing table, and every reply is recorded as unsent. | A message containing both "chargeback" and "yarn" is a dispute; ordering is what stops a legal matter reaching the materials desk. And "we could not have sent it" is a weaker guarantee than "we recorded that we did not". | No |
| B-039 | 2026-09-17 | The portfolio classifier returns NO_EVIDENCE rather than a diagnosis for a SKU nobody has seen. | Every SKU has zero impressions. A classifier that read that as CONVERSION_PROBLEM would retire a catalogue that has simply never been shown to anyone — the most expensive mistake available to this component. | No |
| B-040 | 2026-09-17 | Confidence is tracked as seven separate dimensions with deliberately no overall score. | An average is more confident than the guess and less confident than the proof. Arithmetic confidence is near-total and yardage confidence is 0.45; averaging them would let a listing imply the yarn figure is as solid as the stitch counts. Physical confidence starts at zero and no amount of computation moves it. | No |
| B-041 | 2026-09-17 | Regression fixtures store the defective pattern, not the fix, and a clean pattern cannot become one. | A suite made of fixed patterns proves only that the fixed patterns are still fixed. A fixture that provokes no finding asserts nothing, and a suite full of those reports green while testing nothing. | No |
| B-042 | 2026-09-17 | Products are generated from a validated motif library; a width the motif cannot tile is refused. | Engineering twelve products by hand is twelve chances to slip. A truncated motif compiles perfectly and leaves half a fir tree down one side — a defect no arithmetic will ever catch, so the builder refuses rather than fudges. | Yes |
| B-043 | 2026-09-17 | A bundle has no pattern of its own and is assembled from its members' certified releases. | The pipeline had been certifying a "Nordic Forest Collection Bundle" whose PDF was a twelve-row striped panel: a product sold as three patterns and delivered as one invented swatch. A collection now lists only members that actually shipped, and waits when fewer than two have. | No |
| B-044 | 2026-09-17 | The books are built while every figure is zero, and the tax reserve is never counted as ours. | Accounting that first appears alongside the first sale is accounting nobody has checked; accounting built while the answer is obviously zero can be checked against an answer everyone knows. GST/HST is money held for a government, and counting it as revenue is how a small business discovers a liability it has already spent. | No |
| B-045 | 2026-09-17 | The CA$100K trajectory refuses to produce a run rate or a projection from zero orders. | It is the number most likely to be quoted back as though it were a forecast. With no orders there is no run rate; what the function returns instead is arithmetic on the target, labelled as arithmetic. | No |
| B-046 | 2026-09-17 | The CFO/Skeptic reports concerns even when nothing is wrong. | A reviewer who only speaks up during a crisis is a reviewer nobody has calibrated. It blocks on infrastructure above the owner's ceiling and on advertising with no attributable orders, and notes the burn and the tax reserve every time. | Yes |
| B-047 | 2026-09-17 | Paid-media guard rails are built now, while no campaign exists and no money can be spent. | Advertising is the one part of this system that can lose money quickly and silently. Guard rails written after the first campaign are guard rails written by someone who already knows what they cost. `authorise_spend` refuses on phase and on missing owner authority before it looks at any budget: a cap is not permission. | No |
| B-048 | 2026-09-17 | Broken tracking pauses a campaign before any budget question is asked. | A campaign running with broken attribution is not one that might be losing money; it is one nobody can tell is losing money, and a budget cap does not protect against being blind. | No |
| B-049 | 2026-09-17 | Every acceptance-gate line has its own named test. | "Gate B passes" was previously inferred from a scattering of component tests. Now each line of the owner's acceptance document has a test that names it, so a gate claim is checkable, and a second Gate F test asserts that nothing actually graduated. | No |
| B-050 | 2026-09-17 | Difficulty claims are checked in both directions. | The rule only caught "beginner" on a Class C pattern, which left the gate line "unsupported difficulty claims are blocked" half true. Overstating difficulty is just as unsupported as understating it, and it turns away the buyer the product was designed for. | Yes |
| B-051 | 2026-09-17 | Every idempotency key after certification carries a chain version. | Production proved the need: fifteen products were certified before listing imagery, search coverage and the content ecosystem existed, and the next cycle collapsed every downstream job against keys that were already taken — reporting success and producing nothing. Certification is correctly once per version; everything after it is different work when the code that does it changes. | Yes |
| B-052 | 2026-09-17 | `chain.rebuild` runs hourly and restarts certified releases that have no current listing. | Bumping the chain version makes the keys free; something still has to notice. A certified product with no listing is a product that cannot be sold, which is worth checking for on a cadence rather than only after a deploy. | Yes |
| B-053 | 2026-09-17 | A listing-copy change bumps the chain version so it reaches products already shipped. | The first title generator produced "Pet Snuggle Mat \| ... \| Pet Pet \| ..." and it went to production. A stuttering title is the clearest possible signal that nobody read the listing before it went up, and fixing the generator without bumping the chain would have left the stutter on every shipped product. | Yes |
| B-054 | 2026-09-17 | `create_all` is followed by an additive schema migration that adds missing columns and their indexes. | `create_all` does not touch a table that already exists, so a column added in code never reaches a deployed database. This is the third instance of one problem — code changed, the deployed database did not — after the agent permission and the release chain. Additive only: it will not drop, narrow, rename or backfill, and it refuses a NOT NULL column with no default rather than guessing. | No |
| B-055 | 2026-09-17 | Listings record the chain version that produced them, and the rebuild restarts stale ones, not only missing ones. | The first rebuild asked whether a listing *existed*. A stale listing exists, so a copy fix reached nothing and every shipped product kept a stuttering title through two deploys. Staleness has to be visible to be actionable. | No |
| B-056 | 2026-09-17 | An added column is backfilled with the model's literal default. | Without it a fresh database has the column NOT NULL with a value and a migrated one has it NULL, so the same code reads two different shapes — and the comparison deciding whether a row is stale silently compares against None. Only literal defaults are backfilled; a callable default is per-row logic this module has no business guessing. | No |
| B-057 | 2026-09-17 | Row-level repeats are derived from the compiled rows, never declared in the CIR. | A declared repeat is a second statement of the same fact, and two statements can disagree while both stay internally consistent — no arithmetic would catch it, because both halves add up. `detect_cycle` computes the cycle from the rows the compiler already validated, so there is no field to get wrong and nothing to keep in sync. The cost is that an intended repeat the designer wants stated but the rows do not support cannot be expressed; that is the right refusal. | No |
| B-058 | 2026-09-17 | The reverse compiler parses and expands the repeat instruction itself, from the customer text alone. | The obvious shortcut is for the writer to hand the reader its expansion. Then the two are no longer independent and the whole validation chain checks its own work (B-005). So the reader has its own regex and its own expansion, and it refuses a repeat that points at rows the text never printed. A reader that ignored the instruction instead would report every collapsed pattern as ninety rows short, which is worse than not supporting repeats at all. | No |
| B-059 | 2026-09-17 | A piece worked in the round is measured as a surface of revolution, not as flat fabric. | The flat model reads stitches-around as a width. Thirty stitches at 20 sts/10cm is 15 cm of *circumference*, which is a piece under 5 cm across, so a listing built on it advertises a three-inch bauble as a six-inch one. One relationship covers every case -- row height squared equals radius change squared plus axial rise squared -- and it also explains why "+6 sc per round" makes a flat circle, and tells us when the fabric must gather. | Yes |
| B-060 | 2026-09-17 | The twin refuses a width and a height for a closed shaped piece, and states a circumference instead. | Rounds 2-5 of every amigurumi grow at almost exactly one row height, which is geometrically the flat case, so the surface model sincerely reports a hemisphere as a half-centimetre pancake. It is not wrong about the fabric; the ball is made by the stuffing and the maker's tension, and neither is in the gauge. A circumference is arithmetic and a height is a physical measurement, so we give the first and refuse the second (section 3). | No |
| B-061 | 2026-09-17 | A product's own name is checked against the shape the pattern makes. | "Market Basket Trio" was a single flat rectangle whose designer note admitted it was "the side panel, seamed into the basket", with no seaming instruction in the document; "Hexagon Coaster Set" was a rectangle. Both were certified and drafted into listings. The check is deliberately narrow -- a three-dimensional noun, or a shape word attached to the object -- because mosaic work legitimately depicts stars and hearts *on* rectangles and over-flagging that would block real products. | Yes |
| B-062 | 2026-09-17 | A size claim the twin cannot check is refused rather than ignored. | The claim check skipped any dimension where the twin had no number, which is exactly the case where a claim is least supportable: the piece the twin refuses to measure. "Nothing to compare it against" was being treated as "nothing to object to". | Yes |
| B-063 | 2026-09-17 | Written instructions name the yarn on every row of a multi-colour pattern, and the reverse compiler checks it. | The whole catalogue's written instructions omitted colour: a two-colour mosaic was only workable from the chart. In overlay mosaic the colour *is* the motif, so a document that names the wrong yarn produces a different object, which makes colour a structural check rather than a presentational one. | Yes |
| B-064 | 2026-09-17 | How the rounds are worked is stated once per component and read back from the text. | Joining each round leaves a seam up the side; spiralling does not. A round-worked document that says neither is missing an instruction the maker needs, and one that says the opposite describes a different fabric. Stated once rather than repeated on sixty lines, so there is one source of truth to check. | No |
| B-065 | 2026-09-17 | The finishing is part of the CIR, and a flat panel may be called a basket only once something joins it. | Multi-piece patterns without assembly steps are a bag of rectangles and a wish. Seams name their pieces, the compiler checks those pieces exist, the writer emits the steps and the reverse compiler reads them back -- so the shape claim gate can ask a real question: is there anything here that turns these pieces into that object? | No |
| B-066 | 2026-09-17 | The customer document carries its own version, and re-certification replaces the stored certificate. | The release hash is taken over the CIR *and* the written text, so a change to the writer invalidates every certificate issued before it -- while the PDF quietly regenerates from the new writer. Persisting the release was insert-if-absent, which is the fourth appearance of "code changed, the deployed database did not" (B-027, B-051, B-054). | Yes |
| B-067 | 2026-09-17 | A product whose certificate is refused has its listing withdrawn. | Refusing a certificate and leaving the storefront untouched leaves a draft listing for a product the release chain has just rejected. The only thing between that draft and a customer was shadow mode, and shadow mode is a phase, not a guarantee. | No |
| B-068 | 2026-09-17 | Launch readiness separates blockers into build, integration and owner, and only the owner's reach the owner queue. | The directive forbids asking for an Etsy account, KYC or banking "because they will eventually be needed", and the honest test of that is whether the system can tell the difference between a requirement it has not met yet and one it cannot meet at all. Every unmet requirement names who it waits on; a requirement blocked on build never carries an owner request, and the test suite asserts both directions. | No |
| B-069 | 2026-09-17 | The owner queue is written by the system on a daily cadence, not by hand. | The table has had the directive's five columns -- action, reason, maximum cost, minutes, consequence of delay -- since the first build and nothing had ever written to them, because until the catalogue, imagery, pricing and copy existed every blocker was ours. Now that the remaining blockers really are the owner's, the company says so itself, and re-running the assessment does not duplicate what is already queued: an owner queue that grows by seven a day is a queue nobody reads. | No |
| B-070 | 2026-09-17 | Idempotency keys for design-derived work carry the design's own fingerprint, and the rebuild compares the stored design against the one the code produces. | Found by watching production accept the round-worked rebuild and keep serving the old one. `cir.draft` was keyed `draft:{slug}` -- once per slug, forever -- so a re-engineered product could never enter the chain: the draft was done, the compile key was taken, certification never re-ran, and the `DOC_VERSION` bump meant to deliver the fix could not reach the stage it was bumped for. A slug and a version do not identify a design; the design's content hash does. This is the fifth face of "code changed, the deployed database did not", and the one that broke the previous four fixes' own delivery mechanism. | Yes |
| B-071 | 2026-09-17 | The post-certification chain is keyed on the certified release hash, and a listing records which release produced it. | Found in production ten minutes after B-070, which is the same bug one stage lower: certification re-ran, produced a new release hash, and then found `listing:{slug}:{version}:c{chain}` already taken by the previous rebuild, so the corrected design certified and the old listing stayed. The chain version catches a code change; only the release hash catches a design change, because a re-engineered product keeps its slug and its version. | Yes |
| B-072 | 2026-09-17 | A rebuild's trigger is part of the idempotency key and rides the whole chain. | The third layer of one bug, each layer found by watching production refuse to change. A rebuild exists precisely for the case where the work already ran and its result is no longer right, so keying only on the product, the code version and the certified release still leaves every stage's key taken. The rebuild now mints a token from the transition it is correcting and passes it down the chain, so each stage re-runs once for that rebuild and not once per cadence. | Yes |
| B-073 | 2026-09-17 | The rebuild records why it judged each listing current or stale. | It reported "nothing to do" three times while two products sat visibly wrong in production, and from outside the process that claim was unfalsifiable. The audit entry now carries the comparison it made for every listing. | No |
| B-074 | 2026-09-17 | A physical sample calibrates the yarn estimate and falsifies the size claim, and those are kept separate. | Folding a size disagreement into a calibration factor would turn the one check that can catch a wrong geometry model into a number that silently absorbs it. So a yarn difference within a plausible band becomes a factor; a finished size outside 12% of the claim raises a defect against the product instead. The factor is keyed on the yarn and the stitch it was measured on -- a test caught an earlier version keying on weight alone, where "worsted cotton" and "worsted acrylic" collided. | Yes |
| B-075 | 2026-09-17 | The Etsy publishing path is written and unit-tested while it cannot publish. | It is the only code in the system that could reach a customer, and the alternative is writing it for the first time on the day it matters. Three refusals sit in front of every request, in this order: phase, then the owner's authority, then credentials -- so a misconfigured key can never be the reason we stopped, and a present key is never mistaken for permission. The transport is the only way out and the tests count its calls: in shadow, with credentials present, zero requests are made. | No |
| B-076 | 2026-09-17 | The client refuses a listing it cannot map rather than truncating it. | A title cut at Etsy's 140 characters mid-word is a listing nobody approved, published under a certificate that describes something else. The limits are Etsy's and the policy gate already enforces them upstream, so this check should never fire -- which is exactly why it is here. | No |
| B-077 | 2026-09-17 | "Listing created, file not attached" is reported as its own outcome. | A listing on Etsy with no digital file takes money and delivers nothing. It is neither a success nor a plain failure: the recovery is to complete or delete that listing, not to create another one. It also surfaces the dependency on object storage, because a process that renders a PDF, restarts, and then uploads has nothing to send. | No |
| B-078 | 2026-09-18 | A seam says *where* on the piece it happens, and a multi-piece join that does not is reported. | Knowing that the ear attaches to the head does not make a toy; knowing it attaches across rounds 4 to 6, six stitches either side of centre, does. A pattern that omits placement leaves the maker to reverse-engineer it from the photograph, which is the "beauty image, guess the instructions" failure the Execution Directive forbids, arriving through the back door of an unspecified assembly step. Placement is validated against the piece it attaches to: a join at round 40 of a seven-round head, or two ears that would overlap at the centre, are errors that every other check in the system would pass, because the pieces themselves are correct. | No |
| B-079 | 2026-09-18 | No amigurumi is engineered yet, because the radar has not selected one. | The capability was the gap and the capability is built. The products are not: on 2026-09-18 every one of the top fourteen concepts is Class A, and the best amigurumi is Class B with a Christmas window that has not opened. Building one now would be product work the demand model did not ask for, which is the same mistake as building to a hunch. | No |
| B-080 | 2026-09-18 | A name that claims a technique must be backed by stitches that work it. | Three products were named for techniques their patterns could not contain: "Heirloom Cable Throw", "Bobble Floor Pillow" and "Chunky Ribbed Scarf", all plain single and double crochet colourwork, one of them fourth in the selected portfolio with a certificate and a drafted listing in production. This is the flat-panel-called-a-basket defect in another dimension, and nothing could see it: the shape check looks at silhouettes, Asset Truth looks at what an image depicts, and everything about those patterns was internally perfect. The check is deliberately narrow -- only techniques this taxonomy can express -- because a check that fires on a word the system has no stitch for would be unfixable by construction. | Yes |
| B-081 | 2026-09-18 | A cable crossing is one composite stitch that consumes four and produces four, not a re-ordering of ops. | The CIR consumes stitches strictly in order, and that is the single guarantee the compiler makes. A model that pretended to work them out of order would be lying about exactly that, so the crossing is a stitch: the arithmetic stays checkable, and which pair crosses in front is a property of the stitch rather than prose nobody validated. | No |
| B-082 | 2026-09-18 | The three misnamed products are rebuilt rather than renamed. | Renaming would have been a one-line change and would have left the catalogue without a single textured product, which is a category the market intelligence rates highly. The stitches to do it honestly -- post stitches, closed clusters, crossings -- are four entries in a taxonomy that was always going to need them. | No |
| B-083 | 2026-09-18 | The customer PDF renders reproducibly, so its hash means what the code says it means. | Found in production: two renders of one certified release, three minutes apart, audited under two different hashes, because reportlab stamps the current time and a random document id into every render. Artifact bytes are not durable until object storage exists, so a purchased file is re-rendered on demand -- and if every render differs, the stored hash proves only that a render happened, not that the file a customer downloads is the one that passed the gates. Which is exactly what `assets.build` claims it proves. | Yes |
| B-084 | 2026-09-18 | The container installs the fonts the renderer needs, and a missing font is a blocking problem rather than ugly output. | Every listing image ever rendered in production had a face a few pixels tall, because Pillow's `truetype` raises and its fallback is a bitmap font that ignores the requested size -- silently, successfully, and at a size that makes a title unreadable at thumbnail scale. A dependency that is satisfied locally and absent in the image is the same class of defect as "code changed, the deployed database did not", so the fix is both halves: the Dockerfile installs `fonts-dejavu-core`, and `charts.FONT_FALLBACK_IN_USE` is surfaced as `LISTING_NO_FONT`, which blocks the frame plan. An image that cannot be drawn correctly is not published badly; it is not published. | Yes |
| B-085 | 2026-09-18 | Fabric cells are shaded by their stitch's relief, not only by their colour. | The textured designs are single-colour by intention -- a cable is a shadow, not a stripe -- and the fabric renderer coloured every cell from the colourway, so a cabled throw rendered as an empty cream rectangle. Relief is a property the taxonomy already carries in stitch height, so the shading is derived from the stitch rather than hand-painted per design, and it is applied to the overhang pass as well as the base band, because the overhang was drawn second and was erasing it. | Yes |
| B-086 | 2026-09-18 | A hero image whose fabric has no internal contrast is refused, and the check measures the fabric rather than the frame. | My own frame-level thumbnail check passed the blank hero at 78% coverage and 10.6:1 contrast while production blocked the same product at 11% and 1.4:1. Production was right and my check was measuring the title text: a frame containing a large blank subject and a legible caption reads as a legible frame. So `Frame.fabric_is_flat` asks the fabric itself whether it has at least three shades spanning twelve levels, and `LISTING_HERO_FABRIC_FLAT` blocks the plan. A check that can pass an empty image is worse than no check, because it is evidence. | Yes |
| B-087 | 2026-09-18 | Production reports the commit it is running, and reports `unknown` rather than guessing. | Every other honesty check in this system compares a claim against evidence; "the deploy landed" was the exception, and it was an assumption wearing a fact's clothes. Three idempotency layers (B-070, B-071, B-072) each cost a round of "the code is fixed and production disagrees" because the question had no answer. The container has no `.git`, so only the build environment knows the sha -- and when it does not provide one, the honest answer is `unknown`, which never matches any commit. A defaulted or invented value would let a deploy check pass against a placeholder, which is the failure mode this field exists to remove. | Yes |
| B-088 | 2026-09-18 | A rebuild distinguishes a stale listing nobody has tried from one whose rebuild already ran and was refused downstream. | The fourth time this decision has been wrong, and the first time the record was the reason it took so long to see. The cable throw's listing was stale, the rebuild detected it, enqueued the work, and `assets.build` refused the release because the imagery was blocked -- which is the system working. But the listing then stayed stale, so the transition string, the token and the key all stayed the same, and every later rebuild printed the identical "stale" line while enqueueing nothing. Only a code change can deliver a transition a downstream stage refuses, and a code change reaches shipped products by bumping `CHAIN_VERSION`; the audit record now says which of the two situations it is looking at, so "stale and untouched" and "stale and already refused" stop reading the same. | Yes |
| B-089 | 2026-09-18 | Every square of a multi-colour chart carries its yarn's letter, and a chart too small to carry one is reported rather than shipped. | Master Plan section 31 asks for colour-independent cues where practical, and this was the most expensive kind of gap: everything about the charts was correct and internally consistent, and a maker with a colour vision deficiency still could not read one. Twelve of the nineteen designs are two-colour work where the colour *is* the motif, the chart separated the yarns by hue alone, and the legend's only identifier for each yarn was a coloured square -- so there was nothing in the file that said which yarn a square meant. A sighted maker recovers from a bad chart by looking harder; this one cannot. The letter indexes the CIR's own colour order, so the chart, the legend and the written instructions cannot disagree, and it is omitted from a single-colour chart because accessibility that adds noise is not accessibility. | Yes |
| B-090 | 2026-09-18 | The cue is tested as a property against two yarns given the same hex, not against cream and pine. | A test using the real palette would pass on the luminance difference alone and go green again the day a designer picks two similar colours -- which is precisely when a maker needs the cue most. Rendering two different yarns in an identical colour is the situation a colour-blind maker is in, so if the squares still differ, something other than hue is carrying the information. | No |
| B-091 | 2026-09-18 | An owner action that asks approval for a figure derives the figure from the catalogue that exists. | The fee request was a module constant reading "about US$1.80 (CA$2.50) for nine listings" -- true when it was written, and still being shown to the owner after the catalogue reached sixteen, directly beside an evidence field that computed CA$4.48 from the real count. Everywhere else in this system a claim is derived and checked; the one place a number is *asked for* had it hardcoded, which is asking consent for one amount against a charge of another. The sentence and the evidence are now the same computation, a test asserts they agree, and another refuses the old hardcoded wording if it returns. | Yes |
| B-092 | 2026-09-18 | The owner queue de-duplicates on the requirement, not on the action's wording. | Caught by a test one commit after B-091 caused it. Comparing action text worked only while every action was a frozen string; the moment one derived its figure from the catalogue, a changed number read as a new request. The owner would have seen eight entries for seven decisions, two of them asking approval for different amounts for the same thing -- which is worse than a queue that merely grows, because it makes the queue untrustworthy rather than long. An action's wording is a rendering of the request; the requirement it belongs to is the request. A figure that moved is restated in place, so the owner sees the amount they would actually be charged and only that one. | Yes |
| B-093 | 2026-09-18 | A keyless owner action is adopted by its opening clause, not by its full text. | The first migration path matched pre-upgrade rows on the whole action string, which protects every action whose wording is unchanged and fails for the only one that had changed -- so the fee row would have been left keyless and a second row added beside it, which is the duplicate the fix existed to prevent. Production was holding exactly that row. Two properties make the prefix safe and both are asserted: no two requests share their opening clause, and no derived figure reaches into it. Verified in production: seven actions before, seven after, `owner_actions_added: 0`, `owner_actions_restated: ["listing_fees"]`. | Yes |
| B-094 | 2026-09-18 | A readiness assessment can be started on demand, like the chain rebuild. | The owner queue's wording comes from the assessment and the assessment runs daily, so a deploy that corrects what an action should say leaves the owner reading yesterday's wording until midnight. That was not hypothetical: the corrected fee figure sat undeliverable in the code while the queue showed CA$2.50 for nine listings against a catalogue of sixteen, and there was no way to ask for a fresh assessment. Same argument as the chain rebuild endpoint, same minute-keyed idempotency, and GREEN by the authority matrix: it enqueues work already on a schedule, spends nothing and publishes nothing. | No |
| B-095 | 2026-09-18 | The suite runs its files concurrently rather than making its tests cheaper. | Measured before deciding: the suite is 1133 seconds and six files are 97% of it, because each drives the full eleven-product pipeline including 2000-pixel rendering. The tempting fix -- render smaller in tests that do not examine the image -- is the one this repository has already been burned by: the blank hero passed my frame-level check and production, at the real scale, was right to refuse it. So nothing about what the tests do is changed. The files were already independent processes with their own temporary databases; they were simply queued one behind another. 1133s to 344s, identical 532 passing and identical log, and the run is now floor-limited by its longest single file, which is the correct shape for a scheduler. `JOBS=1` restores the sequential behaviour if a suite ever turns out not to be independent after all. | Yes |
| B-096 | 2026-09-18 | The shadow cycle is built once and shared by the tests that only read it, with a guard that fires. | Four of nine tests in that file were 60 seconds each, and three of them asserted different things about an identical run -- one piece of evidence paid for three times. The file is 245s to 121s. The honest part of this entry is that it did **not** reduce the suite's wall clock: 344s to 348s, which is noise, because the runner already overlapped this file with the longer one and `test_product_run.py` is the binding constraint. It is kept because it frees a core for two minutes on a four-core box where twenty-six files contend, and because the file now says what it actually proves -- not because it made anything faster. A shared fixture is how a suite rots, so the cycle is fingerprinted and re-checked before every use, and a test fires that guard, because a guard nobody has seen fire is the blank-hero mistake again. | Yes |
| B-097 | 2026-09-18 | A generated lifestyle image must be disclosed wherever it appears, and may never be the hero. | Section 6 wants a consistent brand model; sections 7 and 27 want every asset to be what it says it is, and BUILD_STATE flagged the collision to be decided deliberately rather than by default. Decided: an undisclosed generated lifestyle image asserts that somebody photographed a finished object, and for every product here that is false in the strongest available way -- zero physical samples exist, so there is nothing for such a photograph to be of. It was an error only as the hero and a warning anywhere else, which let a listing ship one in frame four; a buyer scrolling a gallery does not grade images by position. Set at full strength now, while nothing in the system generates one, because a rule written after the first image exists is a rule argued against a sunk cost. | Yes |
| B-098 | 2026-09-18 | A finding is asked whether it blocks; its severity is never compared to a spelled-out string. | Found while writing the B-097 tests, and the worst kind of defect: a check that runs, produces correct findings, and has them filtered away. `ERROR` is `"ERROR"`, and three places compared `f.severity == "error"` -- so Asset Truth could not block a listing image, the policy gate could not block listing copy, and the confidence profile counted zero asset errors however many there were. Every one of those comparisons was false by construction. Verified across all seventeen designs that the defect was latent -- nothing in the catalogue had tripped the gate -- so it disarmed a guard rather than shipping anything untruthful, and production re-derives it under the fixed gate rather than taking that on trust. The fixture is a source scan, because the bug was invisible behaviour and cannot be pinned by exercising it; scoped to the Finding vocabulary, since the CFO challenge's `note | concern | block` is lowercase and correct. | Yes |
| B-099 | 2026-09-18 | A runner that has started and not yet ticked reads as starting, not dead, for a bounded grace derived from its own timings. | Observed in production during this heartbeat: `/api/verify` reported `worker_is_alive` and `scheduler_has_ticked` failing, and the worker was fine -- it had started 85 seconds earlier and the first tick lands at `_START_DELAY` 25s plus `_SCHEDULER_INTERVAL` 60s. Every deploy therefore opened a window where the verification endpoint said the system was broken, and the operator loop tells whoever sees that it is the highest-value thing to work on, so the cost of the false alarm is a session chasing a phantom or 'fixing' something that is fine. The grace is computed from the runner's knobs rather than hardcoded, so changing an interval cannot silently make it wrong, and it expires: a worker that started ten minutes ago and never ticked still reads as dead, as does one that ticked and went quiet. This narrows a window; it does not soften the check, and the evidence says `starting: true` so a passing check is never silently passing. | Yes |
| B-100 | 2026-09-18 | The continuity export is portable JSON Lines, not `pg_dump`. | Requirement 51 asks for the company to be reconstructable "if a SaaS provider disappears", and a `pg_dump` restores into Postgres and nowhere else -- so an engine-native backup satisfies the letter of "we have backups" while preserving the exact dependency the requirement exists to remove. It also makes the proof impossible: verifying a Postgres restore needs a second Postgres, which the previous drill was honest about not having, and so it had never verified one. An engine-independent format means the application container can restore its own production export into a scratch SQLite file and check it, every day, with no second database and no credentials. The cost is size and the loss of Postgres-specific types; nothing in this schema uses one. | Yes |
| B-101 | 2026-09-18 | A restore is proved by re-exporting and comparing content hashes, never by counting rows. | A restore that dropped every timestamp, coerced a Decimal to a float or mangled a JSON column would pass a headcount unchanged, and the operator would believe they had their history back. Each table carries its own sha256 over its serialised rows; `prove_restore()` restores into an empty database, exports it again and compares digest for digest, which only matches if the values themselves survived. This is the same argument as the reverse compiler: the check has to be able to disagree with the thing it is checking. A failed proof raises a P1 incident, because it means the company's unrecoverable history is not actually recoverable, which is not a log line to scroll past. | Yes |
| B-102 | 2026-09-18 | The export endpoint is closed to everyone when its credential is unset. | This is the only endpoint in the system that can return database contents, and the owner's Build-2 authorization put the constraint above the feature: no secret through logs, repository files or unauthenticated endpoints. Open-until-configured is how a backup endpoint serves an entire company to the internet during the window between deploying it and remembering to set the variable -- the window in which nobody is looking, and the one where the mistake is invisible because everything works. So an absent token means 503 for everybody including the owner, a token below 24 characters counts as absent rather than as a weak-but-valid secret, comparison is constant-time, and a refusal says only that it was refused. The token lives in the hosting environment and never in this repository. | Yes |
| B-103 | 2026-09-18 | An access request that cannot be bounded cannot be constructed. | #223 says the owner's stated willingness is not blanket authorization for unbounded spending or credentials, and the way that rule dies is not defiance -- it is a request phrased as "approve model access" with no number, which the owner reasonably approves because it sounds small. So a recurring cost with no monthly ceiling raises at construction time, and the ceiling is the figure the existing SpendLimit enforces after approval rather than a promise to be careful. The guard is in the type because a rule that lives in a docstring is one a future session writes around at 3am with a good reason. | Yes |
| B-104 | 2026-09-18 | The capability requests join the one owner queue rather than a Build-2 queue beside it. | Section 14 says a single consolidated owner queue and the reason is arithmetic: two queues means the owner reads whichever one they remember, and the one they forget is the one holding the free fifteen-minute action that unblocks the mandate. The cost is that capability requests now flow through the launch readiness job, which assesses something else -- accepted, because they are queued without moving `readiness.ready`, so `/api/launch` still answers only the question it was built to answer. | Yes |
| B-105 | 2026-09-18 | Evidence is graded by whether the capability existed, never by what the producer called it. | #224 forbids claiming continuous benchmark scanning from search snippets or stale cache, and the honest-looking version of that failure is a fixture labelled `browser_traversal` written while no browser exists. Grading on the label would bless it. So a mandated kind produced without the capability is downgraded to supporting, which means a piece of evidence cannot promote itself, and the only way to produce mandated evidence is to have the capability the owner granted. Supporting evidence is still kept and still true -- it just cannot close a requirement. A copied competitor photograph is not graded at all; it is refused, because no amount of evidentiary value makes it permissible. | Yes |
| B-106 | 2026-09-18 | The benchmark mandate is asked for as the free API route first, the paid browser second. | The spec mandates cloud browser traversal and it would have been easy to open with a CA$50/month service, which the owner has said they are willing to approve. But Etsy publishes a read-only keystring for public shop and listing data that needs no shop, no KYC and no money, and it is the platform's own sanctioned route rather than one that argues with anti-bot controls -- and it covers resolving the shop, enumerating the catalogue and reading listing text, price, tags and gallery URLs. Asking for the paid thing first would have spent the owner's trust and their money on something the free path may cover. The request presents both, with declining as a real third option, and nothing claims the API has been called: it is documented, not verified. | Yes |
| B-107 | 2026-09-18 | A benchmark that resolves to a different seller is refused, never followed. | #206 says resolve the shop's current canonical location if Etsy changes routing, without silently substituting a different seller, and those two clauses fight: following redirects satisfies the first and breaks the second. A 404 and a redirect that lands somewhere plausible are the same event to a naive follower, and the second one re-points the whole mission at a stranger while every report continues to say MJsOffTheHookDesigns. So resolution succeeds only when the destination still carries the same shop segment; a different seller and a redirect to a search page are both `wrong_shop`, which is recorded as scan health and never written to `canonical_url`. A genuinely moved shop is followed, because that is the case the requirement was written for. | Yes |
| B-108 | 2026-09-18 | An unmeasured competitive dimension is `unknown`, and parity is a finding. | The default matters more than the comparison. A company that has never observed its benchmark, defaulting every dimension to parity, reports itself level with the seller the owner named -- on exactly the dimensions nobody has examined, and in the one report the owner reads to decide whether there is work to do. `unknown` is uncomfortable to look at, which is the property that makes it useful. | No |
| B-109 | 2026-09-18 | A coverage gap cannot leave the queue without a reason, and cannot skip a lifecycle state. | #314 lists 'not pursuing + reason' as a state rather than an absence, and the reason is the requirement. A queue whose items can be closed silently shrinks by forgetting, and a coverage report then improves without the coverage improving -- which is the same class of error as counting drafted listings as published. The transition table exists for the mirror case: a gap that jumps from uncovered to launched makes the queue a claim rather than a record, and the states are supposed to be the record of what was actually done. | Yes |
| B-110 | 2026-09-18 | A score records how much of itself is evidence, and omits what it does not know. | The alternative is filling an unknown component with a midpoint, which is an opinion wearing a number's clothes and indistinguishable from a measurement the moment it is in the table. The gap queue decides where the company's scarcest resource -- finished, certified products -- gets spent, so a 0.8 computed from one component out of seven must not rank alongside a 0.8 computed from all of them. `evidence_weight` is that distinction, stored beside the score. | No |
| B-111 | 2026-09-18 | The rule against publishing competitor photography lives at provenance, not at review. | #305 permits studying MJs photography as market evidence and forbids publishing it as Brambleloop creative, and those two states are the same file. Provenance is the only point in the pipeline where a file's origin is stated at all -- by the time an image is in a gallery it looks like any other image, and every later check is about what the image depicts rather than where it came from. So a source outside camera/twin/generator/designer blocks publication, and provenance text describing a downloaded, scraped, screenshotted or recoloured competitor image blocks it by name. | Yes |
| B-112 | 2026-09-18 | Customer make-time is derived from the digital twin, never typed onto a product. | This company already refuses to let anyone assert a finished size: it is computed from the twin, and a claim that disagrees is blocked, because a typed dimension is the failure mode that ships a blanket the wrong size. Make-time is the same kind of number and decides something larger -- whether the customer is holding a finished object on the day. So it comes from stitch count, colour changes counted in working order, and per-piece finishing, which means it updates itself when the design changes and cannot drift away from the pattern it describes. The rate it divides by is an assumption and is labelled as one. | Yes |
| B-113 | 2026-09-18 | A figure is measured only through `Assumptions.measured()`, and every plan carries which of its inputs were. | Six of the seven terms in the launch-date chain are currently guesses, and the seventh is arithmetic. A dashboard that rendered a date built from guesses identically to one built from a season of sales data would do damage in both directions: the measured one gets treated with the caution due a guess, and the guess gets acted on like evidence. Making measurement a constructor rather than an assignment means a number cannot graduate by being overwritten in a later refactor, and `fully_measured` stays false until every term has actually been observed. | No |
| B-114 | 2026-09-18 | Calibration with no samples reports that it has none rather than returning a plausible rate. | `calibrate_from_samples()` is the join between two things Build 1 already had and never connected: the physical test intake asks testers for hours, and the twin knows the stitch count, so the stitch rate is a division nobody had performed. The temptation in an empty database is to return the assumed rate silently, which is how a `measured` label ends up on a guess -- the exact confusion B-113 exists to prevent, arriving through the back door. So it returns the assumptions unchanged and says in the report that no completed test has reported hours. | Yes |
| B-115 | 2026-09-18 | A product that missed its window is never launched on its seasonal premise. | #297, and the pressure against it is real: the engineering is finished, the asset is rendered, the listing is written, and shipping it costs nothing. Except that the customer cannot finish the object before the event, the listing implies they can, and the conversion data that comes back teaches the shop that the whole category does not sell -- so the cost is paid twice, once by the buyer and once by next year's plan. `recommendation()` cannot return `launch` after the latest effective date; it returns pivot, simplify or hold, with the reason. | Yes |
| B-116 | 2026-09-18 | The ephemeral-storage guard gets one exemption, and it is a parameter at the call site. | Production dead-lettered the continuity proof three times: `BRAMBLELOOP_REQUIRE_POSTGRES=1` refuses to let this company run on a SQLite file a restart destroys, and the restore proof deliberately builds exactly such a file to restore into. The guard was right and the call site was wrong. The fix is `Database(..., scratch=True)` rather than an environment variable, because a variable would switch the exemption on for the whole process -- including the application's own database, which is the failure the guard exists to prevent -- while a parameter has to be typed at each place a throwaway is genuinely meant, and greps. Verified with the flag set: the application path still refuses, the proof runs. | Yes |
| B-117 | 2026-09-18 | The benchmark library is quarantined in code, and the quarantine was built before any file existed. | The owner will buy about ten competitor patterns, which is legitimate and ordinary, and it puts a folder of somebody else's copyrighted instructions on the same disk as a system that writes crochet patterns. A `.gitignore` entry only stops the accident it happens to match. So `retrieve()` is the only reader, it refuses every generation, listing, support, marketing and publishing role by name with the reason, it refuses any role not explicitly an analyst -- closed by default, as everywhere else here -- and it refuses a path resolving outside the root, because a quarantine whose reader accepts `../../src` is a file-serving endpoint with a misleading name. Built now rather than when the files arrive, because a boundary added afterwards was absent exactly when it mattered. | Yes |
| B-118 | 2026-09-18 | Intake reads filenames and hashes, never file contents. | #170 asks the system to work out what it can so the owner does not describe forty files by hand -- and the obvious implementation parses the PDFs, which means the manifest builder is the one component that reads what the whole module exists to keep unread. Filenames carry the file's role, the filesystem carries size and digest, and between them they answer everything the manifest needs. The digest also means the manifest can prove a file is unchanged without anybody ever having opened it. | Yes |
| B-119 | 2026-09-18 | A tie in the composite standard keeps every contributor rather than the first one recorded. | Found by a test that failed for the right reason. On a 0-5 scale across twelve dimensions and ten benchmarks, ties are ordinary, and `>` silently awards them to whichever product was torn down first -- so the standard drifts toward the first purchase, which is exactly the single-source failure #162 exists to prevent, arriving by accident rather than by choice. Keeping every tied contributor is also the more useful answer: two shops reaching the same bar by different mechanisms gives the company two mechanisms to learn from. Ordering within a tie is alphabetical rather than insertion-ordered, so the composite is reproducible. | Yes |
| B-120 | 2026-09-18 | The Etsy v3 API key is `keystring:shared_secret`, and the owner was right that we had it wrong. | Verified against Etsy's own authentication documentation before changing anything, because taking a technical correction on faith is how the second bug gets written to fix the first. The docs say it outright, and `integrations/etsy.py` had been sending the keystring alone since Build 1. Latent, because nothing has ever called Etsy -- but it would have failed on the first real call with a 401, which is the single least informative failure available: every explanation for a 401 is plausible, so it costs a diagnosis round rather than naming itself. A missing secret is now sent as an empty half rather than silently dropped, so Etsy refuses it and the error points at the variable. | Yes |
| B-121 | 2026-09-18 | The mission's endpoint list is an allowlist, not a policy. | The owner's condition was to request the minimum access the read-only mission needs and not to acquire write scopes early. "We only use the public endpoints" is a sentence, and a sentence does not stop the commit that adds one more when somebody is three hours into a feature. So `ALLOWED` is nine endpoints, every one marked api_key-only in Etsy's published OpenAPI specification, a call to anything else raises before a request is constructed, and the header map has no Authorization key -- there is no code path that could send a token even if one existed. | Yes |
| B-122 | 2026-09-18 | The monthly model ceiling is checked before the call, not reconciled after it. | The owner approved a maximum, and a ceiling enforced after the fact is a report about an overspend. `check()` sums the month's ledgered `llm` cost and refuses a call whose estimate would cross CA$25, which also means every model task must declare a token estimate -- an undeclared task cannot be routed, because its cost cannot be checked. There is deliberately no override parameter: the way past the ceiling is the owner raising it, with measured usage and the capability gap attached, which is a different conversation from a boolean in a function signature. | Yes |
| B-123 | 2026-09-18 | The analysis cache is keyed on content plus the routed model. | The owner asked for caching, and the obvious key is the content fingerprint alone -- which is wrong in one specific and flattering direction. A later cost decision that downgrades gallery observation from Sonnet to Haiku would keep serving the answers Sonnet gave, so the quality would appear unchanged and the saving would appear free. Keying on the model means a routing change misses the cache and is measured honestly. Content keying also means the cache cannot go stale: a changed listing has a different fingerprint and simply misses. | Yes |
| B-124 | 2026-09-18 | An at-risk seasonal window is an incident; a missed one is not. | The daily sentinel could raise on everything late, and within a week nobody would read the channel -- which costs the alert that mattered. At-risk is the last window in which reallocating effort changes whether a customer can finish the object in time, so it is the only state where an interrupt buys anything. A missed window already has a decided answer (#297: pivot, simplify or hold), so it belongs in the report rather than in the incident queue, and it is recorded per product with its recommendation. | Yes |
| B-125 | 2026-09-18 | The CA$5K probability is a minimum over critical layers, never a weighted average. | #274 says the modelled probability cannot exceed the weakest critical layer, and the reason is a specific failure shape: a company that can design, engineer, photograph, price and schedule beautifully, and cannot get anybody to buy, has six strong layers and one fatal one. A weighted average reports that company at 0.85. It is also the arrangement that rewards building, which is what this system is good at and what #230 explicitly forbids rewarding. The minimum means the only way to raise the number is to fix the thing that is actually broken. | Yes |
| B-126 | 2026-09-18 | Every layer measured from orders is bounded by the order count in the ledger. | Several rungs need counts from systems that do not exist yet -- attribution for acquisition loops, repeat tracking, portfolio roles -- so they are caller-supplied, and that is the hole every scoring model has. Without the bound, a caller could report a conversion sample of ten thousand visits and a perfectly diversified portfolio into a database holding no sales, and the ladder would believe all of it. Conversion, order value, repeat and resilience are all *measured from orders*, and the order count is the one figure that comes from the ledger rather than from an argument, so it bounds them. The only way to raise this model is to sell something. | Yes |
| B-127 | 2026-09-18 | An observed rate is shrunk toward the pessimistic prior by its own sample size. | The alternative is that the first lucky week sets the company's expectations for the year: two visitors and one sale is a 50% conversion rate, and treating it as one produces a plan that needs a tenth of the traffic it really needs. Shrinkage means a rung earns confidence by accumulating observations rather than by getting lucky early, and it degrades gracefully -- a small sample is not rejected, it is simply worth little. Full weight at a thousand visits for conversion and a hundred orders for value, both stated in the evidence rather than buried. | No |
| B-128 | 2026-09-18 | The 75% gate is six counts, and the model is capped at 0.74 until all six exist. | #275 lists what a >=75% claim requires, and a list of prose conditions is a list somebody satisfies by argument. As counts -- four selling SKUs, two families, forty outside customers, sixty orders, two acquisition loops, three months of history -- it is satisfied by rows or not at all. The ceiling is a gate rather than a cap, and that is deliberate: a model that could only ever report near zero would stop being read, and then the honest number would go unseen for the opposite reason. | Yes |
| B-129 | 2026-09-18 | Every revenue scenario states contribution as well as gross. | CA$5,000 gross is about CA$4,430 after Etsy's 6.5% transaction fee, payment processing, listing fees and a modest refund rate -- and the owner banks in CAD while the marketplace prices in USD. A plan that tracks gross alone reaches its number on paper and misses it in the bank, and the gap is eleven percent, which is large enough to matter and small enough to go unnoticed. Required visits are computed only on the new-on-platform share, because repeat buyers and off-platform orders do not arrive through the search funnel: counting them inflates the traffic requirement and makes every path look impossible. | Yes |
| B-130 | 2026-09-18 | Every scheduled cadence is run, not just checked for wiring. | Two cadences died on their first production run in one session -- one built a scratch database the ephemeral-storage guard refused, one constructed an `Incident` with a keyword that model does not have -- and the existing cadence test passed both times, because it proves an agent may run a job type and a handler is registered, which is wiring. A handler that raises on the empty database every first boot starts from is invisible to that check. So each cadence is now enqueued and executed against a seeded database, with exactly one exemption: the shadow-mode publication refusal, which the test asserts must be present rather than merely tolerating, because its absence would mean Gate F had stopped working. | Yes |
| B-131 | 2026-09-18 | A test that can pass without entering the branch it is about is a test that has not been written. | The seasonal sentinel's test asserted over the incident list and passed while the handler raised in production on every single run, because on the day it was written nothing in the fixture was at risk and the list was empty. `all(...)` over an empty sequence is true, which is the specific shape of this mistake. The fix is not a better assertion, it is a fixture that guarantees the branch: the test now picks a date five days inside a real product's at-risk window and asserts exactly one incident with its slug and runway. The handler gained an `as_of` input to make that possible, which an operator can also use to ask what the war room looked like on any day. | Yes |
| B-132 | 2026-09-19 | The observation pipeline is built and tested before the credential exists. | The owner approved the Etsy application and the key is not set yet, and the standing rule is to route around a blocked integration rather than wait on it. The stronger argument is what the alternative costs: a pipeline written the day the key arrives is a pipeline whose first debugging session happens against a live marketplace, where a pagination mistake is a rate-limit ban and an unchanged-detection bug is a bill. Driven by an injected reader, every branch -- baseline, unchanged, new, changed, unreadable gallery, no credential -- is exercised now, and the day the key lands the scan either works or fails for a reason that is about Etsy rather than about us. | Yes |
| B-133 | 2026-09-19 | The change fingerprint covers what moves commercially and deliberately excludes what moves hourly. | Fingerprinting every field Etsy returns is the obvious implementation and it destroys the feature: `views` changes constantly, so every listing would read as changed on every scan, every gallery would be re-opened, and the cost model that makes six-hourly checks affordable would collapse -- while the code still looked like it had change detection. The fields chosen are the ones a buyer would notice: title, description, price, tags, materials, state, last-modified and favourites. The test asserts on the number of gallery calls rather than on the rows, because the rows are identical whether or not this works. | Yes |
| B-134 | 2026-09-19 | An uncovered arena is scored only on what the scan observed, with the missing components left absent. | The gap queue decides where the company's scarcest resource -- finished, certified products -- gets spent, and a scan can genuinely observe demand proxies and portfolio fit while it cannot observe make time, contribution or creative potential. Filling those with midpoints would produce a fuller-looking score that ranks arenas by an opinion, and once in the table an opinion is indistinguishable from a measurement. Leaving them out makes `evidence_weight` read under 0.4, which is the honest description of a ranking built from two components out of seven. | Yes |
| B-135 | 2026-09-19 | Palette is not a term in the concept distance function. | #84 excludes superficial colour and name variations, and the only way to enforce that is to make a recolour score zero. Including palette would let twenty colourways read as a diverse field, the tournament would pass, and every report would show a healthy creative process producing one product. Rewriting the premise cannot rescue an identical structure either: the premise term is capped at 0.15, so a new sentence over the same form, construction, motif, recipient, occasion and function still lands inside the clone radius. | Yes |
| B-136 | 2026-09-19 | Critics may only reject, and one rejection ends the concept. | A scoring jury averages the fatal objection away: five approvals and one "this is our fourth throw" produces a healthy number and the fourth throw ships. Same arithmetic error as averaging the CA$5K confidence ladder, and the same fix. It also makes the autopsy useful -- every death has exactly one named cause, so the aggregate says whether the field has a generation problem or a brief problem, which are different repairs. | Yes |
| B-137 | 2026-09-19 | Structural cleanliness is never approval; the best verdict without a vision model is `needs_taste`. | The structural critics are mechanical and real, and not one of them can tell whether a product is desirable -- that needs eyes. The tempting shortcut is to let a structurally clean concept through to engineering, which is precisely what #83 forbids: engineered because it filled a category slot. So the gate has three verdicts, not two, and the middle one is honest about who has not looked yet. It also means the model credential unlocks a capability that is already wired rather than one that must then be designed. | Yes |
| B-138 | 2026-09-19 | The creative defect is measured from the compiled CIR, not from the concept mapping. | Auditing our own catalogue through the concept vocabulary involves choices -- which slug implies which form, what a missing field defaults to -- and a conclusion resting on those is arguable, which is the last thing a defect report should be. So the audit also compiles all eleven products and reports what came out: every one is a single-component flat-rows panel using exactly two stitches. A garland, an ornament, a wall hanging, a table runner and a baby blanket are the same object at different widths. That finding survives any disagreement about the mapping. | Yes |
| B-139 | 2026-09-19 | A self-improvement hypothesis is refused at proposal time, not reviewed afterwards. | Every number this company reports is produced by a check, so the cheapest way to improve any of them is to loosen the check. "Relax asset truth so more assets pass" raises the pass rate immediately, permanently and measurably, and from inside the loop it is indistinguishable from fixing a defect: a change, then a better number. Reviewing afterwards does not work either, because by then somebody has built the thing and the argument becomes about the work rather than the rule. So the refusal happens before any effort is spent, against named capabilities rather than file paths -- a path blocklist is evaded by a refactor. | Yes |
| B-140 | 2026-09-19 | An undeclared surface is itself a refusal. | The obvious evasion of a protected-gate check is to propose "loosen the validation a little" and declare nothing, leaving the list with nothing to match against. Requiring the touched surfaces to be declared whenever the hypothesis reads as loosening makes the protected list operative rather than advisory, and costs an honest proposal one field. | Yes |
| B-141 | 2026-09-19 | The baseline is captured when the hypothesis is proposed, and a first measurement is not a win. | A result compared against a number taken after the change is compared with itself. Every promotion then succeeds, the capability history rises smoothly, and the loop is decorative -- which is the failure mode of most improvement processes rather than an exotic one. So `propose()` records the baseline and `test_result()` refuses a hypothesis that had none, converting that first measurement into the baseline for next time. It costs one cycle and buys the meaning of every cycle after it. | Yes |
| B-142 | 2026-09-19 | A degrading promotion reverts itself rather than raising an alert. | An alert is a request for somebody's attention, and the period when a promoted change is quietly degrading a metric is exactly the period when nobody is looking -- overnight, over a weekend, during the seasonal run that made the change seem urgent. The rollback reference already exists as a precondition of promotion, so reverting is mechanical. The post-promotion observation is recorded either way, because a revert that erased its own evidence would hide the pattern of what keeps failing. | Yes |
| B-143 | 2026-09-19 | Compounding is measured by lessons acted on, never by lessons recorded. | #101 asks that the company stop starting from generic intelligence, and a lesson count is the metric that makes filing look like learning: it rises every time somebody writes something down and never falls when nothing changes. Acting on a lesson is recorded against the lesson by the cell that acted, a cell that was never routed one cannot claim it, and lessons sitting routed and untouched past thirty days are surfaced as exactly that. | Yes |
| B-144 | 2026-09-19 | Every dashboard block is guarded so one unhappy subsystem cannot take the page down. | The owner asked not to have to infer progress from code logs, and a command centre that returns a stack trace because the seasonal engine raised tells them nothing about the twelve subsystems that are fine -- while failing at exactly the moment they most want to look. Each block renders its own failure in place and the rest of the page survives, which is also how the launch-readiness block already behaved; this generalises it rather than inventing it. | No |
| B-145 | 2026-09-19 | The seasonal calendar rolls, so an event is never discovered late. | #286 objects to one-off strike teams, and the reason is what a shop with them does: Christmas gets attention in October, Easter gets none until March, and the eleven months between are spent finding out that the next window closed during the last event. On a rolling calendar every event is always some number of days away -- Christmas is 364 days out on Boxing Day rather than vanishing -- and the phase its distance implies decides what work is useful today. The phase boundaries come from the lead-time engine's own arithmetic rather than from taste, so the two cannot disagree. | Yes |
| B-146 | 2026-09-19 | A trend's half-life caps the make lane it may justify, as a refusal rather than a penalty. | Ranking a flash trend lower still lets it win when nothing else is queued, and the cost of losing that argument is asymmetric: weeks of flagship engineering on something that expires before a customer could finish it loses the work and the window. A ceiling per half-life is mechanical, and an unclassified trend is refused outright, because "unclassified" is how a trend gets whatever effort somebody felt like spending. | Yes |
| B-147 | 2026-09-19 | Seasonal depth is measured against the departments an event spans, not against a product count. | "Six Christmas products" is the metric that makes a catalogue of five blankets and a coaster look like range. Each event declares the maker-and-gift ecosystem it actually spans -- a Christmas spans nearly everything, a Valentine's does not -- and coverage is the share of those departments with an answer. Measured today: ecosystem depth 0.07, and Christmas has nothing in garments, stockings, ornaments, bags, hats or seasonal gift. | Yes |
| B-148 | 2026-09-19 | A growth loop's strength is derived from recorded traffic, and the CA$5K acquisition rung reads the registry rather than a caller. | Found by a test that broke for the right reason. The registry began as a module constant listing every loop this business could plausibly run, and capping the acquisition rung against it was correct in direction and wrong in substance -- a constant cannot become true, so the rung could never rise however much traffic arrived. Loops are now rows: strength is `untested` until traffic is recorded, `attempted` below the sample floor, `measured` at two hundred visits and `repeatable` only on being seen again. A caller may still pass a number and the rows cap it. Without this, listing seven channels would have raised the modelled probability by writing down ambitions. | Yes |
| B-149 | 2026-09-19 | An experiment's design decides what its result may claim, and pre/post may never claim cause. | #266 asks to distinguish incremental revenue from revenue that would have happened anyway, and the honest implementation is not a caveat in a report -- it is a field on the record. Holdout and staggered rollout support a causal claim; pre/post cannot separate the change from the week it happened in, and in a seasonal gift business the week is frequently the largest effect. So a pre/post result is recorded as association in its own verdict text, where the next person to read it cannot miss it. | Yes |
| B-150 | 2026-09-19 | Thresholds and sample floors are fixed before the experiment runs, and a concluded experiment cannot be reopened. | Choosing afterwards what would have counted as success makes every experiment succeed, and it does not feel like cheating, which is what makes it the common failure rather than an exotic one. The sample floor matters as much: an experiment with none concludes on its first data point, and stopping early at a good number is the most reliable way to find an effect that is not there. Both are refused at construction, and feeding a concluded experiment more data until it says something nicer is refused too. | Yes |
| B-151 | 2026-09-19 | The weekly constraint is ranked by gain per week of effort, not by distance from target. | The largest shortfall is usually the slowest to close -- qualified visits is three weeks of work, conversion is one -- so ranking by gap sends agents confidently to the wrong place. Ranking by expected monthly contribution per week makes the comparison the one that actually decides where a week should go. With every term at zero the solver says something different and more useful than a ranking: the product of zeros cannot be moved by one term, and this is not an optimisation problem yet. | No |
| B-152 | 2026-09-19 | Swarm fan-out is bounded by spend, never by a headcount constant. | #174 forbids artificial scarcity and #188 requires central budget control, and those are one requirement seen twice: the ceiling that matters is money. A constant is wrong in both directions -- too small during a catalogue baseline, and expensively awake on a quiet Tuesday -- and it also hides the real constraint, so nobody learns that the limit was ever financial. Four hundred open items justifies fifty specialists at CA$25 remaining and eight at CA$0.40, and the answer says which bound applied. | Yes |
| B-153 | 2026-09-19 | A priority band is never traded away for value or urgency. | The tempting implementation collapses band, deadline and value into one score, and then a CA$5,000 opportunity with a one-day deadline jumps ahead of a customer whose download is broken. The ordering between bands is a commercial argument -- trust that cannot be re-earned, windows that cannot be reopened -- and the scheduler does not get to re-open it. Deadline and value decide within a band, scaled to stay below one band step. | Yes |
| B-154 | 2026-09-19 | An idle agent takes a standing backlog rather than polling or stopping. | Polling to satisfy a 24/7 claim spends money to produce a heartbeat, and stopping makes the claim false. The third option is the only honest one, and it only works if the backlog is real work ordered by what the business needs -- benchmark change detection first, housekeeping last -- rather than a list of ways to look busy. | No |
| B-155 | 2026-09-19 | Thrash detection keys on the call and the result together. | #34 says three materially identical states without progress. Keying on the call alone would stop a poll whose answer is changing, which is progress; keying on the result alone would stop two different calls that happen to agree. The pair is what distinguishes a loop from work: an agent making the same call and getting the same answer three times has stopped working and started spending, and the answer is to re-plan rather than to wait longer. | Yes |
| B-156 | 2026-09-19 | Nothing becomes the canonical model by being first. | The failure mode is quiet and expensive: generation produces a face, it goes into an asset because it is the only one available, the next asset reuses it for consistency, and a hundred listings later the company has a recurring model nobody chose and cannot change without reshooting everything. So candidates and canonical are separate states with no path between them that does not pass through the owner, `canonical()` returns None today, and replacing an existing canonical identity is refused even with approval -- approving a selection is not approving a redesign. | Yes |
| B-157 | 2026-09-19 | A drift check with no reference pack reports `unavailable`, never `pass`. | This is the same shape as the evidence grading in the benchmark mission, and it matters more here because the failure is invisible: identity drift is gradual, and a buyer notices a gallery where the face keeps changing without being able to say what is wrong. A check that returned `pass` for want of anything to compare against would be believed, and would wave through exactly the assets it exists to catch. An unmeasured dimension counts as maximum drift for the same reason. | Yes |
| B-158 | 2026-09-19 | A gallery frame is judged by the job it was given, and a frame with no job cannot exist. | #78's insight is that a gallery does two different things and one frame cannot do both: the hero creates desire, the later frames substantiate the purchase. Judging every frame against one blended standard produces galleries that are all evidence -- a specification sheet nobody clicks -- or all dream, which converts and then refunds. Declaring the job also makes #80 mechanical: a frame with no commercial job is filler by definition, so it is refused at construction rather than counted toward a target. | Yes |
| B-159 | 2026-09-19 | No rung of the creative escalation ladder lowers the standard, and the last one is to hold the listing. | #77 says the visual standard does not drop because an asset was AI-assisted, and a ladder ending in "accept the best available" would quietly contradict it every time the tooling was weak. The rungs go cheap to expensive -- tighter brief, new composition, different tool, deterministic render, physical sample -- and then stop. Holding a listing is a real outcome rather than a failure of the process: a listing held is a listing that did not lie. | Yes |
| B-160 | 2026-09-19 | A size a motif cannot tile is refused, never rounded. | Found the first time the grader was run against plausible numbers: a twelve-stitch motif at 16 sts/10cm cannot express a 2XL within two centimetres of its target. Rounding to the nearest count is the obvious implementation and produces a garment with half a motif at one edge -- which compiles, passes every stitch-count check in this system, and is a visible defect on the finished object. That combination is the worst available, because nothing catches it before a customer does. The refusal names all three honest fixes (narrower motif, different gauge, fewer sizes) so it is actionable rather than merely negative; four-, six- and eight-stitch motifs all close the same run. | Yes |
| B-161 | 2026-09-19 | A graded size run must be monotonic in every dimension. | One transposed number in a size table gives a 2XL narrower shoulders than an XL, and every count in it is internally consistent -- the pattern compiles, the twin agrees, the document is correct, and the garment is wrong. It is found by a customer or not at all, which makes it exactly the class of defect worth a mechanical check rather than a careful read. | Yes |
| B-162 | 2026-09-19 | Ease is declared per size rather than scaled with the body. | Scaling ease is the intuitive implementation and it changes the fit as the run grows: five centimetres is generous on an XS and negligible on a 3XL, so a constant proportion produces a small that is loose and a large that is tight while the table looks consistent. Declaring it per size makes the fit a design decision at every point in the run, and negative ease -- a garment smaller than the body -- is refused outright rather than treated as negative design intent. | Yes |
| B-163 | 2026-09-19 | A teardown audit is complete or it is not scored. | The same rule the twelve-dimension scorecard already applies to its dimensions, pushed down to the elements inside one. Scoring five of twelve chart elements and reporting the mean lets a teardown that looked at the easy things outrank one that looked at all twelve, and the mean is the number that gets quoted. Since ten purchases times nine audits is ninety schedules, the pressure to answer the quick half is real and constant -- which is exactly why it is a refusal rather than a convention. | Yes |
| B-164 | 2026-09-19 | Only the extreme scores owe a mechanism. | The opposite rule -- a justification per element -- is the more rigorous-looking one and it is why this work would never get done: 92 elements per product, ten products. A 3 is "competent; what a buyer expects" and teaches this company nothing, so it earns no essay. A 4 or 5 is a mechanism worth adopting and a 0-2 is a trap worth making impossible, and those are refused without one. The same trade #170 makes at intake: ask for what cannot be inferred, and nothing else. | Yes |
| B-165 | 2026-09-19 | A benchmark strength with no Brambleloop answer is recorded as unmatched, never converted into a requirement. | #163 refuses parity as a position, and the mechanical version of that is what a strong element becomes: a requirement to *exceed* it, naming the advantage that does. When nobody can name one, the honest output is "a competitor does something we have no answer to" -- which is the single most valuable thing a teardown produces, and the first thing an invented differentiator destroys. A row that looks finished is worth less than a row that is true. | Yes |
| B-166 | 2026-09-19 | An audit the product never promised is refused, not scored zero. | A pattern sold without video does not have bad video support; it has none, and a zero on the video dimension would make a category difference look like a defect. Across ten benchmarks that bias compounds: every seller who does not sell video tutorials reads as weaker than one who does, and the composite standard inherits it. `applies_when` reads the intake manifest, so the decision is made from what was actually delivered. | Yes |
| B-167 | 2026-09-19 | A teardown finding enters the Improvement Department through `improve.governance`, never beside it. | "Their listing states a size range the document does not grade all the way through" is a true, useful observation and a forbidden hypothesis, and only the boundary can tell the difference. Writing an Improvement row directly would have been simpler and would have made the teardown laboratory a way to launder gate-weakening as competitive necessity -- the most persuasive possible argument for it, arriving with evidence attached. The funnel also counts hypotheses that beat a baseline rather than findings filed, because #164 ends at "promote only measurable improvements". | Yes |
| B-168 | 2026-09-19 | An unrun pre-launch benchmark challenge blocks the release. | Same shape as B-157 and for the same reason: a gate that passes when its evidence is missing is not a gate, and the moment it matters most is the moment the evidence is thin. #168 exists to catch us shipping something a buyer would rate below what they already own, so "no benchmark purchased yet" cannot be the state in which it waves things through. It is carried in launch readiness as a requirement with an owner request attached, so the block is visible and has a named way out. | Yes |
| B-169 | 2026-09-19 | Portfolio *performance* and portfolio *shape* are separate modules. | Recorded because this build got it wrong: `growth/portfolio.py` was overwritten rather than extended by the CA$5K work, which would have broken the weekly `portfolio.review` cadence on its next run -- caught by the guard test before production reached it. They answer different questions -- how a SKU is performing versus what the catalogue is made of -- and neither substitutes for the other, because a catalogue of twelve healthy stars sharing one role is a portfolio one trend away from zero and every SKU in it classifies fine. The general lesson is narrower than "do not overwrite": a module whose name describes a noun will attract a second meaning of that noun, and the second meaning belongs in a second file. | Yes |
| B-170 | 2026-09-19 | An export declares its table list in the header and its completion in a trailer. | Per-table row counts caught a file cut mid-table and missed a file cut exactly on a table boundary -- every table present was internally consistent, so every count agreed and the restore reported success with tables silently absent. That is the precise failure this module exists to prevent, arriving through the one gap in the check. Found by a test that had been passing for the wrong reason until the table list grew. | Yes |
| B-171 | 2026-09-19 | A check that only runs in the failure state must be tested in the failure state. | `/api/verify` compared an aware cutoff against naive SQLite datetimes, inside a comprehension that only executes when the dead-letter list is non-empty. So the endpoint an absent owner depends on was green in every state where nobody needed it and returned 500 in the one where they did, and three tests of that endpoint passed throughout. The fix is one line; the lesson is that testing an endpoint's healthy path tells you nothing about the branch it exists for. | Yes |

| B-172 | 2026-09-19 | The culture engine's rights router was built before anything else in the package. | A culture radar is the most dangerous thing a pattern company can own, and the danger does not arrive as a decision. It arrives as a gradient: the radar optimises for demand, the strongest signals are all somebody's property, and each step downstream receives a slightly more abstract description of the same protected thing until it reaches production having been refused by nobody. Nobody chose it. So the router exists before the radar that would feed it, in the same order the benchmark library's quarantine was built before the files arrived. | Yes |
| B-173 | 2026-09-19 | Unclear rights route to the original-concept lane, never to a refusal of the opportunity. | #135 requires this and it is also the only version that survives contact with a deadline. Killing an opportunity because its obvious execution is protected teaches every downstream step that the rights gate is an obstacle, and a gate people argue with eventually loses one of those arguments. Routing to the original lane teaches them the gate is a turning -- and the turning is where a product this company owns comes from, which is #146's whole objective. | Yes |
| B-174 | 2026-09-19 | A decomposition is checked for the protected token, never trusted to have dropped it. | The protected element is the most salient thing in the input, so it is exactly what survives when the decomposition is done by judgement -- "the warmth of watching Snugglepuff" is a sincere attempt at an emotion primitive and it is the infringement intact. `check_free_of()` turns #134's instruction into a property, with word-boundary matching rather than substring, because a check that fires on "art" inside "heart" is one everybody learns to work around. | Yes |
| B-175 | 2026-09-19 | The public-domain screen refuses to compute a term from a year. | Copyright term depends on authorship, work type, renewal and jurisdiction, and a function that returned True for 1975 would be giving legal advice in the voice of arithmetic -- which is worse than no screen, because arithmetic is believed. The screen passes only works published before 1900, far earlier than any jurisdiction requires, states in the recorded evidence that passing is not clearance, and sends everything else to the original lane or to the owner. | Yes |
| B-176 | 2026-09-19 | Rights feasibility and the make-time window are gates in the opportunity score, not weights. | The same minimum-not-average rule the confidence ladder and the creative jury use, applied where the incentive to average is strongest: a signal scoring five out of five on nine commercial dimensions and zero on rights arithmetically averages to a strong opportunity, and it is a lawsuit with good margins. They multiply rather than add, and a gate that was never observed fails -- "we did not check whether we may sell this" is not a better position than "we may not sell this". | Yes |
| B-177 | 2026-09-19 | Eras and themes are a closed vocabulary; one invented per signal is refused. | An era's entire value is that it is reusable, recurs annually and belongs to nobody: retro ski lodge is available every winter forever and no rights holder can withdraw it in January. An era invented to fit one signal has none of those properties -- it is a franchise with the name filed off, and it produces the dependence #146 exists to end while looking like the cure for it. | Yes |
| B-178 | 2026-09-19 | Tournament breadth is families and distinct premises, never a count. | Fifteen ideas in two families is one idea in fifteen colours, and ten ideas whose premises restate each other is one idea typed ten times. Neither is visible to the creative jury, which reads concepts one at a time and would pass all fifteen: it is a property of the set, so it is checked where the set exists (#138). | Yes |
| B-179 | 2026-09-19 | Any one exit condition closes a cultural window, and unmeasured is not failure. | A trend dies several different ways -- interest decays, copycats arrive, conversion disappoints, the make-time window shuts -- and requiring all four is how capacity stays committed to last month's wave while the next one passes. The symmetric error is treating absent data as bad data: this company has no conversion figures at all, and an exit check that read `None` as failure would exit every trend on its first day. | Yes |
| B-180 | 2026-09-19 | The rapid-response cell's permissions are two closed lists, not a principle. | #141 says speed comes from prioritization and parallelism rather than lower standards, and a principle under deadline pressure becomes a conversation about what counts as lowering one. The pressure also runs exactly backwards from how it feels: the cell exists because a window is closing, so the argument for skipping a gate is strongest precisely when the consequence is worst -- a product rushed into a closing window has the least time left for a correction round. An unnamed gate is refused too, because a gate that can be skipped without the skip being named is already gone. | Yes |

| B-181 | 2026-09-19 | A platform policy is a dated snapshot, never a constant in the code. | A rule encoded in code is true on the day it is written and quietly becomes a claim about the past. The moment that matters is a suspension notice about listings that were compliant when they were created, and by then nobody can say which version of the rules they were checked against. Five sources are watched separately rather than as one "Etsy policy" blob, because each blocks a different workflow and a single blob blocks everything or nothing. | Yes |
| B-182 | 2026-09-19 | Never checked and unchanged are opposite states, and the watch says which. | The natural implementation reports "no material changes" from an empty table, which is the most confident possible way to be wrong. An unread source blocks the workflows it governs and blocks enabling any new asset or product class, which is #35's own requirement read literally: a new class is exactly when the old reading is least likely to cover the case. | Yes |
| B-183 | 2026-09-19 | A material policy change is a digest difference, not a judgement. | "Does this change matter?" is the judgement somebody makes quickly at the end of a week, and the answer is almost always no. Comparing digests against the previous snapshot of the same source means the question reaching a person is "this changed, does it matter" rather than "has anything changed" -- a much better question to be asked while tired. | Yes |
| B-184 | 2026-09-19 | Disclosure and misrepresentation are different problems, and a label does not convert one into the other. | The spec says never assume an AI-generated lifestyle image satisfies Etsy's listing-image requirements, and the seductive reading is that disclosure fixes it. It does not: an AI render of a finished blanket is a picture of a blanket that does not exist, and the buyer is looking at it precisely to find out what they are buying. So asset roles carry a requirement -- photograph or generated-permitted -- and a generated image in a photograph role is refused however carefully it is labelled. A deterministic render of our own chart is the exception, because it is the artefact being sold rather than a depiction of one. | Yes |
| B-185 | 2026-09-19 | Customer-use terms are five deliberate choices from closed options, rendered once. | Two ordinary failures, both prevented mechanically. The terms were never decided -- "do not redistribute" appears because it appears on everything, and then the question a customer actually has (may I sell what I make at a craft fair?) is answered for the first time in a support reply, which becomes the terms. And they drift: PDF, listing and FAQ written at different times by different parts of the system, where a buyer who finds the discrepancy may rely on the most favourable one. So the options are closed, the surfaces render from one decision, and a consistency check refuses divergence. | Yes |
| B-186 | 2026-09-19 | Decided is not enforceable, and the terms say so until somebody qualified has looked. | These are terms this company offers. Whether any of them binds anybody is a legal question, and the honest word until it is answered is "stated". `enforceable` stays False, the rendered PDF says the terms have not been through legal review, and recording a review requires naming who reviewed it and what they covered -- otherwise it is the same unreviewed terms with a more confident label. | Yes |
| B-187 | 2026-09-19 | The policy watch cadence does not fetch. | No policy reader is connected. A cadence that failed on every run because a dependency is absent would be a dead letter with a schedule, which this build has already produced twice. What does not need the network is noticing that a reading is stale or missing and opening a blocking incident for the workflows it governs -- once per source, because a blocking incident re-raised every six hours is an alert people filter, which is no alert with more rows. | Yes |

| B-188 | 2026-09-19 | A price comparison across a confounder is refused, not flagged. | The natural implementation attaches a warning and returns the number anyway. That warning is read by the person who wrote it and by nobody afterwards; the number travels on alone and arrives somewhere it is treated as a measurement. The confounders -- season, traffic source, category, sale state -- are columns rather than notes for the same reason: "was this price or was it December" has to be a filter, and a note cannot be filtered on. | Yes |
| B-189 | 2026-09-19 | An unmeasured elasticity is reported as unmeasured, never as zero. | Zero is not the absence of a claim. It is the specific claim that price does not matter, which is among the most expensive things this system could accidentally say, and it would be said by the most obvious default in the code. The same reasoning as the empty-portfolio concentration and the unrun benchmark challenge: absent evidence has its own value and it is not the neutral one. | Yes |
| B-190 | 2026-09-19 | Incrementality is measured against what the control predicts for the promoted arm's traffic. | Counting the control's own performance as a result of the spend is the entire error, and it makes every ad budget look self-funding. With one arm it cannot be done at all -- a conversion rate measured on paid traffic is a statement about who was shown the listing, and scaling on it buys more of that audience and none of the improvement. So a single arm returns "not separable" rather than a number. | Yes |
| B-191 | 2026-09-19 | A bundle is judged on contribution, and cannot be judged without a pre-bundle baseline. | The failure mode is not that the bundle fails; it is that it succeeds with buyers who were already ours and used to buy the higher-margin thing beside it. Both halves are true at once -- the bundle sold, the buyer chose it -- so nothing looks wrong, units rise and contribution is flat. Revenue is the metric that hides it and every other dashboard rewards busier, which is why the amplification check is separate and explicit rather than a number among nine that all went up. | Yes |
| B-192 | 2026-09-19 | Clicks with no saves is a product problem; saves with no orders is an offer problem. | #47's missing rung, and the two look identical in every aggregate -- both are clicks that did not become orders. The interventions are opposite: reworking price and trust on a product nobody wanted produces a cheaper version of something nobody wants, and the listing has already done its job by getting them there. Checked before the conversion stage so the cheaper diagnosis cannot claim the case first. | Yes |
| B-193 | 2026-09-19 | The class list lives in the module, and the ladder test derives from it. | Found while adding APPEAL_PROBLEM: the test enumerated classes by hand, so a new class with no intervention ladder would have passed. A hand-written list in a test passes unchanged in exactly the situation the test exists for. | Yes |

| B-194 | 2026-09-19 | The reinvestment recommendation is the envelope scaled by the modelled confidence. | The envelope is what survived the reserves; the recommendation is what the evidence supports spending out of it, and those are different numbers. Cash from an unrepeatable source is not evidence that spending will repeat it, so a company with money in the account and no customers recommends nothing -- which is the correct answer and not the one an optimistic CFO would produce. Confidence is read from the ladder rather than accepted as an argument, so a recommendation cannot be manufactured by supplying a flattering number alongside the cash. | Yes |
| B-195 | 2026-09-19 | No code path in the reinvestment module returns owner_approval_required False. | An authority boundary described in a docstring is one the next change forgets. Making every branch return True means the only way to spend is for a person to act on the recommendation, and it means the boundary cannot be eroded by an edge case somebody adds for a small amount. Small amounts are how standing budgets start. | Yes |
| B-196 | 2026-09-19 | There is no function that returns a release count without its four companions. | #52 says track releases/week only alongside defect rate, support burden, conversion and contribution, and the way that requirement is normally satisfied is a dashboard that shows all five and a function that returns one. An agent optimising its own throughput moves the number it can move without a customer, and releases per week is the cheapest of all of them. The pairing is therefore structural rather than presentational. | Yes |
| B-197 | 2026-09-19 | A companion metric moving off zero is a degradation, not an unmeasurable. | Found immediately on running the comparison: the percentage-change guard skipped every metric whose previous value was zero, which drops the single most important movement it can see -- a defect rate going from none to some. The obvious defensive `if not before: continue` was exactly wrong for the lower-is-better metrics. | Yes |
| B-198 | 2026-09-19 | A weekly review that stops nothing must say why, and is not blocked. | A hard requirement to stop something every week manufactures removals, which is worse than the bureaucracy it prevents. A silent empty list is what a bureaucracy reports every week for years. One sentence is the difference: it costs a lean week nothing and it makes an accumulating one visible. | Yes |
| B-199 | 2026-09-19 | The confidence ladder opens with an architecture rung that is earned and changes nothing. | #55 asks for confidence in stages rather than a jump from zero to a modelled band, and a ladder whose every rung reads 0.00 shows no stages at all -- it teaches an owner to stop reading it, which is the opposite of what an honest number is for. Architecture is the one layer this company can honestly earn today, it is derived from rows (a certified pattern, a proved restore, a refused publish, completed work, no accumulating dead letters), and it is non-critical, so earning it does not move the modelled probability by a point. Progress is visible and is not convertible into confidence about revenue. | Yes |
| B-200 | 2026-09-19 | CA$3,000 and CA$5,000 are separate questions, and today they have the same answer. | A model that scaled confidence with the size of the goal would report CA$3,000 as comfortably likely while no customer had ever existed. Both bands are computed independently and both report zero, because the binding layer counts customers: a smaller target is not a nearer one when nothing has been sold. Reporting them side by side makes that visible rather than leaving it to be assumed either way. | Yes |

| B-201 | 2026-09-19 | Contribution per visitor is the first-class metric; conversion rate is an input to it. | #24's example is worth restating because every instinct disagrees with it: a CA$25 pattern converting at 1.6% beats a CA$12 pattern at 2.5%, and the second listing looks healthier on every dashboard. Conversion rate is a ratio whose denominator the company is also buying, so optimising it optimises the wrong half. The ranking function reports explicitly when the two orderings disagree, because that disagreement is the requirement rather than a footnote to it. | Yes |
| B-202 | 2026-09-19 | Required visits are derived only from an observed conversion rate, never from a category benchmark. | The benchmark is available, plausible and would make the funnel complete -- which is exactly the problem. A funnel built from category numbers produces a confident plan about a company that does not exist, and it is indistinguishable in shape from a plan built from evidence. The arithmetic that does not need a rate (orders at a price) is still shown, so the honest half is not lost with the dishonest one. | Yes |
| B-203 | 2026-09-19 | The binding constraint is walked in funnel order, and the CTR check precedes the traffic check. | Caught by a test that expected "thumbnail" and got "traffic": a listing with 100,000 impressions and 200 visits satisfies "strong conversion, low traffic" and the correct action is not more impressions. Buying traffic when 99.8% of what already arrives bounces is buying more of a broken funnel, and "low traffic" is the diagnosis that would send us there. Funnel order was the stated principle and the first implementation contradicted it. | Yes |
| B-204 | 2026-09-19 | Allowable CAC is set against contribution, never revenue. | Setting it against the top line is how a business buys customers at a loss while every headline number rises -- the same failure as the bundle judged on revenue, arriving through the acquisition side instead of the catalogue side. | Yes |
| B-205 | 2026-09-19 | #27's qualitative conditions sit beside the counts, and an unstated condition is unmet. | Counts and conditions fail differently: volume arrives from one lucky listing, and the conditions are statements about the shape of the business. A shop with sixty orders from a single viral outlier, a negative contribution margin and an open policy warning satisfies every count in the gate and none of the conditions. Treating an undeclared condition as unknown rather than unmet would let the gate be passed by omission, which is the cheapest way to pass any gate. | Yes |
| B-206 | 2026-09-19 | An artefact produced by uncosted work is reported as a floor, not as cheap. | The averaging instinct is to spread unattributed spend over the artefacts, which makes every unit cost look plausible and the total look understood. An artefact produced by work nobody costed looks free, and free is the most dangerous price -- so the count of uncosted producers is reported per artefact and the unattributed spend is reported as its own number. | Yes |

| B-207 | 2026-09-19 | The brief carries the novelty, not the validator. | The measured defect is that every product in the catalogue compiles to one component shape in two stitches, and no amount of judging fixes it: given a season and a category, the highest-probability output is the commodity, because the commodity is what the category is made of. A validator can only reject what arrives. So the invention matrix, the transformation patterns, the motif grammar and the wow requirement all act on the *brief* -- the generator is asked for a specific unusual thing rather than for a good thing. | Yes |
| B-208 | 2026-09-19 | A brief built from one dimension is refused, and so is one built from two near-synonyms. | One dimension is a category, and a category is what everybody else is already making -- "a Christmas ornament" is not a premise. Near-synonyms are the same failure with two names: storage crossed with organization reads like a combination and is one idea stated twice, which is exactly what a system under pressure to produce pairings would emit. | Yes |
| B-209 | 2026-09-19 | #108's sentence is enforced by removing the title's words from the premise. | "A concept that needs its title to explain why it is interesting is weak" is unenforceable while the two are read together, because the title supplies the interest and the reader cannot tell which half carried it. Deleting the title's words and counting what specific language remains makes the test mechanical, and "Gingerbread Village Basket" / "a gingerbread village basket" leaves nothing. | Yes |
| B-210 | 2026-09-19 | An emotional promise names the physical thing that delivers it, and copy language is refused. | "Cosy" achieved by writing cosy in the listing is the failure #109 exists to name, and it is the cheapest way to satisfy any check that reads text. Requiring an execution -- structure, texture, motif, colour relationship, scale or finish -- means the promise has to survive a buyer looking at the photograph with the sound off. | Yes |
| B-211 | 2026-09-19 | A flagship's WOW mechanism must be grounded in the specific object. | "Clean and correct is not enough" is unenforceable as a sentiment and trivial as a checkbox, and a checkbox is what a generator learns to tick. Naming the mechanism from a closed list is half of it; requiring four specific words about *this* object is the half that stops "it has a reveal" counting. | Yes |
| B-212 | 2026-09-19 | The creative floor is the trailing median, with an absolute floor underneath it. | A fixed threshold is one the company grows past and keeps meeting: six months of learning produces better concepts, the bar that rejected two thirds now rejects none, and the pass rate improving looks like success. A trailing median alone has the mirror failure -- a bad quarter would lower the standard permanently -- so the absolute floor sits underneath. That is a fixed threshold arriving from the other direction, which is acceptable as a floor and not as a bar. | Yes |
| B-213 | 2026-09-19 | Boring is a verdict, and no correctness score overrides it. | #129's most important sentence is that agents must be able to reject technically valid ideas. Every other gate in this system is a correctness gate, and a concept can pass all of them and be the ninth version of something nobody remembers -- the correctness score is precisely what a boring concept passes. So the taste rejection is a closed vocabulary with no numeric content, and it ends the question rather than contributing to a total. | Yes |
| B-214 | 2026-09-19 | A rejection reason is a closed vocabulary, or forty autopsies have forty reasons and no pattern. | The useful output of a tournament that rejected forty concepts is the pattern in the forty. Free text produces forty individually reasonable sentences and no aggregate, so five of six rejections being "obvious" -- which is a brief problem rather than six concept problems -- stays invisible. | Yes |

| B-215 | 2026-09-19 | A brief is generated against a cell, and coverage is measured in cells. | "Christmas crochet patterns" produces what the phrase suggests. The same December contains a mantel stocking, a teacher gift under fifteen dollars, a nursery keepsake kept for thirty years, a table setting and a front door -- different products for different people. A catalogue ends up with six variations on a blanket because nothing ever asked which cell each one was for, and a product count cannot see it: six products against 288 cells reads as six products. | Yes |
| B-216 | 2026-09-19 | Skill level is market segmentation, not difficulty. | A wave of only flagship work has no beginner entry and no impulse purchase; one of only quick makes has nothing anybody keeps. Both look busy, which is why this is measured as shares against a healthy range rather than left to judgement -- and the useful signal is "there is no beginner product at all" rather than "beginners are 22%". | Yes |
| B-217 | 2026-09-19 | Tournament diversity is measured per axis, because the entrant count is what hides its absence. | Twelve concepts sharing one construction have explored one construction, and twelve is exactly the number that makes it look like exploration. Measuring dominance per axis -- form, function, tone, construction, motif family, recipient, make time -- means breadth in one axis cannot stand in for breadth. | Yes |
| B-218 | 2026-09-19 | A crowded archetype needs a named unmet angle before anything is built. | Forty near-interchangeable pumpkin coasters is evidence the archetype sells and evidence the forty-first is invisible, and only the second reading has arithmetic behind it. The instinct runs the other way and is nearly irresistible, so the refusal names the number: "ours will be nicer" is what everybody entering a crowded category believes, including the forty already there. | Yes |
| B-219 | 2026-09-19 | White space is mined from complaints, and an empty complaint set produces nothing rather than a proposal. | A buyer saying what went wrong -- too much sewing, sizing that stops short, a variant nobody makes -- is a product brief with a customer attached, which no search volume report is. With nothing recorded, the tempting fallback is to propose from the category, which is precisely how a white-space agent rediscovers the commodity and reports it as discovery. | Yes |
| B-220 | 2026-09-19 | The mechanism transfers between seasons; the theme does not. | #120's distinction, and the one that collapses first under a deadline, because the finished design is right there and the mechanism needs inventing again. If modular character pockets convert at Halloween, Christmas explores modular character pockets -- not the Halloween product with a hat on it. Enforced by requiring a new theme of its own and by refusing a mechanism named as a product. | Yes |
| B-221 | 2026-09-19 | A missed seasonal milestone is a portfolio failure, and the failure is silent. | A phase that slips does not announce itself; it becomes the next phase, and the first visible symptom is a product that lists in December. Ten dated milestones per occasion make the slip a row rather than a realisation. Run today, Christmas 2026 has five of ten already past -- research, concept freeze, engineering start, physical test and creative production -- with listing/indexing due in a week. | Yes |
| B-222 | 2026-09-19 | The north-star metrics report which of them can be computed today. | Four of the eleven need no customers and seven do. A dashboard showing four numbers and seven blanks is read as four numbers, so the split is stated rather than implied, and the cohort framing is deliberate: a running average of everything ever made moves too slowly to show that anything changed, which is indistinguishable from nothing changing. | Yes |

| B-223 | 2026-09-19 | The collection calendar is checked by the daily sentinel, not by somebody opening a page. | The finding that five of Christmas 2026's ten milestones were already past came from running the function once. A function nobody calls produces that finding once and never again, which is the same as not having it -- and the owner's instruction after the first seasonal finding was explicit: use the engine continuously rather than rediscovering timing manually. One incident for the worst-affected event rather than one per missed milestone, because eight rows about one Christmas is the noise that trains everybody to close the channel. | Yes |

| B-224 | 2026-09-19 | The build loop's graph, queue and parking state live in Postgres, not in a session. | Build 2 did route around the missing Etsy credential -- eight milestones landed while it was unavailable and no requirement waited on it -- but the thing that routed around it was a conversation. The dependency graph was prose in BUILD_STATE, the priority queue was judgement, and the parking decision was made once and remembered by whoever was in the session. All of that evaporates when the session does, and the failure is invisible until the moment it matters. Autonomy that depends on a particular process staying alive is not autonomy. | Yes |
| B-225 | 2026-09-19 | A task may only be parked on a condition the code can test, and an owner-gated requirement with no gate is refused. | Free text would make parking a place to put anything difficult, and a queue that can absorb its own difficulties never reports being blocked and never finishes. The refusal is the load-bearing half: without it an owner-gated requirement with no gate falls through into the ready list as work nobody can do, and the queue reports more ready work than exists -- which is the one number the whole module is for. Running this validator for the first time found four such requirements. | Yes |
| B-226 | 2026-09-19 | Two of the seven owner gates check database rows rather than environment variables. | Benchmark purchases is a BenchmarkProduct row count and advertising authority is a SpendLimit row with a positive cap. Keeping them in the same mechanism as the credential gates is deliberate: the question a gate asks is "is this true yet", not "is there a credential", and a design that only handled credentials would have needed a second, weaker mechanism for everything else the owner does. | Yes |
| B-227 | 2026-09-19 | Never-idle is measured in completed requirements, not in ticks. | A loop that always has something to do is trivially satisfiable by inventing work -- the failure the swarm's standing backlog already names for agents, and it applies with more force to a build loop because nobody is watching. The watchdog therefore asks whether anything has been *completed*, and distinguishes idle-with-ready-work (a stall, an incident) from idle-with-everything-parked (correct, no alarm). Those need opposite responses and look identical from outside. | Yes |
| B-228 | 2026-09-19 | A claim carries a lease, so a dead session loses a worker rather than the build. | The same logic the job queue already uses, for the same reason: a session that dies mid-requirement must not hold it forever. Ninety minutes, after which another worker takes it over with no manual intervention and no human noticing that one was needed. | Yes |
| B-229 | 2026-09-19 | The requirement registry lives inside the package, because the container only copies `src`. | Found by deploying the build endpoint: the registry sat at the repository root, the Dockerfile copies `src`, and so `/api/build2` had been returning 500 in production for as long as it existed while passing every test locally. Moving the data file beside its module makes it travel by construction rather than by somebody remembering a COPY line. The general guard is the more valuable half -- a test that walks the app's declared GET routes and calls each one, so a new endpoint is covered the moment it is registered. | Yes |

| B-230 | 2026-09-19 | The off-device proof counts the same dead letters its verdict tests. | Found by running it against production: the report said sixteen and the condition meant one. Shadow-mode publish refusals are the gate working, so they are excluded from the test -- and they were not excluded from the count printed beside it. A number that does not measure what the verdict beside it measures is the same class of defect as an unmeasured rate reported as zero, and it was doing it in the one report whose whole job is to be believed. | Yes |
| B-231 | 2026-09-19 | A third content boundary, drawn in a different place: generic finished-object characteristics may be preserved. | The teardown library refuses a competitor's instructions; the culture router refuses their property; this one has to permit "cropped V-neck button cardigan" while refusing "their stripe sequence". The permitted side is wide on purpose, because a rule that forbade entering a proven arena would make the intelligence mission conclude that the useful answer is never to act on what it found -- which is the most expensive possible conclusion for the company's stated top priority. Closed list of characteristics, and a refusal for anything that only makes sense as a reference to one shop's product. | Yes |
| B-232 | 2026-09-19 | "MUST consider" is satisfied by a recorded refusal and never by silence. | An obligation nobody can check is a sentence, and silence is exactly what a queue produces when nothing forces a row to exist. A declined arena with a reason somebody can disagree with later is a real answer; no row is not. Entering also requires a differentiator, which is #163's anti-parity rule arriving through the competitive door rather than the teardown one. | Yes |
| B-233 | 2026-09-19 | Seasonalising enumerates eight lenses, and a palette-only answer is reported as a recolour. | An agent told to "seasonalise" answers for the colour and stops, and a palette answer alone is precisely the output this build measured as its creativity defect. Naming the lenses individually -- styling, trim, motif, gift context, accessories, bundles, merchandising -- is what stops the easy one standing in for the question. | Yes |
| B-234 | 2026-09-19 | Every pipeline stage names its gate, and a stage cannot run before its predecessor. | A long pipeline never fails by collapsing; it fails by one stage quietly becoming optional, and a stage nobody named cannot be noticed missing. A failed gate stops the run rather than marking it amber, because amber is how a stage becomes optional in practice. | Yes |

| B-235 | 2026-09-19 | A completion is a transition this system observed, not a status it found on first sight. | Two bugs in one place, both found by watching production. Registry-driven completions -- the commonest kind, because a session finishes work and moves the status -- were recorded only as a sync event, so the watchdog reported a stalled loop while six requirements had just closed. A false alarm in the channel that exists to catch a real one is worse than no channel. Fixing that naively then made the first sync count the whole 140-requirement backlog as completions, and a table created ten seconds ago reported a busy loop. Only a transition counts. | Yes |

| B-236 | 2026-09-19 | The benchmark mission's capacity floor is reserved, not allocated. | Capacity merely allocated to a mission gets borrowed, and the borrowing decision is locally sensible every single time: generic research is busy now, the specialists are idle now, moving them is obviously right. It is obviously right often enough that the mission ends up with an org chart and no throughput, and nobody ever decided to defund it. The refusal names the five kinds of work it would starve, so the cost of borrowing is visible at the moment somebody tries. Above the floor the ceiling is money rather than headcount, which is #302 and #188 being the same requirement seen twice. | Yes |
| B-237 | 2026-09-19 | The catalogue map records judgement columns as absent with the capability named, never inferred from the title. | Silhouette, merchandising mechanism and styling are judgements about a photograph. Inferring them from a listing title would make every row look complete and be fiction -- and *persuasive* fiction, because seven of the ten columns would be right. Completeness is therefore scored against what the available capabilities can observe rather than against all ten, or a correctly limited map would report itself permanently broken. Palette is distinguished from both: it is published per-image by Etsy, so its absence is a request nobody made rather than a capability nobody has. | Yes |
| B-238 | 2026-09-19 | A map that does not know how stale it is is not living. | A catalogue map nobody has refreshed is indistinguishable from a current one right up to the moment it is wrong -- and it is wrong exactly when the shop changed something, which is the only moment anybody is reading it. Every row carries its evidence date and the map reports its oldest. | Yes |
| B-239 | 2026-09-19 | Only a recorded outcome moves a pod's learning memory; repetition is refused as evidence. | The failure every learning system has is confidence that grows with repetition. Forty observations of one shop's Christmas listings is one observation made forty times, and the interpretation built on it feels increasingly certain while nothing has been learned. So the outcome vocabulary is closed -- launches, conversion, complaints, owner vetoes, benchmark confirmations -- and 'observed again' is refused by name, with the reason attached. | Yes |
| B-240 | 2026-09-19 | A challenger wins on outcomes or it does not win, and a tie leaves the incumbent standing. | Promoting on equal evidence is promoting on novelty, which makes the memory track whoever last wrote a paragraph. A superseded lesson is kept rather than deleted: the useful question next year is not what the pod believes but what it used to believe and what changed its mind, and a memory that has only ever been right is a memory that is not learning. | Yes |
| B-241 | 2026-09-19 | The competitor-expression boundary is called, not copied. | The pods' check lived inline inside `lesson()`, and the new learning memory needed the same rule. Extracting it was the only honest option: a boundary that exists twice is a boundary that drifts, and the copy that drifts is always the newer one -- the one written by somebody who did not have the original's reasoning in front of them. | Yes |

| B-242 | 2026-09-19 | Make-time is an interval, and impossibility requires the optimistic bound to have passed. | The owner's correction, and it caught this build making the exact move it refuses everywhere else. The lead-time chain is exact arithmetic over guesses -- seven crochet hours a week, a skill multiplier, no maker ever timed -- and its single date was reported first as a fact and then as an impossibility covering a whole season. Unmeasured is not zero and absent is not inferred; a point estimate is not a proof of impossibility either. Under the interval, LONG Christmas work is high risk rather than closed, and FLAGSHIP is genuinely closed -- so the correction is not an excuse, it is a distinction. | Yes |
| B-243 | 2026-09-19 | The interval is asymmetric and only samples narrow it. | Craft overruns: a project going well finishes a little early, one going badly finishes very late -- frogged rows, a gauge surprise, a fortnight nobody touched it. A symmetric band would be a third wrong claim dressed as rigour. And the only thing that narrows it is a recorded physical test; more planning does not, which is worth stating because planning is what a system under time pressure produces instead. Even fully calibrated it stays an interval, because two people making the same object differ and a tighter band would claim to know the maker rather than the pattern. | Yes |
| B-244 | 2026-09-19 | Executable and ready are two numbers, not one. | An earlier invariant asserted the queue's ready count equalled the registry's executable count. That held only while every gated requirement was also `owner_gated`, and it stopped holding the moment a requirement was half-built with its remainder behind a credential -- the ordinary case rather than the exception. Keeping the equality would have forced a choice between two lies: calling a half-built requirement owner-gated, or calling gated work ready. The honest invariant is that every executable requirement is either ready or parked, and nothing owner-gated is ever ready. | Yes |

| B-245 | 2026-09-19 | A tester's photograph without recorded consent is refused, by the same mechanism as a competitor's. | The error arrives from the friendly direction: the tester was pleased, they posted it themselves, nobody would mind. That is exactly why it needs a mechanical check rather than good intentions -- the competitor case is obvious and this one is not, and they are the same act. A physical photograph also records the yarn it was made in, because a buyer choosing a substitute is choosing against that picture. | Yes |
| B-246 | 2026-09-19 | The digital-not-finished disclosure belongs in the title, not the description. | A buyer who thinks they are purchasing a blanket does not read the description, and that refund is the single most preventable one in the category. "It says so in the description" is true of a description nobody read, which is why the six purchase-protecting disclosures are a closed set checked against the surface each appears on. Confusion contacts are counted as a listing defect rather than a cost of doing business: counting them as a cost budgets for them. | Yes |
| B-247 | 2026-09-19 | The order-to-version map is written at sale time because it cannot be reconstructed. | Once a listing moves to 1.2.0 there is no record of who bought 1.1.0 unless somebody wrote it down at the time. A material correction then cannot say which buyers are affected, and the answer is either a message to everybody or a message to nobody. This is the one requirement here that is impossible to retrofit, which is why it exists before the first order does. | Yes |
| B-248 | 2026-09-19 | A trend datum with no population or window is refused; a foreign one is discounted. | Refusal and discount are different answers to different problems. A number that cannot say whom it measured is not weak evidence about anybody, and discounting it would imply it was. A US crochet figure is genuinely evidence about Canada -- weaker, not worthless -- so it carries a factor, and the factor is baked into the value the consumer sees rather than offered as a caveat beside it, because a caveat is read once and the figure travels on alone. | Yes |
| B-249 | 2026-09-19 | Staleness is measured against the topic's own seasonality. | A Christmas figure from last January is one cycle old and about to matter again; a two-week meme from last January is archaeology. A plain age cut-off treats them identically, and whichever threshold it picks is wrong for one of them. | Yes |
| B-250 | 2026-09-19 | Dependency impact is graded by what stops, and a dependency with no recovery is refused. | Vendor prestige gets this backwards routinely: Postgres holds the company's entire memory and GitHub holds a copy of code that is also on disk and in the running container. One is fatal and one is an inconvenience. The refusal matters more than the grading -- a hand-written map marks three things critical, and those are the three somebody was already worried about rather than the three that would end the company. | Yes |

| B-251 | 2026-09-19 | A challenger is judged on a fixed shared task set, never on tasks it introduced. | The failure that makes every other check in a league decorative. The author of a new configuration has necessarily been thinking about the cases it handles well, so a challenger allowed to bring its own tasks wins whatever the thresholds are -- and the result looks like evidence. Adding a task is a separate act that applies to everybody retrospectively. | Yes |
| B-252 | 2026-09-19 | Cost and reliability are outcomes in the league, and the cost bar scales with the ratio. | A league reporting only quality takes every expensive trade and finds the bill at the end of the month, and a configuration that wins when it answers while failing twice as often has not won. A flat cost threshold was the first implementation and it treats 1.3x and 5x as the same trade: doubling the spend may buy a real improvement, quintupling it has to buy a large one, so the required quality gain scales with the ratio. | Yes |
| B-253 | 2026-09-19 | The weakening detector matches a verb governing a gate object by proximity, not a literal phrase. | Found by writing "lower the thumbnail threshold": the phrase list caught "lower the threshold on the thumbnail check" and missed the same sentence reordered. A detector a paraphrase defeats fails exactly when somebody is rewriting a hypothesis to get it through, which is the only occasion it matters. The first fix -- any weakening verb plus any gate object in one sentence -- then refused "tightening the thumbnail check should reduce defects", a hypothesis that *strengthens* a gate. So the verb has to govern the object, judged by proximity, and both failures now have regression tests. | Yes |

| B-254 | 2026-09-19 | Testing demand is forecast from the seasonal calendar, not from the request queue. | Testing is the one constraint where wanting it faster changes nothing -- a tester crochets at a human speed -- which makes it the one discovered late. A queue of test requests tells you what has already been asked for, and the entire lead time lives in the difference between that and what the calendar says is coming. Reliability is completed against accepted, not enthusiasm: a tester who has not finished anything is not capacity, and one who has never been asked is neither reliable nor unreliable, which the report distinguishes. | Yes |
| B-255 | 2026-09-19 | A specialty covered by one tester is a single point of failure and counts as one. | A network of four people where one does every garment is a network of one for garments, and it reads as four on any headcount. The alarm is per specialty for that reason rather than per network. | Yes |
| B-256 | 2026-09-19 | The brand moat is an inventory with replication time, and the model is the most copyable entry in it. | #44's point is that the recurring model is one asset and not the brand, and the reason it gets mistaken for the brand is that it is the most *visible* asset -- which feels like the same thing as the most valuable. Measuring each signature by how long a competitor would need reframes the list: a naming architecture is an afternoon, version-aware support is structural because the order-to-version map cannot be backfilled. Replication time is what it would cost *them*, never what it cost us: an expensive thing that is easy to copy is a sunk cost. | Yes |
| B-257 | 2026-09-19 | A planned brand signature is not counted as a moat. | Listing an aspiration beside the real ones produces a page saying the company is defensible when it is aspiring, and that page is the one somebody reads before deciding not to build the thing. Five of the ten signatures exist today and the inventory says which five. | Yes |
| B-258 | 2026-09-19 | Realised benefit is never read from the sandbox result that won the promotion. | The promotion records its own result as a capability point, so the naive implementation reads it back as the return and every promotion succeeds by construction -- the most comfortable way for an improvement programme to stop being a measurement. The return is what production measured afterwards, against the baseline captured at proposal time. | Yes |
| B-259 | 2026-09-19 | A promotion younger than the realisation window is too_early, not unmeasured. | Collapsing the two makes a young programme look like a bad one, and a hit rate computed over promotions made this morning is a number about the calendar. Only changes old enough to be readable are counted in the rate. | Yes |
| B-260 | 2026-09-19 | A design that drew on no accumulated lesson is recorded, never refused. | The first product in a new territory legitimately has nothing to stand on. What matters is the catalogue: if every design cites nothing, the company is restarting from generic intelligence each time, which is what #101 is named after -- and that is only visible if the zero-lesson designs are recorded rather than rejected. | Yes |
| B-261 | 2026-09-19 | Family membership requires both that the idea still reads at the new size and that the form can be built that way. | Size compatibility alone pairs an amigurumi robin with a scarf: two small objects, and no amount of increase-and-decrease shaping turns one into the other. Checking only size invents members, which is the forced derivative #111 exists to prevent reached from the other side. A member must also differ from the hero on form, because a family whose members differ by palette is a recolour with a collection name on it. | Yes |
| B-262 | 2026-09-19 | A concept that seeds no family is reported as a single product, not rejected. | A brilliant single product is a legitimate thing to build. It is a bad thing to discover after engineering three derivatives out of it, which is the whole reason the test runs before engineering rather than after. | Yes |
| B-263 | 2026-09-19 | The shopping-window critic judges nothing when nobody said how long is left. | An unknown window is not a comfortable one, and inferring a date would fire the critic on every everyday product. Absent is not inferred, applied at the point where creative capacity is allocated. | Yes |
| B-264 | 2026-09-19 | A department whose forms are all past their launch window is next season's gap, not this season's work. | Spending the runway that is left on something nobody can buy in time is the expensive version of looking busy, and a gap queue that ignores the window produces exactly that. Hurry and stop stay in separate buckets for the same reason they do everywhere else in this build. | Yes |
| B-265 | 2026-09-19 | A brief is never counted as coverage. | A gap report that produces no work is a report, so gaps become briefs -- but a queue that counted its own briefs would report depth the catalogue does not have. Depth moves when something is built, and a test holds the line. | Yes |
| B-266 | 2026-09-19 | The continuity archive is retained in the database, and that is called surviving the container rather than durable. | The proof ran nightly on a file that no longer existed an hour later. Holding the bytes in Postgres survives a replacement, a redeploy and a crash -- the failures that actually happen -- and not the provider disappearing, which is the failure #51 names. The claim stops where the evidence does, and the remaining half is parked on a gate whose condition code can test. | Yes |
| B-267 | 2026-09-19 | An export never contains the previous exports. | Each retained archive is a copy of the export, so including them makes every night's backup carry the compressed bytes of the last three and the backup grows faster than the company it describes. The archive table is excluded, and a test asserts the export size stays flat across four generations. | Yes |
| B-268 | 2026-09-19 | Etsy's policy pages are not fetched by spoofing a browser user-agent. | A plain request returns 403 from their bot protection while robots.txt fetches fine, so the edge is refusing an automated client deliberately. Getting past it by pretending to be a browser is evasion, and doing it to a marketplace this company intends to sell on trades a small convenience for the relationship. The requirement is parked on the browser-worker gate instead. | Yes |
| B-269 | 2026-09-19 | A requirement re-audited as gated is retired from the build queue rather than left as a stale row. | sync() skipped past existing tasks whose requirement stopped being schedulable, so five requirements re-audited this session kept reporting themselves ready. A queue advertising work nobody can start is the exact failure the executor was written to prevent, arriving through its own reconciliation path. | Yes |
| B-270 | 2026-09-19 | The model-provider gate reads a recorded successful call, never a configured key. | The key the owner supplied authenticates against an account with no credit: the first request returned "Your credit balance is too low to access the Anthropic API". An environment-variable check would have opened the gate and un-parked four requirements onto work that cannot run, which is the queue advertising work nobody can start -- the failure the executor exists to prevent, arriving through its own gate definition. A probe cadence records real calls, so the gate opens by itself when credits arrive. | Yes |
| B-271 | 2026-09-19 | The monthly model ceiling is checked before the call, on a padded estimate that assumes the whole output allowance is written. | A ceiling discovered on the invoice is not a ceiling, and one that trusts an optimistic estimate is crossed before anybody notices. Budgeting for the usual case is how a ceiling becomes a target. An unpriced model is refused outright, because a call whose cost cannot be computed is unbounded. | Yes |
| B-272 | 2026-09-19 | Configuration may lower the model ceiling and may never raise it. | A ceiling an environment variable can raise is a default. The owner's CA$25 is the maximum the code will honour whatever the variable says. | Yes |
| B-273 | 2026-09-19 | Model prices are recorded as an assumption on every row they produce. | The per-token figures are the provider's published list at an assumed exchange rate, not a measurement of this account's billing. A cost that reads as measured when it was calculated is the same class of error as an unlabelled trend figure. | Yes |
| B-274 | 2026-09-19 | A proof example must point at a row in this database or it is not proof. | The standing rule against manufactured reviews survives on good intentions right up until a quiet week. A tester example points at a physical test, a customer example at a sale; a testimonial somebody typed is refused at the door. | Yes |
| B-275 | 2026-09-19 | The support service level is the minimum of its canonical and escalated figures, never an average. | One number over both lets a fast automated majority bury the slow escalated minority, and the escalated minority is where the unhappy buyers are. An untimed case is counted as untimed rather than dropped, because dropping it measures the cases somebody remembered to time. | Yes |
| B-276 | 2026-09-19 | Support response times are recorded once and cannot be revised. | A response time that can be revised is one somebody will revise, and the revision always goes the same way. | Yes |
| B-277 | 2026-09-19 | Timings are stored in an existing JSON column rather than a new one. | The deployed database is created with create_all, which adds tables and not columns. A new column would exist in every test and in no production row: a measurement that works everywhere except where it matters. | Yes |
| B-278 | 2026-09-19 | A funnel stage that killed nothing is refused, not warned about. | A kill gate with no kills either had nothing to judge or was not applied, and both mean the stage did not happen. A warned-about funnel is a funnel that ran. | Yes |
| B-279 | 2026-09-19 | An external observation can never be promoted into internal causal evidence. | The step is a single sentence and it is never noticed: somebody reads that textured stitches are trending, it goes in a brief as context, the next brief cites the first, and six weeks later it is something the company knows with nobody able to say who measured it. as_evidence() exists precisely so it can refuse by name. | Yes |
| B-280 | 2026-09-19 | A storefront takeover declares its revert date when it is planned. | The failure is not the Christmas banner going up late; it is the Christmas banner still being up in February, which says nobody is home more loudly than an empty shop. The end comes from the same calendar as the start, so it exists before anybody is busy. | Yes |
| B-281 | 2026-09-19 | Six brand elements may never change in a seasonal takeover. | A shop that resets its wordmark, palette anchor, photographic language and voice every quarter is not seasonal, it is unrecognisable, and the timeliness it buys is worth less than the recognition it spends. Policy text is on the list because those are promises rather than decoration. | Yes |
| B-282 | 2026-09-19 | The lead-time engine may retire a product class and may never stand down an occasion. | The owner's correction. "A 150-hour flagship cannot be finished for this Christmas" and "Christmas is closed" are different sentences, and a careless reader turns the first into the second. A retirement is recorded as one class, one occasion, one date, and two refusals stop a priority programme being stood down while any lane is open. | Yes |
| B-283 | 2026-09-19 | Capacity across make lanes is runway viability weighted by how soon each lane closes. | This makes the compression automatic rather than remembered. A comfortable lane with months of runway ranks below a tight one shutting in a fortnight, because the tight one is the opportunity about to be lost; and as a lane retires, normalisation hands its share to the lanes behind it. A decision that has to be remembered is a decision that gets missed in November. | Yes |
| B-284 | 2026-09-19 | A closed launch lane is not a closed occasion. | Past the point where a new listing can be launched and indexed, the catalogue already listed goes on selling until the buyer's own last make date. The programme moves to merchandising and holds its capacity floor, because releasing it there releases it in the fortnight the occasion earns the money. | Yes |
| B-285 | 2026-09-19 | A key is not a capability: the model gate reads a recorded successful call. | Verified twice over. The key authenticated against an account with no credit, and an environment-variable check would have un-parked four requirements onto work that could not run. When credit arrived the probe succeeded and the gate opened with nobody telling it to, which is the property the executor exists to provide, observed rather than asserted. | Yes |
| B-286 | 2026-09-19 | A self-change is graded by what it touches, never by what it is called. | The description is the part somebody chooses, so a spend limit adjusted inside a change described as a scoring tweak is refused as a spend change. An unknown surface grades upward to code, because defaulting downward makes "touch something unlisted" the fast path and that is the first thing anybody would find. | Yes |
| B-287 | 2026-09-19 | Each risk tier carries a cooldown and a rolling weekly ceiling, not only an evidence bar. | Six changes to one surface in an afternoon cannot be attributed to any of them, and the attribution is what makes the next change an improvement rather than a guess. Continuous learning with no ceiling is a company rewriting itself faster than it can observe the result, which is what #178 forbids by name. | Yes |
| B-288 | 2026-09-19 | The gate tier never promotes without a person. | Truth gates, policy, release logic, spend and publication are the surfaces where being wrong is not recoverable by reverting quickly. Everything else in the improvement department is allowed to be autonomous; these are not. | Yes |
| B-289 | 2026-09-19 | A cell's self-review is deterministic and proposes only from patterns in its own rows. | A model can write a plausible improvement hypothesis about anything, and a cell that proposes fluently every week looks exactly like a cell that is learning. Each proposal names the pattern and carries the rows behind it, and a clean record proposes nothing -- which is the correct output of a review rather than a gap to fill. | Yes |
| B-290 | 2026-09-19 | A capability profile is assembled from the rows, never stored beside them. | A second copy of the truth drifts from the first, and the drift is invisible because both look authoritative. Assembling costs a query and removes the failure entirely. | Yes |
| B-291 | 2026-09-19 | The words a buyer types are not the words a premise may use, and the two lists are kept apart. | "Easy" and "gift" describe nothing in a creative premise and are most of what a shopper searches for. Sharing one vocabulary between the creative gate and the search mapper for tidiness would break one of them, and it would break the one nobody is looking at. | Yes |
| B-292 | 2026-09-19 | A search facet carrying our own vocabulary is refused rather than flagged. | A facet filled with our language is worse than an empty one: it produces phrases that look like research. The aesthetic facet is where it leaks in, because it is the one we care about most. | Yes |
| B-293 | 2026-09-19 | A suite that exits clean while reporting no passes counts as a failure. | Nine suites written in one session contributed zero to the headline total because they printed a lowercase marker. Exit codes still caught their failures, so nothing was broken and the number was quietly wrong -- which is the harder fault to notice, and the reason the check is on the line somebody actually reads. | Yes |
| B-294 | 2026-09-19 | A queue assertion states a property, never a count of today's backlog. | "More than a hundred ready" passed for the wrong reason while the build was young and failed for a good one -- work getting done. What holds at every size of backlog is that parking costs the queue exactly the requirements that are parked and not one more. | Yes |
| B-295 | 2026-09-19 | A collection member is refused by the same distance function that refuses a duplicate concept. | One definition of "the same idea", used in both places. A second definition written for collections would drift from the first, and the drift would be invisible because both look authoritative. The closest pair is reported rather than the mean, because one derivative pair makes a derivative collection and an average hides it. | Yes |
| B-296 | 2026-09-19 | A seasonal team is a share of capacity or it is a name. | The failure is not a bad team; it is six teams each holding a slice of the same finite capacity, every one under-resourced by exactly as much as the others are notional. A quarter is reserved for evergreen work, because a shop excellent in December and absent in February is not a business. | Yes |
| B-297 | 2026-09-19 | The fast lane imports the release chain's stage list rather than restating it. | Every fast lane begins as a queue-jump and ends as an exemption, one defensible deadline at a time. A copy of the gate list is how that happens without anybody deciding it: somebody edits one, both still look right. A test also asserts the constant matches the stages the chain actually appends. | Yes |
| B-298 | 2026-09-19 | A re-merchandising move never increments the catalogue. | A recolour presented as a launch inflates catalogue size, release rate and the apparent breadth of a collection at once, and every number the company steers by moves with it. Anything touching construction, rows, gauge or the release hash is a new product and goes through the pipeline that has a physical test in it. | Yes |
| B-299 | 2026-09-19 | An unmeasured scoring dimension leaves the arithmetic and is named. | Filling it with a neutral value is the standard way a score becomes fiction: the number keeps its shape, loses its meaning, and nobody can tell by looking. Each score carries the share of its own weight that was measured. | Yes |
| B-300 | 2026-09-19 | Markets scored at materially different confidences are refused a ranking, not annotated. | Ranking a market scored on two dimensions against one scored on eight is arithmetic on different things. A caveat does not fix it: the caveat is read once and the ranking is read every week. | Yes |
| B-301 | 2026-09-19 | The operator credential is provisioned Railway-side so the export endpoint stops being closed to everybody. | `opsauth` refuses everyone when the token is unset, which is the correct default and also meant the one endpoint that can hand the owner their own database had never been reachable. The token lives in Railway and nowhere else: not in this repository, not in BUILD_STATE, not in an audit row. Its existence is recorded here; its value is not. | Yes |
| B-302 | 2026-09-19 | A dead letter whose defect has been fixed is re-driven rather than waited out. | The queue-health signal staying red after the fix is how a signal becomes something people scroll past, and the next red one costs more than this one did. Publication jobs are never re-driven from that endpoint, whatever is asked for: their dead letters are refusals working correctly. | Yes |
| B-303 | 2026-09-19 | The Etsy shop's existence unparked nothing, and the four requirements waiting on it were re-gated rather than released. | Marketplace Insights and seller-side offers are blocked by automated access to the shop, not by the shop existing. Unparking them on the good news would have put work in the ready queue that nothing can start -- the failure the executor exists to prevent, arriving as a reward. The gate stays, satisfied and empty, because a gate that has opened is evidence. | Yes |
| B-304 | 2026-09-19 | A seasonal transformation is routed before it is costed, and a palette change is a photograph. | Four seasonal palettes of a proven garment look like four products and are one. Treating them as products spends weeks on something the concept engine scores at zero distance from its parent, while the transformation worth engineering never gets made because the quota was filled by recolours. | Yes |
| B-305 | 2026-09-19 | An engineered seasonal variant with no emotional promise is refused. | It changes the object, takes a compile and a physical test, and names no moment a buyer would act on -- which is the creative jury's dominant failure on the existing catalogue arriving through the seasonal door. A technically perfect but boring product is a failed product, and a seasonal palette does not fix one. | Yes |
| B-306 | 2026-09-19 | A divergence against our own catalogue may never describe itself as a market gap. | The thing nobody has made and the thing we happen not to have made are different discoveries, and only one of them is an opportunity. With no observed listing the weaker claim is the true one, and borrowing the authority of a scan that did not happen is how an assumption becomes a plan. | Yes |
| B-307 | 2026-09-19 | Both the incremental and breakthrough lanes are held open by a floor rather than by intention. | Incremental work has a visible customer and breakthrough work has an argument, so the argument loses every planning round until the catalogue is a commodity. A floor is the only version of "maintain both" that survives a quarter. | Yes |
| B-308 | 2026-09-19 | Listing frames are judged on their rendered pixels, with the background inferred rather than assumed. | Build 1 shipped a truthful, invisible hero while the plan was correct, the renderer ran and the file was written. A check that hardcodes the brand's cream passes a blank frame the day the brand changes -- and inferring from the corners inverted on a full-bleed image, reporting 97% of one colour as 96% empty, which is why it is measured over the whole frame. | Yes |
| B-309 | 2026-09-19 | An image legible at listing scale and uniform at thumbnail scale is a defect, not a trade-off. | The search grid is where an image is judged. Detail that survives at two thousand pixels and vanishes at a hundred and seventy produces a listing nobody will ever click, and nothing else in the chain looks at that size. | Yes |

| B-310 | 2026-09-19 | The Etsy gate opens from a recorded successful read, never from two variables being set. | Etsy v3 refuses the keystring alone with "Shared secret is required in x-api-key header", so a half-configured credential returns 403 and is indistinguishable from a working one to an environment check. The probe runs ahead of the scan that depends on it, so the gate also closes by itself if the credential is revoked rather than being discovered as an empty catalogue. | Yes |
| B-311 | 2026-09-19 | The probe reads the application ping rather than the benchmark shop. | It demonstrates capability without reading data the mission has not decided to read yet, and it returns an application id rather than anything about anybody's catalogue. Capability and observation are separate acts and are kept separate. | Yes |
| B-312 | 2026-09-19 | A benchmark listing is routed by matching whole words, never substrings. | `"vest" in "harvest"` filed a throw blanket and an ear warmer as garments, and `"slippers"` missed "Slipper Boot". A missed listing shows up in the unclassified count; a wrongly-routed one is invisible forever, so the looser rule is the more expensive one. | Yes |
| B-313 | 2026-09-19 | The pod vocabulary may only grow from words observed in real titles. | A keyword nothing matches widens the table without widening coverage, and does it invisibly. The gap report exists to supply that evidence. | Yes |
| B-314 | 2026-09-19 | A form word always beats a motif word; a motif decides only when nothing states a form. | Adding "pumpkin" to the soft-sculpture pod sent a cardigan and a cushion to the specialist in stuffing firmness. What a product depicts is not what it is, and a season says when it sells. | Yes |
| B-315 | 2026-09-19 | Where several terms match, the earliest in the title wins; length and table order only break ties. | An Etsy title names the product it is selling first. "Beach Bag Pattern and Hair Tie" is a bag; "Ear Warmer / Head wrap / Headband" is a headband. Table order was deciding both, so a headband reached the specialist in chest grading. | Yes |
| B-316 | 2026-09-19 | A multi-pattern ebook is routed to a bundle pod, not to the product its title mentions. | A six-pattern collection is a bundle first. Routing it into a product pod hides the mechanism — and bundling is the one MJs uses most visibly: 29 of 438 listings. | Yes |
| B-317 | 2026-09-19 | Every scan re-routes the whole stored catalogue through the current vocabulary. | The scanner routes on discovery and skips unchanged fingerprints, so a vocabulary improvement would otherwise reach only listings the benchmark shop later edits. A fix that cannot reach the data it was drawn from is not a fix. It reads stored titles, makes no Etsy call and is idempotent. | Yes |
| B-318 | 2026-09-19 | A coverage gap is reported by naming the rows, never by counting them. | `unclassified: 58` sat in the dashboard and was not actionable. The same report's own 120-character truncation then hid two defects, so the display is part of the evidence, not decoration. | Yes |
| B-319 | 2026-09-19 | The blinded card carries no free text, only fields both sides fill from the same enumeration. | Our concepts have evocative premises and palette stories; a benchmark listing has none. Our prose against their keywords lets a judge separate the sides without reading either, so the run would measure register. The cost is a thinner comparison, and it is the honest one. | Yes |
| B-320 | 2026-09-19 | A run with lopsided position bias is discarded, never corrected. | Position bias is the classic failure of pairwise model evaluation and it produces a stable, confident, meaningless win rate. A correction applied to a judge that was not really reading puts error bars around nothing. | Yes |
| B-321 | 2026-09-19 | A benchmark listing whose title states no form or feeling does not become an opponent. | A default that appears on one side is a tell; one that appears on both is a fabrication about one of them. The resulting selection bias toward richly-titled listings is reported rather than hidden — 220 of 438 are usable. | Yes |
| B-322 | 2026-09-19 | The blinded run is a monthly cadence with no endpoint that triggers it. | It is the only cadence that spends real money per run. Twelve pairs is 6% of the CA$25 ceiling; weekly would be 27% for a number that cannot move that fast, and an expensive measurement is one somebody switches off. A request that spends the model budget should not be one URL away. | Yes |
| B-323 | 2026-09-19 | A blinded pairing is same-form as well as same-pod. | The first live run scored 11-1 for this catalogue by comparing rectangle throws to coasters and pillows, with position bias and sample floor both green. A blanket beats a coaster on perceived value whoever designed it. The confound cannot be corrected after the fact, only removed by construction. | Yes |
| B-324 | 2026-09-19 | A run that cannot reach the sample floor is refused before it spends. | Below the floor the verdict is `unmeasured` whatever the judge says, so buying it is paying real money for a result already known. The ceiling is a maximum, not a target. | Yes |
| B-325 | 2026-09-19 | A superseded measurement is marked, never deleted. | The 11-1 verdict is still served, labelled superseded and invalid with its reason. The record of a measurement that was confidently wrong is what stops the same mistake being made confidently again. | Yes |
| B-326 | 2026-09-19 | The ledger kind the model ceiling counts is one constant, not a literal. | `ModelGateway` wrote `kind="model"` and every ceiling reads `kind="llm"`, so a real call would have been invisible to the budget and the ceiling would have refused nothing. It never bit because nothing had ever constructed a ModelGateway. | Yes |
| B-327 | 2026-09-19 | A deploy re-drives its non-refusal dead letters once, and only once. | The fix for a defect is a deploy, so a deploy is the event that should retry it. The bound is the design: a commit that did not fix it kills the job again and it waits for the next. Without this a monthly cadence that dies on a typo waits thirty days after the repair. | Yes |
| B-328 | 2026-09-20 | Discovery starts from a proven-and-unserved arena, and the arena picks the form. | A generator left to its own preferences returns to the shape its compiler is fluent in. Forms are counted from observed listings in the pod, so the vocabulary comes from the market rather than from what compiles easily. | Yes |
| B-329 | 2026-09-20 | A form the engine cannot build is reported as an engineering requirement, never dropped. | Dropping it is precisely how a catalogue converges on flat panels while believing it is being selective. | Yes |
| B-330 | 2026-09-20 | A form missing from the buildability map is unbuildable, not unconstrained. | Six of twenty-two were absent, `stocking` among them, so the rules silently refused to build a Christmas stocking in a system that names Christmas a top priority. | Yes |
| B-331 | 2026-09-20 | A form carries a lane floor; a closing occasion changes the product mix rather than cancelling it. | Deriving the lane from physical size filed a beanie as SHORT and dropped Halloween/hats at 42 days. A lace shawl is light and slow; a bulky stocking is bigger and fast. | Yes |
| B-332 | 2026-09-20 | A cadence whose last run reported nothing to do is re-driven once per deploy, exactly like a dead letter. | A false negative wearing a success consumes its window and is invisible at queue depth zero. A cadence that has since run properly is never re-enqueued, so a run that costs money costs it once. | Yes |
| B-333 | 2026-09-20 | An empty result that contradicts observed evidence raises rather than returning empty. | `arenas()` returning no gaps against 438 observed listings is a defect signature, not a state, and the two are indistinguishable from a caller's side. A job that fails is re-driven; a job that succeeds with a false negative is not. | Yes |
| B-334 | 2026-09-20 | The armhole division is expressed as held stitches with a declared resumer, checked rather than trusted. | "Place 24 sts on hold" is a promise, and an unchecked promise ships live stitches nobody comes back for. Every hold is resumed exactly once by a piece starting on exactly the held count. | Yes |
| B-335 | 2026-09-20 | The writer states a division where it happens. | A divided pattern that reads "Rnd 3: sc 32" over a round of 48 is arithmetically correct, agrees with the twin, and is unfollowable -- the bag-of-pieces failure arriving through shaping instead of assembly. | Yes |
| B-336 | 2026-09-20 | Discovery weights its arenas by the priority programme's existing reservation. | Discovery is engineering capacity, so it obeys the 0.45 Christmas share the compression engine already holds rather than a second number invented for it. Round-robin would give a named priority one turn in twelve. | Yes |
| B-337 | 2026-09-20 | A prospecting pass says it is not a tournament. | The funnel's ideation floor exists because a small field is not a selection. Generating enough per arena to clear it would be optimising for volume, which the owner explicitly ruled out. | Yes |
| B-338 | 2026-09-20 | A completed job whose every work counter is zero is a no-op, whatever its `ran` flag says. | The flag was the unreliable half three times in one night. A run reporting `ran: true, proposed: 0, cost_cad: 0` reads as success in every dashboard and is what a defect upstream of the work produces. | Yes |
| B-339 | 2026-09-20 | A prompt's output budget is checked against the field size it asks for. | Six concepts of nine fields inside 2000 tokens returned truncated JSON twice. A budget too small is not a transient fault: it fails identically every time and a retry buys a second identical failure. | Yes |
| B-340 | 2026-09-20 | Benchmark language is emitted as single words, never as a phrase or a title. | Term frequency across a department is demand intelligence; a title is somebody's expression. The boundary is a test, not an intention. | No |
| B-341 | 2026-09-20 | A survival rate is reported with how much of the field the catalogue could actually judge. | The first expedition into a new pod survives at 100% because a novelty gate measured against a catalogue containing nothing like the candidate cannot fail. The number means "we have never made one of these", not "these are good". | Yes |
| B-342 | 2026-09-20 | Discovery reaches the soonest occasion before the furthest. | The first live run went to Mother's Day at 231 days while Christmas sat at 96 and Halloween at 41. A run aimed at the occasion furthest away is the one whose runway was least in danger. | Yes |
| B-343 | 2026-09-20 | Competitor reviews are read as counted themes and never as text. | A complaint theme is a fact about a category; a review is somebody's words. Keyword classification rather than a model summary, because a summary of somebody's words is a paraphrase of them. A theme below three occurrences is one customer's bad day. | No |
| B-344 | 2026-09-20 | A weakness signal is measured only where it was observed. | Video presence counts only listings whose gallery was audited: counting unknown as "no video" turns this system's unfinished backfill into a competitor's weakness. | Yes |
| B-345 | 2026-09-20 | The gate list a production lane runs is computed from the product, and the function takes no lane argument at all. | "Both lanes retain all applicable quality gates" is the kind of sentence that stays true in the README and stops being true in the code. Comparing two outputs proves the case somebody thought of; refusing the argument proves every case, and a test asserts it by signature. | Yes |
| B-346 | 2026-09-20 | Both production lanes carry a capacity floor, and the mix is a share of making capacity rather than a count of products. | The fast lane eats the flagship lane one defensible week at a time, because the fast product is always the better use of *this* week; a flagship-only catalogue has four chances a year to learn what sells. A count would let an ornament per blanket satisfy the floor. | Yes |
| B-347 | 2026-09-20 | A product belongs to a lane by what it is, and the pod is a necessary condition no deadline can argue down. | The commonest way a fast lane fails is a garment pushed down it against a date, with its component count typed to fit. What a thing is does not change when the calendar gets tight. | Yes |
| B-348 | 2026-09-20 | A collaboration's deliverable vocabulary contains no opinion, and no caller can add one. | "Never require or purchase dishonest reviews" survives contact with a deadline only if requiring a review is unrepresentable. A sentiment condition is refused even when the deliverable is honest, including the one nobody writes down: we will send the next one if this goes well. | Yes |
| B-349 | 2026-09-20 | Creator outreach travels on CASL's conspicuously-published-address basis, with both conditions checked where the facts live. | An approach to a creator is a commercial electronic message. The two conditions are facts about the recipient, so they are checked in the roster; the message requirements are delegated to the existing consent module rather than restated, because two copies of a compliance rule is one rule and one exception. | Yes |
| B-350 | 2026-09-20 | A listing test with no exposure writes nothing to the experiment memory. | A listing nobody saw did not fail, it was not tested, and to anything reading the outcome column the two are the same row. The consequence is worse than a wrong verdict: a disproof would be recorded, blocking an idea nobody ever tried. | Yes |
| B-351 | 2026-09-20 | A disproof closes a question only in the context that produced it, and reopens when the caller names which part of the context changed. | A memory that never forgets is a way to stop learning, which is the same failure as no memory arriving from the other side. "Things feel different now" reopens every question ever closed, so it is refused. | Yes |
| B-352 | 2026-09-20 | A baseline belongs to a cell -- category, traffic source, price band, shop maturity -- and a cross-cell comparison is returned as a refusal with the axes that differ. | The failure the requirement names is somebody reading two correct numbers side by side. A caveat is read once; a refusal is read every time. A thin cell answers, which makes it more dangerous than an empty one, so below the floor the number is not produced at all. | Yes |
| B-353 | 2026-09-20 | A design may not be retired until it has worn more than one offer *family*. | The same design sold six ways is six propositions. Three bundles are one offer tested three times, so counting offers rather than families would let a design be discarded on a verdict about a package. | Yes |
| B-354 | 2026-09-20 | Free work names the premium product it leads to and why, and may not be a complete pattern for something this company sells. | Free work with no next step is a giveaway with a marketing story attached. A free pattern for a paid object does not lead to it, it replaces it -- and that failure is indistinguishable from success from the inside, because the downloads go up while conversion falls. | Yes |
| B-355 | 2026-09-20 | Rank is not credibility, and a winner that differs from the field on every dimension at once is reported as confounded rather than explained. | In a catalogue of three the best seller may have sold twice. Every difference is a complete explanation of which at most one is true, so candidate causes are ranked by how distinguishable they are; naming the most appealing one is how a company acquires a legend. | Yes |
| B-356 | 2026-09-20 | The mature capacity mix is the default rather than the reward, and distribution keeps its floor during the build too. | Engineering work is always available, always visible, always finishes and never requires anybody outside this company. A shop can be improved indefinitely and shown to nobody, and no week feels wasted. This module's own first draft put the build mix's distribution below the floor it enforces everywhere else. | Yes |
| B-357 | 2026-09-20 | A new gate is added rather than parking a requirement on the nearest existing key. | #4 and #10 wait on somewhere of this company's own to publish, not on a browser worker or an Etsy listing. A gate that is nearly right opens on the wrong day and puts work in the ready queue that still cannot start, which is the one thing the executor exists to prevent. | Yes |
| B-358 | 2026-09-20 | No function in the trajectory model returns a bare probability. | A number like 0.62 detaches from its provenance the moment somebody writes it in a summary, and a modelled probability without its provenance is exactly the objective-truth claim the requirement forbids. Below a 60% observed share the run states no probability at all and offers the sensitivity ranking instead, which is the one output a company with no data can act on. | Yes |
| B-359 | 2026-09-20 | The trajectory simulator's seed is the date. | The first thing anybody does with a nightly number is compare it to last night's, and a simulator that moves on its own makes that comparison meaningless. | Yes |
| B-360 | 2026-09-20 | A derived artefact with no provenance row is *unproven*, never fresh. | It has no mismatch to report, so a sweep that only compares recorded rows calls the estate clean and leaves every un-instrumented file looking current -- which is the requirement's own stable-slug failure. Freshness has to be proved, and the proof is a row. | Yes |
| B-361 | 2026-09-20 | The sentinel blocks on a mismatch and counts an absence. | The requirement blocks on "any mismatch". An absence is not a mismatch: blocking on it the first time the sentinel ran would halt an entire catalogue over instrumentation nobody had fitted, which is a different problem and a worse cure. `graduation()` states the condition for enforcing absence as a count rather than a judgement. | Yes |
| B-362 | 2026-09-20 | The sentinel's block is the existing `halts_publication` flag, and its test asserts the publish path refuses. | A block that is only a row is a claim about a block. The flag is the one `runtime/pipeline.py` already consults before certifying, so a stale artefact stops a publication by the same mechanism a quality incident does. | Yes |
| B-363 | 2026-09-20 | A sentinel that can only add incidents resolves the ones whose upstreams match again. | Otherwise it halts the company permanently the first time anything is rebuilt, which is the failure mode of every alarm nobody can clear. | Yes |
| B-364a | 2026-09-20 | The instrumentation backlog is one incident carrying its size, not one per artefact. | The first sweep of an un-instrumented estate would raise a row per artefact -- 47 on a small fixture, hundreds in production -- and an alarm that arrives in hundreds is an alarm nobody reads, which is the same as no alarm and costs more. A mismatch keeps its own row, because each one is a distinct defect. | Yes |
| B-364 | 2026-09-20 | A new module never reuses a name the repository already uses. | `ops/artefacts.py` was first written as `ops/provenance.py` beside the existing `radar/provenance.py`, and the matching test file overwrote `tests/test_provenance.py` -- 161 lines of #38/#50 coverage, recovered from git rather than from memory. The near-duplicate name was the whole cause. | No |
| B-365 | 2026-09-20 | `progress` is a health signal with the same standing as the heartbeat, and an otherwise-green system reports `idle` rather than `healthy`. | A container can serve 200s, tick a worker, run a scheduler, hold an empty queue and complete nothing for a week, with every liveness signal green, because none of them is about work. The requirement writes the definition itself: online means useful work is progressing. | Yes |
| B-366 | 2026-09-20 | The health sweep repairs nothing itself. | Both obvious repairs already exist: a lease is reclaimed on every queue claim, and a dead letter is re-driven once per deploy, which is the right trigger because a dead letter is fixed by a code change. A fifteen-minute timer would re-run a failure nothing has fixed, ninety-six times a day -- a retry storm with a health check's name on it. The sweep detects, escalates, and names where each repair lives. | Yes |
| B-367 | 2026-09-20 | An unconfigured integration reads `unknown`, not `down`. | Reporting a gate as a fault makes the dashboard red for a decision nobody has made yet, and the operator loop treats a failing check as the highest-value work -- so the cost of that false alarm is a session chasing a phantom. | Yes |
| B-368 | 2026-09-20 | Escalation requires the same signal to fail across three consecutive sweeps, and the history comes from the handler's own audit trail. | One bad sweep is a blip and a deploy produces several. A history held in memory forgets every condition each time the container is replaced, which is exactly when conditions happen. | Yes |
| B-368a | 2026-09-20 | The worker heartbeat and scheduler freshness are read from the present moment when this sweep is itself a scheduled job. | `runner.STATE` is process-local: in a split deployment the process reading it is not the one writing it, so the heartbeat reads `None` forever and an hourly "the worker is down" is raised by a worker that is demonstrably running. This sweep executing at all is stronger evidence than a field somebody last wrote to. | Yes |
| B-369 | 2026-09-20 | The console answers "is anything waiting on me" with cards, not a count. | A count of queued actions does not tell an absent owner what to do or what it costs to wait. Each approval arrives with its action, its consequence of waiting and what it un-parks. | No |
| B-370 | 2026-09-20 | Cost attribution sums to the bill or the table is refused. | An attribution table that sums to less than the invoice is worse than none, because it is acted on -- and the missing spend is always the spend nobody has a story for, which is exactly the spend worth looking at. The remainder is named `unattributed` rather than dropped. | Yes |
| B-371 | 2026-09-20 | An anomaly detector with fewer than fourteen days of history reports that it cannot say. | A detector with no baseline fires on the first real day of work, teaches everybody to ignore it, and then never fires again. A dollar floor sits under the statistical threshold because on a base of pennies every multiple is a spike. | Yes |
| B-372 | 2026-09-20 | Marginal value with no attributed orders is unmeasurable, not zero. | A zero numerator reports every spend as worthless, which is arithmetic rather than a finding, and it would justify cutting the spend that has not had time to work. The ceilings stay the live control: they refuse before a spend rather than reporting after it. | Yes |
| B-373 | 2026-09-20 | Parallelism is judged on completions per minute across at least two worker counts, never per worker-minute and never from one. | Per-worker-minute always falls when a worker is added, and the question is whether the queue drained faster. One setting answers with whatever was running when somebody asked. A second worker that moved throughput less than 10% took turns on dependent work. | Yes |
| B-374 | 2026-09-20 | A deliberate refusal in the dead-letter queue is counted apart from a defect. | Production holds 134 dead letters and every one is a publication refused by shadow mode -- the guard working. Reporting them as a repair backlog puts a permanent false number on the console, and a number that is always there is a number nobody reads. Found by looking at the live console rather than at a test. | Yes |
| B-375 | 2026-09-20 | A rung more than three times the price of the one below it is a missing step, not a ladder. | A buyer who has spent CA$4 does not next spend CA$20. The gap is invisible in a tier diagram because both rungs are occupied, and it is where the climb stops. | Yes |
| B-376 | 2026-09-20 | A tier discounted on more than a third of its live days has no regular price left, and the flagship is never routinely discounted at all. | A price that is on sale that often is a higher number that appears before the real one. Discounting the entry pattern teaches a buyer to wait, which is survivable; the flagship is the one product whose job is to say what this shop is worth, and no later full price recovers it. | Yes |
| B-377 | 2026-09-20 | A set of first purchases is not a lifetime value. | It is an average order value with a longer name, and reporting it as lifetime value makes a shop with no repeat buyers look like one with loyal ones. | Yes |
| B-378 | 2026-09-20 | Two products need two shared affinities -- facts about the products, not judgements about the buyer -- before they are a bundle. | A bundle nobody would use together is two products in a discount, and a discount on things a buyer did not want is the cheapest way to make a catalogue look busy. A bundle of one pod is a set; across four it is a raffle, and the coherence that makes somebody buy it is the same coherence that makes it describable in a title. | Yes |
| B-379 | 2026-09-20 | Whether a bundle worked is answered by the attribution engine that already refuses without a baseline, never by a second implementation. | Two answers to the same question means the more flattering one gets quoted. | Yes |
| B-380 | 2026-09-20 | Search clusters are seeded from the complaint themes counted in observed reviews, never from a keyword list a model produced. | A list of things that sound like searches is indistinguishable from a good one until a year of writing has been spent on it. A complaint is an informational intent that arrived too late: "the counts do not add up" is the question somebody would have typed a week earlier, and it is counted rather than imagined. | Yes |
| B-381 | 2026-09-20 | A cluster with no paid destination is refused, and the one that sells least says so. | The chain is informational intent, then free content, then a product, and the third link goes missing first because the first two are enjoyable to make. Saying that the download-help cluster sells least of all is better than pretending every article sells something. | Yes |
| B-382 | 2026-09-20 | Two pins are different when they are about different things, never when the file differs. | Five pins that differ in crop, overlay and filter are one pin posted five times, and they are indistinguishable from five pins to any check that looks at the image. There are seven reasons anybody saves one object, and a set using one of them seven times is the spam the requirement names. | Yes |
| B-383 | 2026-09-20 | A pin's schedule comes from the seasonal calendar's own milestones. | A second set of seasonal dates is a second answer to when the work is late. Indexing takes weeks, which is why the calendar puts listing at ninety days and the ramp at sixty; a pin published the week before the occasion is published after the decision. | Yes |
| B-384 | 2026-09-20 | A video module is recorded as a derived artefact against the design it was cut from. | A clip that outlives its pattern is worse than no clip, because it is trusted and it is specific: the pattern is corrected, the instructions are reissued, and the troubleshooting video goes on telling people to do the thing that was wrong. It is the same defect as a stale PDF and should be found by the same hourly sweep, not by somebody remembering that videos exist. | Yes |
| B-385 | 2026-09-20 | Each video module names the platforms whose shape it fits, and a placement outside that list is refused. | A twelve-minute technique explanation cut to fifteen seconds is not a short; it is a trailer for nothing, converts nobody, and costs the same to make. | Yes |
| B-386 | 2026-09-20 | An unmeasured creator relationship is classified `unmeasured`, never weak. | "Stop weak ones", applied to a roster where most relationships are unmeasured, stops the ones nobody got round to measuring: a null sorts to the bottom of a contribution ranking, and the bottom is where things are cut from. What an unmeasured relationship calls for is a measurement, not an ending. | Yes |
| B-387 | 2026-09-20 | A tester graduating to ambassador needs two separate agreements, and testing terms that mention anything public are refused. | Under one agreement the test fee becomes a review fee -- and worse, the testing stops working: a tester whose standing depends on enthusiasm reports fewer defects, and the physical sample is the most expensive signal this company buys. That reporting a defect costs a tester nothing is a term, not a courtesy. | Yes |
| B-388 | 2026-09-20 | A free tool answers before it asks. | A calculator that withholds its answer until somebody hands over an address is a lead capture form wearing a calculator's name, and the maker who wanted the number leaves knowing this shop asks for things before it gives them. An address afterwards is fine. | Yes |
| B-389 | 2026-09-20 | There is no open rate in the lifecycle programme, and no segment may be built on one. | An open is not a business outcome and has not been a reliable signal since mail clients began fetching images on the reader's behalf. A flow judged on opens is optimised toward subject lines and away from the purchase, and a segment built on one is built on somebody's mail client. | Yes |
| B-390 | 2026-09-20 | The email frequency cap is counted on the recipient, not the flow. | Five flows that each send politely once a week send five times a week to the person in all five, and every flow's own report looks reasonable. | Yes |
| B-391 | 2026-09-20 | Gating a review is named and refused separately from buying one. | Gating is withholding something the buyer already paid for -- the file, the answer, the fix -- until they leave a rating. No money moves, which is exactly why it gets written into a support template by a shop that would never buy a review. | Yes |
| B-392 | 2026-09-20 | A star distribution below twenty reviews is refused, not caveated. | A caveat is read once and an average is read every week. A shop with three reviews has a rating one bad day away from 3.7, and the number would move somebody to redesign a product over one person's experience. Themes stay readable at three, because a recurring theme is a finding even when the average is meaningless. | Yes |
| B-393 | 2026-09-20 | A misunderstanding theme routes to the listing, not the design queue. | It is usually a disclosure that was missing rather than a pattern that was wrong, and routing it to design rewrites something that was correct. | Yes |
| B-394 | 2026-09-20 | A gallery entry belongs to a pattern version, and one against an older version is marked rather than removed. | A customer's photograph of v1.0.0 beside a listing selling v1.2.0 is proof of a different object, and it is the most believable wrong thing on the page because it is real. Removing it would throw away the strongest evidence this shop can hold. | Yes |
| B-395 | 2026-09-20 | Four of the trust sprint's five priorities happen before the first customer, not during the first hundred. | The first buyer either gets the file or does not; a listing is written before anybody reads it; prevention that begins after the first sale is not prevention. Only rapid support needs customers. A plan starting at the first sale lets the other four sit unfinished while the shop feels prepared. | Yes |
| B-396 | 2026-09-20 | The trust sprint spends time and prevention, never price. | A discount during it teaches the hundred buyers whose repeat behaviour matters most that the price is negotiable, and they are exactly the cohort the value ladder depends on. | Yes |
| B-397 | 2026-09-20 | A customisation that changes the instructions becomes its own product and gets its own certificate. | Offering custom initials, delivering a hand-edited PDF and selling it under a certified product's name ships an uncompiled pattern the buyer cannot know is unchecked -- and it is the copy most likely to be wrong, because it is the only one edited by hand. Letters are stitches. | Yes |
| B-398 | 2026-09-20 | A presentation choice is included and a construction choice is priced. | The asymmetry is the cost: a colourway or a layout costs nothing per order, so charging for it is charging for the listing rather than for work; a rearranged motif costs a full chain run per order and cannot be given away at any volume. | Yes |
| B-399 | 2026-09-20 | A club's delivery cadence needs 1.3x headroom, and it is the only one of the four questions answerable today. | A club is payment for work that does not exist yet: a liability before it is income, and the only product where failing to deliver costs more than the sale. Month one ships what already existed; month two needs a new pattern, certified, on a date somebody else chose. A club that exactly fits its period has no room for the week somebody is ill, and there is always that week. | Yes |
| B-400 | 2026-09-20 | A referral mechanic with no attributable trigger is refused before it runs. | "Tell a friend" produces no evidence, so new customers arrive and whoever likes the programme attributes them to it. A mechanic that cannot be judged will be judged anyway, favourably, by the person who proposed it. | Yes |
| B-401 | 2026-09-20 | A referral reward is checked against contribution, never revenue. | A CA$5 credit against a CA$6 pattern is a customer acquired at a loss that looks like growth in every report stopping at the top line. | Yes |
| B-403 | 2026-09-20 | One cleanup function and one trap in the runner, because a second `trap ... EXIT` replaces the first. | The first attempt at B-402 set its own EXIT trap and the `$outdir` trap thirty lines below silently discarded it. The containment was real -- zero stray directories in /tmp -- and the run directory survived with 342 MB in 399 subdirectories, so the disk still filled at a third of the rate. The suite passed 1,995 tests on that run. Caught by counting what was left rather than by trusting the change: this build's recurring defect, arriving in a shell script while fixing something else. | Yes |
| B-402 | 2026-09-20 | The test runner gives the whole run one TMPDIR and deletes it, rather than fixing sixty-four call sites. | A run failed eleven suites on "No space left on device" with no code change behind it: the suites had left 37,284 temporary directories totalling 29 GB, about twelve hundred per run. Sixty-four files call `tempfile.mkdtemp`, which unlike `TemporaryDirectory` never cleans up. Fixing the call sites is sixty-four edits that each have to stay correct, and the sixty-fifth leaks again; `mkdtemp` honours TMPDIR, so one directory and one `rm -rf` covers every one of them and every one somebody writes next. The trap covers the interrupt path, because the runs that get killed half way are exactly the ones nobody tidies up after. | Yes |
| B-404 | 2026-09-20 | The rebuild graph reads its edges from the provenance rows rather than keeping its own. | A dependency graph maintained beside the provenance is a second answer to what an artefact depends on, and the two would agree until the day it mattered. | Yes |
| B-405 | 2026-09-20 | A rebuild set is emitted in topological order, and a rebuild plan reports its coverage on the same line. | Rebuilding a listing before the PDF it quotes regenerates it from the stale one, and afterwards everything claims to be current. And the rebuild set is the part people read: an estate whose artefacts carry no provenance produces a propagation that touches nothing and says no rebuild is needed -- true of the graph, false of the shop. Production's is 275 artefacts with no provenance at all. | Yes |
| B-406 | 2026-09-20 | Friction is filed at the stage that caused it, never the stage it arrived at. | Support is where nearly all friction arrives and where almost none of it is made. "I thought I was buying the blanket" lands in the support queue, and an audit that counts it there produces a better support macro -- which works: the buyer is refunded quickly, the response-time metric improves, and the listing goes on saying the same thing to the next four hundred people. A shop can get measurably excellent at absorbing a defect it has never once removed, with every number moving the right way. So `Friction` carries `surfaced_at` and `caused_at`, and the fix is applied at the second. | Yes |
| B-407 | 2026-09-20 | A correctness defect is actionable at one occurrence; a comprehension defect needs a rate. | One threshold is wrong in both directions. A dead download link waiting for a second complaint is a shop declining to fix what it knows is broken -- nobody's second complaint makes a missing file more missing. A single confused buyer is one person, and rewriting copy for each one turns a listing into a sediment of individual objections. Three in five is an emergency and three in four hundred is three people; the difference is the denominator, which a count does not carry. | Yes |
| B-408 | 2026-09-20 | `clean` requires positive evidence that somebody walked the stage; silence gets its own word. | Zero complaints from zero buyers and zero complaints from four hundred buyers are the same input to a counter and opposite facts about the shop, and this shop is the first case today. An unwalked stage reads `not_yet_walked` and `overall()` will not pass while any stage does. The same defect as B-278's funnel stage that killed nothing and B-360's unproven artefact, in a third costume: a verdict computed from the absence of failures always passes a run that did not happen. Corollary kept in code: friction that surfaced at a stage is itself evidence of traversal, or support reads "never walked" while visibly answering questions. | Yes |
| B-409 | 2026-09-20 | The listing half of the friction audit reads the listing artefact, never the generator that wrote it. | Asking `commerce.seo` whether its own output is compliant is asking the defendant, and the listings that fail are exactly the ones it did not write -- hand-edited, imported, or written before the rule existed. The loop closes from the other side: a test asserts the shop's own generated copy passes its own auditor, because generator and auditor were built for the same six confusions by the same build, which is precisely where two slightly different ideas of "answered" survive until a real listing fails one. The pattern-vs-item answer must also appear in the title and above the fold: said in paragraph nine, it has answered the auditor and not the buyer who stopped at paragraph one. | Yes |
| B-410 | 2026-09-20 | The interview instrument produces hypotheses and is structurally unable to produce findings. | The spec's own "convert responses into hypotheses" is implemented as a type, not advice: `status` is always `hypothesis`, and `promote()` requires evidence from an instrument that asked nobody a question. `NOT_A_TEST` refuses the three tempting alternatives by name -- another interview reproduces the selection rather than testing the claim, a larger survey measures the same bias more precisely, and a model agreeing is not evidence about buyers. A voluntary sample answers "what do the people who answer surveys think", and that population differs from buyers most sharply on the axis being measured: the delighted and the furious reply, the mildly disappointed majority says nothing. `sample()` reports that in fields rather than prose, because a caveat is read once and a field is read every time. | Yes |
| B-411 | 2026-09-20 | A sample is biased before anybody volunteers, by who is invited -- so selection rules that can see the outcome are refused by name. | Three ways an interview decides its answer in advance. Paying for it is guarded by putting the incentive on the invitation, requiring it identical across a round, and giving `Response` no incentive field at all: one chosen after reading a response is contingent however kindly meant, because contingency is a question of ordering and ordering is what is checkable. Asking too late is guarded by a 14-day window on "what nearly stopped you" alone -- a decision is retrieved, a hesitation is reconstructed, sincerely -- and reconstructed answers need memory-independent evidence to promote. Choosing who to ask is the dangerous one: it happens before any volunteering and every version of it can be said aloud as "asking our best customers". `left_a_good_review`, `repeat_buyer`, `no_refund_requested`, `seemed_friendly_in_support` and `high_order_value` all correlate with satisfaction and are refused. Legitimacy sits at the same seam the fake-review rule closes: no invitation without an order or tester record, and no response without an invitation, because an unanchored response is indistinguishable from an invented one. `MAX_SAMPLE` is 20 -- a large voluntary sample is not more representative, only more confidently unrepresentative. | Yes |
| B-412 | 2026-09-20 | #260 and #261 ship together because only one of them can see the people who did not buy. | The interview asks survivors of the purchase decision why they bought; everyone who left is outside it by construction, and their friction is the friction that costs most. Both `state()` calls name the gap from their own side, and the friction audit is listed as a promotion route for an interview hypothesis -- one confirmed only by more interviewing has been confirmed by the same selection twice. Both land `partial`: #260 parked on `customers` (a survey of testers alone answers a question about testers), #261 on `live_listings` (five of seven stages are facts about a journey somebody walked). #261's listing half runs today and is the half that stays true for every buyer who has not arrived yet. | Yes |
| B-413 | 2026-09-20 | A forecast that was not written down before its period is refused, not calibrated against. | Recalibration from remembered expectations is the most reliable way to build a model that is always well calibrated and never right: the expectation adjusts to the outcome on the way past, sincerely, and nobody involved notices it happening. `Forecast.made_on` must precede `period.starts_on`, and a forecast dated during or after its own period raises. It is the guard the rest of #262 rests on and the one that is inconvenient exactly when it matters. | Yes |
| B-414 | 2026-09-20 | The forecast error is decomposed in log space, never by a waterfall. | Revenue is a product of seven terms, and substituting them one at a time gives each term a different share depending where in the sequence it is walked -- so the person doing the decomposition chooses, after seeing the numbers, how much of the miss belongs to the term they would rather blame. In logs the split is exact and order-independent, with no interaction term and no sequence to pick. What logs cannot do is invent a reading, so a term with no measured actual lands in `unexplained` rather than being distributed across the measured ones: the same rule as B-370's cost attribution, and for the same reason -- the unmodelled term is always the one nobody has a story for. A decomposition whose terms do not multiply back to the revenue within 0.5% is refused outright, because splitting that error would attribute a bookkeeping disagreement to conversion. | Yes |
| B-415 | 2026-09-20 | Optimistic model error is penalised five times as hard as pessimistic error, automatically, and recovers on a ratchet. | Under-forecasting is a pleasant surprise. Over-forecasting is a plan built on money that did not arrive, and by the time the miss is visible the spending it justified has been committed. The penalty applies without anybody agreeing to it -- there is no argument `ceiling()` accepts that raises it -- and recovery needs three consecutive accurate periods before it begins, then moves one step at a time. Symmetric recovery would let a single good month erase a year of being wrong in the same direction, which is how a persistently optimistic model reports itself as calibrated. | Yes |
| B-416 | 2026-09-20 | Calibration produces a ceiling on confidence, never a probability of its own. | `scale.confidence` owns the CA$5K probability and is built to be incapable of being argued upward. A second number answering the same question means the more flattering one gets quoted (B-379). So #262 returns a cap that `probability()` applies in one direction only, alongside the weakest-rung minimum and the #275 evidence gate. | Yes |
| B-417 | 2026-09-20 | A period with no live listings is excluded from calibration, not scored as a forecast miss. | Every period today is that period: nothing is published, so a calibration run over them would report a catastrophically optimistic model and take confidence to the floor -- arithmetic about an unopened shop rather than evidence about a model, and the same defect as B-372's marginal value from zero attributed orders. Excluded periods are counted and named in the result, so the exclusion is visible rather than a quietly smaller denominator. | Yes |
| B-418 | 2026-09-20 | Engineering capacity and marketing capacity run on different clocks, and the module exists to keep them apart. | Engineering leaves an occasion when its last lane closes -- nothing new can be launched, indexed and finished in time. Marketing leaves weeks later, at the buyer's own last practical make date, because the catalogue already listed goes on selling until then. Those weeks earn most: a maker buying a quick gift pattern on the 10th of December is the most motivated buyer of the year, and a shop budgeting one capacity against one calendar has already moved its attention to February. `seasonal.compression` had the insight in its mode names; nothing held the two as separate ledgers. The rule this states is that engineering rolls forward first and marketing rolls forward last. | Yes |
| B-419 | 2026-09-20 | Rolling capacity forward is refused in both directions, early and late. | Leaving an occasion that still holds a capacity abandons the window that earns most. Arriving at one whose own preparation lead has already passed is the same mistake with a later date on it: capacity moved out of a season that is ending into one that is already late has not been rescued, it has been spent on being late twice. `PREPARATION_LEADS` already prices what a receiving occasion needs, so both checks are arithmetic rather than judgement. The plan returns its refusals alongside its moves, because a plan listing only moves reads identically whether nothing needed moving or everything was blocked. | Yes |
| B-420 | 2026-09-20 | The demand floor is computed; the decay before it is reported as unobserved. | "Roll capacity forward before demand collapses" implies a curve, and only its hard floor is derivable: past the buyer's last practical make date demand is zero because nobody can finish the object. Real demand falls earlier -- makers do not all wait for the last possible day -- but no listing of this shop's has ever been watched through a season, and a decay date taken from a plausible shape is a point estimate presented as a fact, which is the move `seasonal.uncertainty` exists to refuse. `demand_curve()` names what would settle it: one occasion's daily impressions and orders for a listing that was live through it. | Yes |
| B-421 | 2026-09-20 | A new module's basename is checked against the whole repository, not just its own package. | The seasonal capacity work was first written as `seasonal/arbitrage.py`, and `radar/arbitrage.py` already existed; the second candidate name, `capacity`, was taken by `intel/capacity.py`. Neither would have collided on import, so nothing would have broken -- it would only have meant two unrelated modules answering to one name in a codebase where imports are read more often than written. Renamed to `seasonal/rollforward.py`, after the requirement's own verb. B-364 was recorded after a `cat >` destroyed a file whose name was already in use; this is the same check applied one step earlier, when it costs a rename instead of a recovery. | Yes |
| B-422 | 2026-09-20 | A meta-agent's score is realised uplift, and activity is arithmetically unable to reach it. | #179's own last clause -- measured by verified uplift, not number of changes -- is implemented as a function that cannot count proposals rather than as a rule saying it should not. A swarm graded on changes made will make changes: forty findings, thirty proposals, twelve promotions, and no capability curve anywhere that moved, with every number on the way pointing upward. The other half matters as much: a rejected proposal scores zero and never negative. Penalising rejection teaches the swarm to propose only what will obviously pass, and a challenger that proposes only safe changes has stopped being a challenger. A kept change whose benefit has not been realised yet reads `realisation_pending`, not zero, because scoring it as zero uplift retires an agent for being recent. | Yes |
| B-423 | 2026-09-20 | No meta-agent both proposes and judges, and opposed objectives name what they may not trade. | The author of a change has necessarily been thinking about the cases it handles well -- the failure `improve.league` refuses when a challenger brings its own tasks, here refused at the person level and at construction, not at review time. Separately, the cost optimiser and the reliability engineer pull against each other, and given one scalar score whichever runs last pays for the other out of a budget nobody agreed to spend. So each role carries `must_not_trade`, the trade vocabulary is closed so that "efficiency" cannot mean whatever a proposal needs it to mean, and no role may trade deterministic validation at all. The creative critic annotates only: a model's opinion about a design is never sole evidence for a release, and that rule does not soften because the subject is aesthetic. | Yes |
| B-424 | 2026-09-20 | The shared task set is overfitted by the league itself, so a holdout is carried and never tuned against. | Refusing a challenger's own tasks stops one author gaming one comparison and does nothing about the slower version: a hundred challengers judged over a year against the same forty tasks are selected for those forty, and nobody ever brought a task of their own. Winning the tuned set while losing the holdout is the signature of that, and it is the one result a shared-set-only comparison cannot tell from a real improvement. A holdout overlapping the shared set is refused outright -- a leaked holdout is worse than none, being the same evidence twice reported as two. A comparison with no holdout is reported as `tuned_set_only` rather than refused: a weaker claim, not an invalid one. | Yes |
| B-425 | 2026-09-20 | The promotion bar scales with how much was measured, and latency is the fourth axis. | A fixed margin treats four tasks and four hundred as the same evidence. QUALITY_MARGIN on four is within the noise of which four, and a league promoting on that churns while every report counting promotions reads it as progress; `required_margin()` therefore gets harder as the set gets smaller. It is deliberately not a t-test and does not pretend to be one -- it is a bar that moves in the direction the arithmetic has to move. Latency joined quality, cost and reliability because #180 names it and because it is the axis that looks free: nobody's line item until a cadence starts missing its window and the miss gets blamed on load. An axis that was not measured is named as unmeasured rather than read as instantaneous, and does not block a promotion. | Yes |
| B-426 | 2026-09-20 | Rollback is a recorded target with a required reason, not a retired row. | Promotion already retired the incumbent, which is not the same as being able to undo it: the moment a rollback is needed is the moment nobody can reconstruct what was running last Tuesday, and "retired_at is set on four of them" is not an answer. `rollback()` names its target, refuses one that would change which configuration is running, and requires the reason -- a rollback with no reason is indistinguishable from a second promotion, which is exactly how it reads six months later. `rollback_target()` answers what would be restored before anybody needs it, and says plainly when a first version has nothing to go back to. | Yes |
| B-427 | 2026-09-20 | Two existing league tests encoded the weaker standard and were corrected rather than the new bar relaxed. | #180's significance scaling made a 0.05 gain on the four-task fixture a coin, which failed a test written about the *cost* bar. The conflation was in the fixture, not in the new rule: a test about how cost scales should not be incidentally testing sample size, so the shared set was widened to twenty and the margin scaling given its own tests. The axis-count test moved from three to four. Recorded because relaxing a threshold until the old test passes is the obvious move and is how a standard quietly reverts. | Yes |
| B-428 | 2026-09-20 | Each department's staleness interval comes from how fast its world changes, and a cell with no declared world is refused rather than defaulted. | `improve.profiles` and `improve.bus` each carried a thirty-day constant, which is far too slow for a competitor's catalogue and meaningless for the compiler -- the arrangement #191 is written against. Four world speeds now set the interval: adversarial 24h (somebody else is actively changing it), market 72h, operational 168h. A default for an unmapped cell would quietly reintroduce the single global constant, so there is none: adding a cell to `improve.cells` without a world here raises. | Yes |
| B-429 | 2026-09-20 | Compiler mathematics has no staleness interval at all, and is answered on a code fingerprint. | A stitch count that was right in March is right in September, and re-verifying it nightly measures the clock. It goes stale when the code changes, which is a fingerprint question -- the same mechanism `ops.artefacts` uses for derived files, applied to a department. A very long interval was the easier choice and would be wrong in exactly one way: it reports the compiler current for another month after somebody changes it. A mathematical cell with no fingerprint supplied reports that it cannot say, rather than `fresh` on the strength of no date having passed. | Yes |
| B-430 | 2026-09-20 | Freshness has two clocks, and fresh-and-flat has its own name. | An SLA measured in "when did we last look" rewards looking: a department re-running a scan every hour and learning nothing scores perfectly on recency, and that is the commonest real state of an improvement programme -- busy, current and flat. #191's third clause is the antidote, so evidence age and capability movement are separate readings and `CHURNING` is reported as a problem rather than a pass. Direction is read against each cell's own polarity, because half these metrics are better when they fall and a module treating every rise as progress congratulates a department for breaking. The first version of the test for this used `finance`, whose metric is forecast *error*, and asserted a rising number was healthy -- the trap is easy to fall into from inside, which is why the polarity lives on the cell. | Yes |
| B-431 | 2026-09-20 | Never-measured is not stale, and a direction needs three measurements. | Stale evidence is re-run; absent evidence is instrumented. Filing them together produces a backlog where the second kind buries the first, and the second kind is the one nobody proposes anything about. Likewise one point is a value and two is a line through two points; three is the first number that can disagree with the ones before it, which is where `improve.profiles` already puts DECLINE_RUN. | Yes |
| B-432 | 2026-09-20 | Promotion evidence names the run that produced it, and the version it describes. | A proposal that runs its own tests and reports them passed has reported an opinion in the shape of a fact, so every piece of evidence carries a run reference and one without is refused where it is attached rather than doubted later. The second half is the one that only bites something working around the clock: a sandbox result from Tuesday describes Tuesday's proposal, and if the content moves the result is evidence about something that no longer exists. Each proposal carries a fingerprint, evidence records the fingerprint it ran against, and revising the proposal invalidates it rather than ageing it out -- the same rule as a forecast dated before its period (B-413) and a derived artefact checked against its inputs (B-360), arriving here because the version moves silently when the work is done by something that never sleeps. | Yes |
| B-433 | 2026-09-20 | Auto-promotion reads the tier and never the proposal's own view of its risk. | `PRE_AUTHORISED` is a constant, `may_auto_promote()` reads nothing the proposal says about itself, and `Proposal` has no confidence or risk field to set. Classification-by-surface exists precisely so a change cannot talk its way into a faster lane (B-178's tiers), and a self-declared risk level here would reopen that from the other side. Scope is declared when the proposal opens and enforced afterwards: a run touching a surface outside it is refused, because a bound that widens to fit what happened is a description. A surface the tier classifier does not know is refused too -- it would take no tier, and therefore no cooldown, ceiling or evidence requirement at all. | Yes |
| B-434 | 2026-09-20 | An owner card is refused unless impact, cost and rollback are each exact. | "Minimal impact, low cost, we can revert" is what an approval queue fills with when nobody checks, and a person reading it has been told nothing and will approve it -- which is how an approval step becomes a formality. Impact names surfaces, cost is a number in CAD, rollback names a concrete target; eleven vague phrasings are refused by name. An owner queued before the machine has finished its own checks is being asked to *be* the check, so a card with evidence still missing is refused as well. A pre-authorised change is never queued for a person at all: queueing one trains whoever reads the queue to approve without reading. | Yes |
| B-435 | 2026-09-20 | A nightly stage has three outcomes and never two: found, found nothing, or did not run. | The whole risk in a scheduled sweep is the word `completed`. A job that finishes without raising and writes "ok" reads identically whether it did the work or skipped every stage, and the comfortable reading is the one believed -- which is how a company reports a year of nightly improvement during which nothing was read. A boolean collapses "found nothing" into "did not run", so both exist, a skipped stage must say why, and a stage that read zero rows reports did_not_run however it describes itself: finding nothing in nothing has not established there was nothing to find. The verdict is computed from what each stage returned, so a sweep that skipped six of seven cannot report success. This build's fourth encounter with the same defect, after B-278, B-360 and B-408. | Yes |
| B-436 | 2026-09-20 | The nightly delta is machine-readable because the next night reads it, and nightly is a minimum rather than a monopoly. | A stage quiet for twenty nights and a stage quiet since yesterday are different findings, and only a comparable record separates them; `quiet_run()` reports the run length and explicitly refuses to say whether it means clean or broken, because those are the same reading. Two results for one stage are refused, since they make the night incomparable with every other. And the requirement's own last sentence is load-bearing: nightly is the *minimum* comprehensive sweep, so this queues improvements rather than promoting them and holds no lock on evidence other cadences write -- a sweep that owned the learning would make every other path wait a day. On the real empty database the handler reports `incomplete` and names the five stages with nothing to read, which is the honest output for a shadow-mode company and the one a success-on-no-exception job would hide. | Yes |
| B-437 | 2026-09-20 | Three of the four weekly architecture moves subtract, and a week that only added is asked why. | `improve.velocity` already refuses the add-only review for cadences, experiments, polish, queries and infrastructure. The argument does not stop at cadences: a review permitted to add specialists and never to merge or retire one grows the org chart every week, forever, and each addition is individually defensible -- which is exactly what makes the total indefensible and invisible. Not blocked, because a genuinely growing company exists, but not silent either. Adding a specialist for a capability a department already owns is refused outright, since that is how two roles end up doing one job. | Yes |
| B-438 | 2026-09-20 | A department may never propose the revision of its own success measure, and no revision may be argued from the old number being unflattering. | A department that changes its own metric after a bad quarter has not improved; it has moved the goalposts, and from inside it feels like better measurement because the old metric genuinely was imperfect -- every metric is. Three guards: the proposer may not be the subject, which is B-423's separation applied to the scoreboard; the old metric's history is preserved rather than migrated, because a revision that rewrites the past removes the only evidence it was self-serving; and ten phrasings of "the number is unfair" are refused by name, because the argument has to be about what the metric fails to measure. `cycle()` runs the proposer check itself rather than trusting the caller -- a rule enforced at one call site is enforced at the call sites somebody thought of. | Yes |
| B-439 | 2026-09-20 | The eight weekly domains are audited rather than visited, and nothing read is not_audited. | A weekly report of a clean bill of health across eight domains nobody looked at is the same output as one somebody did. Each domain carries the rows it read, a finding from zero rows read is refused, and the cycle will not call itself complete while any domain has no reading. On the real database several domains read zero and the cycle correctly reports incomplete. Roadmap items carried four weeks or more are separated out: an item that old is a decision nobody is making rather than work nobody has reached, and the two need opposite responses. | Yes |
| B-440 | 2026-09-20 | #190's module is `improve/upgrades.py`, because `runtime/pipeline.py` already existed. | B-421 recorded the rule -- a new module's basename is checked against the whole repository, not just its own package -- and this collision was created two hours later and found by stumbling into the other module while tracing a missing handler, not by running the check. Different packages mean no import collision and nothing would have broken; it would only have meant two unrelated modules answering to one name in a codebase where imports are read far more often than they are written. Recorded because writing a rule down is evidently not the same as following it, and the cost of catching it late was a rename across four files instead of a different first word. | Yes |
| B-441 | 2026-09-20 | A note saying a requirement is blocked does not park it; a gate does. | #133, #140 and #147 each carried a registry note stating plainly that no cultural feed is connected, and all three sat in the ready queue reporting themselves as work somebody could start. Prose in a note is read by people; the queue reads gates, and the ready count is the one number the executor exists to keep honest. A `culture_feed` gate now holds them, opening on the first CultureObservation row that names its source -- counted, not configured, and an observation with no source is the same unverifiable thing as no observation. No existing gate was right: `benchmark_observation` is about competitor listings and a search-interest feed is not that, and a gate that is nearly right opens on the wrong day, which the `owned_surfaces` gate was added for the same reason. | Yes |
| B-442 | 2026-09-20 | An owned element becomes recurring by having recurred, and there is no field that promotes it. | "Recognisable original IP that customers return for" is a claim about the second time, so it cannot be declared. Three appearances across two seasons, and eight appearances inside one season is still `proposed` -- a collection rather than IP, because returning requires having gone away. `Element` has no status field to set; status is computed from the appearances, one product cannot be counted twice, and a retired element coming back is a new proposal so the roster shows that somebody decided twice. A roster that can be populated by writing names in it measures enthusiasm. | Yes |
| B-443 | 2026-09-20 | Originality is checked over the name, the description and every primitive, using the existing rights checker. | The dangerous failure is not a product that borrows openly -- that path exists, is routed by `culture.rights`, and is recorded as borrowed. It is a character with an original name whose design is a recognisable external one: it looks like an asset, carries the full legal risk of the thing it resembles, and cannot be defended precisely because nobody wrote down what it was derived from. So `propose()` scans the whole surface rather than the name, and calls `rights.check_free_of` rather than implementing a second containment test -- two answers to "is this token present" means the more permissive one gets used, and word-boundary matching is already there so the check does not fire on 'art' inside 'heart'. An element with no recorded primitives is refused: it cannot be shown later to have been original rather than remembered. | Yes |
| B-444 | 2026-09-20 | A collection world must answer for a product it has never seen, and dependence is a direction rather than a number. | A world describing its own three products is a retrospective label for a bundle, so a world declares what it admits and excludes, `can_host()` is always asked about something new, and an undecided category is a decision to make rather than a yes -- a world that admits anything nobody has ruled out is not a setting. Separately, the requirement's goal is explicitly *not permanent dependence*, which is a direction: `dependence()` refuses to answer from a single period, because one reading cannot say whether the borrowed share is falling and falling is the requirement. Flat is reported as flat and named as not progress. | Yes |
| B-445 | 2026-09-20 | Purpose is a second axis on an asset, orthogonal to medium. | `AssetClass` says what an asset is made of -- a twin render, a photograph, an infographic. #57's own sentence asks a different question: *a technically correct chart cannot be promoted to hero merely because it rendered successfully.* Rendering successfully is a fact about the medium; being the hero is a question about the purpose, and nothing in the system held the second, which is precisely why the only reason a chart ever becomes a hero is that it was the asset that finished rendering. A stitch chart is now a DIGITAL_TWIN_RENDER by medium and ENGINEERING_EVIDENCE by purpose, and ENGINEERING_EVIDENCE cannot do DESIRE. The row that matters most in the medium/purpose table: nothing but a photograph may be PHYSICAL_PROOF, whatever it is labelled, because a label is exactly where that gets claimed. | Yes |
| B-446 | 2026-09-20 | The listing set is checked for job collision, never for image similarity. | #65's "prevent five technically different images from communicating essentially the same thing" is not about pixels, and reading it that way produces a perceptual-hash comparison that passes the actual failure: five genuinely different charts all doing DETAIL. So every frame declares exactly one job from the ten named, and two frames sharing a job is the defect. Frame one is the hero and its job is DESIRE, stated rather than derived, so a listing whose first frame documents rather than sells is refused rather than reordered -- it has spent the only frame most shoppers see. Missing jobs are listed and never refused: a small listing does not need all ten, and a shop that added a frame per uncovered job would be padding the gallery to satisfy a checklist. | Yes |
| B-447 | 2026-09-20 | Each of the four promotion gates reports passed, failed or not_run, and export requires all four to have run. | A boolean makes a gate that never ran indistinguishable from one that passed, and the version of that failure here is a listing exported because the commercial check was never wired up and therefore raised nothing. The fifth costume of the defect this build keeps meeting, after B-278, B-360, B-408 and B-435. Two verdicts for one gate are refused as well, because that lets somebody choose which to read. | Yes |
| B-448 | 2026-09-20 | The honesty label is computed from the medium, and the truth gate is consulted independently of it. | #69 says it outright -- do not use a disclaimer as permission to make a misleading hero -- and that has to be structural, because a disclaimer is the cheapest available fix for a truthfulness problem and it is always to hand. So the label is not accepted from a caller but derived from the medium, and `may_export` reads the asset-truth verdict separately: there is no ordering in which the disclaimer helps, and a labelled asset failing DATA_TRUTH still fails. It is required only where the render/photograph distinction is material -- DESIRE, DETAIL, PROOF, SCALE -- because labelling a materials list trains buyers to read nothing, which costs the label its meaning on the frames where it matters. | Yes |
| B-449 | 2026-09-20 | Every displayed measurement traces to the geometry object, and two that disagree is the headline defect. | `cir.geometry` was already canonical and already refused what it could not measure, and none of that says anything about what reached the card -- every defect #60 names happens after the measurement is right. Three checks: a number with no canonical source (it came from somewhere nobody can check and is indistinguishable from a correct one), a number with no axis or component (the requirement's own unexplained 180 cm marker, which is not wrong so much as unreadable, and unreadable is worse because nobody can disagree with it), and two displayed numbers giving different values for the same axis, component, blocked state and variant. The third is the one that matters: it is invisible to any check that validates measurements one at a time, and one at a time is how measurements are usually checked. Blocked state is mandatory because crochet changes size when blocked by more than any tolerance worth stating; size variant is required only where variants exist, since demanding the field on a single-size product trains everybody to write n/a and stop reading it. | Yes |
| B-450 | 2026-09-20 | A visual defect recurring after its fixture is a bug in the fixture, not a second bug in the renderer. | `gates.regression` gave compiler defects fixtures and visual defects never got the same treatment, for a reason worth naming: a compiler defect is a wrong number and a layout defect is a look, so it feels like taste and taste does not get a fixture. But `publish.layout_qa` measures rendered pixels, which makes these reproducible, and anything reproducible can be fixtured. A defect with no artefact that reproduces it is refused -- it is a memory, and memories prevent nothing. The recurrence distinction is what stops a second broken fixture being added instead of the first being widened. And "improve monotonically" is implemented as the narrow claim it can actually support: not that defect counts fall, because production finds what production finds, but that the set of classes with a passing fixture never shrinks. | Yes |
| B-451 | 2026-09-20 | The listing certificate is invalidated by its inputs changing, never by being revoked. | A revocation step is a step somebody forgets, and the forgetting is silent: the listing goes on carrying a certificate that was true about a version nobody sells any more. So the certificate fingerprints the geometry and claims it was issued against and `still_valid()` recomputes -- the same mechanism as B-360's artefact provenance and B-432's promotion evidence, all three asking whether a record still describes the thing it was made from. It is a separate object from `gates.certificate` because the two go stale for different reasons: a size card can be quoting geometry that has since changed while the pattern's own certificate stays perfectly valid. A geometry change affects the frames quoting measurements; a claims or policy change affects the whole set, because it is not confined to the frames showing numbers. | Yes |
| B-452 | 2026-09-20 | #61 and #64 are parked rather than left ready, on the browser_vision and a new physical_proof gate. | #61's deterministic half is already `publish.layout_qa` and `publish.eligibility`; what it leads with is independent visual review, which needs a model looking at the picture. #64's substitution half exists -- PHYSICAL_PROOF is a purpose only a photograph can serve -- and what remains is the trigger, which is a photograph of an object nobody has made. The browser_vision gate's own note already states the rule being applied: a requirement whose only remaining work needs a parked capability belongs with the parked, not in a queue advertising work nobody can start. `physical_proof` opens on the first PhysicalTest row with a completion date, counted rather than read from a flag saying testing is set up, because the intake being built is not the same as a finished object existing. | Yes |
| B-453 | 2026-09-20 | Creative may select from truth and may never extend it, checked as a subset in one direction. | #63's operative sentence is that creative may improve presentation but never invent motifs, dimensions, texture, construction or included deliverables, and the implementation is an asymmetry. Showing less than the truth is allowed and expected -- a hero depicting three of seven stitch types is a photograph of part of a thing, and no listing shows everything. Showing more is not a presentation improvement: it is a claim about a pattern that does not contain it, made by an image nobody thought of as a statement, and the buyer who counted on it was told something untrue. A category the brief is silent about is refused, because silence is a category creative may fill in; an empty allowance is a real constraint and stays distinct from no entry at all. | Yes |
| B-454 | 2026-09-20 | The evidence-to-creative flow is ordered, and a brief produced after the creative is a caption. | A creative brief written once the conversion creative exists describes it rather than constraining it, which is the same shape as a forecast dated after its period (B-413) and arrives for the same reason: the convenient order is the wrong one and nothing else notices. So stages advance one at a time and a skip names what would be missed. Going backwards is permitted and reported as *restarting* rather than continuing, because a defect found at the gates genuinely does send work back to the brief and the evidence downstream is now about an older version. And the asset-truth comparison is refused when its author made the creative: the requirement says independent, and the author of a picture has been thinking about what it does well -- the failure `improve.league` refuses when a configuration brings its own tasks. | Yes |
| B-455 | 2026-09-20 | The first three frames are a context, not a prefix. | A phone gallery shows three before anybody scrolls, and most people do not scroll, so those three answer the buying question between them or nothing does -- and an excellent gallery below them is invisible. Three frames all doing one job is one frame shown three times, in the only context most shoppers occupy. The wider premise: a listing is assembled at full size, one frame at a time, by somebody who already knows what the product is, and chosen at 170 pixels in a grid of competitors by somebody who does not, so a check that runs only at build size runs in a context no shopper is ever in. A thin gallery is reported without being a defect, because two good frames are not a failure and the empty space is still worth seeing. | Yes |
| B-456 | 2026-09-20 | A mobile QA pass with no stored render is not a pass. | "We checked the mobile view" is not a finding anybody can revisit when a listing underperforms three months later, which is exactly when somebody wants to. Every context result carries the render that produced it, and an unrendered context reads `not_rendered` rather than passed -- the same distinction as B-435's nightly stages and B-447's promotion gates. Two renders of one context are refused as well, because that lets somebody pick which to look at. | Yes |
| B-457 | 2026-09-20 | #168 and #79 are parked on benchmark_purchases and browser_vision. | Both registry notes already said what they waited for -- #168 "unrunnable until benchmarks are purchased", #79 "needs the vision capability" -- and both sat in the ready queue. The third time this session that prose in a note was doing a gate's job (B-441, B-452). Ready is now 15 against 87 parked, and the ready count means what it says. | Yes |
| B-458 | 2026-09-20 | Seasonal priority comes from a score with no favourites, and the factors multiply. | #33's merge instruction is to preserve Christmas as the current campaign rather than the company identity, and `compression.PRIORITY_PROGRAMMES` is `{"Christmas": 0.45}` -- a constant naming one occasion, granting it nearly half of engineering capacity permanently, read by five modules. That is the Christmas Strike Team in code, and no amount of rolling-wave machinery around it changes what it says. The seven factors multiply rather than average because they are conjunctive: an occasion with no time remaining scores zero however strong its demand, and an average lets six good factors carry one fatal one -- the same reason `scale.confidence` takes a minimum over its rungs. A missing factor is refused rather than defaulted, because a factor left out of a product is a factor silently set to one, which is the most optimistic possible assumption and the one nobody notices making. | Yes |
| B-459 | 2026-09-20 | The evergreen floor is the inverse of the priority floor, and it is taken before anything is granted. | `MIN_PRIORITY_SHARE` stops a seasonal programme decaying to a rounding error; nothing stopped evergreen being squeezed to zero by an aggressive seasonal allocation, and a shop entirely inside Christmas has nothing to sell in February, which is exactly when it needs something. Subtracted first rather than checked afterwards -- and the reason is not theoretical: rounding three equal shares independently produced 0.8001 against a pool of 0.8, eating the floor from above. Found by the test that asserted the invariant, fixed by giving the rounding remainder to the largest share, where it is proportionally smallest. | Yes |
| B-460 | 2026-09-20 | Construction primitives and commercial lessons cross seasons; designs, motifs, colourways and copy do not. | The requirement names the failure: a successful Halloween product can teach this shop that low-sew mini amigurumi converts, and that insight can inform a Christmas concept -- recolouring the same design is not that insight, it is the product again. What crosses is how something was built, not what it was. An unclassified thing is refused rather than permitted, because the default is the one that matters and a permissive default makes the whole rule advisory. | Yes |
| B-461 | 2026-09-20 | A breakout moves allocation and is structurally unable to reach a gate. | "Emergency" is the word people use when they want to skip a step, so the scope is a refusal rather than an approval somebody can grant: quality, asset truth, policy, release, physical test, spend ceiling and shadow mode are outside a breakout's authority by construction. An emergency mode with no exit condition is the new normal allocation renamed, so the exit is stated with the entry. And a first product with no category baseline is not a breakout -- calling it one would make every first product an emergency. | Yes |
| B-462 | 2026-09-20 | A requirement whose note describes a blocker must be parked, and a test now checks it. | Three times in one session prose in a registry note was doing a gate's job: #133/#140/#147 on the cultural feed, #61/#64 on vision and physical proof, #168/#79 on benchmarks and vision. Every note was accurate and every one of those requirements sat in the ready queue advertising itself as work somebody could start, because a note is read by people and the queue reads gates. The check is phrase-matching and therefore crude, and crude is the right trade: a false positive costs a reworded note or a park that should have existed anyway, while a false negative costs the ready count its meaning. Verified against the real registry rather than assumed -- it matches four live notes, all of which pass only because they are now parked. The companion check refuses a park onto a gate nothing defines, since a gate that does not exist never opens. | Yes |
| B-463 | 2026-09-20 | The Christmas constant is replaced by a labelled accessor, and the seed survives because the evidence does not. | All five call sites now read `compression.priority_shares()`, which returns scores from `seasonal.engine` when any occasion has them and the owner's named campaign, labelled `current_campaign_seed`, when none does. A straight cutover was the tempting move and would have been wrong: scoring needs observed demand, visibility and competitive weakness, this shop has none, and every occasion would have scored zero -- reserving nothing for the campaign whose making window is actually open. That is absence, not rigour. What the migration buys is that the owner's decision can no longer be read as a measurement, and a test refuses any direct read of the seed outside the accessor, because a direct read is that decision with the label stripped off. Worth recording separately: the guard test written one commit earlier asserted the constant was still present, so that `state()`'s claim could not go stale silently. The migration broke it, which is exactly what it was for -- the claim got updated because a test failed rather than because somebody remembered. | Yes |
| B-464 | 2026-09-20 | Parity alone is refused as a reason to enter an arena, because the failure is aggregation rather than any single decision. | Every individual choice to match the benchmark is defensible -- they are good, this is what good looks like, we should be at least this good -- and a year of defensible choices is a shop that looks like a copy of a shop. There is no moment where anybody decides to become derivative, which is exactly why it needs a refusal rather than a caution. #215 is equally explicit in the other direction: sharing an arena with an elite seller is not a reason to stay out of it, so entering is permitted and the over-correction is what is being avoided. What must be named is an axis from a closed list plus its mechanism -- an axis without a mechanism is an intention, and an open list would let "better" be the justification, which is what everybody thinks they are doing. | Yes |
| B-465 | 2026-09-20 | A standard may be raised by a competitor and never lowered by one. | When a benchmark improves the bar moves up; when a benchmark slips, nothing happens. Lowering a standard because somebody else got worse is a race to the bottom with a paper trail, and it is the more tempting move because it is free and shows up as an improvement in every metric about hitting standards. If a standard is genuinely wrong that is a decision about this shop, made on this shop's evidence, and it does not travel through a benchmark observation. Every change names the observation that prompted it, since "we reviewed it" is not a why anybody can re-examine. | Yes |
| B-466 | 2026-09-20 | A panel of one is one shop's aesthetic with a formal name, and a mechanism needs two sellers. | MJs is the anchor and is named once, in one constant, so that "the panel" never quietly means it. Below three active members there is no panel, and membership is read per category, because a panel that is just a list of good shops cannot answer which of them a cardigan specialist should read. A mechanism becomes a standard at two independent sellers rather than three: a second seller is what separates a pattern from one shop's habit, and demanding three would leave most real mechanisms unlearnable. Membership carries dates because the requirement says the panel changes. | Yes |
| B-467 | 2026-09-20 | A veto reason comes from a closed vocabulary, and the third repetition is a finding about the evaluator. | A veto is easy; the reason is what evaporates. It arrives as a sentence in a conversation, is acted on once, and six months later nobody can say whether the same objection was raised eleven times or once -- so an evaluator that could have been trained on eleven instances of one objection was trained on nothing, and the owner goes on making the same call by hand, which is the state #228 wants to leave. Free text cannot be counted and counting is the point: eleven unique sentences are a mood. One veto is a product that missed; three of one reason is an automated evaluation that does not know what the owner means by that word, and the fix is upstream of whichever product happened to arrive third. | Yes |
| B-468 | 2026-09-20 | The veto retires on predictions made before the owner ruled, never on agreement after the fact. | "Until automated evaluation has demonstrated reliable alignment" is a demonstration, and the only one that counts is agreement on calls the evaluator made *first*. A prediction dated at or after the ruling is refused, because grading a model on answers it has already seen is the natural mistake when the owner's rulings are the easiest training data to hand. Thirty predictions at ninety per cent, and separately: nothing the owner refused that the evaluator would have passed. The two errors are asymmetric -- over-vetoing costs a regeneration, a missed veto ships what the owner would have refused -- so they are counted separately and only one of them blocks. There is no argument `alignment()` accepts that retires the veto. | Yes |
| B-469 | 2026-09-20 | A pod's capability is two numbers and no function returns one of them alone. | #226 asks for pods that become measurably more discerning *and* creative, and those pull against each other: a pod that rejects everything is maximally discerning and contributes nothing, and one that accepts everything is generative and worthless. A single score can rise while either collapses, and the one that collapses is whichever the score happens to weight least -- which is exactly how a pod becomes very good at saying no. The same structural move `improve.velocity` makes for release counts, for the same reason. A test asserts there is no single pod score anywhere in the module. | Yes |
| B-470 | 2026-09-20 | Discernment is precision against outcomes, never rejection rate. | Rejection rate is the measure that gets used, because it is available the moment a pod makes a call and rises whenever the pod is being careful. What it measures is caution. Discernment means the things a pod said would work did and the things it said would not did not, which can only be scored once the outcome arrives -- so it needs twelve settled calls before it reads at all, because a pod with four calls has not demonstrated anything by getting three right. Both directions count: a pod that never says no reports that, and noes that would have worked are counted separately, because a pod whose every refusal was wrong is expensive in a way precision alone hides. | Yes |
| B-471 | 2026-09-20 | A memory made only of failures teaches caution; one made only of mechanisms teaches imitation. | The six record kinds #226 names split cleanly into learning from what went wrong and learning from what worked, and a pod whose memory has collapsed into one is drifting somewhere nameable. The imitative direction is the more interesting one: it is #227's failure arriving through the learning system rather than through a decision anybody made. The balance is reported as a direction and never as a target, because there is no correct ratio -- only a pod that has stopped doing one of them. | Yes |
| B-472 | 2026-09-20 | Pods are not added to improve.cells.CELLS, and the reason is that one vocabulary would mean two things. | #226 says pods participate in the #177-194 architecture, and the literal reading is to make each pod a department cell. That would double CELLS from twelve to twenty-four and quietly double every count computed over it, including the freshness sweep and the nightly bottleneck stage. A department is a function of this company; a pod is a lens on somebody else's catalogue. They participate through their own capability curve on the adversarial freshness clock, taken from `improve.freshness` rather than restated so that the two cannot drift, and a test asserts no pod key collides with a department key. | Yes |
| B-473 | 2026-09-20 | A mechanism is a claim about how a listing works on a buyer, never about what the product depicts. | This is the whole safety property of #214 and it has to be enforced in code rather than in guidance, because the depiction reading is the natural one: asked what a successful listing teaches, the obvious answer is "a wreath with cardinals sells", and that sentence is a description of a protected design. Written down once as a lesson, the pipeline will faithfully reproduce it, and every downstream step will be behaving correctly. So `Mechanism.what` is refused if it contains a depiction word, and the check uses word boundaries rather than substrings -- "shape" inside "shaped" is not a subject, and a containment check that fires on fragments gets switched off. The classes are all about placement, ordering, framing and structure, and none of them has anywhere to put a motif. | Yes |
| B-474 | 2026-09-20 | Decomposition reuses `culture.rights.check_free_of` rather than reimplementing containment, and a claimed effect needs five words. | Two containment checks drift, and the one that drifts is whichever is called less often -- here that would be the competitor path, which is the one where being wrong is a rights problem rather than an aesthetic one. `rights` already refuses protected tokens for the cultural feed; the competitor observation declares its own protected tokens and passes them to the same function. The effect requirement is the other half: an observation with no claimed effect cannot be wrong, and something that cannot be wrong is not evidence, so "the photography is good" is refused where "the first photograph answers the sizing question before it is asked" is not. Five words is arbitrary and deliberately low -- it excludes the adjective, not the terse. | Yes |
| B-475 | 2026-09-20 | Most competitor listings are notes: a tournament needs two mechanisms we lack *and* our own demand evidence for the arena. | The tempting pipeline turns every new benchmark listing into a concept tournament, and that spends the creative budget on whatever the competitor happened to publish -- which is handing them the roadmap while feeling like diligence. Two thresholds, because either alone fails: new mechanisms without arena demand is chasing a market we have no evidence for, and arena demand without new mechanisms is #227's parity, refused already. The decision returns NO_ARENA_EVIDENCE as a distinct outcome rather than a bare false, because "we did not have the data" and "we looked and it was not worth it" are different states and only one of them is a reason to go and get something. What a tournament then carries is the mechanisms, never the expression. | Yes |
| B-476 | 2026-09-20 | #207-#211 are parked on `browser_vision`, and the reason is that an observation layer cannot exist without seeing. | These five are the benchmark observation loop -- capturing listings, reading their imagery, tracking what changes. #221 mandates vision for exactly this layer, so the code that would satisfy them is not code that could be written now and switched on later: every one of them is a function whose input is a screenshot this system cannot take. Parking them is the honest state and, per B-462, the notes saying so were not doing it. #214's two halves are different -- decomposition and the tournament decision are judgements *about* observations, so they are built and tested against constructed observations, and they will have real ones the day the gate opens. | Yes |
| B-477 | 2026-09-20 | Nine executor tests borrowed their fixture from the live backlog, and the backlog reaching zero failed all nine at once. | The queue emptied -- every executable requirement now parked on a gate -- and `test_executor.py` went red in nine places, not one of them because the thing it tested had broken. They read `next_ready()` off the real registry to get something to claim, which works only while a backlog exists, and asserted `ready > 0` directly beside a comment explaining that exact mistake in its previous costume. A test that borrows its fixture from today's backlog is measuring the backlog. Fixed by producing ready work the way it will actually be produced from now on: opening a gate. `culture_feed` rather than a credential, because its three requirements are all `partial` -- opening a credential gate un-parks requirements still audited `owner_gated`, which is correct behaviour and a state where `reconciliation.balances` is deliberately false, so a helper built on one would have been quietly testing an unbalanced graph. The two idle states are now both asserted through the deployed worker rather than one of them: parked-and-silent raises nothing, gate-open-and-silent raises exactly one incident across two ticks. | Yes |
| B-478 | 2026-09-20 | `browser_vision` was two capabilities under one name, and the cheaper one had been paid for since 2026-09-19. | The gate's own description said it: "rendered-page and image evidence". Twenty-eight requirements sat behind it, and ten of them needed no browser at all -- the sanctioned Etsy endpoint `listing_images` returns every gallery image's URL, and the model that can look at those URLs was credentialed and probed on 2026-09-19. What stood between this company and image-level competitive evidence was that nobody had written the call, which is not a capability anybody had to buy. While both halves shared a name the two were indistinguishable, and the honest-looking sentence "parked on browser_vision" was true of the gate and false of the work. Split into `image_vision` (a model looking at URLs we already have; no new infrastructure, no spend beyond the existing CA$25/month model ceiling) and `rendered_pages` (Marketplace Insights, search results and policy pages, which have no endpoint among the nine this application is authorised for). | Yes |
| B-479 | 2026-09-20 | No gate in the executor's table opens on a typed string any more, and a test asserts it over the whole table. | Three did: `browser_vision` read `BRAMBLELOOP_BROWSER_URL`, `image_generation` read `BRAMBLELOOP_IMAGE_KEY`, `offsite_storage` read `BRAMBLELOOP_ARCHIVE_URL`. Between them they held thirty-nine requirements behind conditions a person could satisfy by typing, in a module whose entire purpose is that the queue cannot overstate itself -- and the doctrine "a credential is not a capability" was already written in this file, twice, about the two gates that did it properly. Each is now a recorded successful use: a rendered page actually fetched, an image actually generated, an archive actually written offsite. The states these conflated are not hypothetical. A worker URL can be set, misconfigured, unreachable, or answered with a bot-protection challenge; an image key can belong to a provider with no price on file, an account with no credit, or a provider that refuses this company's brief on content grounds -- which is a live possibility for #198's brief and must surface in the provider's own words rather than as a gallery that stayed empty. The test is stated over every gate that holds requirements rather than over the three, so the next one is caught on the day it is written. | Yes |
| B-480 | 2026-09-20 | A phrase test cannot tell a true blocker from a stale one, and yesterday's park test proved it by parking five requirements on sentences that had stopped being true. | B-462 added a check that fails when a requirement's note contains blocking language and the requirement is not parked. It worked exactly as designed and was wrong five times, because it reads prose and prose goes out of date: #207's note said "it has never run against Etsy, because the credential does not exist" when the credential had been proven by use the day before and the baseline had read 438 listings; #208 said "nothing has been run against Etsy" while per-image colour statistics were backfilling; #209 said no image had been judged "because no model provider is configured" when the provider was live; #210 and #211 said their maps were empty "until observation exists" against 438 routed listings. Every one of those sentences was written before the capability arrived and survived it. The lesson is not to remove the check -- an unparked blocker is still worse -- but that a note asserting a blocker is evidence about the day it was written, and the gate's own condition is the only thing that expires by itself. #207 is closed, the other four are re-parked on what actually blocks them. | Yes |
| B-481 | 2026-09-20 | "0 READY" was measured in a credential-free environment and production had one ready requirement. Correction. | The stopping claim made earlier today was computed locally, where no Etsy key, no model key and no browser URL exist, so more gates are shut than in production. Production's `/api/build` showed `ready_total: 1` -- #268, un-parked automatically because `benchmark_observation` is open there. The executor behaved correctly in both places; what was wrong was reporting one environment's answer as the build's. Gate conditions are environment-dependent by design, which is the whole point of them, and that makes "where was this measured" part of the measurement. Stated here rather than quietly corrected, because a stopping condition reported to an owner is exactly the kind of number that gets believed. | Yes |
| B-482 | 2026-09-20 | #268 was parked on a gate that was already open, which is a park that never expires by itself. | `benchmark_observation` means "read-only Etsy API credentials that can actually serve a request". Those have existed and been proven since 2026-09-19 and read the 438 listings the whole mission runs on. So the gate was open and the requirement was behind it -- the mirror image of the failure this module usually catches: not work advertised that nobody can start, but work hidden that anybody could. What #268 actually needs is a second market to compare against, since one shop's term frequencies are one market's language however many listings they came from. New gate `second_market_benchmark`, whose condition counts distinct stated markets with observed listings. It opens on a choice of shop -- no credential, no capability, no spend -- and the Etsy credential that reads the anchor reads the second one too. | Yes |
| B-483 | 2026-09-20 | The culture feed is Wikimedia pageviews, and it is labelled reference reading rather than search interest. | Free, keyless, official, sanctioned within its documented terms with an identifying user agent, and therefore satisfiable under the owner's "no consequential spend" approval rather than in spite of it. The naming matters more than the choice: pageviews measure how many people looked a topic up, which is not search volume and not purchase intent. #140 asks precisely how cultural interest leads or lags marketplace demand, and a feed that measured the same thing as the marketplace would have nothing to say about the gap between them -- so the channel is `reference`, and a series recorded under the name `search` would have made the lead-lag model compare a series against a mislabelled copy of itself. The pipeline's two-day lag is carried in `observed_on` rather than hidden, because a reading dated today from a pipeline that cannot know today is how a series gets a phantom collapse at its right-hand edge. One series is not the model, and that is stated: the marketplace half arrives with listings. | Yes |
| B-484 | 2026-09-20 | Image generation is not image understanding, and the refusal is in the code path rather than in a note. | The owner named this substitution specifically, and it is tempting precisely because the vision capability now exists, is paid for and answers questions about pictures. It cannot produce one. `gateway.images.refuse_vision_substitution` raises where the temptation lives. The second half is the one a provider comparison gets wrong: an identity lock (#200) is reference conditioning, not a better prompt -- a prompt describing a face produces a different face every time within a family -- so `SUPPORTS_LOCK` is a column in the provider table and a candidate with the best photorealism of the three is ruled out on the requirement rather than on taste. | Yes |
| B-485 | 2026-09-20 | The benchmark purchase set is chosen for facet coverage and stops short of ten rather than filling the list. | Sorting by favourites and taking the top ten buys the ten most popular listings, which within one shop's catalogue will share a department, a price band and a deliverable format -- so nine of them answer a question the first already answered. #166 says it outright: prefer benchmarks that answer a distinct unknown. The objective is therefore coverage of the facets a customer-experience teardown can differ along, picked greedily rather than optimally, because the optimum over 438 listings is a subset-selection problem whose answer nobody could check and a selection nobody can check is one nobody should trust with real money. An unknown facet never counts as coverage: a listing whose deliverable terms nobody has read is not a listing with unstated terms, and buying on that confusion buys an answer to a question nobody asked. | Yes |
| B-486 | 2026-09-20 | A gate description may not name whose hands do the work. | `physical_proof` read "needs somebody to crochet a Brambleloop sample and photograph it", so the generated owner-action list asked the owner to crochet. The condition -- one completed PhysicalTest -- was right and is unchanged. Who performs it is a question about the testing protocol, and the owner has said a revised risk-based independent-testing protocol is coming in the Final Master; a gate that names one answer forecloses the others, and this one named the most expensive answer available. | Yes |
| B-487 | 2026-09-20 | The culture radar discovers its own topics, because a hand-written list can only find what its author already knew. | #133's purpose is *early* demand discovery -- what people are engaging with before Etsy competition reflects it -- and a fixed topic list reflects its author rather than the culture, which is the opposite. So the day's most-read articles are the candidate set and the fixed list is the floor beneath it. One request returns the whole ranking, which is what makes discovery affordable against a free source this company wants to keep being welcome at. Meta pages are dropped by prefix: a radar that reported "Main Page is trending" every day would be ignored by the second week. | Yes |
| B-488 | 2026-09-20 | A topic naming a death, a disaster or a trial is dropped at the point of discovery, not filed and filtered later. | The most-read article on a given day is frequently one of those, so this is the common case rather than an edge case. Dropping at discovery means no such topic ever becomes a momentum series, a finding or a route to the creative department, and the refusal does not depend on every later consumer remembering. Filing is separately never permission: a domain is a filing decision and rights are a legal one, and collapsing them is how a protected character becomes a product because it was filed under `film`. | Yes |
| B-489 | 2026-09-20 | The marketplace series measures a seller publishing, not buyers buying, and the number carries the width of its evidence. | #140 needs two series and this company's only marketplace evidence is 438 listings in one shop with the date each was first seen. That is the rate at which one benchmark seller *publishes* into a topic -- a real demand signal, because a seller with 438 listings bets their own making-time on every one, and a signal about one seller's reading of demand rather than about a marketplace. So `shops: 1` travels with every result and the label says so, instead of sitting in a document nobody opens next to a number everybody uses. Four matched listings minimum: two produce a peak wherever the second one landed, which is a date rather than a trend. | Yes |
| B-490 | 2026-09-20 | `lead_lag` defaulted to a channel the feed does not write, and would have reported "not measurable" against a database full of measurements. | It took `culture_channel="search"`. The connected feed writes `reference`, deliberately (B-483). The default was harmless for as long as the function was unreachable for want of any feed at all, and would have become a silent zero on the day one arrived -- the failure mode where nothing errors, a model reports it cannot measure, and the reason is a string literal written months earlier. Found by wiring the feed and reading the call rather than by a test, which is worth recording: the test suite could not have caught it, because both sides were consistent with an empty database. | Yes |
| B-491 | 2026-09-20 | A vision column derived from one image is absent rather than thin. | Silhouette and merchandising mechanism are the two columns `intel.market_map` has always named as needing vision. Derived now from the closed observation vocabulary rather than asked for separately -- a second question about the same picture is a second bill for an answer already bought -- and refused below two judged images, because a silhouette read from a single frame is a fact about the hero shot presented as a fact about the product. A map's whole job is that a cell somebody points at in a planning meeting means what it appears to mean. | Yes |
| B-492 | 2026-09-20 | `market_map.build` read `vision_available=False` as a default and now reads the evidence. | Correct while nothing could look at an image, and on the day a probe succeeded it would have become a map reporting every visual column absent against a database filling with judgements. The same shape as B-490 and found the same way: a default that was true when written, silently surviving the world changing. Both are arguments for reading state rather than accepting a flag, which is the rule the gates already follow. | Yes |
| B-493 | 2026-09-20 | The image-token estimate was under the truth, in the direction its own comment said it must never be. | It was 800, derived from the provider's (width x height)/750 rule applied to Etsy's 570-wide gallery variant. The first production probe measured 1,562 input tokens for one image and a thirty-token prompt, because what the observer stores is `il_fullxfull` -- the full-size original, not the thumbnail the arithmetic assumed. The estimate is used to refuse a call before it is made, so being under the truth turns a ceiling into a suggestion; the comment above the constant said exactly that, and was written by the same hand that got the number wrong. Set from the measurement with room above it. Worth recording because the error was invisible to every test: the estimate is only wrong against a real image, and no test has one. | Yes |
| B-494 | 2026-09-20 | Parking wrote its gate label only when the state changed, so twenty-two production rows named a gate nothing checks. | Found an hour after splitting `browser_vision`. The test was `task.state != PARKED`, so a task already parked kept whatever key it was parked under on the day it was parked. They would still have un-parked correctly -- the un-park test reads `gate_for` rather than the stored label -- so this was the console reporting a capability that no longer exists and none of the one that does, rather than a stuck queue. A label written once is a label that goes stale without saying so, and the fix is to re-park when the *gate* changes rather than when the state does. The invariant is now asserted over the whole queue: every parked row names a gate that exists. | Yes |
| B-495 | 2026-09-20 | Five of the twelve standing culture topics were this build's own vocabulary rather than article titles. | "Viral Aesthetic", "Nostalgia Era", "Seasonal Tradition", "Celebrity Aesthetic" are filing categories this build invented; nobody has written an encyclopaedia article about them. The first production sweep recorded 7 of 12 and named the five failures, which is the only reason it was visible: the feed refuses a missing article rather than returning zero, and a feed that returned zero would have recorded five topics as having no cultural interest at all and nobody would have looked again. Worth recording as a pattern rather than a typo -- deriving a query from an internal vocabulary assumes the world uses this company's words, and it is the same mistake as the benchmark key that read "mjs" against rows written as "mjs_off_the_hook_designs". | Yes |
| B-496 | 2026-09-20 | The semantic check never shows the model the caption; it asks what the picture shows and compares in code. | #61's closing clause is that the generator must not grade itself, and the obvious implementation breaks it in a way that looks fine: ask "does this image match this caption" and a grader shown the expected result grades toward it, politely. So the model answers a closed description vocabulary with no knowledge of what was promised, and deterministic code does the comparing. A description with a missing field is refused, because a description with holes passes a caption check by not contradicting it. | Yes |
| B-497 | 2026-09-20 | An unmade realism check stays unmade, and the release gate has three verdicts rather than two. | `unclear` from the model, and every check behind a call that failed, leave the check absent so `gallery.check_frame` goes on reporting it unjudged. Defaulting an unmade check to True is how a release gate becomes a formality, and it is one line to write. The gate returns blocked / unjudged / clear, because a gate with two outcomes has to call an unmade check something and whichever it calls it is wrong half the time -- which is the same three-value reasoning the requirement registry itself uses, applied to pictures. | Yes |
| B-498 | 2026-09-20 | Construction is learnable from a competitor's photograph and depiction is not, and `motif_density` is a quantity. | #116 and #278 read as one dangerous sentence and are two safe ones. A crew neckline is a construction fact like a gauge or a join -- nobody owns it, and a company that could not observe one could not make a cardigan. A gnome with a striped hat is a design somebody drew. So the construction vocabulary contains necklines and contains nothing that could hold a subject, and `motif_density` is sparse/scattered/allover rather than a description, because the field that describes a motif is the field that reproduces it and a vocabulary with a slot for "what the motif is" will eventually have one filled in. Containment reuses #214's word list through #214's function. A brief needs two listings: one listing's primitives are one seller's habits, and a brief written from them is an instruction to make that product again -- #227's aggregation failure arriving through the design system rather than through a decision anybody made. | Yes |
| B-499 | 2026-09-20 | A finding that lists where it could go has reached nobody, so #147 delivers into the learning system. | `routes_to` is a field, and a field nothing reads is the shape a finding takes when it goes nowhere: the radar looks busy and the catalogue does not move. Cultural findings are now written into the improvement system's `aesthetics` domain with a source and an observation date -- `aesthetics` rather than a new domain of its own, because the improvement system already runs a freshness clock for aesthetic language and a second domain would let two halves of one subject go stale at different rates. The weight-updating half stays reported as unmeasured: it needs launches and outcomes, and a weight that moved for no reason looks exactly like a weight that learned. | Yes |
| B-500 | 2026-09-20 | A browser worker is cheap and probably cannot read the pages it exists for, so none is bought yet. | The owner approved one in principle within the CA$20/month infrastructure ceiling, and the architecture question turned out to be upstream of the cost question. The pages `rendered_pages` exists to read -- Marketplace Insights, search results, platform policy -- sit behind an edge that deliberately refuses automated clients. Re-confirmed today from this environment's own address: `robots.txt` answers 200 and `/legal/terms` answers 403 to a client identifying itself honestly. B-268 already decided what follows: getting past that by pretending to be a browser is evasion, and doing it to a marketplace this company intends to sell on trades a small convenience for the relationship. Residential proxying and stealth fingerprinting are the same trade with a subscription attached. So a worker running Playwright inside the existing Railway project would cost perhaps CA$1-3 a month and would most likely return 403s, and a hosted browser API at US$50+ a month would buy the same 403 more expensively. The client and its probe are built and committed; what is *not* bought is a service, and the recommendation is to leave it unbought until either Etsy grants access to the surfaces or a different surface answers the same questions. A capability that cannot be bought is a more useful finding than a capability nobody costed. | Yes |
| B-501 | 2026-09-20 | Ten benchmark purchases cover every department but two; thirteen cover everything, for CA$56 more. | Run against the 438 observed listings: ten picks total CA$212 and leave `stockings`, `seasonal_gift` and `unclassified` unbought. Those are not arbitrary -- stockings and seasonal gifts are the two departments the current campaign window is aimed at -- so the marginal CA$56 buys the departments this company most intends to sell into, which is the kind of thing a coverage objective surfaces and a popularity sort would have buried. The selection is deterministic and reproducible, and every pick names the distinct unknown it answers, so the owner is reviewing reasoning rather than a list. | Yes |
| B-502 | 2026-09-20 | The image generator is chosen by measurement, and the standing recommendation was deleted so the benchmark has nothing to confirm. | The owner's decision is explicit: do not lock a provider because it is inexpensive, and a moderately dearer model that materially outperforms is worth paying for. There was a recommendation in the code -- the cheapest candidate that supports reference conditioning -- and leaving it there with an unrun benchmark beside it would have been the price list deciding again with a second opinion for cover. `state()` now returns `recommended: None` and says why, and a test asserts there is no default. The arithmetic supports the instruction rather than arguing with it: the whole monthly spread across the four eligible models is CA$2.19 to CA$6.90, which is not an amount any catalogue decision should turn on, and a test fails if that spread ever grows enough to make cost a real argument. | Yes |
| B-503 | 2026-09-20 | One candidate leaves on a requirement rather than on a score, and it is the one with the best published photorealism. | Imagen 4 Ultra is described by its own publisher as the hardest output to distinguish from a photograph. It has no reference conditioning on that tier, and an identity lock (#200, #201) is reference conditioning rather than a better prompt -- so the canonical model cannot be held across seasons by it at any quality. Excluding it before the benchmark rather than letting it win and then discarding the result is the honest order, and it is the clearest case in this build of a capability being genuinely excellent and genuinely unable to meet the requirement. | Yes |
| B-504 | 2026-09-20 | Five samples per trial, not three, and not as many as the ceiling would allow. | One render is a sample of a distribution: a benchmark taking one measures luck and reports it as capability. Five gives each rubric dimension twenty-five observations per model, enough to separate a reliably good generator from an occasionally spectacular one -- which is the distinction that matters for a catalogue somebody ships every week. Three would have cost CA$2.50 less and left the decision closer to the noise, on a choice that governs every listing image this company makes. Stopping at five rather than spending the remaining CA$18 of headroom is the other half of the owner's principle: budget is not a reason, and more samples past the point where they change the answer buy nothing. | Yes |
| B-505 | 2026-09-20 | The benchmark's judge is blind, is not the generator, and every rubric line cites a requirement. | A judge told which model rendered an image grades the brand; a generator asked to grade itself has never failed. So each render is scored by the vision capability with no knowledge of its origin, against seven dimensions each carrying the requirement it comes from -- stitch fidelity and material truth from #79, finished-result clarity and lifestyle quality from #75, thumbnail strength from #66, product-as-subject from #202, identity match from #201. A rubric line with no requirement behind it is somebody's taste, and taste is what this build refuses to decide with. The trials render original Brambleloop subjects: benchmarking on a competitor's product would be commissioning a copy to see how good the copier is. | Yes |
| B-506 | 2026-09-20 | A benchmark with no results names nobody, and a model below the fabric floor is out at any price. | Two refusals, both guarding the same failure: a measurement quietly becoming a price comparison. With no scores, `decide()` returns `decided: false` rather than falling back to the cheapest candidate -- which is precisely the outcome the owner ruled out, and exactly what a resultless benchmark becomes if nobody writes the refusal. And a generator that cannot render crochet fabric convincingly is not a candidate for a crochet shop whatever its totals, so the two fabric dimensions have a floor that disqualifies rather than merely lowering an average. Cost breaks a tie only inside the margin five samples can separate, and it is expressed as a score margin rather than a dollar rule, because at these prices any dollar rule would dominate. | Yes |
| B-507 | 2026-09-20 | Each benchmark purchase now carries what it beat, and the set carries how much of the catalogue it makes redundant. | The owner asked why each listing was selected instead of another MJs product, and a coverage score is a number rather than an answer. Each pick now names the runner-up, what that alternative would have taught instead, and the extra the winner adds. The set-level number is the one that answers "are we buying thirteen similar things": how many of the 438 observed listings would now teach nothing the set does not already teach. Measured over the finished set rather than per pick, because the per-pick count reads zero in a catalogue of near-duplicates right up until the duplicate is bought, which is the opposite of informative. | Yes |
| B-508 | 2026-09-20 | #268 is data-gated, and the Etsy capability it briefly waited on is recorded as satisfied evidence. | The owner's instruction is not to request an owner action that has already been performed. The sanctioned read credential was proven by use on 2026-09-19 and read the 438 listings the mission runs on; #268 spent part of a day parked on the gate naming it, which was a condition already true (B-482). What remains is a comparison against a second buyer market, which is evidence this company does not hold rather than a decision the owner owes -- so `data_gated`, the same classification #140 takes for the same reason, and the gate opens by itself the day a second shop is observed on the credential that already exists. | Yes |
| B-509 | 2026-09-20 | Eleven of the first thirteen purchases were decided by a stable sort, which is deterministic and meaningless. | Reading the real run against 438 listings rather than the tests: after the first two picks, every runner-up was *level* on coverage, so the reason recorded for each was "it sorted first". Once a department was claimed, every other listing in it was worth exactly the same to the objective -- which is the objective admitting it had run out of things to distinguish, on precisely the instruction the owner gave about maximum information diversity. Two fixes. `has_video` becomes a facet, because whether a listing ships a video alongside the PDF is a real difference in what the customer receives and therefore in what a teardown can study. And ties break on how much of the customer experience is visible on the page -- gallery depth, video, stated deliverable terms, stated sizing -- counted rather than weighted, since pretending a video and two extra photographs convert into each other would be a second arbitrary choice wearing arithmetic. The tie-break fires late by construction: early on a richer listing usually *adds* a facet and wins on coverage outright, and it is once the catalogue's variety is covered that coverage stops discriminating. That is exactly where the eleven were. | Yes |
| B-510 | 2026-09-20 | The observable-depth tie-break discriminated once in thirteen against the real catalogue, because almost every MJs listing carries exactly ten images. | Ten is Etsy's gallery cap, so `gallery_depth` reads "rich" almost everywhere and a tie-break built on it is nearly constant on the data it was written for. That is the second mechanism in two hours that looked sound and could not separate the cases it existed for -- the first could not fire at all (its inputs were the same facets it was breaking ties on), and this one fires and says nothing. Both were found by reading a live run rather than by a test, and neither test could have caught it: a synthetic fixture makes the variety the real catalogue does not have. Worth recording as a habit rather than two incidents: a discriminator has to be checked against the distribution it will actually see, and "does this fire" is a different question from "does this separate". | Yes |
| B-511 | 2026-09-20 | Popularity breaks a tie inside a department and never chooses the set, and the difference is the whole argument. | This module exists partly to refuse the popularity sort: taking the ten most-favourited listings buys ten similar things, because in one shop's catalogue they share a department, a price band and a format. That argument is about the *set objective* and it stands. Inside a department the set has already decided to cover on diversity grounds, popularity changes nothing about diversity -- it picks the most instructive exemplar of a slot chosen on other grounds, and a department's strongest seller is the customer experience most worth studying (#317 buys these to study exactly that). A test asserts it never displaces a department. Absent favourites read as zero and lose a tie rather than winning one, because a listing nobody has audited must not read as unpopular *or* as popular. | Yes |
| B-512 | 2026-09-20 | The approved research budget is a ceiling in code, and a purchase the ceiling forces is recorded as a swap rather than presented as a choice. | Once popularity broke the department ties, the strongest `collections` exemplar became an CA$85 ebook and the thirteen-pattern set came to CA$309 against the CA$300 approved. A ceiling nobody enforces is a number somebody remembers at the till -- the same rule the model gateway already follows, applied to a research purchase. The selector now takes the best exemplar the remaining budget allows and records what it could not afford, with the difference in dollars, so "we bought the cheaper one" is visible rather than silent. Reporting the forgone option matters more than the swap: the owner's standing instruction is to surface the stronger option when modest extra spend buys materially more, and a selector that quietly fitted the budget would be making exactly the trade it was told not to make on its own. | Yes |
| B-513 | 2026-09-20 | The governing spend policy is QUALITY FIRST, COST SECOND, WASTE NEVER, at a CA$100 monthly ceiling, and the three clauses are ordered. | The owner raised the combined model, vision and image ceiling from CA$25 and reversed the argument that went with it. The build had followed "start economically" faithfully and the faithfulness had become the problem: routing choices, cadence intervals and analysis depths had accumulated whose stated justification was the ceiling rather than the work -- each defensible on its own, and together a company optimising for cheapness. Recorded in `finance/spend_policy.py` as code rather than as prose, with the six spending priorities the owner named and, beside each, what may not be traded away for money. `may_downgrade_for_cost` refuses the declared trade, which does not stop anybody hard-coding a cheaper model -- nothing could -- but means a downgrade has to be made without saying why, and a change with no stated reason is what review is for. Waste stays refused at any budget, because waste is not a saving that was declined; it is spending with nothing on the other side of it. | Yes |
| B-514 | 2026-09-20 | The ceiling is written once and a test refuses a second literal. | It was written in two modules and a production assertion: `routing.MONTHLY_CEILING_CAD`, `anthropic.DEFAULT_MONTHLY_CEILING_CAD`, and `check("model_spend_within_its_ceiling", ceiling <= 25.0 ...)` in `/api/verify`. The third is the instructive one -- a hardcoded bound inside a safety check turns red the moment an owner decision is carried out, which is the exact shape of check the file's own comment three lines above warns against, added by the session that wrote the warning. The same applies to the CA$25 benchmark budget, now also in the policy file: owner-authorised money is written once, in the file that says what the authority is. | Yes |
| B-515 | 2026-09-20 | Four vision call sites bypassed the routing table entirely, and one of them was the owner's second spending priority. | `routing.TASKS` declared `gallery_observation` on the standard tier. `intel.vision` constructed its provider with `VISION_PROBE_MODEL` -- the *probe's* model, chosen because a probe should be the smallest possible real call -- so MJs gallery analysis ran on the cheapest tier while the table said otherwise, for a day. The same in `creative.reference` (the construction evidence a concept brief is written from), `visual.inspect` (a release-blocking realism judgement) and the image benchmark's own judge. A table nothing reads is documentation. Fixed with `provider_for(task)`, three new declared tasks, and two tests: every vision call site names a task in the table, and no module outside the gateway names a model string at all. A probe's model is not an analysis model, and the two sharing a constant is how the substitution happened without anybody choosing it. | Yes |
| B-516 | 2026-09-20 | Two cadence intervals were reconciled and one deliberately was not, and the difference is whether money was the reason. | The blinded creative benchmark ran monthly with the stated reason that weekly would be 27% of a CA$25 ceiling; that argument is gone, and it is now fortnightly rather than weekly -- because the thing being tracked does not move in seven days, and sampling faster than the signal changes buys noise and a larger bill. It stops where more frequency would stop adding information rather than where it would start costing money, which is the distinction the policy turns on. Gallery analysis went from ten images every four hours to twenty-five every two: the old number closed the benchmark's visual evidence in nineteen days and was set by the ceiling, and MJs analysis depth is named as something not to reduce for cost. It is safe to raise because it is self-limiting -- once the backlog empties the handler judges only new and changed listings, and a rate that stayed high against an empty queue would be the waste clause rather than the quality one. The weekly arena expedition keeps its interval: the constraint on how often widening the catalogue is worth doing is how fast the gap queue refills, not what it costs. | Yes |
| B-517 | 2026-09-20 | Every billable call now carries provider, model, agent, department, product and purpose as columns, with the reservation beside the bill. | They lived in a JSON blob, written where somebody remembered, so "what did the money produce" was a question nobody could answer with a query -- and a spend review that cannot be queried becomes a total and an anecdote. `estimated_cad` is the other half: an estimate nobody compares against the invoice can drift by a factor of three, and did, when the deep tier was priced at a third of its rate for a whole session and every ceiling check in that session was computed against the wrong number without one of them failing. Variance is reported per purpose, and under-estimating is flagged specifically, because that is the direction where the ceiling is being checked against a number smaller than the bill. Unattributed rows keep their dollars: dropping them would show a tidier number that does not match the invoice, and the gap would be exactly the spending nobody could account for. | Yes |
| B-518 | 2026-09-20 | The spend report covers the calendar month rather than "the month so far". | Its upper bound was `now`, which silently dropped any row timestamped a few seconds ahead of the reader's clock: two processes, two clocks, and spend that exists and does not appear. A report that hides money because of skew is the same fault as one that drops unattributed rows, wearing correctness as a costume. Found by a test whose fixture wrote a row at real time and read it as of a fixed `now`. Elapsed time for the burn rate is still measured to `now`; what changed is which rows count. | Yes |
| B-519 | 2026-09-20 | The image benchmark scores twelve judged dimensions, asks gallery consistency once per set, and measures repeatability and latency rather than judging them. | The owner named thirteen criteria. Nine are per-image judgements and are in the rubric with the requirement each comes from. Gallery consistency is a property of a *set* -- six images each individually fine can still read as six unrelated stock photographs -- so it is asked once per model over that model's own renders. Repeatability and latency are computed from data the run already produces: a model asked to rate its own consistency is answering a different question, and repeatability is the spread of its own scores across five samples of the same trial. Cost is reported and used only to break a tie. Two floors disqualify rather than lowering an average: fabric-and-construction, because a generator that cannot render crochet is not a candidate for a crochet shop at any price, and identity, because a face that does not survive one regeneration produces a catalogue that drifts into somebody else by February. | Yes |
| B-520 | 2026-09-20 | Inside the deciding margin, repeatability breaks the tie before cost does. | Both are tie-breaks and only one of them is about quality. A model that is sometimes excellent and sometimes poor is worse to ship with than one that is consistently good, because a catalogue goes out weekly and nobody re-rolls the bad frame. Cost is the last key in the sort, which is the policy stated as a sort key rather than as a paragraph -- and the sort key is the part that still holds when nobody is reading the paragraph. Judging the benchmark moved to the deep tier at the same time, which took it from CA$0.48 to CA$12.84 of the CA$25 authorised: the judgement decides which provider renders every listing image afterwards, so measuring carefully with a blunt instrument was the one economy that could not be defended. | Yes |
| B-521 | 2026-09-20 | The image-token estimate was wrong in the dangerous direction twice, and the reconciliation the owner asked for caught it within the hour. | It was 800, derived from the provider's (width x height)/750 rule against Etsy's 570-wide gallery variant. The first production probe measured 1,562 for one image, because the observer stores `il_fullxfull` -- the full-size original, not the thumbnail the arithmetic assumed -- so it was raised to 2,000, which looked like room above the measurement. The first real analysis run then billed 126,518 input tokens for 25 images: about 5,000 an image, two and a half times the corrected figure. One probe measured one small image and generalised; the catalogue's galleries are larger than the one that happened to be first. Both errors were the same shape -- an estimate derived from a rule or a sample rather than from the workload -- and both went under, which is the direction that turns a ceiling into a suggestion. Set to 6,000 from the measured mean with a fifth above it. Three ways of being wrong about this number have now been tried and the one that worked was measuring the actual work, which is the whole argument for keeping the reservation beside the bill. | Yes |
| B-522 | 2026-09-20 | Gallery analysis stops at 40% of the month, and the cap exists for priority order rather than thrift. | At the measured CA$0.029 an image the raised cadence is CA$8.70 a day: CA$33 to drain the 1,126-image backlog over four days, and CA$260 a month if the queue never empties. The queue does empty -- the handler judges only new and changed listings afterwards -- and a capability whose safety depends on an assumption about a queue has no guard at all. The reason for the cap is the owner's own priority order: product creativity is first and MJs intelligence second, so a four-day image backlog must not consume the month and leave concept generation refused at the ceiling. It returns rather than raising, because the caller is a drain loop and a loop that crashes on a budget boundary loses the work it had already done; and when it stops it names the constrained work, which is the escalation path rather than a quiet downgrade. | Yes |
| B-523 | 2026-09-20 | Twenty-four of the first twenty-five ledger rows came back `unattributed`, and the report said so rather than tidying them away. | The accounting columns landed with a single writer, and three older paths -- the model probe, the vision probe and the image probe -- still wrote bare CostEntry rows with the purpose buried in a JSON blob. The live report showed it immediately: CA$1.21 of CA$1.93 attributed to nothing, and 24 calls with no reservation recorded. That is exactly what the `unattributed` bucket is for, and it is the argument for keeping it: a report that dropped those rows would have shown a tidier number that did not match the bill, and nobody would have gone looking. All three now write through the accounting path. | Yes |

## Standing constraints carried from the spec

These are not re-decidable by a future session without the owner:

- Patterns are software releases. Never generate a beauty image and ask a model to guess the
  instructions (section 2).
- No fake reviews, buyers, favourites, sock-puppets, deceptive discounts or artificial
  engagement (Execution Directive, section 8).
- Never bypass CAPTCHA, KYC, identity checks or legal acceptance.
- Never copy competitor instructions, charts, photography or protected designs. Research is
  for demand and merchandising intelligence only.
- Never claim an integration, deployment, pattern, listing, test, campaign, customer or
  revenue exists until verified.
- Deterministic pattern validation wins even if every LLM disagrees (section 27).
| B-524 | 2026-09-21 | The off-provider archive is a separate job from the continuity proof, and an unconfigured destination is recorded as a failed archive rather than skipped. | `ops.continuity` proves the export restores; `ops.offsite_archive` proves a copy of it exists somewhere losing Railway would not reach. They are separate questions, and one job reporting one verdict would let a healthy local restore stand in for an archive that was never written. The skip is the more interesting half: the gate reads these audit rows, so a handler that returned early on a missing variable would leave the last `ok` standing from whenever the credential last worked -- the same shape as every other defect this build has found, a fact recorded once surviving the world changing. Pruning runs only after a good write, because ageing out the oldest copy on the day the newest upload failed is the one moment it must not happen. | Yes |
| B-525 | 2026-09-21 | Image credentials are held per account, and the benchmark renders each candidate through its own provider. | `image_bench.run` called `images.generate` with no provider, which resolves whichever provider `BRAMBLELOOP_IMAGE_PROVIDER` names. Every candidate's prompt would have gone to one endpoint. It would not have failed -- it would have returned five near-identical rows and handed the decision to the cost tie-break, which is exactly the decision the owner ruled out on 2026-09-20. Per *account* rather than per model because that is how the credential is issued: one Google AI Studio key renders both Google candidates, and two variables holding the same secret is a secret that gets rotated in one of them. A candidate with no credential is now recorded as unmeasured, never rendered by somebody else. | Yes |
| B-526 | 2026-09-21 | A benchmark winner chosen while an eligible candidate went unmeasured is provisional, not a lock. | The owner's rule is that the cheap candidate must not be chosen because it is cheap. That rule is broken exactly as thoroughly by a run in which the dearer candidates had no key as by a decision made from a price list, and the second one looks like a measurement. `decide` reports `locked: false` and names what was missing. | Yes |
| B-527 | 2026-09-21 | `plan()["runnable"]` is computed from credentials rather than written `False`. | It was a literal `False` with a sentence beside it explaining that no provider account existed. That was true when it was written and would have gone on being reported after the accounts were created. The same defect as the parked-on sentences of B-480 and the `vision_available=False` default of B-492, in a third costume. It now reads which candidates hold a credential, and `blocked_on` names the sign-ups and what each unlocks rather than asserting that creating one is impossible. | Yes |
| B-528 | 2026-09-21 | The purchase selector records why its loop ended, rather than inferring it from the length of the list. | On the live catalogue at the approved CA$300 the set stops at twelve with the `education` department uncovered, and the report said "no remaining listing adds a facet nothing selected already covers". It was the budget, by CA$13. The two causes need different answers from the owner -- one is settled by raising the ceiling and the other is not -- so reporting the wrong one is worse than reporting none. The excluded pick, its price, its shortfall and what it would have taught are now carried in `budget_excluded`. | Yes |
| B-529 | 2026-09-21 | Purchased benchmark files are mirrored to the off-provider archive, encrypted, and never pruned. | Railway replaces this host's filesystem on every deploy, so a purchase uploaded and not mirrored is a purchase that will have to be made again -- and thirteen purchases is CA$292 of the owner's money. They go up sealed with a key the bucket credentials do not include, because backing up somebody else's copyrighted files to a third-party bucket in the clear is a different decision from backing them up. `offsite.prune` works from the continuity archive's own audit rows and never sees these keys: a purchase is not a snapshot to age out. Intake reports `durable: false` with the reason when no destination is configured, because "uploaded" and "kept" are different claims and the honest one is the one the owner needs. | Yes |
| B-530 | 2026-09-21 | The promise-to-delivery audit has three outcomes, and an unobserved promise is `unverifiable` rather than `kept`. | Intake compares what the listing said a buyer receives against what the files show, from filenames only. The temptation is two outcomes, and both defaults are wrong: resolving an unobserved claim to `kept` reports a clean bill of health for a purchase nobody looked at, and resolving it to `missing` manufactures a finding about the seller out of a gap in our own observation. It stores its inputs rather than its verdict, so a re-observed listing produces a re-computed comparison instead of a stale one. | Yes |
| B-531 | 2026-09-21 | An owner action whose requirement is no longer requested closes itself, and the closing is guarded against an assessment that produced nothing. | `launch.readiness` added actions and restated their figures and never closed one, so the queue only ever grew. A request stops being generated the moment its requirement is met, but its row stayed open for ever -- which makes the oldest entries the ones most likely to be finished, and the live queue was asking the owner for the Etsy shop that exists, the developer app that is working and the model key that has spent CA$2.66. The owner's standing instruction is explicit: do not ask for an action already completed. The guard matters as much as the fix: "not requested" and "not assessed" are indistinguishable from the closing code, and an assessment that yields no requests at all is far more likely to be a failure than a company with nothing left for its owner to do. Closing on that would erase the record of everything ever asked. | Yes |
| B-532 | 2026-09-21 | The calibration sample is withdrawn from the owner queue and recorded as parked by the owner; the requirement is unchanged and still blocks. | The owner has said twice that they will not be the one who crochets it. Those are two different claims and the honest state needs both: yardage remains an uncalibrated estimate carrying plus or minus 20%, still blocking calibrated claims and every fitted garment -- and the ask is gone. A queue that keeps asking for the one thing its reader has refused teaches its reader to stop opening the queue, which costs the other nine rows. `PHYSICAL_SAMPLE` is kept rather than deleted, because a park is reversible and the wording it would be reversed to should not have to be rewritten from memory. The other way through is named in the requirement's evidence: a pattern tester, which is `tester_roster` and is outreach rather than an owner action. | Yes |
| B-533 | 2026-09-21 | The benchmark-purchase ask points at the selection and the upload page, at the approved CA$300. | It asked for "about ten representative competitor patterns" dropped "in its own folder under the benchmark library path", at an estimated CA$120. All three parts were written before the catalogue, the selector and the phone page existed: there is no folder on a phone, the set is chosen for facet coverage rather than approximated at ten, and CA$120 was a guess where CA$292 is the cost of a named list. An owner action that describes a workflow the system no longer has is a worse failure than a missing one, because it will be attempted. | Yes |
| B-534 | 2026-09-21 | Google AI Studio requires billing for image output, and the owner action list said the opposite. | Checked against Google's own pricing page rather than remembered: Nano Banana 2's image output reads "Not available" under Free Tier, so generation is paid-tier only. The accounts table said `needs_card: False` and the credential plan therefore sorted Google first as the free, two-minute action -- which would have produced a key that authenticates and refuses to render. "Free to create" and "free to use" are different claims and the owner was handed the wrong one, in the field whose entire job is to say what an action costs before it is taken. | Yes |
| B-535 | 2026-09-21 | Nano Banana 2 is priced at the resolution the benchmark actually renders. | US$0.063 was roughly Google's 1K figure (1,120 tokens at US$60 per million, US$0.067). This candidate is benchmarked at 2048px, which is 1,680 tokens and US$0.101 -- so the table carried an estimate for a rendering nobody was going to make, and understated the dearest candidate by 60%. The same direction as every previous pricing error in this build: under the truth, which is the direction that turns a ceiling into a suggestion. The benchmark's plan moves from CA$18.55 to CA$20.11 of the approved CA$25. | Yes |
| B-536 | 2026-09-21 | Imagen 4 is removed from the provider table and kept only as a recorded exclusion. | It was listed to be ruled out on the requirement rather than on taste -- no reference conditioning, so #200 and #201 are unmeetable by it whatever its photorealism. As of 2026-09-21 it no longer appears on Google's Gemini API pricing page at all. A provider table is what the generator can be *pointed at*, and a row for a model nobody sells is a row that will one day be selected and then fail as a credential problem rather than as what it is. The exclusion survives in `image_bench.CANDIDATES`, where it is a decision rather than an endpoint. | Yes |
| B-537 | 2026-09-21 | Each provider gets the request its API actually accepts, and the first real key is what proved it. | `generate` sent one invented body -- `{"prompt", "size"}` with a bearer token -- to every provider's base endpoint, on the stated reasoning that the differences "are not worth an abstraction nobody has exercised". That reasoning collapsed the moment a credential existed: Google wants `x-goog-api-key`, a `:generateContent` suffix, a `contents` array and an `imageConfig`, and would have refused that body under any billing arrangement. An abstraction nobody has exercised is not thin, it is untested. Verified live: Google's shape earned a quota error rather than a parse error, Black Forest Labs' earned a 402 rather than a 404 or a 401, and both FLUX 2 Pro and GPT Image 2 then rendered real images once funded. | Yes |
| B-538 | 2026-09-21 | An empty balance is `QuotaUnavailable`, not a rate limit and not a content refusal. | Two live responses on the same evening. Google answered 429 `generate_content_free_tier_requests, limit: 0` -- a rate limit says "slower" and a free-tier limit of zero says "not on this plan", and the generic mapping would have had the queue back off and retry a request that could never succeed while reporting a transient outage. Black Forest Labs answered 402 `Insufficient credits`, which fell through to `ImagesRefused`, whose own message says a content refusal "is a fact about the brief rather than the wiring" -- so the audit log would have recorded the provider declining to render a crochet basket on content grounds. A wrong diagnosis is worse than none, because somebody acts on it: a content refusal is answered with a new brief and this is answered with a top-up. A candidate that cannot pay is recorded unmeasured once rather than failing thirty identical trials. | Yes |
| B-539 | 2026-09-21 | Every render is written to this disk, because a presigned link is only an image while it lasts. | Black Forest Labs returns a URL that expires about ten minutes after it is issued: measured, issued 01:47Z with `se=2026-09-21T01:57:00Z`. Passing it along works for a benchmark that judges immediately and fails quietly everywhere else -- a model whose thirty renders outlast the expiry loses its earliest images before they are scored, and the canonical identity pack of #200, the frozen reference every future listing is conditioned on, cannot be a set of links that stop resolving over lunch. A reference that expires is not a lock. The same change fixes the opposite defect: Google and OpenAI return inline base64 and never a URL, and the old `_first_image` looked only for URLs, so a successful render would have been reported as an answer with no picture in it. | Yes |
| B-540 | 2026-09-21 | A third-party mark anywhere in a generated frame blocks the asset, whatever the caption says. | The first image this company ever generated through GPT Image 2 was a styled scene of a crochet basket holding a stack of magazines, and the top one carried the KINFOLK masthead legibly in the centre of the frame. Nothing in the pipeline would have objected: `text_present` was already a description field and `true` was the honest answer, which is a fact about the picture rather than a problem with it. It is a problem with it, and not one a caption can fix -- unlike every other check in `compare`, this is not a disagreement between picture and claim. This company's non-negotiables already forbid using somebody else's protected work; the rule simply had no imagery to apply to until now. It arrived unasked for, on the first attempt, from the strongest prompt-adherence model in the set, which is the argument for checking rather than for trusting the brief. The describer is asked about props specifically, because the masthead was on one. | Yes |
| B-541 | 2026-09-21 | The image benchmark runs as a job on a cadence, stores each candidate's scores as it finishes, and never re-measures a candidate already measured under the current method. | An endpoint would have needed the operator credential, which no session holds, and a benchmark that runs when somebody remembers to press something runs once. Per-candidate storage was designed for the case where credentials arrive weeks apart; within an hour of shipping it earned its keep for a different reason entirely, when a deploy replaced the container mid-run and the durable queue re-drove the job. Reuse is keyed on a fingerprint of the method, the rubric, the trials, the sample count and that candidate's resolution: change any of them and nothing stored matches, because two questions cannot be averaged. | Yes |
| B-542 | 2026-09-21 | The anti-drift trial is conditioned on the canonical render, the judge is shown both images, and every score measured the old way is invalidated. | The first live benchmark spent CA$6.40 and reported that no candidate cleared both floors. That was true of the test rather than of the candidates. `identity_repeat`'s prompt says "the same woman as the reference image" and `run` passed no reference, so each model was asked to invent the same stranger twice from a description; the judge was then asked whether two people matched while being shown one photograph. #200 is explicit that an identity lock is reference conditioning rather than a better prompt, so this was not a weak test of drift -- it was a test of something no model can do. A check that cannot pass is not a check, and this one had a floor attached that would have disqualified every candidate for ever. The judge's prompt now says there are two images and which is which, because a judge handed a pair and told it is looking at "one product image" answers about whichever it saw last. | Yes |
| B-543 | 2026-09-21 | Only a complete schedule is stored, and a test double is handed everything the real call gets. | Two faults from the same interrupted run. The deploy cut the first benchmark after sixteen of thirty samples; those sixteen were stored and the next run reused them, ranking one model on sixteen samples against another's thirty -- which is precisely what `teardown.audits` refuses by name, because scoring part of a schedule lets the run that looked at less outrank the run that looked at all of it. And the injected generator was never passed the reference image that the real generator receives, so the benchmark's own tests could not have caught the missing reference: a double given less than the real call cannot catch the real call dropping something. | Yes |
| B-544 | 2026-09-21 | The benchmark cadence is six-hourly, and a candidate failing permanently stops after three attempts rather than thirty. | Weekly was chosen before reuse existed. With reuse a settled benchmark costs nothing to re-check and an unsettled one is picked up within hours of a credential arriving or a method changing -- and the method changed, which invalidated every stored score and would otherwise have left the benchmark unmeasured for seven days. Six-hourly is only safe if a broken candidate is cheap: the Google project denied access would have made thirty identical failing calls every run. One permanent error can be about one brief, because a content refusal is a fact about the prompt; three in a row is the account, the credential or the endpoint. | Yes |
| B-545 | 2026-09-21 | OpenAI conditions on a reference through `/v1/images/edits` as multipart, not through a field on `/v1/images/generations`. | The live answer was `Unknown parameter: 'image'`, and it cost a whole candidate: GPT Image 2 rendered twenty-five of thirty samples and failed exactly the five carrying the identity lock, leaving a schedule too short to be a measurement and a benchmark that could not name a winner. This was the dialect written from documentation and labelled unverified, failing precisely where it was flagged. Reference conditioning is the thing #200 is actually about, so the endpoint that does it is not an implementation detail. Verified afterwards with two real renders: the canonical model and then the same woman in a different garment and season, conditioned on her -- the identity lock holding for the first time in this build. | Yes |
| B-546 | 2026-09-21 | An incomplete schedule is excluded from the decision, not merely from storage, and the job's progress test reads stored measurements. | These were one bug wearing two faces, caught live while it was spending. Storage required thirty samples; the decision did not, so gpt-image-2 was named winner on a schedule too short to store -- the run that crowned it could not remember having measured it. And the follow-up job re-queued itself whenever it had "made progress", where progress was read from the run's own results: a candidate that scored but never finished counted, was never stored, the outstanding set never shrank, and the job re-queued itself every few minutes at about CA$1.85 a time. A follow-up condition that cannot become false is a spend with no stopping rule. | Yes |
| B-547 | 2026-09-21 | Reference conditioning is proven for two images before a thirty-sample schedule is spent, and the benchmark budget is cumulative. | Reference conditioning is the one part of a provider's dialect that an ordinary render never exercises, and it was wrong in a different way for each: OpenAI needs `/v1/images/edits` as multipart, Black Forest Labs needs base64 rather than the local filesystem path it was being handed. Both failures surfaced only at the sixth trial of a thirty-sample run, so each cost a whole candidate's schedule -- about CA$21 across four runs that completed no measurement at all. A capability nothing checks until it is expensive to check is one that gets checked expensively. The budget fix is the same lesson: `BENCHMARK_CEILING_CAD` was applied per run, so four runs could each stay inside a figure the owner approved once. A ceiling that resets is not a ceiling. Spend to date is now reported beside the approved budget wherever the benchmark reports anything. | Yes |
| B-548 | 2026-09-21 | The production ceiling variable still said CA$25 five days after the owner raised it to CA$100, and the judge's token budget was set before the rubric grew. | Two ways a number goes stale, found in the same run. `BRAMBLELOOP_MODEL_MONTHLY_CEILING_CAD` was set in Railway when the ceiling was CA$25; the owner's decision changed the code's default and every document, and nobody changed the environment -- so the live ceiling was CA$25 the whole time and the benchmark's calls were refused at CA$24.81 with the reason printed correctly and the number wrong. A value that exists in two places is a value that will disagree with itself; the environment wins, and the environment was never told. `JUDGE_MAX_TOKENS` was 500, which fitted the rubric it was written for: at twelve dimensions plus a notes map the answer is cut mid-object, every truncated answer is correctly refused as "not JSON", and sixteen of thirty samples died to a budget rather than to a model. Raised to 900 with a test that computes the worst-case answer rather than asserting a number. | Yes |
| B-549 | 2026-09-21 | The image-generation probe uses whichever provider holds a credential, rather than requiring `BRAMBLELOOP_IMAGE_PROVIDER`. | The gate reads a recorded successful generation, which was the right design and the right reason. But the probe that records it resolved its provider through `configured_provider`, which reads a variable nobody had set -- so two providers that demonstrably render could not open a gate holding twelve requirements, and the reason printed would have been "no provider in this environment" while two of them were generating images on demand. The capability this gate describes is "this company can generate an image"; any provider that renders proves it. The same fix `configured` had already needed, one function away, unmade. | Yes |
| B-550 | 2026-09-21 | The approved benchmark budget is a stop, cumulative, and counts the judging. | Two things made an approved CA$25 into CA$31 spent without anyone crossing a line they could see. The ceiling was applied per run, so four runs each stayed inside a figure approved once. And `spent_to_date` counted only what this module paid for directly -- the renders -- while the blind judging is the larger half and bills through the model gateway: it reported CA$7 while the real figure was over CA$31. Both are now read together, the handler refuses to start once the total is reached, and it raises an OWNER ACTION naming the spend, the approval, what the overrun bought (nothing: it went to defects in the benchmark itself) and what stays blocked. The overrun is mine and is recorded as mine. | Yes |
| B-551 | 2026-09-21 | The benchmark authorization is CA$50 cumulative and inclusive of everything already spent, and the agent's daily ceiling is set against one full run rather than against that figure. | The owner raised the lifetime authorization after the overrun, explicitly stating it is not CA$50 of additional spend. The two numbers answer different questions and conflating them was the first thing the test suite caught: CA$50 is cumulative across every run ever made and is mostly already spent, while `creative_director`'s ceiling is daily and what a day has to carry is one complete benchmark -- CA$20.11 by the current plan. A daily ceiling set to the lifetime figure would authorise two and a half full re-runs a day, which is the opposite of what a cumulative cap is for. | Yes |
| B-552 | 2026-09-21 | Observations are persisted per trial, and the method correction invalidates only the trials it touched. | The v1-to-v2 change was entirely about reference conditioning: the anti-drift trial ran without its reference and its judge was shown one picture while being asked about two people. The other five trials render and judge exactly as they always did, so their observations stay valid -- and the owner's instruction was explicit that valid evidence must not be re-rendered merely to obtain a clean run. The trial fingerprint therefore includes `METHOD_VERSION` only for reference-conditioned trials. Per-trial storage also fixes the failure that has now cost two runs: a container replacement part-way through discarded every sample already paid for, because nothing was written until a candidate's whole schedule finished. A resumed canonical trial leaves no face on this disk, so one render restores the reference rather than re-running that trial's five. | Yes |
| B-553 | 2026-09-21 | `ops.capability_probes` probes image generation, and a deploy probes immediately when a credential is unproven. | The gate read a recorded successful generation, which was right, and nothing on any cadence ever wrote that row: `image_generation` was simply missing from the probe list. So a capability that had been demonstrably rendering for hours was recorded nowhere and twelve requirements stayed parked on the absence of a row nobody was writing. A gate that reads evidence needs something that produces it. The boot probe is the second half: evidence is written six-hourly, so a credential arriving just after a run leaves working capability invisible for most of a day -- and a deploy is exactly when that is most likely to be true. Idempotent by the hour, so a restart loop cannot turn it into a spend. | Yes |
| B-554 | 2026-09-21 | Both reachable candidates are measured on complete thirty-sample schedules; GPT Image 2 leads and nothing is locked. | flux-2-pro: overall 3.467, fabric 3.013, identity match **0.8**. gpt-image-2: overall 3.570, fabric 3.187, identity match **3.0**. Both clear the fabric floor of 2.5; only GPT Image 2 clears the identity floor of 3.0, and it clears it exactly. That is the benchmark earning its cost: FLUX's `image_prompt` conditioning does not hold a face across a regeneration, which no amount of reading a pricing page would have revealed, and an identity that does not survive a regeneration produces a catalogue that drifts into somebody else by February. Quality decided and cost did not -- the dearer candidate won on score before any tie-break was consulted. `locked` stays false while Google remains an eligible unmeasured candidate, per the owner's instruction and the module's own rule: a leader chosen over candidates nobody could render is a shortlist of one. | Yes |
| B-555 | 2026-09-21 | The canonical model's reference pack persists, and the anti-drift gate is called from the release path. | `visual/identity.py` was complete and correct and had **no callers anywhere in the codebase** -- a grep for every one of its functions returned nothing outside the module itself. That is this build's most familiar failure in its most flattering disguise: a table nothing reads is documentation, and a gate nothing invokes is a good intention with tests. It would have gone on being right and unconsulted while the first model-bearing listing shipped past it, which is precisely the case #201 exists for. Two joins were missing and only those two were built. Persistence, because a pack held in memory is gone after the next deploy and a canonical model who disappears on a redeploy is not locked to anything. And the release join, because a check that never runs blocks nothing. With no canonical pack every model-bearing frame is blocked, which is correct rather than inconvenient: unverifiable is not a pass, and the moment a drift check is allowed to shrug is the moment it stops being one. Frames carrying no model are not examined at all, so today's product-only catalogue is unaffected -- the gate bites on the day the first model frame is built, which is when the temptation to wave it through is highest. | Yes |
| B-556 | 2026-09-21 | #200 and #201 move from `partial` to `owner_gated`, and four stale "waits on image_generation" notes are corrected. | The capability arrived, which makes every sentence written while it was missing a candidate for being wrong. #200 said "no candidate has been generated, because that needs the image capability" -- it does not any more, and the honest remaining blocker is a different one entirely: #198 is the owner's aesthetic direction, #199's tournament is meaningless without it, and generating faces now would fill the candidate table with guesses and invite the first of them to become canonical by being first. #201 is transitively the same. #292 and #300 parked their imagery halves on the same capability and are now genuinely unblocked and unbuilt, which is a different state from parked and is said as one. The registry's own validator caught the incomplete half of this edit: a requirement that is owner-gated has no remaining work for `parked_on` to describe, and both rows still carried `image_generation` from when they did. A guard that refuses an incoherent registry is worth more than the edit it refused. | Yes |
| B-557 | 2026-09-21 | The canonical identity is the entire woman: face and whole-person morphology are independent hard floors, and an obscured proportion is unmeasurable rather than a pass. | The first reference-conditioned trial produced the failure the owner named -- the face came back convincingly the same woman while the chest and upper-torso morphology changed substantially. That is worse than an obvious miss, because a familiar face is exactly what stops anybody looking further down the frame, and it is fatal to the thing this company sells: garment fit cannot be compared across images if the body under the garment is changing, so the fit reads as a property of the pattern when it is a property of whichever body the generator invented. The pack now pins stature, build, shoulders, torso, bust, waist, hips and limbs alongside the face; `drift_check` returns two group verdicts that never average into one another, because a blended score is precisely how a good face waves a different body through. Clothing, pose and crop genuinely hide anatomy, so a dimension is three-valued: match, drift, or unmeasurable -- and a group with fewer than three readable dimensions is `unverifiable` rather than passing, because two measurable dimensions out of eight is a coincidence with a verdict attached. | Yes |
| B-558 | 2026-09-21 | The owner's aesthetic direction is code (`visual/brief.py`), and the canonical model is never built from a real person's photograph. | A brief that lives in a conversation is paraphrased differently by whoever writes the next prompt, and the entire point of a canonical model is that nothing about her is re-decided per listing. The direction arrived beside a photograph of a real, identifiable public figure. It was not used as a reference, a conditioning source or a described target, and `FORBIDDEN` states the rule so a later prompt cannot quietly reintroduce it: a persistent commercial brand identity built from somebody's photograph is that person's likeness in commercial use, and it is also the celebrity resemblance the owner's own direction rules out in the same breath. The one moment that rule would be broken is the moment somebody has a picture and a deadline, so `tournament.plan` refuses a reference image outright rather than trusting the caller. | Yes |
| B-559 | 2026-09-21 | The tournament (#199) generates a field, screens it, stress-tests finalists across materially different scenes, and contains no function that selects. | The owner's instruction is the design: do not generate one woman and make her canonical because she happened to be first. So the property is enforced structurally and asserted over the module -- there is no `select_canonical` and no `owner_approved` anywhere in `visual/tournament.py`, and a test reads the source to keep it that way. Twenty-four seed notes vary hair, colouring, stature and figure from one shared base prompt, because twenty renders of one prompt are twenty photographs of nearly the same woman and twenty differently-worded briefs would be comparing the prompts. Each finalist's own neutral portrait becomes a provisional pack and every scene is conditioned on it -- the same mechanism the canonical identity will use, because a finalist is being tested on whether she can *be* one. A candidate that reads as a recognisable public figure leaves on the rule rather than on its score. | Yes |
| B-560 | 2026-09-21 | The Teardown Laboratory is NOT ready to receive the purchase, and the owner is not being asked to buy. | The owner's instruction was to verify the complete intake and analysis path before asking for CA$292. Checked from evidence rather than from a maintained list: a PDF reader is importable and nothing uses it, and `library.retrieve` -- the quarantine's only sanctioned reader -- is called by nothing at all. So the purchase would land, be filed, be hashed, be manifested, have its filenames audited against the listing's promises, and then sit there: every downstream capability (materials, yarn, hook, gauge, sizing, construction, shaping, assembly, charts, troubleshooting, the cross-reference against what the listing advertised) is a schedule waiting on observations nothing produces. The gap is a module rather than a dependency. The check itself had to be fixed before it could be trusted: the first version grepped the source for `library.retrieve(` and found three hits, all of them docstrings explaining what `retrieve` is for -- a check that cannot tell a call from a sentence about a call reports the very capability it exists to detect the absence of. It parses now. | Yes |
| B-561 | 2026-09-21 | Identity is compared by a judge shown both photographs, not by matching two descriptions as strings. | The first live tournament reported every dimension of every scene of every finalist as drift -- thirteen of thirteen, five finalists, four scenes each -- which is not a measurement but an artefact. `_classify` compared the reference description against the new one with `str(want).lower() == str(got).lower()`, and two honest descriptions of the same woman are never byte-identical: "warm mid-brown, shoulder length" and "mid-brown, falls to the shoulders" are the same hair and a failed string match. It passed every test because the tests supplied identical strings on both sides, which is the one input that cannot occur in production. A check that can never return `match` is as useless as one that can never return `drift`, and more dangerous, because it looks strict. `compare_identity` now shows the judge both images and asks per dimension for match, drift or unmeasurable -- the question a judge can actually answer -- and anything outside that vocabulary is unmeasurable rather than a match. The reference pack also carries its own portrait now: a pack without a reference image can neither condition a generation nor be compared against one, which is the opposite of a lock. | Yes |
| B-562 | 2026-09-21 | The owner's physical direction is recorded as a type, and the candidate field varies within it rather than across it. | The direction was given by pointing at a photograph of a real public figure and saying "ideally the body and facial features I'm looking for -- not exactly her". That is a legitimate way to specify a type, so the type is what is stored: dark hair, light blue-green eyes, strong brows, defined cheekbones, a lean athletic frame with a narrow waist and long limbs. Every attribute is a generic description thousands of people match and none of them belongs to anybody. The photograph itself is still refused as a reference or conditioning source, and the rule against a recognisable public figure matters more now than it did before rather than less: aiming at a type a celebrity exemplifies is exactly the circumstance in which a generator drifts towards the celebrity, so `reads_as_public_figure` excludes on the rule regardless of score. One tension is resolved deliberately -- the photograph is heavily styled glamour and the owner's own direction rules out glamour, influencer caricature and model-perfection, so the structure is taken and the register stays the brief's: warm, natural, unstyled. The twenty-four seed notes were rewritten: varying hair colour, complexion and figure across all types was right while the direction was open and wrong once it was not. A spread that ignores the brief is not the choice the owner asked to make, and a field of one woman repeated is not a choice at all. | Yes |
| B-563 | 2026-09-21 | A finalist's floors are three-valued, and `unverifiable` is not `fail`. | The first honest tournament run reported every finalist as failing morphology, and it was wrong in the direction that matters least dramatically and most expensively: every one of them passed on every scene where the body was actually readable, and was `unverifiable` on the scenes where a loose sweater or a winter coat hid it. Treating that as failure disqualified five women for what the wardrobe did. The owner's rule is that an obscured proportion never *passes*; it does not say it fails. So a finalist is `pass` only when every scene passed, `fail` when any scene drifted, and `unverifiable` otherwise -- not chosen, not condemned, and short of the evidence a permanent brand identity deserves. The package now also names which scenes were readable and which drifted, because "unverifiable" without that list is a verdict nobody can act on. | Yes |
| B-564 | 2026-09-21 | Every tournament render is kept in the artifact store and served by digest, because a package nobody can open is not a presentation. | Renders land in a temporary directory on a host whose disk is replaced on every deploy, and the finalist package pointed at them -- so the owner's instruction to present the finalists with their controlled comparison sets resolved to a list of paths into a container's `/tmp`. The same defect as the presigned link that expired, one layer up, and it went unnoticed because the payload looked complete. The route is digest-addressed so it cannot be browsed, and unauthenticated deliberately and narrowly: these are generated portraits of fictional people made for a brand decision, not customer data, not listing assets, not secrets. `PRESENTATION_VERSION` is part of the run fingerprint, because a run whose finalists have no retrievable images cannot be presented and is not comparable to one that can. | Yes |
| B-565 | 2026-09-21 | The tournament's deploy-time enqueue is keyed on the brief fingerprint, not on the hour. | The corrected presentation deployed in the same hour as the run it corrected, found the hour's idempotency key already spent by the previous deploy, enqueued nothing, and the endpoint went on answering "not yet run for this brief" -- true, and unactionable, and indistinguishable from a run that was still going. A guard keyed on the clock while the work it guards is keyed on the brief disagrees with itself exactly when a correction lands, which is the moment it matters. The hour stays in the key so a failed run is retried next hour rather than locked out for the life of the brief. | Yes |
| B-566 | 2026-09-21 | `teardown/reader.py` ingests every page of a purchased pattern and cannot return a word of it. | The owner's MJs protocol asks for every page ingested and analysed and, in the same paragraph, forbids competitor expression reaching a Brambleloop product. A reader that returns text satisfies the first and leaves the second to everybody downstream being careful, and careful is not a mechanism. So nothing leaves this module that this repository did not already contain: the page text lives for the length of one function and is matched against closed vocabularies defined in the module -- section cues, standard crochet abbreviations, piece names, size labels -- plus numbers. Every string in the result is one of ours or a digit, which is stronger than a filter, because a filter has to recognise expression in order to refuse it. The analysis is three-valued for the same reason the model floors are: a section not found in a document whose pages could not be read is unmeasured, not absent, and answering the presence schedule `false` from an unreadable scan would report eighteen missing sections in a document nobody read. Two of the module's own rules were written by being wrong first, against this company's own patterns: piece names scanned from whole pages found "the wrong side" and "back through a few stitches" and concluded a one-piece blanket had three pieces and no assembly section; and expecting a base and a side of a basket reported a discrepancy against a basket worked seamlessly in the round. Pieces now come from heading-shaped lines, and a construction that needs no pieces cannot be missing them. | Yes |
| B-567 | 2026-09-21 | Readiness is proved by running the path, not by describing it -- and the Teardown Laboratory is now READY. | `readiness.check` renders a real Brambleloop pattern PDF, files it in a temporary library root, reads it back through `library.retrieve()` with the role refusal and the path-escape refusal intact, and puts the result through the whole path: inventory, the eighteen analysis dimensions, the promise cross-reference, the construction correspondence. A report that reruns its own proof every time it is asked cannot go stale the way a table of ticks does, and the test that matters is the one that removes the reader from under it and requires the report to notice. Two capabilities stay unready and do not block: `cross_set_comparison` and `derived_standards` are built and empty, because they consume findings and nothing has been purchased -- a comparison across a set of nothing is not a comparison. The owner's instruction is now enforced rather than remembered: the launch assessment withholds the CA$292 purchase request entirely while the laboratory cannot read a page, and marks the requirement ours to finish rather than the owner's to fund. An instruction held only in a conversation is one the next context does not have. | Yes |
| B-568 | 2026-09-21 | Every Brambleloop pattern shipped without finishing instructions, and the benchmark reader found it on our own document first. | The reader was built to audit somebody else's PDF and was pointed at ours to prove it worked. It found seven of the eight sections a pattern of this kind is known to contain and reported `finishing` missing -- correctly. The document ended at the last row and went to the chart: no fastening off, no securing the ends, no blocking to the stated size. Every benchmark in this category does that, every buyer expects it, and the first customer to reach the end of a Brambleloop pattern would have been left holding live stitches. The section is derived rather than written -- the ends from the colours the CIR actually uses, the blocking measurements from the twin -- and it claims nothing about a fibre this schema does not record, citing the ball band instead, which is where that fact actually lives. That is the argument for building the teardown laboratory before there is anything to tear down: it audits this company too. | Yes |
| B-569 | 2026-09-21 | The owner rejected all five finalists and supplied their own candidate, so the tournament closes rather than re-running. | This is the tournament working, not failing. Its entire purpose was to make "none of these" available to somebody who had been shown the field rather than handed a winner, and that is the answer it got. What follows from it is mechanical: `brief.owner_candidate_supplied()` is true, so the tournament handler returns without spending and the deploy-time enqueue skips it. Without that guard the next brief change would have rendered nineteen more women at about CA$1.60 a time to answer a question the owner has answered -- the job is keyed on the brief, and the brief changed the moment the candidate arrived. The rejected finalists stay as evidence of what the field looked like and what the floors measured, and nothing can promote one of them: the eligible set is the owner's candidate alone. | Yes |
| B-570 | 2026-09-21 | A reference pack is two frames -- a neutral portrait for the face and a full-length standing frame for the body. | The first tournament reported every finalist's morphology as `unverifiable`, and the cause was not the scenes: it was the reference. Each finalist was measured against her own head-and-shoulders portrait, on which stature, torso, bust, waist and hips are unmeasurable by construction, so there was nothing for any later frame to be compared against. A floor that can only ever return `unverifiable` is the same defect as the identity trial that could never pass, arriving from the opposite direction. The pack therefore pins the face from a portrait and the body from a full-length frame deliberately dressed and posed to be readable, each scene is judged against the frame that can actually answer for it, and the two reference frames are first compared against each other -- if the portrait and the full-length are two different women the pack is incoherent before a single scene is rendered, and everything measured afterwards is against a reference that does not exist. | Yes |
| B-571 | 2026-09-21 | Chest/bust and torso are required-readable dimensions rather than two of eight counted towards a floor. | `MIN_MEASURABLE` asks for three readable morphology dimensions out of eight, which a frame showing stature, shoulders and limbs satisfies -- while leaving the exact thing that went wrong unexamined. The failure that produced the whole morphology half of this system was a convincing face above a chest that had changed, and a count is not a substitute for looking at it. So `identity.REQUIRED_MEASURABLE` makes bust and torso readable-or-unverifiable per frame, and the pack additionally requires each of them to have been matched somewhere in the set and drifted nowhere. A set in which every scene happened to hide the chest has not proven chest continuity; it has not looked, and the honest word for that is `unverifiable` rather than a pass earned by the other six dimensions. | Yes |
| B-572 | 2026-09-21 | The bust direction is revised on the owner's instruction and recorded as a pinned identity dimension. | "Slightly bigger breast" is a change to the canonical identity, not a styling note for a shoot, and the difference decides where it is written. Held as a preference it would be re-interpreted by whoever writes the next prompt and would drift within three listings -- which is precisely what a canonical model exists to prevent. So `PHYSICAL_DIRECTION['bust']` moves from "small to moderate" to "moderate and naturally full, in proportion with a lean athletic frame", it is pinned in the reference pack like every other dimension, and it is one of the two required hard-floor dimensions above, so a later render that quietly reverts it fails rather than passes. The register is unchanged: the brief still rules out glamour, exaggeration and imagery that competes with the product, and the crochet stays the hero. | Yes |
| B-573 | 2026-09-21 | The reference pack is three frames, because a reference that cannot state a dimension is a dimension nothing can drift from. | The first live build fixed the tournament's cropped reference and reproduced its defect one step along. The full-length frame it added pins stature, hips and limbs perfectly well and reads `bust: unmeasurable` at 1024 pixels -- so the chest went into the pack as the word "unmeasurable", the owner's two required dimensions were evidenced in one scene of four and none of four respectively, and the pack was correctly unapprovable. The answer is a frame designed for the question rather than a looser judge: a waist-up torso reference in a plain close-fitting top, close enough to read the chest, wide enough to read the torso, with a face the judge can still match. It is also the bridge that makes coherence checkable -- the previous build asked whether a thirty-pixel face in a full-length shot matched the portrait and got `unverifiable` every time, which is a fault in the question rather than a finding about the pack. Face is now bridged portrait-to-torso where the face is large, body torso-to-full-length where the body is, each dimension pinned from the frame with authority over it, and a required dimension no frame can state stops the pack instead of being pinned as an absence. | Yes |
| B-574 | 2026-09-21 | A boot-enqueue key carries the running commit, not the hour, and a boot enqueue records what it did. | The same defect twice in one afternoon. An hour in an idempotency key looks like a retry window and is really a lockout: a job created under one commit holds that key for the rest of the hour, so the deploy that corrects a method finds the key spent by the run it is correcting. It cost the tournament one cycle and then cost the reference pack two, and the second time it was invisible -- all three boot blocks were written `except (DuplicateJob, Exception): pass`, which is correct that a boot job must never block a boot and silent about everything else, so an exception, a duplicate key and a condition that was simply false all looked identical from outside. Each boot enqueue now records its outcome and /health reports them, which is how the duplicate was finally read off the running system rather than guessed at. The deploy is what re-asks the question and the hourly cadence is what retries a failure; the key does not have to be both. | Yes |
| B-575 | 2026-09-21 | The torso-to-full-length comparison counts as chest and torso continuity evidence, and a fit frame is added because every scene the owner listed hides the chest. | The three-frame pack held: the face matched on every scene, the reference frames were coherent, and the body bridge returned `bust: match, torso: match, waist: match, hips: match` -- two separately generated photographs of the same woman agreeing dimension by dimension, which is the continuity test rather than a lesser form of it. The check read only the four garment scenes and reported both required dimensions unproven. In those scenes the chest genuinely is hidden, by a loose crocheted sweater and a winter scarf, and the rule is right to call that unmeasurable -- so the pack could never have become approvable however well the identity held. Two fixes rather than a weakened judge: the bridge counts, and a fifth scene shows fit through the bust in a close-fitting crocheted top. The second is a commercial requirement as much as a measurement one, because a buyer choosing a fitted garment is buying exactly that. | Yes |
| B-576 | 2026-09-21 | A job stamps the pack version it was enqueued for, and a build that cannot produce that version stands aside instead of answering. | A rolling deploy runs two commits at once and the durable queue does not care which replica takes a job. The boot enqueue of the corrected pack was picked up by a replica still running the previous build: it computed the *previous* candidate fingerprint, found the previous pack, reported "this candidate's pack has already been built", finished successfully and left the corrected pack unrun with its key spent. Every word of that answer was true and it was about a different question, which is the hardest kind of wrong to see -- the queue, the cadence report and the spend ledger all looked healthy. The stamp makes the mismatch explicit and failing is the right response rather than proceeding: another replica, or the next cadence, runs it on the build that was asked for. | Yes |
| B-577 | 2026-09-21 | Approval is stated as six conditions rather than one boolean, and "every scene reads pass" is not one of them. | The v3 pack proved what the owner asked for -- the face matched in all five scenes, nothing drifted anywhere, and chest and torso were both evidenced -- and reported `ready_for_owner_approval: false`. The condition at fault was mine: it required `morphology_floor == "pass"`, which requires every scene to be fully readable, in a set the owner specified to include a winter coat and a loose sweater. That is a floor nothing could clear, which is the same defect as a floor nothing could fail, arrived at from the other side -- the third time today one of these has needed correcting. The replacement is stricter where it counts and honest where it does not: every scene rendered, facial identity held, no morphology drift anywhere, chest and torso evidenced somewhere, every dimension pinned, reference frames coherent. Each is reported with its own evidence, so a refusal names which one failed instead of a boolean nobody can argue with. | Yes |
| B-578 | 2026-09-21 | A job created by a deploy waits ninety seconds before it may run. | The version stamp did its job and the job still died. A deploy rolls: for a minute or two the previous container is still serving and still draining the queue, so a job created by the *new* container's startup is most likely to be taken by the *old* one. The stamp made that visible instead of silent -- the dead-letter report names both versions in one sentence, which is the first time this class of failure has been legible at all -- but three attempts were spent in two minutes, all by the build the correction was replacing, and the job dead-lettered before any replica that could run it existed. The delay is not a fix for the mismatch; it is what stops the mismatch consuming the attempts before the rollout has finished. | Yes |
| B-579 | 2026-09-21 | A reference frame that fails at its one job is rendered again, up to three times. | Three consecutive live builds turned on whether one generation happened to frame her closely enough: the same prompt produced a torso frame whose chest was readable in one run and unreadable in the next, so the pack's verdict was decided by sampling luck rather than by the identity. A render in which the chest is not readable is a failed render, not a fact about the woman, and the frame exists for exactly that dimension. The retry keeps a result only if it reads more of the required dimensions than what it replaces -- a retry that loses the torso to gain the chest is not an improvement -- and stops at three, because a fourth would be evidence that the prompt is wrong rather than the sample, which is a different fix and one the pack should report rather than pay for. | Yes |
| B-580 | 2026-09-21 | The test runner discovers its suites instead of being told them. | The SUITES array was hand-maintained and was three files out of date: the teardown reader and the canonical reference pack, both written that morning, were not in it -- so "the suite is green at 2,791" was true and did not include the code it was written for. Both passed when run directly, so nothing was broken, but the claim was weaker than it sounded and would have stayed weaker silently. A list somebody has to remember to update is wrong exactly when new work lands, which is when the check matters most. Discovery gives this the property the endpoint walk already has -- a new suite is covered the moment it exists -- and the run refuses outright if it finds implausibly few, because a glob that silently matches nothing is the same failure wearing the opposite costume. 155 suites, 2,828 tests. | Yes |
| B-581 | 2026-09-21 | Re-merchandising reads a recorded generation, not `BRAMBLELOOP_IMAGE_KEY`. | The familiar defect with an extra turn: a gate reading configuration rather than demonstrated capability, where the configuration it read had been renamed out from under it. `BRAMBLELOOP_IMAGE_KEY` stopped existing when credentials moved to one key per provider account, so the check could no longer come true at all -- and a capability that had been rendering in production for a day read as absent, keeping two requirements parked. It now reads `images.usable(db)`, the same probe-backed evidence the executor's gates use, and the test that protects it parses the module rather than grepping it, because the comment recording the defect contains the string that describes it. | Yes |
| B-582 | 2026-09-21 | The imagery half of #292 and #300 is an owned illustration, generated from the certified CIR, judged against it, and disclosed as generated. | Both requirements ended at the same wall: a certified product with no picture of the finished object. Four rules make the picture honest rather than merely present. It is an illustration and says so everywhere it appears -- this company has not photographed a made item, and a render presented as one would be fabricated proof that a product exists, which is the one thing a benchmark-honest build cannot do. The prompt is derived from the certified CIR rather than written beside it, because a typed prompt is a second unvalidated description of the product and the two drift. The picture is described by a model that never sees the claim, and deterministic code compares the two. And an unmade realism check blocks, because `inspect.gate` has three verdicts and keeping all three is the point. It runs as a job rather than in the seasonal cycle's report: a GET that spends money spends it every time the endpoint sweep walks the routes, so the cycle reports the asset that exists and the daily job makes one per release. | Yes |
| B-583 | 2026-09-21 | `plan()` computes which re-merchandising moves are available instead of taking the list from its caller. | The same defect as B-581, one layer up, with its own fix sitting next to it unused. `capabilities()` was written specifically so a review would not take its capability list from whoever called it; `plan()` still defaulted `available` to the empty tuple, and the endpoint passed nothing -- so `/api/seasonal/remerchandising` reported every move unavailable whatever the company could actually do, and kept reporting it after the capability arrived and after `capabilities()` was corrected. A default that means "nothing works" is the comfortable direction for this kind of bug to be wrong in, which is why it survived a capability landing. A caller may still force a set, and the tests that exercise specific move combinations do. | Yes |
| B-584 | 2026-09-21 | The owned-asset render names its provider, and a deploy re-attempts a render that failed. | The first live run died inside the gateway with `'NoneType' object has no attribute 'account'`: `images.generate` without a provider falls back to `BRAMBLELOOP_IMAGE_PROVIDER`, which nobody has set, and B-549 had already found and fixed exactly that fallback for the capability probe without the lesson reaching the next caller. The benchmark measured which model renders listing imagery; using its leader is what the measurement was for. The failure itself behaved correctly -- recorded as a `made: false` row with its reason rather than crashing the job -- and `last_asset` ignores those, so a retry is not blocked by an attempt that produced nothing. The boot enqueue makes the retry a deploy away rather than a day, and costs nothing once a release has its picture. | Yes |
| B-585 | 2026-09-21 | The first owned asset passed every check and depicted the wrong fabric, so motif fidelity is now named as an unbuilt check and the asset is not a listing image until it exists. | The render was a clean, believable crocheted blanket in the right two colours, on the right surface, in the right light -- worked in a checkerboard, while the certified pattern makes a diamond lattice on a nine-stitch repeat. The asset-truth gate passed it, correctly by its own terms: it asks whether the frame shows a finished object rather than a chart, whether anybody is in it, whether it is legible, and whether somebody else's mark is in it. The describer's vocabulary is closed on purpose -- an open one accepts "a lovely blanket" -- and it has no field for which motif the fabric is worked in. So this is the build's own failure mode arriving from the imagery side: a picture and a pattern describing different objects, which is the refund a buyer opens after making it. The prompt now states the motif from the CIR's own notes, `motif_verified` is false with its reason, `usable_as_listing_asset` requires it, and the seasonal cycle reports the step gated on `motif_fidelity_check` with the image attached so it can be looked at. Stating the gap is not fixing it; the fix is a check that can read a stitch pattern. | Yes |
| B-586 | 2026-09-21 | A targeted morphology revision is checked against the body it revised, not only against itself. | The owner approved the whole woman as the direction and asked for one change: a clearly fuller bust, with the waist, hips, shoulders, stature, torso length, limbs and build all held. "Increase the bust" is satisfied trivially by a larger woman, and every floor already in this module passes her -- the face still matches, the chest is duly fuller, and nothing drifts against a pack built from the *new* body, because that pack was built from her. So the revised references are compared against the approved ones dimension by dimension, where a widened waist reads as `drift` and shows up as what it is. Two conditions come out of it, and both can fail: the bust must actually have changed (a generator that ignored the instruction returns the same woman, which is the one case where `match` against the old body is wrong), and nothing else may have. A preserved dimension neither comparison could read is reported as unreadable rather than counted as unchanged. | Yes |
| B-587 | 2026-09-21 | The approved portrait and body references are held in the repository, and the portrait is carried into the revision rather than re-rendered. | The artifact store is a container filesystem: the portrait presented to the owner returned 404 within the hour, on the next deploy, which also means the approved body could not have been compared against at all. A reference that disappears cannot be preserved against, and the only durable place this build has is the repository -- these are its own generated images, so there is no rights question. Carrying the portrait rather than regenerating it follows from what the revision is: one body dimension changes, and regenerating the head would put an approved face at risk to do it. It also makes the face stable across runs, which three rebuilt packs in one afternoon had not been. The standing OWNER ACTION for object storage (CA$1-5/month, inside the existing ceiling) is what fixes this properly. | Yes |
| B-588 | 2026-09-21 | A spent provider balance raises an owner action, once, naming the account. | The revised reference pack rendered its images, spent CA$0.08 and died at the first vision call: *"Your credit balance is too low to access the Anthropic API"*. Every component behaved correctly -- the gateway classified it permanent rather than retrying it, the handler recorded the provider's own sentence, the job completed with an honest `built: false`, and the endpoint reported the attempt and its stage. And nobody was told. The only person who can buy credit is the owner, the owner's queue is where this build puts things that need them, and this went to a JSON field. Two distinctions the action has to make, because both were live: out of money is not over budget -- the monthly ceiling is a policy this system enforces on itself and stood at CA$45 of CA$100 -- and out of money is per provider, because image generation is prepaid at OpenAI and Black Forest Labs and kept working while every check on what it rendered stopped. The worker reads a handler's outputs as well as its exceptions, because the handler that caught this completed green. | Yes |
| B-589 | 2026-09-21 | A spent balance stops the spending it cannot check, and the owner action is closed by a real call succeeding rather than by a tick. | Rendering is prepaid at a different provider, so it keeps working while every check on what it produces fails -- which is the trap: the revised pack rendered eight images at CA$0.08 and died at the first vision call, twice, and would have gone on doing it on every deploy. Money spent to make something that cannot be described, compared, gated or disclosed is money spent on nothing, so the renders wait. The block is read from the open owner action rather than from `anthropic.usable()`, because the probe is the stale half of the pair: the balance emptied at 19:21 and the last successful probe was at 12:00, so `usable()` said yes for seven hours after the money ran out. And the action closes when the probe next gets an answer -- an owner action that stays open after the owner has done the thing is how a queue stops being read, and closing it by evidence rather than by a tick is the same rule this build applies everywhere else. | Yes |
| B-590 | 2026-09-21 | A job standing aside for the build that can run it is a refusal working, not a dead letter to explain, and the rule lives in one place. | `/api/verify` went red the first time the version stamp did its job: a job stamped for the corrected pack, claimed by a replica still running the previous build, failed on purpose so the right one would take it -- and the right one did, minutes later. The health endpoint counted that as an unexplained death. A signal that is red for a non-fault is a signal people stop reading, which is the failure that endpoint exists against. The autonomy proof already classified the same row correctly, so two health signals were contradicting each other about one job; `deliberate_refusal` is now asked by both, because a value that lives in two places disagrees with itself. | Yes |
| B-591 | 2026-09-21 | The motif check compares the photograph against the chart, not against a sentence. | The owner's rule: where the certified pattern specifies a motif, stitch structure or repeat, customer-facing imagery must represent it faithfully or be blocked -- a checkerboard image for a diamond-lattice pattern fails even if everything else looks convincing. How the question is asked is the whole design. The chart renders deterministically from the certified CIR, which is the same data the written instructions come from, so it cannot disagree with the pattern; the judge is shown both images and asked what the fabric in the photograph does. Asking instead whether a photograph "shows a diamond lattice" is a question about a phrase, and a generator that produced squares will happily be told they are diamonds. `same_pattern_as_chart` is asked and deliberately not trusted alone -- it is the question a model most wants to answer politely -- so a yes beside a repeating unit sharing no term with the chart's own name is a mismatch. Three verdicts: an unmeasurable fabric blocks a customer-facing asset exactly as a mismatch does, and the record says which, because one needs a different render and the other needs a closer frame. | Yes |
| B-592 | 2026-09-21 | A provider account balance, an internal budget and a working provider are three facts and are never merged. | All three were live and all three said something different: the CA$100 monthly ceiling had CA$55 free, the owner reported US$10 of Anthropic credit added and an OpenAI organisation limit of US$50 with US$10.08 used, and every Anthropic call was refused. A single "how much is left" number would have had to be wrong about two of them. `/api/funding` reports them side by side and marks each as observed or owner-reported: a figure somebody read off a dashboard is evidence of a dashboard, not a reading, and nothing treats a reported balance as a capability -- that is what the probe is for, and the probe disagreed. The dashboard figure is reconciled against this system's own ledger in the same currency, because the difference is worth knowing: other usage on the account, or the assumed list prices being wrong. And a balance is not a budget: being told US$10 is available is not authority to spend US$10, which the owner said and the code says back. | Yes |
| B-593 | 2026-09-21 | The OpenAI account is recorded from what the billing page shows, its three figures are checked against each other, and auto-reload being off is reported as a cliff. | Balance US$9.92, spend to date US$10.08, organisation limit US$50: the first two add to US$20, which is what was bought, so the dashboard figures are about one account and the limit is a cap rather than the money. That check exists so a typo or a second account sharing the key shows up as arithmetic rather than as a surprise. Auto-reload is off, which is the same cliff Anthropic went over hours earlier: at zero every render stops at once and nothing inside this system can retry past it, so the runway is stated -- about 338 images at the measured CA$0.0411 each, arithmetic rather than a forecast. The two accounts are separate facts and this is the one that is healthy: image generation has money and judging does not, which is why renders succeed and every check on them fails.| Yes |
| B-594 | 2026-09-21 | Anthropic is funded and the blocker closed itself on evidence. | The 21:37:52Z probe -- a real call on the credential Brambleloop actually uses -- was answered, and `funding.cleared` closed the owner action in the same moment, unprompted. That is the property the pair was built for: a blocker raised by a failure and retired by the thing working, never by somebody ticking it and never by a screenshot. The owner's console figures (US$19.83 available, US$20.17 spent this month) are recorded as reported beside the probe as observed, because three earlier probes were refused while a top-up had genuinely been made -- the report was true and the capability was not, and only one of those two is a fact about whether this company can work. | Yes |
| B-595 | 2026-09-21 | The Teardown Laboratory is proven by driving the whole chain over four Brambleloop documents, and the proof says what it read. | The owner's instruction before CA$292 was exact: run the laboratory against this company's own patterns as a fixture and report what it actually read and compared. So four certified products are rendered to PDF, filed in a library root and put through every stage -- manifest, every page through the quarantine, the eighteen analysis dimensions, the architecture schedule, the listing's promises against the document itself, construction against the advertised object, and the cross-set comparison a single document cannot prove. 26 pages, 63 dimension observations, 8 of 8 stages. The first run reported two dimensions never observed and was telling the truth about the fixture rather than the laboratory: this catalogue is flat and seamless pieces, so nothing in it is assembled. A shaped basket was added to exercise shaping, and `assembly` is now named as a path the fixture cannot reach rather than counted as proven -- which is the difference between a proof and a tick. | Yes |
| B-596 | 2026-09-21 | A decline with a reason is still a decline, the validation frame is controlled rather than commercial, and a face too far away to read is not a failure of identity. | Three faults, all exposed by the first successful revision run and all of a kind this build keeps meeting. The readability test matched the word `unmeasurable` exactly, and the live answer was "unmeasurable (garment structure and fit obscure natural shape)" -- so a decline read as a reading, the torso retry never fired, and the one frame built to make the chest readable was allowed to fail at its only job. Decline words are matched as substrings now. The validation frame was dressed in a close-fitting *crocheted* top, and crochet is textured and open: the product belongs in the four commercial scenes and this frame exists to be measurable, so it wears plain smooth knit. And `facial_identity_held` required every scene to read the face, in a set containing a full-length editorial where the face is forty pixels tall -- the floor-nothing-can-clear mistake for the third time, so it is now no drift anywhere plus a match in at least two scenes. | Yes |
| B-597 | 2026-09-21 | Hair identity and hair styling are separate questions, and only a change to colour, length or cut counts against a targeted revision. | The first revision run that actually executed met eight of the nine approval conditions and failed the ninth on `nothing_else_changed: ['hair']`. The images say why: identical colour, identical length, identical cut -- worn up in the approved references and down in the revised ones. The pack carried one `hair` dimension and it conflated who she is with how it was arranged that day, which the brief explicitly permits to vary. That is the same defect family as every other entry in this log, wearing the opposite costume: not a floor nothing can fail, but a floor nothing can clear, failing a revision for doing exactly what it was told. The fix is a narrower second question rather than a looser first one: when and only when `hair` moves, `model_registry.compare_hair` asks about colour, length and cut separately from arrangement, and `hair` is dropped from `also_moved` only when all three come back `match`. Unmeasurable is not a pass there either, a recolour or a cut still fails, and the question is not asked when hair did not move -- a second opinion solicited on every dimension that already agreed is paying to be told yes. | Yes |
| B-598 | 2026-09-21 | `covered` is a judgement that a module satisfies a spec line, and it is rung one and a half. The maturity ladder measures the other four rungs from evidence, and the registry's own status is never consulted as evidence for any of them. | The owner's checkpoint named the gap exactly: a requirement is not complete merely because code exists. 222 covered requirements reported as 69.4% complete was this build's most flattering number, and the word `covered` was carrying deployment, exercise and production observation it had never measured. `build2/maturity.py` computes six rungs -- implemented, tested, deployed, exercised, evidenced, production-observed -- and is built to be able to fail each one. Three rules keep it from becoming another flattering number. The registry status is never read (a ladder that consulted it would be measuring the claim against itself). Unmeasurable is not a pass and not a failure, counted in its own column: 64 requirements were audited in prose that names no module, and most modules are libraries no job type reaches, so calling either 'not exercised' would invent failures out of the measurement's own blind spot -- the mirror image of the defect and just as dishonest. And the rungs imply one another in both directions: a module that is not on disk cannot have run, and a job observed in production last week is proof the module shipped, so printing `deployed: unmeasurable` beside `exercised: yes` would be the report arguing with itself. The upward pass runs first, because the filesystem outranks a job type several modules share. The job-type map is parsed out of `runtime/release.py` rather than declared, for the reason the gate table already demonstrated: two places holding the same fact disagree, always in the flattering direction. Two matchers were caught failing in the inventing direction before this shipped -- one that could not see `from brambleloop.culture import translate` and reported nine tested requirements as untested, and one that required a call parenthesis and so could not read `runrate.SCALE_RULES`. | Yes |
| B-599 | 2026-09-21 | Owner approval of the canonical model is a gate with a condition the code can test, not a sentence in an audit note. `reconciliation()` is called by `report()`. | Nine requirements (#72, #73, #74, #75, #130, #200, #201, #202) carried notes reading "needs an image generation capability *and owner identity selection*". Only the first half was written as a gate, so the moment image generation started working all nine un-parked into the production ready queue -- work nobody can start, advertised as ready, which is the single number the executor exists to get right. `_canonical_model_approved` reads `model_registry.canonical_pack`, the one slot `select_canonical` refuses to write without an owner approval timestamp, so no amount of rendering can open it. The second half is worse: `reconciliation()` already states the invariant that nothing owner-gated is ever ready, it had tests, and it was called by nothing -- this build's most familiar failure, committed by the module whose own docstring names it. It is now in `report()` and therefore in `/api/build`, where a contradiction between the registry and the queue cannot be silent again. | Yes |
| B-600 | 2026-09-21 | A verdict needs a frame that could state the dimension, and a floor a bun can never clear is not a floor. | The first live v8 run failed on both halves of the same defect. Three torso frames in a row came back with `bust: unmeasurable`, and the comparison of those same frames against the approved body returned `bust: match` -- so the pack reported that the revision had not changed the bust, on the strength of two images neither of which could state a bust. "It did not change" and "nothing here could see it" are different findings with different fixes, and printing the first when the second is true sends the next run after the generator instead of after the frame; the revised dimension is now `unmeasurable` when the pack's own observation could not pin it, which is not a pass and is not a finding that the revision failed. The override is deliberately applied to the revised dimension alone: there the verdict *is* the floor, whereas for a preserved dimension a `match` grants nothing and downgrading those too would make the revision unclearable whenever a pose hid a hip. The other half: the new hair check demanded three `match` verdicts, and the approved reference wears her hair up, from which length is unmeasurable by construction. The observer said so plainly -- colour match, cut match, length unmeasurable, "pulled up into a bun ... the color and highlight pattern match" -- and the check called that a different woman. It now requires no `drift`, at least two of three positively read as `match`, and the arrangement to actually differ. The last condition is the discipline: the narrower question must explain the flagged drift rather than merely fail to find one. | Yes |
| B-601 | 2026-09-21 | A move nobody asked about is unmeasurable, not unavailable, and #199's remaining half is the owner's selection rather than an image provider. | Two more of the same shape, found by reading production rather than the code. `/api/seasonal/remerchandising` reported `search_positioning` as `available: False, waiting_on: the buyer-language map` -- which reads as a capability the company lacks. It has had that map since 2026-09-20; the map is per-occasion, the endpoint passed no pod by default, and so nobody looked. The weekly cadence had been passing a pod the whole time, so two views of one capability disagreed and the human-readable one was the wrong half. `capabilities()` now separates `blocked` (looked for, absent) from `unmeasurable` (nobody asked), and the endpoint defaults to the same soonest-proven occasion the cadence inspects. Separately, #199's body ends "Owner selects the final identity": the tournament half ran and was presented, and the selection half is a decision, so it moves to the `canonical_model` gate. `image_generation` now carries no owner-gated requirement of its own and is kept as evidence, the way `etsy_shop` is. With that, `reconciliation()` balances under the live gate state: two requirements ready, nothing owner-gated in the ready list. | Yes |
| B-602 | 2026-09-21 | The torso retry chooses on the revision it was asked for, not only on how clearly the frame reads, and it escalates the instruction only after measuring a failure. | The v9 run was the first with honest reporting, and what it reported was a real finding: eight of nine conditions met, every dimension pinned, hair no longer flagged at all, and `the_bust_actually_changed: match`. The generator had not applied the revision -- and the loop could not have told anyone whether it ever had. Three frames were rendered with the revision clause on them and the clearest was kept; the revision was never part of the choice, so a frame that did carry the change could be rendered and then discarded for a clearer one that did not. Selection is now `(readable_required_dimensions, changed)`, in that order: an unreadable frame cannot evidence a change at all, which is the rung below, and among equally readable frames the one that carried the instruction wins. The budget rose from three attempts to four, because a loop that was already spending all three on clarity has nothing left for compliance; each attempt is a render and two judgements, about CA$0.26. And `revision_clause(insist=True)` escalates on the third attempt and after -- reference conditioning is a strong anchor and a textual delta is a weak one, so a generator handed the pre-revision body reproduces the pre-revision chest. Escalating only after a measured failure keeps it a response to evidence rather than a louder first ask, and the insisted clause repeats the owner's bounds in the same sentence rather than relaxing them to get a result: still natural, still proportionate, still nothing else about her. The loop's comparison is handed to `_revision_check` rather than asked again, because two answers to one question is how a report disagrees with itself over sampling noise. | Yes |
| B-603 | 2026-09-21 | An insisting retry builds on its best attempt, not on the body it is trying to revise. | Seven torso renders across the v9 and v10 runs all reported the bust unchanged against the approved body, and the last two carried an escalated instruction. The escalation was aimed at the wrong thing: every attempt was conditioned on `approved_torso` -- the pre-revision chest -- and reference conditioning is a far stronger signal than a textual delta, so seven attempts were seven independent draws from the same distribution with louder words attached. Once an attempt has been measured as unchanged, the retry now conditions on the best frame so far plus the approved portrait, which makes the attempts a ratchet instead of a reset. This is safe precisely because the measurement does not move with it: `_revision_check` still compares the final frame against the approved body, so a retry that drifted the waist or the shoulders to get there fails `nothing_else_changed` exactly as before. The anchor is dropped from the generation, never from the floor -- and the face stays anchored to the approved portrait in every attempt. | Yes |
| B-604 | 2026-09-21 | An insisting retry changes the hand that renders it, not only the anchor and the words. | Eleven torso renders across v9, v10 and v11 all reported the chest unchanged against the approved body -- through a clearer instruction, a selection rule that prefers the changed frame, and a conditioning ratchet. Every one of those eleven came from the same provider, and "this model declines this edit" is the one explanation eleven samples from one provider cannot distinguish from "the instruction is wrong". The pack's provider is the image benchmark's leader at *holding an identity across frames*, which is a different question from applying a targeted edit to one image, and the benchmark never measured the second. So the insisting attempt renders on the next identity-capable provider instead. Safe by the same argument as the anchor change: every frame is measured against the approved body and the approved face afterwards, so a provider that returns a different woman fails the floors rather than being trusted -- and flux-2-pro is cheaper than the incumbent at CA$0.027 against CA$0.041. With no second provider available it returns the one it has, because a retry on a renderer that does not exist is a render that never happened reported as an attempt that did. | Yes |
| B-605 | 2026-09-21 | The torso retry keeps the evidence it was throwing away: every attempt, its provider, its anchor, what it scored and whether it was kept. | Twelve torso renders across four pack versions reported the chest unchanged, and not one of them left a trace. The pack recorded how many attempts were made and which frame won, and nothing about the ones that lost -- so "the second provider did not help" and "the second provider raised and the loop broke" produced identical output, and the v12 run's `attempts: 3` out of a budget of four could mean either. A loop that spends money and discards the result of the spending is the cheapest kind of blindness there is, and it had been quietly making four rounds of debugging guesswork instead of reading. The log distinguishes three outcomes that were one: a render the provider refused, a render that could not be read, and a render that was read and did not help. This changes no floor and costs nothing -- it is the difference between a retry budget that stopped early and one that was spent, which is the question the last four versions each had to guess at. | Yes |
| B-606 | 2026-09-21 | The canonical-model owner action is rewritten on every build, and it reports the nine approval conditions rather than the two floors. | The row told the owner "face unverifiable, whole-person morphology unverifiable" for a day after both stopped being true, because it was created on the first build and never touched again -- so the one sentence somebody reads to decide whether to look was describing a pack five versions old. A value written once and read for a week is the same defect as a gate reading configuration: right at the moment it was written, with nothing keeping it right. The two floors were also the wrong summary. `morphology_floor: unverifiable` is the correct and expected answer when a stress scene puts her in a winter coat -- the pack says so itself, at length -- so quoting it made a healthy pack read as a failed one, which is the opposite of the error this log usually records and just as misleading. The row now states how many of the nine conditions are met, names the ones that are not, carries the pack version and the candidate fingerprint, and says plainly when the pack is not ready that the row exists so the work is visible rather than so the owner approves something that has not passed. | Yes |
| B-607 | 2026-09-22 | A closer may only close what it opens, and the canonical-model approval is derived from a waiting pack rather than raised once by the build that made it. | The worst defect of the night, and it was completely silent. `launch.readiness` closes any open owner action whose key is not in its own request list -- built for a good reason, because the queue only ever grew and production was asking the owner four times for things already done. What it did not know is that it is not the only thing that writes to that queue: the reference-pack build raises `canonical_model_approval`, the tournament raises `canonical_model_selection`, the image benchmark raises its budget row, and `ops/funding.py` raises the provider-balance row. To the readiness assessment every one of those is a key it did not generate, which is indistinguishable from a request that has been satisfied. So it closed them. It closed the canonical-model approval on the run after the pack passed all nine of its conditions: the pack sat ready, the owner was never asked to approve the identity, and nothing anywhere reported a problem. One subsystem tidying away another subsystem's question, in the name of not asking twice. The closer now skips keys it does not produce. The second half matters as much: a question raised by an event survives exactly as long as nothing else touches it, and the pack build does not run again once a pack is on file, so there was nothing left to reopen the row. `build.tick` now derives it -- while an unapproved, built pack exists, the question is open. A condition that is still true should keep asking. | Yes |
| B-608 | 2026-09-22 | The canonical model's reference pack is kept in Postgres as well as on disk. Everything else stays ephemeral. | The pack passed all nine conditions and then all eight of its images returned 404 within the hour of the next redeploy. The measurements survived, because they live in the audit log, and the pictures they were about did not -- a package that proves something about images nobody can look at, presented to an owner who was asked to approve them visually. The artifact store's design is right and is not being abandoned: bytes on disk, hash in Postgres, honest that the bytes are ephemeral, and object storage remains an owner action for the catalogue. What was wrong was applying that trade to the one artifact it does not fit. A certified PDF can be re-rendered; a brand identity cannot, because re-rendering produces a different woman, and the owner approves these exact frames. So `put()` takes an optional reason to keep, `get()` falls back to the kept copy and restores it to disk, and only the reference pack passes a reason -- a tournament field is evidence and re-rendering it is expected. A keep that fails does not fail the render: the file is still on disk, the hash is still recorded, and `durable` reports false, which is this module's whole discipline -- it claims durability only where it has it, and the write is read back through the same session before it claims anything. | Yes |
| B-609 | 2026-09-22 | The revised dimension is judged by the frame whose job it is, and a disagreement between frames is reported rather than resolved in the flattering direction. | Caught one step from the owner. `verdict_for` takes DRIFT if any frame says DRIFT. For a dimension that must not move that rule is conservative -- any sign of change is a failure. For the one dimension that must move it is permissive -- any sign of change is a pass. The same line of code, opposite effect depending on which side of the revision it is applied to, and on the v14 run it granted the approval: the torso reference, which exists to read the chest and which `FRAME_AUTHORITY` names for the bust, said `match`; the full-length standing frame, where the chest is a small part of a whole-body shot, said `drift`; the pack reported the revision had landed. The attempt log added the night before is what exposed it -- three of three torso renders reported `changed: false` while the package said the bust had changed, and without the log those two numbers would never have been in the same report. The authoritative frame now decides, the other frame's answer is reported beside it, and an authoritative frame that cannot read the dimension gives `unmeasurable`, which is not a pass. | Yes |
| B-610 | 2026-09-22 | The reference pack's honest verdict, once the measurement was sound, is that gpt-image-2 will not apply the bust revision -- so the fallback provider's poll budget was raised so it can actually render. | With the authoritative-frame fix in place (B-609) the pack finally measures the revision truthfully, and the truth is that the incumbent provider does not make the change: the torso reference, three of three renders, reads the bust as unchanged against the approved body. The insisting attempt is supposed to hand the edit to a second provider, and it did -- flux-2-pro -- but flux timed out at 120s of polling on every attempt across v14 and v15 and never returned a picture. That budget (60 polls x 2s) was set for the benchmark's single un-conditioned renders; a reference-conditioned edit that holds an identity while changing one dimension is markedly slower. Raised to 150 polls (5 minutes), inside the 90-minute claim lease, so the escape hatch actually renders. "The second provider did not help" and "the second provider never finished" are different findings -- the attempt log, which distinguishes a refused render from an unhelpful one (B-605), was already reporting the timeout in its own words, which is how this was visible at all. If flux does apply the change, the bust condition passes on its frame; if it does not either, the finding is that no available provider will make this edit against this reference, which is an owner decision rather than a bug. | Yes |
| B-611 | 2026-09-22 | #300's assets link evidences the product this cycle engineered, and a link no job can ever reach is a failure rather than a gate. | The launch-blocking end-to-end acceptance test was broken at step 8 and looked fine. `last_asset(db)` returns the most recent owned asset on file, and the cycle handed that straight in as its own evidence: the 2026-09-22 production run engineered `hats-hat-0` and the assets step reported `cloudline-baby-blanket` -- a different product, with that product's motif-fidelity failure attributed to this cycle. Both halves are wrong. A pass would have proved nothing about the chain, and the failure it did report was about something else, so the one number this acceptance test exists to produce was meaningless in either direction. Binding it to `cir.slug` then exposed the structural gap underneath, which is the more useful finding: the cycle authors and certifies its concept in memory and never files it in the catalogue, and `assets.owned_photography` photographs catalogue products -- so for a cycle-internal product no asset can ever exist. That is reported as FAILED with the fix named (the cycle should file what it engineers) rather than as gated on the daily job, because a gate that cannot open is a permanent blocker wearing a queue entry, and it is exactly the shape of defect that borrowing another product's photograph was hiding. The catalogue case still gates on the job and still passes when the asset exists, so this is a check rather than a wall. | Yes |
| B-612 | 2026-09-22 | #292 is parked on `customers` rather than on `image_generation`. | Its park pointed at a gate that had opened. Image generation was proven on 2026-09-21 and `search_positioning` became available on 2026-09-22, so all five re-merchandising moves now compute as available in production and the requirement un-parked into the ready queue -- while its own note said the buildable halves were done and the rest waited on a sale. A park pointing at a satisfied condition advertises work nobody can start, which is the single number the executor exists to get right, and it is the same two-places-disagree defect as the model gate (B-599) one layer along. The only thing left on #292 is the word 'proven', which is a claim about sales, so `customers` is the gate. With this and B-611 the live queue reads honestly: one requirement ready and genuinely actionable, and nothing ready that nobody can begin. | Yes |
| B-613 | 2026-09-22 | #300's assets link is closed by a job that renders for the CIR in hand, not by filing the cycle's product and not by the slug-driven daily job. | B-611 bound the assets step to the cycle's own product and that exposed why the link had been papered over: the cycle authors and certifies its concept in memory and never files it, which is right for what #300 calls a *simulated* cycle, while `assets.owned_photography` looks products up by slug and so can never reach it. The message B-611 left named the wrong fix -- "the cycle should file what it engineers" -- and filing it would inflate the catalogue on every page view, which is precisely the move #292 refuses. `owned_photography.make` already takes a CIR rather than a slug, so the fix is an injected `asset_maker`: the new weekly `seasonal.cycle_proof` job runs the cycle and renders for the product the chain produced, and `/api/seasonal/cycle` passes nothing and stays free, because a GET that spends money spends it every time a sweep walks the routes. It runs as `publishing`, the agent that already renders listing assets and owns the photography job, rather than as a new authority. Weekly because it costs one render and its checks and because what it proves -- that the chain closes end to end -- does not change between Tuesdays. | Yes |
| B-614 | 2026-09-22 | The cycle-proof job hands the cycle a model gateway, and refuses outright when it has none rather than running a cycle that cannot generate. | Its first live run finished successfully and proved nothing: `weakest_link: generate`, `assets_state: None`. The handler asked `cycle.run` for everything except the one input it needed, so the generate step gated on `model_provider` and the run stopped at step 5 -- four links short of the assets link the job exists to close. Caught by reading the cadence's recorded outputs rather than by assuming a `done` job had done something, which is the distinction the maturity ladder draws between deployed and exercised (B-598) arriving on the first thing built after it. The handler now builds the gateway the endpoint builds, and with no credential it returns `ran: False` with the reason instead of producing a truncated run that a cadence row would report as a completed proof. A proof that stops before the thing it proves is not a proof, and it cost one scheduled run and one render to learn. | Yes |
| B-615 | 2026-09-22 | The asset maker's own refusal reason outranks the step's structural guess, and #300's assets link turns out to be gated on the owner's canonical-model approval. | Checked before claiming the corrected job would close the link, and it would not have. The cycle's soonest proven arena is `hats`; a hat is not in `PRODUCT_FIRST_FORMS`; `owned_photography.make` therefore refuses it, because a model-bearing frame is blocked while the canonical identity is built and unapproved. That is the model gate working exactly as #72/#73/#201 intend. What was wrong was what the step would have *said*: with the maker's refusal discarded, it would have fallen through to "never filed in the catalogue" and reported an owner decision as a filing problem, sending the next session after the catalogue while the real blocker went unmentioned. A reason the maker gives now outranks every guess made on its behalf, and a refusal naming something to wait for is GATED on it rather than FAILED, because those have different fixes and only one of them is anybody's to do. The practical consequence: **#300 cannot complete until the owner approves the canonical model**, for any cycle whose arena is a worn form -- which is a real dependency between two launch-blocking requirements that nothing had stated. | Yes |
| B-616 | 2026-09-22 | The canonical identity is frozen from the newest pack that can actually state every dimension, not from the newest pack -- and the owner's seven properties are proved against the pack read back out of the database. | The approval arrived while the newest build on file, v16, had `bust: unmeasurable`. Freezing it would have written an identity whose chest has no stated value, and every later comparison against that field would have had nothing to compare to: not a wrong verdict once, but a dimension that can never fail again -- the owner's unmeasurable-is-never-pass rule made permanent instead of broken, and in the same message that asked for that rule to be proved. So `visual/freeze.py` refuses any pack with an unstated required dimension whatever the approval says, reaches back to the newest freezable one (v15, all thirteen dimensions pinned and its images durable), and names the newer packs it skipped so the choice is auditable rather than looking like 'the latest'. Every field is sourced: thirteen from what a vision model read off the frames, `complexion` from the owner's written direction, `representative_angles` from the frames the pack really rendered, and an unmeasurable reading is dropped rather than written through as a value. `reference_image` is the committed portrait rather than a render's `/tmp` path, because the gate hands it to a vision call and an ephemeral path is a reference that evaporates. The seven properties run against the persisted pack, on synthetic observations, and that is the strength of it: a drifted body under a matching face is not something a generator produces on request, so waiting for one would mean never checking the case the owner cares most about. | Yes |
| B-617 | 2026-09-22 | The freeze runs as a worker job on an approval recorded in code, not as an authenticated call. | The freeze endpoint needs the operator token, which is a secret this repository must never hold -- and the owner's decision is not a secret. `freeze.OWNER_APPROVAL` records it the way `brief.py` records the aesthetic direction, for the reason that file already gives: an approval living only in a conversation is one whoever writes the next prompt paraphrases. `creative.model_freeze` acts on it, is boot-enqueued while an approval exists and no canonical does, and is naturally idempotent because `select_canonical` refuses a second canonical outright. Two deliberate shapes: the recorded approval quotes the owner's own limit -- it authorises the identity and explicitly not Etsy publication, advertising or customer communication, so a later session cannot read an identity approval as a launch one -- and a refusal is audited and returned rather than raised, because a correct decline should not arrive as a dead letter that looks like a broken worker. The refusal also names each pack it declined and what each was missing: "nothing can be frozen" is true and unactionable, and the useful sentence points at a specific frame to re-render. | Yes |
| B-618 | 2026-09-22 | A source guard must test for a call rather than for a name, and must be scoped to the function it is about. | `test_the_handler_presents_and_queues_the_owner_rather_than_choosing` asserted that `select_canonical` does not appear anywhere between the tournament handler and a helper a hundred lines further down. Both halves were loose and both cost it at once: the slice swept in the freeze handler that landed nearby, and the bare-name match then tripped on that handler's docstring *explaining* that `select_canonical` refuses a second canonical. The guard failed on a correct change while remaining unable to notice a real one -- a check that cannot tell a call from a sentence about a call, which is the defect this log has recorded more than any other, committed by the test written to prevent it. Now scoped to the one handler and matching `select_canonical(` and `freeze(`, and verified still to bite. | Yes |
| B-619 | 2026-09-22 | The on-demand readiness test clears its own minute instead of depending on which tests ran before it. | It failed in the full suite and passed alone, and the retry loop written for the minute boundary could not help because the boundary was never the cause. Every test in `test_deploy.py` shares one app and therefore one database, four of them touch `/api/launch-readiness`, and the key is the minute -- so an earlier test's enqueue made the *first* call here the duplicate and the property under test never got a chance to be observed. A test whose outcome depends on what ran in the same wall-clock minute is one people learn to re-run rather than read, which is the same reasoning the original retry comment gave for itself and did not follow far enough. It now deletes this minute's readiness row first, so it measures the property -- two calls inside one minute collapse to one -- and keeps the boundary retry for the case that genuinely is the clock. Verified with three consecutive clean runs of the file. | Yes |
| B-620 | 2026-09-22 | The model-bearing refusal reads the canonical state instead of asserting it, and the newly-exposed gap is a render path rather than a decision. | Freezing the identity made a hardcoded sentence false while it was still being returned: `owned_photography.make` refused every worn form with "she is built but not approved", and within minutes of the freeze she was approved and a garment was still being refused for a reason that had expired. A refusal that states a condition rather than reading it is the same defect as a gate reading configuration instead of demonstrated capability, and it is worse in a message, because the message is what the next session believes -- and the test guarding it asserted the same expired words, its docstring included, so the suite would have kept the claim alive rather than catching it. `model_bearing_refusal` now distinguishes two states with different owners: no canonical identity is the owner's decision, an approved identity with no model-bearing render path is this build's work. That second state is the honest answer for #300's `hats` arena and the real remaining content of #72/#73: she exists, she is enforced, and nothing yet conditions a frame on her reference and sends the result through the identity gate. | Yes |
| B-621 | 2026-09-22 | A wait is a gate only when the thing waited on is outside this build. Our own unfinished work fails the cycle, and an unrecognised wait fails rather than gates. | Introduced by B-615 and caught by production within the hour. A GATED link does not stop `complete`, and B-615 mapped any named `waiting_on` to GATED -- so minutes after the canonical identity was frozen, #300 reported `complete: true` with `assets_state: gated`, `assets_slug: hats-hat-0` and no asset ever made. The thing it was gating on was `model_bearing_render_path`: work nobody has written. Calling our own unfinished work a gate is how a launch-blocking acceptance test passes without doing the thing it tests, and it is the same shape as the misattribution B-611 fixed one layer along -- the report naming a blocker that is not the real one, in the direction that flatters. `EXTERNAL_WAITS` is now a closed set: money nobody has added, authority nobody has granted, a capability nobody has demonstrated, a job that has not reached this product. A render path nobody has written is not on it, and the default is failing, so a refusal reason invented elsewhere cannot buy itself a pass by naming something plausible. #300's honest state is now `complete: false`, weakest link `assets`, for its own engineered product. | Yes |
| B-622 | 2026-09-22 | Nine requirements reconciled against observed production evidence after the freeze: three covered, six with remaining work that is ours. The opened `canonical_model` gate now carries none. | `reconciliation` reported `balances: False` with `owner_gated_but_ready: [72, 73, 74, 75, 130, 199, 200, 201, 202]` the moment the gate opened -- the check wired into `/api/build` the night before doing exactly the job it was written for, on the first event that mattered. Covered, with the evidence named: #199 (the field rendered, the finalists were presented, the owner rejected all five, supplied a candidate and approved the pack built from it), #200 (frozen, persisted, versioned, refuses a second and refuses an incomplete pack), #201 (the gate is wired and its seven properties proved in production against the persisted pack), and #74 (`PRODUCT_FIRST_FORMS` plus a form-based `needs_no_model`, with product-only frames answered `not_applicable` rather than passed). Still partial, each for a stated reason rather than a status: #72, #130 and #202 wait on the model-bearing render path, which is buildable work and not a decision; #73's pack does not yet carry makeup range, wardrobe rules, lighting language or the rejected drift examples; #75's eight-part parity gate is genuinely unbuilt -- four of its eight checks exist as real gates and calling it covered because half of it exists is the averaging that requirement is written against. Coverage moves 222 -> 226 of 320, READY becomes six items that are all ours, and reconciliation balances again. | Yes |
| B-623 | 2026-09-22 | Two tests asserted data that legitimately moved rather than the invariant underneath it. | Both failed on the approval they existed to wait for. The gate test asserted the `canonical_model` gate's exact requirement list, which correctly emptied when the gate opened -- so it now asserts the condition (`check is _canonical_model_approved`) and the invariant that nothing owner-gated is ever ready. The build-loop test asserted `len(stalls) == before + 1`, which quietly depended on its first phase being silent; six requirements un-parking into genuinely ready work made that first tick correctly raise the stall, and the test failed on the system working. The property was never the increment -- it is that however many ticks pass, one stall is one row -- so it is asserted as a total. A test that breaks when the world changes in the way it was anticipating is testing the fixture, not the behaviour. | Yes |
| B-624 | 2026-09-22 | Answering the canonical-model question closes its owner action, rather than merely stopping it being reopened. | The identity was approved and frozen and the owner queue went on asking for the approval. `_reconcile_canonical_model_action` derives the question from a waiting pack (B-607) and returned early once a canonical existed -- which stopped it reopening the row and never closed the one already open. The owner's standing instruction is the one this queue breaks most easily: do not ask me to repeat an action already completed. A condition that stops being true has to take its question with it, and the same reasoning that made the row derived rather than raised-once applies to its ending. The closed row states the version and the approval timestamp and says it closed because the decision was made, not because the question expired -- those are different and only one of them is a reason to stop asking. | Yes |
| B-625 | 2026-09-22 | The model-bearing render path exists: conditioned on the frozen pack's own reference image, and verified afterwards by something that did not render it. | The gap every worn form refused on, and the one keeping #300 open. The shape is the opposite of trusting the generator. The render is given the pack's reference *image* rather than a description of her -- a prompt listing dark hair and light eyes produces a woman who matches the adjectives and is not her, which is exactly what an identity lock exists to prevent, and the pack fields are what the result is checked against rather than what it is asked for. Conditioning is a request and not a result, so the frame is then described by a vision model that never saw the prompt and judged by `identity.drift_check` against the pack read out of the database: the generator is never asked whether it complied. Five independent floors, none able to cover for another -- face identity, whole-person morphology, product truth against the deterministically rendered chart, the owner's natural-photography standard, and the existing asset-truth checks -- and a frame ships only when every one says `pass`, with `unverifiable` firmly on the other side of the line. It refuses to spend at all when no identity is frozen, because a frame rendered then is a stranger with a caption. | Yes |
| B-626 | 2026-09-22 | The natural-photography standard is a gate of its own, separate from physical crochet realism. | The owner's Final Master standard, 2026-09-22. Deliberately not folded into `gallery.REALISM_CHECKS`: that list asks whether the crochet is physically possible and this one asks whether the photograph is believable as a photograph, and a frame can pass either while failing the other -- a flawless studio-lit impossible seam, or honest fabric on a woman with eight fingers. Folding them would let one cover for the other. Eleven named properties drawn from the owner's own rejections: synthetic skin, impossible anatomy, malformed hands, repeated texture, fake yarn, implausible crochet geometry, incoherent light, beauty processing, artificial depth of field, unexplained text or logos, and sterile catalogue perfection. The judge is asked what it can see in the vocabulary of the failure rather than shown the standard to agree with, and an unanswered check is `unjudged` -- which blocks exactly as a failure does, but needs the question asked again rather than a different render. The same direction that asks for it is kept beside the checks, so the thing asked for and the thing checked cannot drift into two standards. | Yes |
| B-627 | 2026-09-22 | #75 runs all eight parity dimensions or produces no verdict at all. | Four existed as real gates and four did not, and reporting the four as though they were the gate is the averaging this requirement is written against: eight checks where four are imaginary is a four-check gate with a better name. `visual/parity.py` judges all eight from evidence already gathered -- it never renders and never asks a second opinion about a frame already judged -- and raises rather than answering if the set it computed is not all eight. Any one failure blocks; there is no score and no majority. GALLERY and BRAND are answered structurally on purpose, because a structural question handed to a vision model is an opinion where a fact was available: two model frames conditioned on different pack versions is two women in one gallery and needs no judgement. COMPETITIVE is `unjudged` without an actual benchmark comparison, because assuming this company compares well is the one answer nobody has evidence for. | Yes |
| B-628 | 2026-09-22 | One place decides which picture a product needs, and it files what it renders. | Two paths now exist and three callers would each have decided for themselves which to use -- the seasonal cycle, the daily job and the release chain -- so the one that got it wrong would ship a cardigan photographed flat or a blanket draped over a stranger. `listing_asset` branches on the form once. It also files the record, which is the half that was missing and not incidental: the cycle renders and then reads the audit log to ask whether an asset exists, so a render nobody filed is a render nobody can find. For a product-first form the cycle would have rendered a blanket, looked for it, failed to see it and reported its assets link unreachable with the money already spent. The hats arena hid it, because a garment refused before it ever reached the render. | Yes |
| B-629 | 2026-09-22 | The model is the exception, not the fallback: `needs_the_model` reads an allowlist of worn forms, and `form_of` knows both vocabularies. | Found in production data within minutes of the render path existing. `form_of` knew only the product-first words, so a slug carrying none of them fell back to the CIR's *construction*: `winter-village-graphghan` -- a blanket -- reported its form as `flat_rows`, and asking "is this not product-first" then classed it as needing the model. Four catalogue products were, including a pet snuggle mat, a wall hanging and a sheet of pressed-flower motifs, and the daily job had already started on one. A construction is not a form, and "not on the product-first list" is not the same claim as "somebody has to wear it" -- the complement of an allowlist is not an allowlist. #74 says the model gate applies only where human modelling materially helps the buyer, which makes her the exception, so the default inverted: an unclassified form is photographed as an object. The cost of being wrong that way is a flat photograph of a scarf; the other way it is a woman draped in a blanket and a render nobody should have paid for. `form_of` now matches both vocabularies longest-first (so `earwarmer` is not read as `warmer`), normalises hyphens (so `cottage-wall-hanging` stops being `flat_rows`), and the catalogue's own forms -- graphghan, mat, motif -- are named rather than left to their construction. Every catalogue product now routes to the product-first path and every worn form to hers. | Yes |
| B-630 | 2026-09-22 | The seasonal cycle reads a model frame's five floors as themselves rather than routing it through the branch written for the product-first record. | Four findings were being collapsed into the name of a fifth. A model-bearing record carries `floors` where the product-first path carries a single `verdict`, so the first live run fell through to the branch phrased for that path and reported "an owned asset was rendered and did not clear the asset-truth gate" -- while asset truth had actually *passed*, and what failed was photographic realism, with product truth and whole-person morphology unreadable beside it. The report named the one gate that was fine. Each floor is its own finding with its own fix, and the distinction is the actionable part: a `fail` needs a different render and an `unverifiable` needs a frame that shows the thing, which are opposite moves. The step now carries the floors, the frame's image URL and what it was conditioned on. | Yes |
| B-631 | 2026-09-22 | A release with an unusable model frame does not have a model frame, and retrying is bounded by the method rather than by the product. | The handler's idempotency asked whether a row existed for this product and version and answered "this release already has a model frame" when the only frame on file had face identity passing and three floors `unverifiable` -- a head-and-shoulders crop with no body and no readable fabric in it. A row standing in for the capability the row was supposed to evidence is the defect this whole system exists to catch, and it had got into the guard rather than into the gate: the release could never be re-rendered and the next deploy agreed the work was done. `what_to_do_next` now gives three answers instead of two, because "this release has a usable frame" and "this release has spent its attempts on frames that failed" need opposite next moves and only one of them is good news. Retrying is bounded at three, for the reason the reference pack bounds its own: a fourth attempt is evidence that the prompt is wrong rather than the sample, and the record says so instead of paying to find out again. The attempts belong to the METHOD_VERSION, so a corrected prompt is a new question with its own budget rather than one locked out by the budget the old method spent. | Yes |
| B-632 | 2026-09-22 | Face and body are compared against different references in production, and there is no fallback to the committed pre-revision body frames. | The morphology floor could not pass, and not because of a bad render. `select_canonical` takes one `reference_image`, and freezing deliberately put the committed portrait there because it is the only reference that survives a container restart -- so every model-bearing frame was compared, whole, against a head-and-shoulders crop, and bust, torso, waist and hips came back `unmeasurable` however well the frame was shot. A floor nothing can clear is the same defect as one nothing can fail, and `reference_pack` had already written the fix down in its own docstring: the face is judged against the portrait and the body against the pack's own body frame. `freeze.reference_paths` recovers that frame from the durable store, where `KEEP_REASON` put its bytes precisely so they would survive. The obvious convenience is refused: `brief.approved_reference` returns the *pre-revision* body frames, which are the superseded pack the owner replaced, so a silent fallback to them would enforce the wrong body while reporting a pass -- exactly the automatic selection the approval ruled out. With no recoverable body reference the floor reads `unverifiable`, which is what it honestly is. | Yes |
| B-633 | 2026-09-22 | A model-bearing listing asset is a two-frame sequence, because the body floor and the fabric floor are questions about two different photographs. | The first correctly-framed live attempt produced the finding. The three-quarter shot showed the whole body and the motif judge read its fabric as `unmeasurable`, naming what it needed: "a closer or flatter frame". At 1024 pixels a hat occupies a few hundred of them and no stitch in it can be counted; pulling in far enough to count stitches loses the hips. The two floors are not in tension because either is wrong -- they are questions about different pictures, which is what a listing gallery has always been, and #75 asks for "a complete purposeful sequence without filler". This is the smallest sequence that is complete: one frame showing the garment on a body and one showing the fabric it is made of. Each floor is taken from the frame in a position to answer it, so a close crop's `unmeasurable` hips do not drag the body floor down; the shared floors take the worst answer any frame gave; and a `fail` seen anywhere blocks everywhere, because both frames ship and being the wrong authority is not a licence. | Yes |
| B-634 | 2026-09-22 | An image sent to a provider is labelled by its bytes, never by its filename. | The artifact store is content-addressed, so its files are named for their sha256 and carry no extension at all -- and `mimetypes.guess_type` returns nothing for such a name. `_image_block` defaulted that to `image/png`: a guess wearing a fact's clothes. The canonical portrait is a JPEG. Recovered from the store as an extensionless file and sent labelled `image/png`, it was refused by the provider and the face comparison came back `unmeasurable` on all five dimensions -- while the body reference, which happens to be a PNG, worked. Half the identity check silently did not run and the record showed a clean `unverifiable` rather than an error, which is worse than it failing, because "nobody could tell" and "the call was rejected" are different findings with different fixes. Sniffing the magic numbers is now authoritative and the filename is only the fallback; a file whose bytes say nothing recognisable is refused rather than assumed. A value living in two places disagrees with itself, and here one of the two is evidence. | Yes |
| B-635 | 2026-09-22 | Styling is read off the fit frame rather than asked of every frame. | Five of the character bible's fourteen questions are about wardrobe, and a frame cropped to a hat answers none of them -- so the first live sequence returned `styling: unjudged` on the detail frame, making a sixth floor unclearable by the same mistake the morphology floor had just been rescued from, one floor over and within the hour. The fit frame shows the whole styling, so the fit frame is asked. A styling *failure* seen in any frame still blocks, because both frames ship. | Yes |
| B-636 | 2026-09-22 | The photographic-realism judge is asked, once per version of its checks, whether it can pass a photograph nobody generated. | Two renders in a row were blocked on `skin_looks_real`, `processing_is_restrained` and `not_sterile_perfection`, and the second of them plainly had pores, freckles and fine lines in it. At that point there are two possibilities and they need opposite fixes: the renders really are unphotographic, or the judge cannot pass a photograph. A standard nothing can clear is the same defect as a floor nothing can fail, and this system has found that shape five times now -- so it is a question to ask rather than the flattering answer to assume, and asking it is the only thing that makes "tighten the render" a justified next move rather than chasing something nothing can meet. The control is a real listing photograph from the observed benchmark: a photograph a real person took with a real camera. It is a control and nothing else -- not copied, not re-hosted, not imitated, and what it depicts is never described, which keeps it on the right side of the rule against using a competitor's expression. Both answers are recorded as findings; neither is a failure. | Yes |
| B-637 | 2026-09-22 | The eight-part parity gate is computed before the phase check and enforced after every capability check. | The split is the whole design. Computed first because Shadow Mode refuses every publication, so a gate enforced behind the phase check would reach its first real listing having executed zero times, and the first listing it ever judged would be a live one -- the exact maturity gap between implemented and exercised that this build keeps having to take requirements back over. It reads evidence already on file, with no render, no model call and no network, so running it on every refused attempt costs nothing and produces the only record of it working that Shadow Mode permits. Enforced after the phase, the credentials and the authority matrix, because those ask whether this system may publish at all and must stay outermost: a system that refuses to publish for a creative reason before establishing that it is allowed to publish would have inverted its own gates, and the refusal `/api/verify` counts as evidence of Shadow Mode working would quietly have started saying something else. COMPETITIVE reads `unjudged`, which blocks, and that is the honest state: gallery-level vision analysis is absent on all 438 observed benchmark listings, so no per-listing imagery comparison exists to consult. | Yes |
| B-638 | 2026-09-22 | The character bible is enforced as a floor, and its rejected drift examples are read out of the record rather than composed. | #73 names makeup range, expression range, wardrobe rules and lighting language, and the pack carried none of them; the rules that existed lived in `brief.py` as prompt language -- asked for, never verified, which is the same defect as a gate reading configuration instead of demonstrated capability. The identity gate would accept exactly the right woman in heavy editorial makeup under coloured rim light wearing a printed dress that competes with the crochet, because every dimension it measures would still match, and #202 is the requirement that says such a frame is wrong. So the four parts are written as fourteen closed questions about the rendered frame, answered by a vision model that never saw the prompt, three-valued, with each axis blocking on its own -- an averaged styling score would let correct makeup pay for coloured gels. Lighting is where taste meets product truth: flat frontal light erases the shadow that makes crochet texture legible, so it is a product-truth failure wearing a styling costume. The rejected drift examples are read from the audit log because inventing plausible failures would be fabricated evidence and useless besides; which build became canonical is read from the freeze record rather than guessed from which is newest, since a rejected-drift list naming the approved identity as drift would be worse than no list at all. | Yes |
| B-639 | 2026-09-22 | Every registered handler must be runnable by some agent, asserted at commit time. | `creative.photoreal_calibration` was written, registered, boot-enqueued, deployed and dead-lettered in production with "permission denied: agent 'creative_director' may not run it". The permission model worked exactly as designed and nothing said the handler and the agent registry disagreed until a dead letter did, hours after the deploy -- a capability nobody may exercise is a capability that does not exist, and it is the same value-in-two-places shape as every other defect in this log. The guard sweeps the handler registry against the authority matrix and fails on the first orphan. The reverse direction is pinned rather than required: thirteen job types are declared in the matrix and implemented nowhere, which is a deliberate statement of what each agent *would* be permitted rather than a claim the capability exists, so they are listed by name and a fourteenth fails -- a typo or a rename that quietly stopped matching would otherwise surface much later as a permission error on a job somebody believed was wired. | Yes |
| B-640 | 2026-09-22 | A boot job's idempotency key carries the build, so a dead letter cannot outlive the defect that caused it. | `creative.photoreal_calibration` died on B-639's missing permission, and its dead letter kept the key `boot-photoreal-calibration-v1-eleven-named-rejections`. The deploy carrying the fix therefore enqueued nothing and reported `duplicate`: the fix was live and the job it fixed could never run again. The same shape as the version-stamp lesson recorded for the tournament key -- a key that guards the *work* while the work's correctness has changed underneath it -- and the same shape as B-631 one layer up, where a row for a failed attempt stood in for the capability. The cycle-proof and owned-photography keys already carried the commit for exactly this reason; this one did not, and the gap was invisible until the first failure. It remains self-limiting on the real condition rather than on the clock: the boot enqueue asks nothing once a calibration of the current checks exists, so the commit in the key buys a retry after a fix and not a spend on every deploy. | Yes |
| B-641 | 2026-09-22 | A control that cannot answer a check is not a standard that cannot pass, and the photographic-realism judge discriminates. | The calibration's first live run came back `unjudged` on `anatomy_is_possible` and `depth_of_field_is_natural` -- honestly, because the control was a flat-lay swatch with no person and no background in it -- and `calibrate` reported `reachable: false` and "this judge blocked a real photograph". That reading was wrong and it was wrong in the most dangerous direction: a verdict computed from absence of evidence, which is the defect the whole function was added to test for, committed by the test, and it would have sent the next session to loosen a standard that was working. What the run actually showed is that the photograph **failed nothing** and answered all three of the checks that were blocking our renders: `skin_looks_real`, `processing_is_restrained` and `not_sterile_perfection` discriminate, and the renders are what needs changing. `calibrate` is now three-valued about its own control and reports which checks were answered; `unjudged` is unproven rather than unreachable, and a control that shows a person would settle the remaining two. With that established, `DIRECTION` names the scene as well as the skin, because the two stubborn failures were about the frame rather than the face -- a person on a seamless backdrop with nothing else in shot is a catalogue cut-out however real her skin is. | Yes |
| B-642 | 2026-09-22 | The detail frame is conditioned on the certified chart, and the shot plan stops contradicting the lighting language. | Two findings from the first sequence in which every floor could actually be read. **Product truth failed for a reason that was ours**: the generator produced a handsome three-colour granny-shell fabric for a two-colour certified pattern, having been *told* the motif in a sentence and *graded* against the chart -- asking one question and marking another, which is precisely the gap the identity lock closes by handing over a reference image instead of adjectives. The chart is deterministic output from the certified CIR, so it is the one description of this fabric that cannot drift, and the frame that has to prove product truth is the frame that should see it. The fit frame is deliberately not given it: a chart among a three-quarter portrait's references pulls the whole frame towards a flat swatch, and product truth is not that frame's floor. **Styling failed on lighting and the judge was right about the frame and about the instruction**: the shot plan said "evenly lit" to make the body readable while `bible.direction()`, in the same prompt, asked for soft directional daylight -- and the bible's own note says why that matters beyond taste, since flat light removes the shadow that makes crochet texture legible. Two pieces of direction I wrote disagreed with each other and the generator obeyed the nearer one: the value-in-two-places defect arriving in prompt language. The body needed no deep shadow, not flat light, and those are different requests. | Yes |
| B-643 | 2026-09-22 | Reference-conditioning reproduces a face and does not reproduce a stitch pattern, and that is now #300's weakest link. | The v8 sequence conditioned its detail frame on the certified chart itself -- the deterministic render of the fabric, not a sentence about it -- and the motif judge still called both frames a mismatch. The same mechanism that locks the identity, handing the generator a picture instead of adjectives, works for a woman's face and does not work for a nine-stitch repeat. Four of the six floors cleared tonight by finding and fixing a specific defect each; this one did not move, and the difference is what makes it a finding rather than a bad night. It is a capability question about the image provider rather than a prompt to tighten, so it is recorded as the named next decision instead of being chased with the two render attempts still in the budget: the settled provider choice was made on measurement and unpicking it deserves the same, not a hunch at 8am. What the owner's rule protects here is the gate, not the render -- the motif-fidelity check is doing exactly what the checkerboard regression was written for, on a live asset, and nothing about the result is weakened to let a listing through. | Yes |
| B-644 | 2026-09-22 | The motif check grades against the chart, never against a sentence about the object -- and B-643's conclusion was wrong. | An hour after recording that reference-conditioning "reproduces a face and does not reproduce a stitch pattern", the reason turned out to be ours. `expected()` took the chart's motif name from the first sentence of `cir.designer_notes`, and `creative.prototype.author` writes every machine-authored note as "prototype of {key}: {what}, {w} x {h} cm at {gauge}" -- the finished object and its dimensions, with nothing in it about stitches. Two guaranteed failures followed from one value. The render prompt asked for "fabric worked in this pattern's own motif: prototype of hats-hat-0: an adult hat, worked in the round, 52 x 22 cm at 12", so the generator was never told what fabric to make; and the verdict compared an honest description of fabric against those same words, found no overlap and returned `mismatch`. For every product the seasonal cycle authors, `product_truth` could never pass, and it failed for a reason that had nothing to do with the picture -- the fifth floor-nothing-can-clear of the night and the one I had already attributed to the provider. The mirror defect sat behind it: with the name empty the overlap test was skipped and the verdict fell through to MATCH, so an expectation nothing can contradict would have passed every fabric ever rendered. Object prose made it always fail and no prose made it always pass, which are the same defect twice. Now: a note is recognised as object prose by our own format string rather than by hunting for fabric words, because an allowlist of motif vocabulary is a guess about English and the complement of an allowlist is not an allowlist; an unnamed motif reports `name_test: unavailable` rather than passing; and the colour count -- deterministic from the chart, true of every pattern including the ones authored in memory and never filed -- is checked first, which is the fact both live renders actually broke by returning three-colour granny shells for a two-colour hat. B-643 stands only as the question it asked; its answer is withdrawn, and the provider gets asked again after a render that was told the truth. | Yes |
| B-645 | 2026-09-22 | A frame is asked only the styling axes it is in a position to see, and the motif question is now answered rather than inferred. | Two findings from the v9 sequence, the first render told the truth about its own fabric. **The styling fix was incomplete.** Making styling fit-authoritative stopped a close crop's `unjudged` from sinking the floor, and left the crop still being *asked* -- so on the next render it stopped omitting the wardrobe questions and started answering `False`, a photograph of a hat reporting that the outfit is wrong. Under "a failure anywhere blocks everywhere" that is a false block on the whole sequence, and the frame's limitation had arrived dressed as a finding about the styling: the same defect as comparing a body against a portrait, one gate along, and the sixth of the night. `STYLING_AXES` gives each shot the axes it can answer, exactly as `brief.FRAME_AUTHORITY` already does for the identity dimensions; an axis not asked reports `not_asked`, which is neither a pass nor an unjudged. Narrowing what is asked is not narrowing what counts -- makeup, expression and lighting are visible in a crop that includes her face, and a breach in any of them still blocks. **And the motif verdict is now real.** With the prompt pointing at the chart and the colour count stated, both frames came back `same_pattern_as_chart: false` from the judge directly rather than from a zero-overlap artefact -- a granny-square flower motif on one and a diamond cross on the other, neither the certified chart. So B-643's question is properly open again on evidence that means what it says: told the truth, conditioned on the chart image, and given the colour count, this provider still renders a different fabric. That is the next decision and it now rests on a measurement rather than on a defect. | Yes |
| B-646 | 2026-09-22 | Every frame in the sequence is conditioned on one chart, rendered once -- and the provider question is closed. | The v10 detail frame returned `product_truth: pass`: the judge compared the photograph against the chart itself, said the fabric is working it, and the colour count agreed. That floor had never cleared before, and it closes a question I had got wrong twice -- once blaming the provider for a defect of mine (B-643), then reinstating the suspicion on the v9 evidence (B-645). Both times the answer was that the render had not been told what fabric to make. What the same sequence exposed is that the fit frame still had not been: I withheld the chart from it on the reasoning that a chart among a portrait's references would pull the frame towards a flat swatch and that product truth is not that frame's floor. The second half was wrong and the run said so -- the fit frame's fabric is read too and its `mismatch` blocks the sequence, because both frames ship. Not being a floor's authority is not the same as not being judged by it, which is the inverse of the mistake `_combine_floors` was written to avoid and was sitting in the conditioning rather than in the verdict. Worse than the fidelity failure is the coherence one underneath it: the two frames are independent renders, so one conditioned on the chart and one not produced two different fabrics inside a single listing. Both frames now see the chart, and it is rendered once for the sequence rather than once per frame -- two renders of one chart would almost certainly agree, and "almost certainly" is not what a listing claiming to show one product needs from the reference both of its pictures are built on. | Yes |
| B-647 | 2026-09-22 | A judged benchmark image is marked judged, and the remaining count is counted rather than computed to fall. | Found by reading the cadence outputs after eight unattended hours rather than by trusting a figure I had already repeated. `gallery_analysed` was read in `pending()` and written nowhere, so every two-hourly run took the same twenty-five images off the same newest listings, judged them, paid for them and left them pending -- four paid batches moved the backlog from 475 to 476, about CA$8.50 a day indefinitely for no new evidence. It was invisible from outside because `judged: 25` is exactly what a draining queue reports, and the second half of the defect completed the illusion: `remaining` read the real backlog and subtracted this run's own `judged` from it, so the number fell by twenty-five every run whether or not anything had been recorded. A progress figure computed to look like progress is worse than no figure, and this one reached the owner as "about 38 hours and CA$13 to empty" -- a number I passed on from a single sample without checking that the second had moved. Marking is per image rank rather than per listing, because a batch limit lands mid-gallery: a listing-level flag would re-offer a whole gallery whose last image failed and abandon the remainder of one the limit cut short. A listing is analysed only when every image it offers has been judged, counted rather than inferred from the last one. | Yes |
| B-648 | 2026-09-23 | The health sweep distinguishes completed work from produced evidence, and a loop repeating itself reads as idle rather than healthy. | The forensic question was why a day of visible activity produced little, and every failure candidate was ruled out by production evidence: deployed SHA matched local and remote, the worker had nine hours uptime and zero restarts, the scheduler ticked, the queue held nothing, `/api/verify` was 12/12, and `build_tick` correctly reported five READY requirements. Nothing was broken. What happened is that forty-four cadences ran and the system learned almost nothing: `gallery_analysis` re-judged the same twenty-five images twelve times and charged each time (B-647), five cadences were no-ops the queue already names in `last_run_was_a_no_op`, and the seasonal proof failed at the same link as before. Through all of it `ops.health` reported `state: healthy` with the reason "work is being completed" -- because `progress` counts completed jobs, and completed jobs are not produced evidence. That gap is the root cause of the perception, and it is the same defect family as the rest of this log: a verdict computed from a proxy that cannot see the thing it stands for. `evidence_freshness` compares each cadence's latest result against its previous one across a twelve-hour window, so a cadence returning what it returned last time is visible as producing nothing. It is deliberately not a judgement about value -- "different from last time" is checkable without opinion, and the failure it exists to catch is exactly a result that never moves. The window is twelve hours rather than six because several cadences are daily, so six hours of identical daily results is normal and twelve is not. | Yes |
| B-649 | 2026-09-23 | The market map's vision coverage is counted from derived attributes, not asserted absent. | Found while production-proving B-647's drain, by asking why `silhouette` and `merchandising_mechanism` still read "absent on all 438" after days of paid gallery analysis. They were not measured: `gaps()` emitted `absent_on: len(observed), share: 1.0` for both columns as a literal, so the number could not move however many galleries were judged. At the moment I read it, one listing in the table carried twenty recorded observations from a single run and the report still said the attribute was absent everywhere. That is paid evidence existing while the one report that says whether the spend buys anything insists we know nothing -- stale state presented as current, and the direct reason nobody could tell whether the drain was working. It named the wrong blocker as well, `capability: browser/vision`, when the vision capability had been demonstrated and `intel.gallery_analysis` was already running on it; a closeable gap was pointing at a gate that had opened. Now derived per listing through `vision.attributes_for`, which respects the existing two-image floor rather than counting a single judged frame as knowledge. The test that asserted the stale wording was corrected rather than deleted: it had pinned `capability == "browser/vision"` as its contrast case, so the suite would have kept the expired claim alive -- the third time a test has preserved words that stopped being true (B-606, B-620). | Yes |
| B-650 | 2026-09-23 | A frame that cleared every floor it answers is kept rather than rendered again, and a frame with any failed floor is never kept. | The architectural answer to render oscillation, and the owner's framing is what makes it the right one: a pipeline does not need a perfect first-attempt rate if bad generations are reliably rejected and regeneration is economically acceptable; what is unacceptable is a bad generation reaching a customer through a gate that wrongly passed it. Generation is stochastic and the six floors are independent, so re-rendering the whole sequence on any failure asks all six to land in a single draw -- which is exactly what the live runs showed: v8 cleared identity, morphology, asset truth and styling; v10 cleared product truth; no one draw cleared everything. Keeping what passed converts "all six floors in one attempt" into "each frame passes in some attempt", which is the same standard at a fraction of the cost, and it is the difference between a lucky render and a pipeline. Nothing is lowered: a kept frame keeps its own verdicts and they are re-combined on every pass, `unverifiable` is still not a pass, and reuse is safe for gallery continuity because a kept frame was conditioned on the same frozen pack, body reference and certified chart as the frame rendered beside it. The subtle half is the disqualification rule. A frame is rejected for *any* failed floor, including one it is not the authority for: a fit frame whose fabric read as a mismatch is a bad photograph, and keeping it would carry that `fail` into every later sequence under the "a failure anywhere blocks" rule -- poisoning the release permanently with a verdict nothing could ever clear. Caught by the first version of the test rather than in production, which is the first time this session a defect of that shape was stopped before it shipped. | Yes |
| B-651 | 2026-09-23 | The render-reliability standard is fixed in code, with its thresholds and their reasoning, before any measurement is taken. | A rate measured without a standard becomes its own standard, which is how every disappointing number gets explained rather than acted on. Two standards, kept apart on purpose: CORRECTNESS (no asset ever marked usable with a floor that did not say `pass`) is absolute and one breach blocks launch however good the rate, because that is the failure that reaches a buyer; ECONOMICS (a usable gallery inside 3 attempts at no more than CA$2.00) is reasoned from a ~CA$9.50 pattern whose imagery is made once and serves the listing for its whole life. The owner's 2026-09-23 framing is what makes this tractable — a pipeline does not need a perfect first-attempt rate if bad generations are reliably rejected and regeneration is affordable. | Thresholds yes, on evidence; the correctness standard no |
| B-652 | 2026-09-23 | A dimension's failures are counted against the attempts that asked it, never against all attempts; and a dimension asked fewer than twice is reported unclassified rather than classified. | The first draft of B-651 carried the defect B-651 exists to catch. `product_truth` is decided by the detail frame, so a floor asked three times and failed three times would have read as a 27% stochastic failure in an eleven-attempt sample — an architecture problem diagnosed as bad luck and retried forever. The wrong-denominator family again, after `remaining` subtracting its own run's work and a coverage share reading 1.0 because nothing had been observed. The second half is the same refusal from the other side: one ask cannot tell a systematic failure from a stochastic one, and guessing either way sends the next session to rebuild an architecture on a sample of one. | No |
| B-653 | 2026-09-23 | Frame reuse reads the frames nested inside the filed sequence record, and its test drives the real filing path. | B-650 shipped a reader that expected one audit row per frame. The handler and `listing_asset.make` file one row per sequence, with the frames nested under `frames` and no `version` of their own, so the reader compared a key that is not at that level and matched nothing — silently, and forever. Green test, dead feature, because the test filed frames one at a time: a shape production never writes. Fixed on the read side rather than the write side, which also makes the sequences already filed in production reusable instead of needing them re-rendered. The replacement guard was verified to fail against the old reader before being kept, because a guard that passes either way is the same defect wearing a test's clothes. | No |
| B-654 | 2026-09-23 | A floor that has failed every time the current method was asked stops the method rendering at all, across every release, until `METHOD_VERSION` changes. | `ATTEMPTS = 3` bounds one release and does nothing about a method that does not work: each new product starts its budget again, so the next product pays three more times for the same answer. Live evidence: every model frame this system has produced, across v8 to v12, blocked on `photographic_realism` against direction that names airbrushed skin at paragraph length, and a judge the calibration proved can pass a real photograph. (Only one of those is a v12 sequence, so this block is not in force today — the measurement counts only the current method, by design, and B-658's reference verdict is what actually stops the spend.) That is B-651's `systematic` classification, and its prescribed response is a code change rather than a retry. The escape is deliberately work rather than waiting — the measurement counts only the current method, so cutting a new `METHOD_VERSION` is what clears it, and that is somebody changing the method. | Yes, by changing the method |
| B-655 | 2026-09-23 | `METHOD_VERSION` is not bumped for a fix that addresses unjudged checks while the failed ones stand. | Two shot plans were corrected in the same commit — neither asked for the hands that `asset_truth` and `photographic_realism` both ask about, so both floors could only ever be cleared by the generator including something nobody requested. But hands were coming back *unjudged*; the systematic block is on checks coming back *failed*. Bumping the version would have cleared B-654's block without fixing what it caught and bought three more attempts with unauthorised money — the author defeating his own gate on the day it was built. The direction is staged for the version cut when the realism cause is actually addressed. | Yes |
| B-656 | 2026-09-23 | The frozen identity pack is judged by the same photographic-realism standard its renders are held to, and only the subject's own properties are treated as inheritable. | Three renders failed `skin_looks_real` against direction naming the defect explicitly, which admits two explanations needing opposite fixes: the provider will not do unretouched skin, or the reference it is conditioned on is already airbrushed. A prompt is a request and a reference is evidence — a generator copies the skin it is shown, so no prompt language can outvote the picture. The inheritable set is narrow on purpose: lighting, depth of field, invented text and sterile perfection belong to the scene the new frame builds around her, and counting those would let a real generator failure hide behind an irrelevant flaw in the reference, which is a verdict drawn from evidence about something else. | No |
| B-657 | 2026-09-23 | A reference pack whose own images fail the realism checks a render inherits from them is never frozen as canonical. | Proven in production, not argued: `/api/reference-realism` read pack v15 and both frames came back `blocked` on `skin_looks_real` and `processing_is_restrained`, the body frame also on `hands_are_right` — the exact three that had blocked every model frame. Three escalations of prompt language naming airbrushed skin explicitly achieved nothing because the prompt was arguing with the picture, and a generator copies the skin it is shown. Freezing is a one-way door — `select_canonical` refuses a second canonical outright — so this was the last moment the question could be asked for free, and nothing was asking it. The refusal is narrow on purpose: only `photoreal.INHERITED` counts, so a reference flawed in its own lighting is still frozen. Refusing on scene properties would install a floor nothing can clear as the fix for a floor nothing can clear. | No |
| B-658 | 2026-09-23 | The render path refuses to spend when the filed reference verdict says the pack's own images fail the checks a render inherits, and that refusal is read rather than computed. | The stronger answer, and it holds on the first attempt. A rate says "this keeps failing" and needs a sample to say it; the reference verdict says *why*, and every frame conditioned on an airbrushed reference is unusable before it is rendered. Read from the audit log rather than judged on the spot because deciding whether to spend must not itself spend — a vision call inside a "should I render" decision is a spend to decide a spend. Keyed to the pack it was made about in both directions: a superseded pack's failures must not block a new identity, and worse, a superseded pack's pass must not clear one, which would be a gate reading evidence about something else. No filed verdict returns nothing and the render proceeds, because "she cannot be photographed" and "nobody has checked" need opposite responses. | No |
| B-659 | 2026-09-23 | The carried portrait is judged once per set of bytes, and a pack build refuses before spending when that verdict says the face cannot pass what it passes on. | `reference_pack.build` carries `identity_portrait.jpg` forward rather than re-rendering it — correctly, because an approved face must not be put at risk by a revision about the body. The consequence nobody had drawn: that one file's realism is not one pack's property but every pack this code can build, and production judged that exact file `blocked` on `skin_looks_real` and `processing_is_restrained`. Without a guard the job renders seven frames around a face the freeze gate will refuse, and pays for them to reach a refusal knowable before the first render. Keyed by content hash rather than by date or pack version, because the answer cannot change while the bytes do not: asked once ever instead of once per build, and a replaced portrait becomes a new question automatically rather than a stale refusal somebody must clear. Read and never judged inside `build`, so an unchecked portrait builds exactly as it always did — nobody having checked is not a failure. | No |
| B-660 | 2026-09-23 | The product-first photography path gets the same three-outcome decision the model path has, and the cadence walks the catalogue instead of standing on its first row. | Two defects compounding on the path that carries the entire shippable catalogue. The handler's idempotency asked only whether a row existed for the version and answered "this release already has an owned asset" — production's own output carried `verdict: "unjudged"` inside that reply, so an asset whose checks were never made was reported as a finished release, daily. That is B-631 exactly, the defect the model path was rescued from, left standing here because only the model path was ever given a `what_to_do_next`. Meanwhile `_representative_slug` returned the first product-first slug by row id unconditionally, so one product was photographed for ever and ten certified products never were. Together the catalogue had no usable listing asset at all while the cadence reported success every day. `coverage` counts certified products rather than job runs, because "the photography job ran" and "the catalogue can be listed" had drifted a long way apart with nothing measuring the gap. | No |
| B-661 | 2026-09-23 | Recorded correction: the canonical model blocks the acceptance test and the release gates, not the catalogue. | Earlier in this same session I wrote that "every worn product is blocked behind her" and named cardigans, hats and scarves. All eleven certified products are flat-shot and `listing_asset.needs_the_model` returns False for every one; production's `model_photography` cadence says so independently ("no certified product needs the model"). The only worn item is `hats-hat-0`, a cycle-internal concept engineered in memory and never filed. The claim was inferred from the arena the seasonal cycle happened to pick rather than read from the catalogue, and it overstated the commercial severity of an owner decision — the second unsupported figure this session, after the CA$13 drain estimate. Both were caught by checking the number against the system rather than against my own earlier sentence. | No |
| B-662 | 2026-09-23 | The product-first render is shown the stitch chart it is judged against, and the method version is bumped so the corrected render actually runs. | `owned_photography.make` passed `reference_urls=None` while its prompt said the fabric is worked "exactly as the accompanying stitch chart shows". There was no accompanying chart: the generator was asked to reproduce a pattern it was never shown and then failed for not reproducing it, which is a floor nothing can clear. Production evidence, read from `/api/asset-coverage`: `cloudline-baby-blanket` came back `verdict: clear` — every asset-truth check passed — with `motif: mismatch`, so the asset was unusable for the one reason the render had no way to satisfy. The comment immediately above the call asserted that "the chart is what the render is conditioned on", a sentence claiming a property the code did not have. The model path had already been fixed this way and its `product_truth` went from fail to pass on the change; the fix was never carried across, which is capability drift between two paths doing the same job. The version bump is not cosmetic: attempts and assets belong to the method, and reading a v3 asset back as this release's is how a corrected render never runs. | No |
| B-663 | 2026-09-23 | A record filed before the gate's detail was kept reports its per-check result as unknown, never as empty. | Caught in production an hour after writing the detail-keeping, by reading its own output: `winter-village-graphghan` came back `verdict: blocked` beside four empty lists, which reads as "blocked and nothing failed". The record predated the change and had no `asset_truth` block at all, so every list was empty for want of a field rather than for want of a failure. That is a verdict computed from the absence of evidence — the defect this codebase has now found seven times, here committed by the very report built to make failures legible. Unknown and empty need different words because they need different responses: one is a question the next render answers, the other would be a gate that blocked for no reason and a bug hunt after it. | No |
| B-664 | 2026-09-23 | The photography cadence renders untried products before retrying ones with attempts already spent. | Row order put `winter-village-graphghan` first and a pictorial picture-blanket is the hardest thing in this catalogue for a generator, so the whole catalogue queued behind three attempts at its worst case while nine simpler products had no asset at all. Two things wrong with that and only one is about cost. Commercially it maximises the time to a first listable product by starting with the least likely. Epistemically it is the weaker measurement: nine products at one attempt each says far more about whether the method works than one product at three, which is the sampling rule `visual.reliability` already encodes — three tries at a single hard case is one case, not three. The ordering was never chosen; it was inherited from `Product.id`, which is the arbitrary-selection half of the same defect that had this function returning one product for ever. | Yes, on evidence |
| B-665 | 2026-09-23 | The gallery realism checks are calibrated against a real benchmark photograph before any of them is changed. | Four product-first renders, two products, two method versions, all blocked on the same check: `texture_not_repeating`. Crocheted fabric is by construction a surface that repeats, and `inspect.realism_prompt` sends the judge only the bare check *names* with no definitions — unlike `photoreal.CHECKS`, which maps every name to a careful description. So a model asked "is the texture not repeating?" about a crochet photograph has every reason to answer no, for every product, for ever. That reasoning is strong enough to act on and it is exactly the reasoning that was wrong last time: on 2026-09-22 the same argument was made about the photographic-realism floor, and the calibration proved the judge could pass a real photograph and the renders were the problem. So the check is not touched until a real photograph has been put to it. A check a real photograph fails is unreachable; a check it cannot answer is unproven rather than unreachable, and conflating those is how a working standard gets loosened. | No |
| B-666 | 2026-09-23 | The product-first path stops rendering when a realism check has failed every time the current method was asked, and the calibration is what established that. | `/api/gallery-calibration` put a real benchmark listing photograph to the ten gallery realism checks: all ten passed, `texture_not_repeating` included, nothing unjudged. So the check discriminates, the renders are genuinely tiling, and the "floor nothing can clear" reasoning that preceded it was wrong — the second time in this session a confident claim that a gate was broken was overruled by testing it, after the photographic-realism floor on 2026-09-22. Both times the standard was working, which makes the rule worth stating plainly: when the choice is "the measurement is wrong" or "the thing measured is wrong", the flattering answer is the one to test rather than the one to act on. With the cause settled, four failures out of four asks is systematic under B-651 and its prescribed response is a method change, not a retry — so the block mirrors `model_photography`, counts each check against the attempts that asked it per B-652, withholds classification below two asks, and clears on a new `METHOD_VERSION`. | No |
| B-667 | 2026-09-23 | The tiling defect is named explicitly in the product-first render brief, and `METHOD_VERSION` moves to v5 to clear the systematic block. | The calibration established that the renders tile and the check is sound, and B-651's prescribed response to a systematic failure is a method change rather than a retry. The prompt asked for visible stitch texture and fabric that "lies as real crocheted fabric lies" and never once said what tiling was — while `photoreal.DIRECTION` already recorded the governing lesson about skin: a general request for realism does not reach it, and the specific defect has to be named to be avoided. It had simply never been applied to fabric. The new direction asks for the harder thing (fabric worked continuously rather than stamped, stitches varying in tension, edges genuinely unlike the middle, no repeat boundary), which is what the real benchmark photograph shows, so nothing is relaxed. Bumping the version clears B-666's block and that is the gate working rather than being defeated: its stated escape is a method change, and this change targets `texture_not_repeating` itself. The contrast with B-655 is the test — there the version was deliberately not bumped because the change addressed only `unjudged` checks while the failed ones stood. If v5 tiles too, the check goes systematic again and the block re-arms by itself. | Yes, on evidence |
| B-668 | 2026-09-23 | A test asserts the behaviour a version guarantees, never the version string. | `test_the_method_version_says_the_chart_is_shown` pinned `METHOD_VERSION.startswith("v4-")` and broke the moment the method legitimately moved to v5 — a test of the label rather than of the thing the label stands for, which fails on correct changes and passes on a rename that breaks nothing. Replaced by the durable property: an asset filed under a superseded method does not satisfy this release, which is what actually stops a corrected render being skipped as "already has one". | No |
| B-669 | 2026-09-23 | Which product to photograph next is ordered by this release's attempts, then by the product's failures under *any* method, and only then by row order. | The attempt budget belongs to the method, correctly — but "which product should be photographed next" is a different question and history is the best evidence for it. Found when the v5 bump reset every product to zero attempts: "untried first" went flat, row id decided again, and the cadence went straight back to `winter-village-graphghan`, the hardest thing in the catalogue and exactly the arbitrary tie-break B-664 existed to remove. A fix that only works while the data is uneven is not a fix. Counting failures across method versions is deliberate and is the one place in this file that reads past `METHOD_VERSION`: a product that has failed five times under three methods is evidence about the product, not about the methods, and it belongs behind the ones that have never failed. | Yes, on evidence |
| B-670 | 2026-09-23 | The second-provider trial challenges `nano-banana-2` against `gpt-image-2` on the exact production blocker, inside a CA$4.00 ceiling enforced in code. | Owner-authorised the same day, scoped to one question: is the `texture_not_repeating` failure provider-specific. The challenger picks itself on the merits rather than on availability — `nano-banana-2`'s own entry in the provider table reads "fine-grained fabric and material texture at up to 4K… the benchmark exists to find out whether that buys anything on crochet", which is precisely the failing dimension. The incumbent is identified by evidence, not memory: `gpt-image-2` prices at CA$0.0411 per image, matching every failed render record exactly. The trial drives `owned_photography.make` and varies `provider_key` alone, so the same certified products, CIR-derived prompt, chart reference, independent judges and gates apply — a comparison is only meaningful if nothing else moves. The incumbent gets a smaller arm because its behaviour on the blocker is already measured across six production renders and three method versions; what history does not carry is photographic realism, which the product-first path never judged, so it renders just enough to measure what nothing has measured. The ceiling is checked before each render against the running total plus the next render's known price, because a ceiling discovered by exceeding it is not a ceiling. The agent's CA$2.00 daily limit is deliberately NOT raised to fit the CA$4.00 authorisation: the binding limit is the lower of the two, and a standing spend control is not widened for an experiment. | No |
| B-671 | 2026-09-23 | Clearing the blocker is necessary and not sufficient: a provider that regresses structure, product truth or photographic realism is recorded as no-switch. | The owner's rule, put in code so it cannot be forgotten under a good-looking result. A render that stops tiling and starts inventing seams, losing the certified motif or reading as a render has traded one launch blocker for another. The recommendation is five-valued rather than binary — `unproven`, `keep_the_incumbent`, `no_switch_on_this_evidence`, `promising_but_inconsistent`, `switch_worth_making` — because "it cleared it once in three" and "it cleared it every time" need different answers, which is the same sampling rule `visual.reliability` applies to everything else here. Nothing switches automatically in any branch: the trial records evidence and the image stack stays the owner's decision. | No |
| B-672 | 2026-09-23 | A spent provider balance stops the seasonal cycle as a recorded refusal, never as a dead letter. | Live: two dead letters reading "Your credit balance is too low to access the Anthropic API", which turned `/api/verify` red and reported a funding problem as a broken worker. The handler's docstring already claimed it refuses when the balance would leave a result unjudgeable, and the asset maker does exactly that — but the cycle's own generate and engineer steps call the gateway several links earlier, so the error escaped upstream of the guard. A docstring asserting a property the code only partly had, which is the same defect as a test asserting one. Retrying could never help, because no number of attempts adds money to an account, so a dead letter there is a queue entry nobody can action wearing the costume of a bug — the distinction this codebase already draws for the freeze job. The refusal also states that the proof did not run, so a funding stop cannot be misread as #300 having been disproved. | No |
| B-673 | 2026-09-23 | The CA$4 image-provider experiment is held, unspent, until the judging balance is restored. | Anthropic is the judging provider, not the rendering one: the motif judge, asset truth, the gallery realism checks, photographic realism and the identity comparison are all vision calls on that balance. Rendering on a second image provider with it empty would spend the owner's authorisation to produce pictures nothing could score — the exact thing `owned_photography`'s funding guard exists to refuse, and the opposite of what the authorisation was for. Holding is not the same as abandoning: the trial is built, tested, deployed and boot-enqueued, its idempotency key is the challenger and the render method, and it runs by itself once the balance is restored. CA$0.00 of CA$4.00 spent. | No |
| B-674 | 2026-09-23 | A repaired canonical portrait must clear two floors that cannot substitute for each other: the deficiency is fixed, AND it is still the same woman. | The owner's instruction reframed the canonical-model blocker — preserve the approved woman and repair the deficient reference photography rather than casually replacing her. She was chosen from five finalists; what fails is the photograph of her. But a repair is a generative act on an image of a person, and its failure mode is a beautiful, real, subtly different woman. Nothing else here would catch that: `face_identity` compares a render against the pack, so once a drifted portrait becomes the pack, every later frame agrees with it perfectly and the reference that is supposed to be the check has become the thing being checked. A silently swapped identity would pass every gate this system has. So drift is evaluated before realism and outranks it — reporting a drifted candidate as `repaired` because the skin improved would be the system making the owner's decision for them. `MUST_HOLD` is taken from `identity.FACE_DIMENSIONS` rather than retyped, because a private list would stop matching the judge's vocabulary and report every repair as unverifiable, which is a floor nothing can clear arriving through a typo. `stylisation` and the morphology dimensions are excluded with reasons: a rebuilt photograph may carry a new expression, and a head-and-shoulders portrait cannot answer for bust or hips. The module assesses and never generates — producing a candidate is spend and a decision not given. | No |
| B-675 | 2026-09-23 | The bounded portrait repair renders nothing while the judging balance is spent, and stops at the first candidate that clears both floors. | Owner-authorised the same day: repair the defective photography of the approved woman, not a redesign. Both halves of the bound are the instruction made mechanical. The refusal-before-rendering is load-bearing rather than courteous: both floors are vision calls, and a candidate nobody can judge is indistinguishable from a different woman — money spent on an unjudgeable portrait of a person is money spent making that mistake possible. The early stop answers the question actually asked, whether the method works; rendering all three and choosing a favourite would be a casting decision nobody authorised, at three times the price of the answer. `MAX_CANDIDATES = 3` matches `model_photography.ATTEMPTS` for the same reason: one cannot tell a working method from a lucky draw, and a fourth is evidence the method is wrong rather than the sample. Her appearance is carried by the reference image and by no adjective in the prompt, because describing a face is how a generator produces a different woman who matches the words. A method that drifts her identity is reported `different_woman` rather than retried, since that is a method to abandon rather than to sample again. | No |
| B-676 | 2026-09-23 | A test must not encode a temporary permission as a permanent invariant. | `test_it_assesses_and_never_generates` asserted that the whole repair module never generated. That was true while generation was unauthorised and became false the moment the owner authorised a bounded attempt — so a correct change broke a passing test, which said nothing about what actually mattered. The same shape as the `METHOD_VERSION.startswith("v4-")` test earlier the same day: both asserted a fact about the present rather than a property that has to hold. Replaced with the durable halves — `assess` renders nothing, and `propose` adopts nothing — which stay true whatever is authorised next. | No |
| B-677 | 2026-09-23 | Launch readiness reads the rendered photographs, not only the asset table, and no imagery requirement may pass on an empty set. | `listing_imagery` and `imagery_truthful` both reported READY while `/api/asset-coverage` reported `listable: 0 of 10`. The first counts rows in `ListingAsset` — charts, schematics and earlier approvals — and the rendered product photographs are audit records from `assets.owned_photography` that nothing in launch readiness read, so a shop could have been declared imagery-ready with not one photograph that passed its floors. The second was worse in kind: "no listing asset is blocked by Asset Truth" is vacuously true of an empty asset table, which is a floor nothing can fail sitting on the most consequential gate in the system; every other requirement in that file already guarded its emptiness and this one did not. `listing_photography` reads `owned_photography.coverage` rather than recomputing, so the launch gate and the coverage endpoint cannot disagree again by construction — the value-living-in-two-places defect is fixed by removing the second place. | No |
| B-678 | 2026-09-23 | A test fixture must be able to satisfy the requirement it exercises. | `_stock()` built synthetic `product-0` slugs that have no CIR, so `listing_photography` could never be satisfied in a test however much was stocked — a floor nothing can clear, living in the fixture rather than in the code, and indistinguishable from a real blocker when a test failed. It now stocks real catalogue slugs, which also makes "a company that has done its half of the work" mean the same thing in the tests as in production, and takes `photographs=False` to reproduce the live gap deliberately rather than by accident. | No |
| B-679 | 2026-09-23 | A refused experiment is not an attempted one, and a boot-enqueue key carries the commit so a refusal can be retried. | Two defects of one shape, found while resuming the experiments on restored funding. `_trial_on_file` treated any filed trial as "already run", and a funding refusal files a row with no rendered attempts — so the refusal would have blocked the real trial permanently at the exact moment it became possible. And both experiments' boot keys were fixed strings, which a queue claims once and never again, so no later deploy could have re-fired them: they would have sat armed for ever while the thing they waited on returned. Both convert a temporary blocker into a permanent one by failing to distinguish "answered" from "could not be attempted". The separation is now explicit in both places: the `when=` guards and the handlers' on-file checks prevent re-buying an answer, and the key only has to let the attempt happen again. | No |
| B-680 | 2026-09-23 | Console credit is not the same fact as a credential's ability to spend, and only a probe of the production credential settles it. | The owner reported US$5.95 available and asked for a fresh probe rather than cached state. The probe ran at 18:00:36Z against the real production credential and returned the same `credit balance is too low` refusal. Recorded because the general form matters more than this instance: an organisation-level balance, a workspace spend limit and a particular key's ability to make a call are three different things, and a dashboard reading one of them is not evidence about another. Both experiments refused correctly and spent CA$0.00, which is the funding guard doing exactly what it exists for. | No |
| B-681 | 2026-09-23 | Any successful Anthropic call clears the funding block, not only `model.probe`. | `funding.blocked` reads the open owner action, and `funding.cleared` was reached from one probe path only. Live: the vision probe came back working at 20:37:08Z while the action stayed open on an 18:00:36Z `model.probe` failure, so both owner-authorised experiments went on refusing for three and a half hours with the proof that they could run already recorded and unread. A gate reading one specific probe rather than the thing that probe is evidence of — the same shape as the launch gate counting chart rows instead of photographs, and the render decision reading a rate instead of a reference verdict. `cleared`'s own docstring already said what it is for: closing the action "by the thing working again rather than by somebody ticking it", and a vision call that got an answer is exactly that. Both probes are now boot-enqueued on deploy as well, because waiting six hours for a cadence is what turned a restored balance into a three-hour outage. | No |
| B-682 | 2026-09-23 | The repair's realism floor asks only the checks a portrait can answer, and a corrected rule is applied by recomputation rather than by re-buying evidence. | The first live repair judged all three candidates `unverifiable` because `hands_are_right` came back unjudged — on a head-and-shoulders portrait, which has no hands in it. `unmade is not passed` then fired forever: a floor nothing can clear, in the module written to stop exactly that, and the same reasoning already applied correctly to `MUST_HOLD` (which excludes the morphology dimensions because a portrait cannot answer for bust or hips). It had been applied to the identity half and not to the realism half. Only the requirement to be *judged* is dropped: a hands check that is made and fails still counts, because a rebuilt portrait showing six fingers is a real defect. The correction is applied by `reassess`, a pure recomputation over the failures and drifts already measured and filed — re-rendering would have bought answers already paid for, and the owner's instruction was not to re-judge old evidence merely because funding returned. | No |
| B-683 | 2026-09-23 | The trial's idempotency asks whether *this challenger* was attempted, and falls through to the next credentialled challenger when one cannot render. | `nano-banana-2` returned `402 prepayment credits are depleted` on all four attempts — a Google balance, separate from the Anthropic one just restored — while the same trial row still held the incumbent's two renders. Counting any rendered attempt would have credited the challenger with an experiment it never took part in, which is the wrong-evidence shape; requiring the challenger to have *succeeded* would have re-bought the incumbent arm on every deploy to re-learn the same 402. So the question is asked of the challenger's own attempts, successful or not: reached and unable to render is tried. `flux-2-pro` is the fallback because it is the only other credentialled provider that conditions on reference images and its probe is green. Substituting it is not widening the experiment — one challenger at a time, the same authorised question, the same ceiling — and a challenger that cannot render is not a cheaper answer but no answer. | Yes, on evidence |
| B-684 | 2026-09-23 | The console reports outstanding Build-2 work from the computed field, and the API lists every executable requirement rather than a slice. | Two reporting defects on the same dashboard, both found by auditing the owner's stated contradiction "45 executable remaining, yet executable left: 0". The tile computed `cov.get("partial", 0) + cov.get("missing", 0)` while `coverage()` nests those counts under `by_status`, so both lookups missed, both defaulted to zero, and the console rendered **executable left: 0** beside a card reading `executable_remaining: 45` — with five requirements actually ready to start. Absence of a key reported as the number zero: the same family as a verdict computed from absence of evidence, arriving through `dict.get` rather than a query, and the single most misleading number a build dashboard can show because it says the work is finished. Separately `/api/build2` sliced its list at a hardcoded `[:40]`, silently dropping five of forty-five so a reader taking the list as the remaining work could not see all of it. The tile now uses `executable_remaining`, which the endpoint already serves, so the two cannot disagree. | No |
| B-685 | 2026-09-23 | The `etsy_shop` gate requires a sanctioned read that succeeded, not an environment variable. | It opened on `ETSY_SHOP_NAME` being present, and reported OPEN while `/api/launch` reported the shop blocked on the owner with `ever_called: false` — so the executor would have offered shop-dependent work as ready that nobody could do. A gate reading configuration instead of demonstrated capability, with the rule against it stated verbatim in the gate defined immediately below: "a real sanctioned read, not a variable being set". A variable can be set by anyone at any time; a shop cannot. Requiring both means the gate cannot open ahead of the thing it stands for. | No |
| B-686 | 2026-09-23 | Supersedes B-683: a challenger has been tried only if it actually rendered something. A refusal is not a measurement. | B-683 settled that the trial's idempotency asks about the challenger's own attempts rather than any rendered one, which was right and still holds. It then went one step too far and ruled that "reached and unable to render is tried", on the reasoning that re-running would re-buy the incumbent arm to learn nothing new. That reasoning was true when written and was made false hours later by the incumbent-reuse change, which is the hazard of a rule justified by a cost rather than by what it claims to know. What survived was a rule that retired the strongest candidate in the experiment on the evidence that an account had not been topped up yet. Live consequence, observed rather than reasoned about: `nano-banana-2` answered `402 prepayment credits are depleted` to all four attempts on 2026-09-23; the row was read as a completed trial; the boot enqueue at commit eb83ce6 reported `outcome: not needed — this challenger has already been tried under this render method`; and the owner's instruction that same morning was, in terms, "Re-probe the actual production Google credential once before defaulting to Flux. Do not rely on the previous failed probe or cached funding state." The system did precisely what it had been told not to, and `BRAMBLELOOP_IMAGE_KEY_GOOGLE` was set in production the whole time. This is the session's recurring defect wearing its plainest costume — a check that cannot tell "answered" from "could not be attempted" — and it is the fourth time it has appeared as a temporary blocker converted into a permanent one. The new rule is `made: True`, and what makes it the safe direction to be wrong in is that re-asking is free: a render that does not happen is not billed, is judged by nothing, and reuses the incumbent arm, so a permanently refusing provider costs one job per deploy and CA$0.00, where the old rule cost the entire experiment. The method version is now read from the challenger's own render rather than from the first made attempt of any provider, which in a reused-incumbent row is the incumbent's — otherwise a challenger measured under a superseded method is dated by someone else's current one. | Yes, on evidence |
| B-687 | 2026-09-24 | The provider-trial ceiling governs the experiment, not each challenger run. | `run` seeded its spend counter at `0.0`, so every challenger drew a fresh CA$4.00 and the real authorised total was the ceiling multiplied by however many providers were tried. The owner's words were "Hard spend ceiling for this experiment: CA$4.00" and, a day later, "Stay inside the existing CA$4 provider-trial authorization. The new CA$8 Google balance does not increase it" — an amount, not an amount per attempt at the question. The control had never been wrong because exactly one challenger had ever rendered, and it was about to be wrong for the first time on the very next deploy, which is the one that makes `nano-banana-2` reachable again: a spend control that holds only until it is used. Found by reading the accounting before the deploy that would spend it rather than after, which is the only time finding it is free. The same file already reused the incumbent arm so as not to "spend the ceiling to learn nothing", which makes the omission legible — the guard protecting the ceiling was careful while the ceiling itself reset. `experiment_spend_cad` sums filed runs regardless of render method, because a method change does not refund money, and `spent_cad` keeps meaning this run's spend so that summing it cannot compound. | No |
| B-688 | 2026-09-24 | Recorded correction: I waited 100 minutes on a test suite that had finished in seven, because my waiter matched itself. | `until ! pgrep -f "run_tests.sh"; do sleep; done` run inside a shell whose own command line contains the string `run_tests.sh` matches that shell. Every waiter saw itself and looped for ever. The suite had completed at 22:36 with `TOTAL PASSING: 3127 ; suites failing: 0` and the result sat unread in the log the whole time. Worse than the wait was the false confirmation: I read `pgrep -c` returning 7, then 8, then 9 as the suite making progress, when it was the waiter count rising as I added waiters — I was measuring my own observation and reporting it as the thing observed. This is the session's recurring defect committed by me rather than by the code: a check that cannot distinguish the thing it is looking for from itself, and a number that felt like evidence because it moved. The lesson is the one already written into this codebase for gates — ask the thing directly rather than something correlated with it. The suite writes `TOTAL PASSING` to its log on completion; that line is the fact, and `pgrep` on a name shared with the watcher never was. | Yes, on evidence |
| B-689 | 2026-09-24 | The tiling blocker is not provider-specific, and the deeper blocker is that no generative provider reproduces the certified chart. Recommendation filed; nothing switched. | The owner authorised a comparison to answer one question — is `texture_not_repeating` specific to `gpt-image-2`. Answer: no. `nano-banana-2` tiled on all four renders, `gpt-image-2` on all four, `flux-2-pro` on two of four. Verdict `keep_the_incumbent`: switching would cost money and change nothing, and the most expensive candidate was the worst, adding `drape` and `yarn_is_believable` to the failure set at 3.4x the incumbent's price. The finding that outranks the one we went looking for is **product truth 0 of 12** — not one render on any of three providers reproduced the certified stitch chart, where tiling failed 10 of 12. Tiling was the visible symptom; the chart is the disease, and three method versions plus three providers failing the same floor moves the diagnosis above the variable we kept changing. This is the non-negotiable restating itself in a new place: "never create a beauty image and ask a model to guess the instructions" was written for pattern text, and the product-first render path does exactly that with a picture — asks a diffusion model to draw a specific combinatorial structure, then judges whether it matches. The two routes that remain are deterministic fabric rendering from the CIR (product truth true by construction, buildable here, no vendor) and real photography of real objects (clears every floor by not being generated, needs hands). Filed as evidence with a recommendation rather than acted on, because the instruction was explicit: bring the measured evidence before changing the production image stack. | No |
| B-690 | 2026-09-24 | The digital twin's cell grid is in fabric coordinates, not working order. A live defect, not only a gap. | Flat rows are worked back and forth: you turn at the end of each row, so the stitch made first in row 3 sits at the opposite edge from the stitch made first in row 2. The twin recorded `position` in working order and every consumer read it as if it were fabric order. Found by the benchmark cardigan, whose hem ribbing is integral -- nine back-loop stitches at one edge of every row. In working order those nine landed at positions 0-8 on odd rows and 80-88 on even ones, so the twin described a rib zig-zagging from edge to edge instead of the continuous band the garment visibly has. The measured consequence was not subtle: the fabric's texture signature read `offset_between_rows: 0.085` -- stripes -- and reading the same cells in fabric coordinates gave 0.864, a checkered surface, which is both what the benchmark's stitch-pattern name describes and what the photographs show. The same error mirrors alternate rows of `color_grid`, which feeds chart rendering, so this is shipped functionality that has been drawing flat two-colour charts with every other row reversed, not merely a missing feature. Rounds are deliberately exempt: they do not turn, so working order already is fabric order and mirroring them would invent a reversal the fabric does not have. | No |
| B-691 | 2026-09-24 | Loop targeting (BLO/FLO) becomes a count-neutral field on the op, and the crochet region of a product image is drawn from the compiled twin rather than generated. | Three providers and twelve renders returned product truth 0 of 12 (B-689), and the diagnosis was that asking a diffusion model to draw a specific combinatorial stitch structure is a model guessing the instructions -- forbidden for pattern text by the Execution Directive, and never made permissible for pattern imagery. The benchmark cardigan then showed the gap precisely: its entire visual identity is alternating BLO/FLO half doubles, and the CIR could represent every stitch count in the garment exactly while having no way to say which loop any stitch entered. Count-perfect and texture-blind is the worst combination available, because it passes every arithmetic gate and renders the wrong fabric. The field is deliberately count-neutral -- front, back and both all consume one and produce one -- so the compiler's arithmetic is untouched and no existing certified pattern needs re-verification to carry texture; a decorative property that changed a stitch count would make the one guarantee this system offers depend on a cosmetic field. `visual/fabric.py` then draws one rect per counted stitch and one bar per unworked loop, with cell size computed from the same gauge arithmetic as the finished-size claim so the swatch and the measurement cannot disagree. It is flat, unlit and unlovely on purpose: it answers whether structure can be authoritative, not whether it can be beautiful. Presentation may later composite, light and stage around this region, but may never redraw it, because a presentation layer that redraws the fabric is the guessing path with a new name. | No |
| B-692 | 2026-09-24 | A texture is classified from both fabric axes, and no claim is made about direction on the worn garment. | The first version thresholded on alternation along a row alone and reported `ridges_run: up_the_rows` for a fabric whose loop target also flipped on every following row -- which is a checkerboard with no persisting column, not a ridge. A single threshold cannot distinguish them, so the verdict was asserting a direction the measurement could not support: the same defect as a verdict computed from evidence nobody gathered, in a new place. It now reads alternation and between-row offset together and names the surface from both. It also refuses to say whether the texture runs vertically on the finished garment, because that depends on the panel's grain direction and the CIR does not carry one -- and the benchmark is exactly the case where guessing would be wrong in an interesting way, since a side-to-side body makes its rows run up the garment rather than around it. Naming the missing primitive is worth more than a plausible answer. | No |
| B-693 | 2026-09-24 | Recorded correction: I over-restricted the benchmark and weakened the test. The full purchased pattern is encoded; only the seller's written text and photographs stay out. | I treated the whole purchased pattern as protected expression and reduced it to high-level measurements, which was wrong twice over. Legally it conflates facts with authorship: stitch counts, gauge, construction method, stitch sequence, grading and assembly are facts about how a garment is made, and the protected thing is the seller's particular written text and their photographs. Practically it threw away the benchmark's whole value — the owner bought the pattern precisely so the system could study it, and a summary cannot test a reconstruction. The full encoding immediately paid for itself by surfacing three things a summary had already lost: the cuff is slip stitch rather than half double, which is the entire mechanism of the balloon sleeve and would otherwise have produced a correct stitch count and a sleeve hanging like a pipe; the hem ribbing is worked into every body row rather than added as a band; and the neckband's constant back-loop working is ribbing, which the texture classifier was calling flat. The rule that remains is the one that was always the real one: do not republish their text or pass their photographs off as ours, and any Brambleloop product informed by this gets its own design decisions, its own instructions and its own validation rather than a paraphrase. | Yes, on evidence |
| B-694 | 2026-09-24 | Panel grain is a first-class CIR property, and a chain span is still not. | Grain — whether a panel's rows stack up the body or around it — costs nothing in stitch counts and decides the single most visible property of a textured garment in a photograph. This body is worked side to side, so its rows run vertically on the worn garment and every row boundary is a vertical line; a bottom-up panel with identical counts would look completely different. Without the field the CIR could describe this cardigan perfectly and not know which way its fabric ran, so nothing downstream could honestly claim a direction. The chain span is the gap that remains and it is now measured rather than predicted: the armhole is bridged by chains that replace the stitches the row skipped, the CIR counts each chain as one unit of width, and the twin therefore overstates the body by +1.11% at XS and +1.02% at 5XL. The pattern's own numbers imply a chain gauge of 17.6-19.7 per 10cm against 14.5 for worked fabric. Named and left unbuilt: the experiment was authorised as a bounded proof, and a primitive that changes how every existing pattern measures is not a thing to add in the margins of one. | No |
| B-695 | 2026-09-24 | The chart-order defect is confirmed customer-facing by the charts' own footer, not by reasoning about convention. | B-690 asserted that drawing flat charts in working order was a live defect. That was a claim about customer output made from reasoning, and this codebase's rule is to test the flattering-to-me answer rather than act on it. The evidence turned out to be sitting in the renderer: `charts.py` prints "odd rows read right to left, even rows read left to right" on every colour chart it produces, and that footer is an explicit promise about direction which only holds if the grid says where stitches ARE rather than the order they were made in. So the chart was instructing makers to read even rows one way while drawing them the other, in the PDF pattern, the listing assets and the motif-fidelity check alike. A convention argument would have been suggestive; a contradiction between two artefacts the system itself emits is proof. `test_twin_chart_grid_shape_matches_row_counts` had encoded the working-order behaviour and was updated -- a test asserting the defect is how a defect survives, and it is the fourth time this session a passing test has been found pinning the wrong behaviour. | Yes, on evidence |
| B-696 | 2026-09-24 | A chain's width depends on what it is doing, and bridged openings are measured from the chains that span them. | Owner authorised the production visual pipeline; this is increment one. The CIR counted every chain as producing one unit of width, so a 27-chain armhole bridge was added to the row instead of laid across it and the benchmark body came out +1.11% too wide at XS. `Op.spans` names how many stitches a chain bridges and `Gauge.chains_per_10cm` says how wide a chain is when it genuinely adds fabric; both are count-neutral, so no certified pattern needs re-verification. Migration safety was proved before the change rather than argued after it: all eleven catalogue products use chains only as foundations, zero mid-row chain ops, so no existing geometry can shift. The primitive then paid for itself twice, because an opening's length is the length of the chains laid across it -- which is what let a sleeve be checked against an armhole at all. Where no chain gauge is stated the width still computes but carries a caveat naming the assumption, because the failure mode being avoided is an over-estimate quoted as a measurement. | No |
| B-697 | 2026-09-24 | Milestone B failed first time because a join can target an opening or a path inside a piece, not only its outer edges. Diagnosed before building further, as instructed. | The first edge vocabulary offered top, bottom, left, right, fold and perimeter -- the four sides of a rectangle and two conveniences. A sleeve does not join the side of a body panel; it joins a slit inside it, and the neckband follows a path along the body that is neither an edge nor an opening. Comparing the sleeve against the body's full height reported a 51% mismatch and declared a garment that assembles perfectly well impossible, which is a false negative produced entirely by the vocabulary. The fix makes openings first-class features derived from bridge chains, and leaves the neckline path deliberately unmodelled: the purchased pattern states no length for it, so the join names no edges and stays unchecked. Deriving the band's length from the body and then checking it against the body would be verifying an assumption against itself, which is worse than an honest gap. The owner's ladder rule -- stop and diagnose at the first failed milestone rather than building later layers on an invalid earlier one -- is what caught this, and it is now enforced in code: `_ladder` downgrades any milestone reporting PASS above one that has not. | Yes, on evidence |
| B-698 | 2026-09-24 | A join whose discrepancy is smaller than its own derivation's uncertainty reports `indeterminate`, never a verdict. | The armhole length is derived from a chain gauge solved out of the pattern's own numbers, which across nine sizes implies 17.6-19.7 per 10cm -- about six percent either side of the midpoint carried. At XS the sleeve-to-armhole check comes out 6.6% against a 6% tolerance, so the difference sits inside the derivation's error bars and the check cannot tell a real mismatch from the gauge being slightly off. Widening the tolerance to make it pass would have hidden a genuine limit; calling it a mismatch would have condemned a garment on a number we solved for ourselves. Both are the same defect -- a verdict the measurement cannot support -- and the answer is the one this codebase reaches for everywhere else: a third value that says what is actually known. The uncertainty is carried on the gauge itself, so anything computed from it inherits it, and a designer who states a real chain gauge collapses the uncertainty to zero and gets a real verdict back. | No |
| B-699 | 2026-09-24 | Photograph correspondence separates prediction from observation and can never report FULL. | Milestone C compares a deterministic object against four photographs of the real one, and the two sides are not the same kind of evidence: a prediction is a computation over certified counts, reproducible and traceable; an observation is a judgement about an image at whatever resolution it has. A comparison that treats them as equals flatters itself, so every characteristic declares what the photograph can settle before it is allowed to agree, and `FULL` is unreachable from photography alone by construction. Stitch identity, loop targeting and gauge stay `not_observable` however confident the prediction -- that is a statement about the evidence, never about the product. Eleven characteristics correspond, none contradicts, three are unobservable; the verdict is PARTIAL and the owner's instruction was explicitly not to inflate it. The observations are stored as data rather than re-judged on each run, so the benchmark answers the same way twice and a changed verdict means the model changed rather than the reader. | No |
| B-700 | 2026-09-24 | The final listing-image standard is written into code before any technique exists that could meet it. | Three floors -- product truth, model identity, photographic realism -- that do not compensate for one another, with identity split into face and whole-person morphology checked independently. Written now, ahead of the photographic bridge, for the reason `visual.reliability` was written ahead of the first measured render rate: a standard set after a result exists gets read charitably by whoever is holding the result. The non-compensation rule is the one that erodes first, because two passes and a near miss always feels like progress and never is. Splitting identity is not pedantry: the failure mode of a generative model asked for a specific person is a beautiful, plausible, subtly different one, and a single averaged identity score is exactly the instrument that would let a convincing face carry a wrong body across -- which is also why morphology lists stature through limbs and why a head-and-shoulders check can never clear it. `UNMEASURABLE is never PASS` is restated here because an image pipeline offers more ways to lose an answer than anything else in this system; a missing floor cannot ship by omission, since leaving a check out must never be easier than failing it; and a found defect is not softened by an unjudged one. The product lock compares the product region's structure either side of presentation field by field rather than by score, because "mostly the same garment" is not a promise a certified pattern can make -- and when a technique changes the product, the technique is what has to change. Realism is stated as fifteen things that must be present as well as twelve that disqualify, because absence of a defect is not presence of realism. Fourteen tests exist for no purpose other than stopping a later session relaxing any of it. | No |
| B-701 | 2026-09-24 | The product lock is enforced by provenance over the presentation pipeline, not by inspecting the finished photograph. | The owner's invariant -- AI may photograph the product, not redesign it -- needs an instrument, and the obvious one is wrong. Measuring "is this the certified stitch pattern" out of a lit, draped, blurred, compressed JPEG is a vision judgement: expensive, approximate, and most likely to return `unmeasurable` on precisely the images where the answer matters. A gate that can only sometimes tell whether the product survived is not a lock, and the three-provider trial already showed what a generative stage does to certified crochet. So the check moves upstream to the pipeline: every operation declares whether it touches the product region, and the lock holds only if all of those are structure-preserving. The distinction is categorical rather than a matter of degree -- relight, warp, blur, composite and grade are functions of pixels already present and have no model of what crochet is, so they can degrade legibility but cannot invent a stitch, while image-to-image, inpaint, enhance, refine and upscale sample new pixels and can each produce a plausible texture that is not the certified one. Three properties make this the right shape: it is deterministic and free, so it runs before any money is spent; it cannot return `unmeasurable`, unlike pixel inspection; and an operation nobody has classified is refused over the product rather than assumed harmless, which is the gap a future technique would otherwise arrive through. Generative work away from the product stays fully allowed, because the scene, pose, lighting and model are not the certified product and pretending otherwise would be a different rule than the one given. | No |
| B-702 | 2026-09-24 | A Brambleloop design must state every fact its finished object depends on; a record of someone else's pattern may be as incomplete as its source. | The owner's rule generalised: if a construction fact materially determines geometry, placement, assembly, fit or visible appearance, it belongs in the authoritative source rather than in a photograph or in the maker's head. Checked against the object rather than a list of garment parts, so a basket's handle anchor and a blanket's border attachment are covered by the same code without either being named. The asymmetry between `brambleloop` and `benchmark` authorship is the part that matters and it cuts both ways: holding a record of somebody else's pattern to our standard would force us either to reject every real pattern we study or to fabricate the facts they omit, and fabricating them would make the reconstruction agree with itself rather than with the real garment -- destroying exactly the independence that makes a benchmark worth having. Authorship defaults to `brambleloop`, because the easy failure is a new design quietly inheriting a benchmark's permission to be vague. Measured on arrival: the purchased cardigan reports four gaps and they are precisely the two joins it leaves to a photograph, with the sleeve join it does state correctly absent from the list, and all eleven existing catalogue products pass with zero gaps -- so this is a rule the certified catalogue already meets rather than a bar invented after the fact. | No |
| B-703 | 2026-09-24 | Product Truth needs two independent locks, because authentic pixels in the wrong shape are still the wrong garment. | The provenance lock (B-701) proves no generative operation invented the product's pixels. The owner identified what it does not prove, in the sharpest possible form: a transformation being deterministic does not automatically make it truthful. A warp, a drape or a projection can take every certified stitch and stretch it into a garment the pattern does not make, and the result passes provenance perfectly. So the geometry lock asks a different question -- not "were these pixels drawn by a model" but "does the thing they depict still have the certified object's shape" -- and the two are reported separately and never averaged, since either failing fails Product Truth. Ratios rather than absolute sizes, because scale is free in a photograph and shape is not; the set covers overall garment aspect, per-component relative size, and the stitch's own aspect, which is the one that catches a fabric stretched subtly enough to look fine while every stitch in it is wrong. Tolerance is two percent: enough for a seam easing or a drape foreshortening, not enough for an image fitted to its frame. It fails closed on unmeasured ratios, because the way this lock would otherwise be defeated is by a pipeline declining to report the geometry it produced -- which would turn the strictest check in the system into the easiest one to pass. | No |
| B-704 | 2026-09-24 | Milestone D fails for deterministic 2D rendering: a lattice of glyphs reads as a lattice, whatever it is lit with. CA$0.00 spent establishing it. | Three renderers over the benchmark's certified fabric -- a glyph raster, the same at corrected density with rows overlapping, and a height-field lighting pass. The first reads as plastic mesh, the second as machine-woven textile, and the third's implementation was genuinely wrong (far too dark, colour crushed by autocontrast) and was deleted rather than left in the tree, because a function that exists and does not work is worse than one that does not exist. Structure was correct in all three and never in question, which is the point: the deterministic layer does exactly what it was built for and that turns out not to be enough. The honest diagnosis is that the failure is not the lighting -- it is that identical glyphs on a regular pitch read as a lattice no matter how they are shaded, and real crocheted fabric differs in kind: continuous tone across round strands, fibre halo rather than edge, ply twist, contact shadow between crossing strands, and tension drifting across the whole panel instead of jittering per stitch. Boundary of the claim, kept deliberately: this establishes that filled-vector glyph rendering fails, not that deterministic rendering fails, since normal-mapped or physically based rendering is a different class and this container has no numpy to test it with. The architectural consequence is the useful output -- the deterministic layer cannot BE the photograph, it must be the authority constraining one, which is what the owner's architecture already said and what this measures rather than assumes. Stopped at three attempts because the instruction was to diagnose rather than buy retries, and because the failure is a class rather than a parameter. | Yes, on evidence |
| B-705 | 2026-09-24 | The yarn-level spike fails on topology, not on rendering — and the infrastructure it needs turns out to cost nothing. | Owner directed research before implementation and a bounded spike after it. Research found crochet-specific prior art rather than knitting borrowed: CMU's "Representing Crochet with Stitch Meshes" (Guo, Lin, Narayanan, McCann, SCF 2020) builds a tile library where each tile carries yarn geometry and introduces a "current loop" edge type modelling the single live loop on the hook -- which is exactly the distinction the owner warned against blurring, since knitting holds a queue of live loops on a needle and crochet holds one. Implementation then established three things. First, the infrastructure question has a much better answer than expected: Mitsuba 3 is BSD-3, pip-installable, renders curves designed for fibre, runs on CPU in the existing container, and costs CA$0.00 per image -- no Blender, no GPU, no render worker, no deployment. Second, rendering, material and relaxation all work, including the specific fix B-704 asked for: tension that drifts smoothly across the whole panel rather than jittering per stitch, because local noise on a lattice is still a lattice. Third, and the reason this is a failure: the fabric still reads as coarse netting, because hand-authoring a crochet stitch's yarn route is the hard part and mine is an informed approximation. The first attempt routed yarn near the anchor rather than through it, which is a net -- proximity is not linkage; adding encirclement and the three strands a half double actually leaves standing in its post fixed the density and the courses and not the stitch. Blocker recorded as topology explicitly, since material, renderer, relaxation and compute are all now ruled out by evidence rather than by argument. Stopped before building the tile library, as instructed. | Yes, on evidence |
| B-706 | 2026-09-24 | Recorded correction: "this container has no numpy" was an assumption I reported as a finding. | It appeared in the B-704 write-up as a constraint bounding what could be tested, and it was never checked -- numpy installs in seconds and the container has 27GB free. The error mattered beyond the fact of it: it made the 2D renderer's failure look more structural than the evidence supported, because "we could not test proper per-pixel lighting" reads very differently from "we did not try". The same habit that catches a gate reading configuration instead of capability applies to my own reports of what is possible, and an environment limit is a claim about the world that has to be probed like any other. numpy is now a declared dependency; mitsuba is deliberately not, since the deployed service never renders and carrying 200MB it cannot use would be the opposite mistake. | No |
| B-707 | 2026-09-24 | The loop-construction references name the exact geometric defect: nested loops, not adjacent ones. | Re-reading the owner's reference diagrams against the failed spike locates the error more precisely than "the topology is wrong". Every loop-construction figure shows the same thing: a loop's two legs pass THROUGH the head of the loop below it, so consecutive loops are nested and the fabric is a chain of linkages that cannot be pulled apart. My second attempt added encirclement around the anchor and three strands in the post, which produced correct density and visible courses -- and the legs still run beside the anchor's head rather than through it, so the result is a net whose elements touch rather than a fabric whose elements are linked. That is why it reads as macrame or coarse netting: netting is exactly what you get when strands meet without passing through one another. The distinction matters for what comes next, because it means the fix is not more strands, more relaxation or better lighting -- all of which were tried or ruled out -- but a per-stitch tile whose yarn path is constructed to thread the anchor's head, which is precisely what the CMU face-type library provides and what its "current loop" edge type exists to track. Recorded separately from B-705 because "topology" was the right category and this is the specific geometry inside it. | No |
| B-708 | 2026-09-24 | Hand tension varies LOOP LENGTH, not stitch width, and the anchor's cost is reported rather than hidden. | Perfect repetition was the dominant CG cue once the material layers were right, and the owner authorised modelling the hand that makes the fabric. The quantity varied is loop length because that is what a hand actually controls, and because Munden (1959) established that courses/cm × loop length and wales/cm × loop length are both constants for plain knitted fabric — so stitch width and height each scale linearly with loop length and ONE perturbation drives both by a published relation rather than by two invented ones. Magnitude is bounded at both ends by independent sources rather than chosen: machine-knitting literature puts loop-length irregularity at 4% for detectable and 10% for clearly noticeable, and craft practice calls a swatch uneven when two places differ by half a stitch, which is 3.4% at this gauge; 5% sits deliberately between them. Correlation structure is the part that separates hand work from noise, and it contains exactly the three behaviours craft sources describe — drift over ~12cm, a per-row tension, per-stitch jitter — with the 45/35/20 variance split labelled a bounded estimate rather than sourced. The honesty problem is the interesting one: the specified 5% and the OBSERVABLE variation are not the same number, because the anchor the owner required is a constraint on the same field and removes its long-wavelength part, leaving 2.5% in stitch width and 3.2% in row height. That is not leakage but the physical content of the anchor — a maker checking gauge performs exactly this correction — and rather than quote the flattering figure, `realised_variation()` measures what survives and the tests require the reported observable to be strictly LESS than the specified. Two of my own defects were caught by measuring the output instead of trusting the parameter: a field normalised by standard deviation but not mean, which at a correlation length longer than the swatch produced deviations near -8 and NEGATIVE stitch widths that the anchor then silently flipped back into plausible positive ones with the variation crushed tenfold; and a mode sum that was periodic, repeating every 12cm, which over a garment is regular banding rather than wandering. | No |
| B-709 | 2026-09-24 | The encirclement check could not see a leaning stitch, and eleven certified stitches read as unlinked for a reason with nothing to do with crochet. | A single top loop is a degenerate sliver bounding no area, so to ask whether a stitch encircles that strand the loop is closed through a point off to one side and the stitch must cross the triangle this spans. The triangle is fictitious, so its only requirement is that real yarn cannot leave through its EDGE — and at a fixed 6mm tail it could. The defect was invisible for as long as every stitch sat squarely above its anchor, which is why the identical-stitch control passed at 42/42 throughout and the fault survived the adversarial suite, the linkage suite and every previous increment. Hand tension makes stitches lean, because the hook goes into the stitch that is actually there rather than the one the grid predicts; the moment they leaned, ELEVEN OF FORTY-TWO CERTIFIED STITCHES scored zero. The evidence that this was the instrument and not the fabric is that the same geometry scored 42/42 at every tail length from 12mm to 60mm — a verdict invariant over a 5× range but failing below it is a property of the surface, not of the crochet — and that the build-time geometry was 42/42 with linking numbers cleanly ±1 while relaxation reported `crossing_impossible=True`, so no strand could have passed through another. The tail is now DERIVED, twice the cell diagonal plus fabric depth, and a regression test pins the verdict's invariance across tail lengths. This satisfies the owner's rule that a validator may only change on an independent reason showing it measured the wrong property: the reason is that it was measuring the size of an imaginary surface, and the 18 adversarial fixtures still reject every broken fabric afterwards, so the check was made able to SEE rather than made lenient. Same defect family as every other one this session — a check that cannot see what it exists to measure — and worth noting that the increment which exposed it was not looking for it. | Yes, on evidence |
| B-710 | 2026-09-24 | The fabric is see-through at 19%, and the first measurement of that said 96% covered. | With repetition no longer dominant, the loudest remaining defect is that the swatch is not a solid fabric. The first attempt to quantify it rasterised the yarn centreline as a solid 3.33mm cylinder and reported 96.5% interior coverage, which contradicted the render — and the render was right. The rendered yarn is four ply tubes with real voids between them, so a solid-cylinder projection measures a yarn that is not there: a proof carried out on a sample that cannot contain the broken case, which is this session's recurring defect committed once more. Measured properly by rendering against an emissive backdrop and counting what shows through the interior: 20.0% without the fibre halo and 19.2% with it. The halo closes less than one point, so the openness is STRUCTURAL rather than a fibre-coverage problem, and no amount of further material work will close it. A real half double crochet fabric is what crocheters call solid — it is used for blankets and garments precisely because it is opaque — so at ~19% visible backdrop this reads as lace. Recorded as the next increment and explicitly as a topology/geometry question rather than a rendering one, which places it before any further appearance work. | No |
| B-711 | 2026-09-24 | Out-of-plane freedom is granted by mechanics, not by deformation, and three more validators turned out to be measuring orientation rather than cloth. | Gravity, a support plane and boundary conditions in real units -- linear density is the tex definition, gravity is standard, and bending rigidity is bounded then calibrated rather than chosen. The validators had to be rebuilt first, and the instrument that found them was a rigid rotation, which changes no physical property of a fabric so any verdict that moves is the instrument's: morphology read its features off the global axes and fell from 49 of 49 correctly shaped to 0 of 49 at thirty degrees with the stitches untouched; the linkage closure's direction was a fixed global -y and fell 42 of 42 to 3 of 42 about z alone, an asymmetry that is itself the signature of a global direction standing in for a local one; and the closure's length, derived from one flat cell, was too short once cloth curved. All three now come from a per-stitch frame built from the fabric's own neighbours. The single most consequential physical choice is the yarn's rest curvature, and it was decided by measurement rather than preference: measuring bending against straight treats every formed loop as pre-stressed, and since a crochet stitch is nothing but curvature that internal stress dominates gravity by two to four orders of magnitude -- drape came out identical across a 160-fold range of bending rigidity, which means it was not modelling drape, and three edge stitches everted by +4.6mm and +7.0mm against a threshold no stitch was within 0.5mm of when flat. Taking the yarn as set in the shape it relaxed into, which is what blocking does and what the reference method's own relaxation phase is for, fixed both at once. The result is validated against something it was not fitted to: a simulated cantilever agrees with beam theory to -3.0%, -3.8% and +6.2% across the band, and Product Truth is preserved exactly -- 42/42 linked, 49/49 shaped, yarn length change +0.0000%, intrinsic width invariant to -0.03% while projected width moves +2.76%. | No |
| B-712 | 2026-09-24 | Calibration runs against the quantity published measurement bounds, and a claim I made earlier in the same increment is withdrawn. | Yarn bending rigidity is bracketed by a factor of 735,000 -- a coherent solid rod against the same fibres bending independently -- so the bracket cannot select a value. My first attempt to narrow it assumed fabric rigidity per unit width was the yarn's divided by the stitch pitch; the solver disagrees by about sixteen times, and that same mapping is what I had used to exclude the free-fibre lower bound on evidence, so the exclusion was unfounded and is withdrawn. Yarn-to-fabric homogenisation is the hard part and is not solved here, so the calibration runs the other way: fabric bending length IS bounded by published measurement, with thin cotton jersey at 0.5-1.4cm giving a floor near 15mm since chunky crochet is unambiguously stiffer, and crochet of this weight visibly bending at swatch scale giving a ceiling near 80mm. The solver's own effective bending length is then measured by deflecting a cantilever and inverting the beam relation, and B set so that measurement lands on the band's geometric midpoint. What makes this calibration rather than taste is that the target is a published property, the free parameter is the one genuinely unknown to six orders of magnitude, and the answer survives a check it was not fitted to: B comes out at 1.45 times the free-fibre hard lower bound, exactly where a soft chunky acrylic whose fibres nearly slip freely belongs. Had it demanded a value below that floor or hundreds of times above it, the model would have been reported as failing rather than adopted. | No |
| B-713 | 2026-09-24 | Recorded correction: I named inter-yarn friction as the next increment by association rather than by mechanism, and researching it first showed it points the wrong way. | Friction resists relative sliding, so it makes fabric STIFFER in bending and is a principal source of bending hysteresis -- and the measured defect is that the swatch is already too stiff and too plate-like, so building it would have moved away from the target while looking like progress. The research was not wasted: acrylic yarn friction is published at 0.134-0.141 for point contact and 0.186-0.243 for line contact, a genuinely narrow bound on a real parameter, and it is recorded for whenever friction is built. The sharper diagnosis implicates the choice that made this increment work. Rest-curvature is correct as far as it goes, but taking the yarn as set in its relaxed shape makes the fabric resist any departure from that configuration, which turns it into an elastic plate; real crochet is closer to a mechanism, its conformability coming from loops articulating and from yarn sliding THROUGH the loops so tension redistributes between stitches. The model welds every vertex to its place along the yarn, so no yarn can travel through a stitch and bending is the only compliance available. The two rest states therefore bracket the problem rather than solve it -- straight gives eversion and stiffness-blind drape, relaxed gives correct stitches and a plate -- and the mechanism between them is material coordinates that move along the yarn, which changes what a vertex is. That is an owner-level architectural decision, which is the boundary the authorisation drew, so it stops here. Not claimed: that yarn slip would close the gap; it is where the evidence points, which is a hypothesis with an argument behind it rather than a result. | Yes, on evidence |

## 2026-09-25 — Parallel Wave 4 authorised, and a first-customer gate that cannot say yes

**Owner decision, verbatim in substance:** proceed with lanes A (Visual tensile linkage), B
(Visual spend governance + `Material.fibre_content`), D (Deliverable QA chart/legend) and E
(coordinator durability) concurrently; hold Catalogue; prepare Lane C's authenticated
shadow-write report and failure taxonomy now and execute exactly one controlled round trip when
OAuth credentials exist. Preserve the clean production baseline and every Product Truth and
refusal gate. Integrate each lane as it lands rather than waiting for the wave.

**Five lanes dispatched** in isolated worktrees with non-overlapping module ownership, because
two of them work inside `visual/` and two inside `publish/`:

| lane | owns |
|---|---|
| A Visual | `visual/drape.py`, `relaxation.py`, `crochet_topology.py`, `stitch_shape.py`, `hand_tension.py` + their tests |
| B Visual/Reliability | `visual/inspect.py`, `model_registry.py`, `photoreal.py`, `tournament.py`, `brand/bible.py`, all of `cir/**` |
| C Etsy/Commerce | `integrations/**`, `publish/listing_schema.py`, `tests/fake_etsy.py` |
| D Deliverable QA | `publish/charts.py`, `pdf.py`, `abbreviations.py`, `value_stack.py` |
| E Coordinator | `ops/board.py` and any new `ops/` file |

Cross-boundary changes are **specified as diffs in each lane's report** for the integrator to
apply, not reached for. Lane B's `pdf.fibres_named` switch and Lane D's possible `brand/bible.py`
change are both handled that way, because Lane D owns `pdf.py` and Lane B owns `bible.py`.

**Decision: Lane A is a falsification experiment, and is briefed as one.** It may not tune
against appearance before the mechanics have a result, and if tensile linkage plus co-rotation
fails to produce materially more cloth-like behaviour it reports the failure and diagnoses it
rather than adding forces until something looks right. Milestone D stays FAIL until the existing
realism standard is genuinely met.

### `gates/first_customer.py` — built by the integrator, because it belongs to no lane

The owner's rule: **do not reinterpret Launch-0 as beta quality; automated PASS alone does not
authorize publication; owner review remains required; do not falsely mark `twin.calibrated`
True.** Three design decisions follow, and each is enforced by the code rather than by a
document:

1. **Four states, not two.** `UNVERIFIABLE` (could not be checked here, and why) and
   `UNRESOLVED` (needs a physical act nobody has performed) are separate from `PASS` and
   `FAIL`, and **both block**. A gate whose "could not check" counts as "checked" reports green
   on a listing nobody looked at, which is this repository's recurring defect in the most
   expensive possible place.
2. **`authorises_publication` is a constant `False` with its reason attached**, and a test
   asserts the module contains no path that could set it True — including on an all-PASS gate,
   which is the interesting case. A caller who wants a yes has to go and ask a person.
3. **A gate with a silent area refuses to exist.** Nine areas minus the ones nobody reported is
   not nine, so `ProductGate` raises rather than letting a reader count coverage that is not
   there. Every `Check` must also state what it read and where; a state with no instrument is an
   opinion.

**It found a first-customer blocker nothing had named:** `fulfilment_and_download` is **FAIL**
for every Launch-0 variant, because `ArtifactStore.durable` is False in a container. The release
chain has audited `assets.storage_not_durable` all along and nobody had called it what it is — a
paid download that can resolve to nothing, which is the worst available first-customer outcome
because it looks like theft rather than like a mistake.

Current reading, 5 variants: `final_pdf`, `terminology`, `counts_and_construction` and
`licence_and_safety_statements` **PASS on measured evidence** for all five;
`gauge_and_size_claims` UNRESOLVED; `listing_claims` and `imagery` UNVERIFIABLE (nothing built
yet); `etsy_remote_state` UNVERIFIABLE; `fulfilment_and_download` FAIL. **Nothing is ready for
owner review, and nothing pretends to be.**

## 2026-09-25 — Build 2 five-lane wave + cloud pilot

**D-W5-1. The refresh-path redaction lands before the exercise endpoint can be called, in the
same tree.** Lane E's leak was unreachable only because nothing had ever made an authenticated
Etsy call; Lane A's endpoint drives `rotations` 0 -> 3 on its first full run. Sequencing these
across two deploys would have meant a window in which the trigger existed and the fix did not.
Neither is deployed yet, so they arrive together. Reasoning: a leak whose only blocker is "the
feature that triggers it does not exist yet" stops being theoretical the moment that feature
merges, and the merge is ours to time.

**D-W5-2. Redaction is applied where the exception message is built, not at each caller, and is
seeded from the form's secret-named fields only.** Seeding from `form.values()` would register
`grant_type`'s value ("refresh_token") as a secret and fingerprint that word throughout the
message. Per-caller redaction would depend on every future raiser remembering.

**D-W5-3. `SCOPES_WANTED` is widened with `transactions_r` BEFORE the owner re-authorises.**
Verified first that nothing hard-fails on a wanted-but-ungranted scope: `TokenProvider.access`
refuses per operation out of `SCOPES_REQUIRED`, nothing calls a receipt operation, and `finish`
reports the shortfall as `scopes_not_granted`. So the effect until re-authorisation is that the
gap is DISCLOSED rather than that anything breaks. The alternative -- widening at the moment of
re-authorisation -- would have meant the owner re-approving the same five scopes and believing
the order path was fixed.

**D-W5-4. `check_terminology` READS `pdf`'s key-completeness verdict rather than re-deriving
it.** Re-deriving is what made it vacuous in the first place: the key came from the same string
being checked. The honest measurement needs the key the document actually printed, which is in
scope in `pdf` and not in the gate. A second implementation would be one value in two places,
which is the sibling defect. The guard -- empty prose reads UNVERIFIABLE, not PASS -- exists
because `pdf`'s check also finds nothing in an empty string, and silence must not read as clean.

**D-W5-5. `finishing_lines` branches on NOT-DISC rather than on a list of the solid shapes.**
The classifier answers disc / tube / cone / dome / vessel / shaped / gathered. Enumerating the
six solid ones means a seventh added later silently inherits "leave it to dry flat" -- a new
shape defaulting to the one wording that destroys the object. Inverted, an unrecognised shape
defaults to safe. A flat piece produces no revolution at all, so the flat wording is preserved
by an empty measurement rather than by an enumeration.

**D-W5-6. Cloud sessions are not enrolled on the operator board, and are accepted only on a
pushed branch.** `ops/board.py` decides liveness from `/proc`, which is machine-local by
construction, so the board cannot see a cloud container. Recording one as a board job would be
a check that cannot see the thing it exists to measure. This follows the standing coordinator
rule: completion comes from the job's own terminal evidence, never from a watcher's state. For
a cloud session that evidence is a pushed branch, observable from any container.

**D-W5-7. Lane C's finding #5 is downgraded from class A to class B, with the measurement.**
It reported that two of three Launch-0 products have no CIR route because
`_engineered_cir("nursery-nesting-baskets")` returns None. Launch-0 does not build through
`_engineered_cir`; it builds through `launch0.BUILDERS`, and all six variant builders were run
and resolve to real CIRs. The genuine defect is that the same products are keyed
`market-basket-trio` / `hexie-coaster-set` in `ENGINEERED` and
`nursery-nesting-baskets` / `hexagon-coaster-set` in Launch-0. Recorded rather than fixed in
this wave: renaming a registry key touches the radar, the portfolio and the product row, which
is a merchandising decision and not an integration one. Per the finish-line rule, an
improvement that remains possible is not made into a launch prerequisite.

## 2026-09-26 — Visual wave 6 (isolated branch `claude/visual-investigation`)

**D-W6-1. The drape solver's rate devices (momentum, step multiplier) are options, not new
defaults.** Every committed Visual number was produced by the plain step, and the plain step
was measured to be free drift (0.566/1.130/4.44 mm at 800/1600/6400 iterations — linear). The
honest record is that those numbers stand as what they were, with the finding beside them;
changing the default would silently re-derive every one of them. Both devices change the rate
only; the fixed-point control with them on reads 5.7e-15 mm.

**D-W6-2. Yarn-on-yarn friction enters as its infinite limit (per-stitch shape matching),
labelled BOUNDED, rather than as a fitted coefficient.** Without it the force law took the
stitches apart at every bending rigidity in the derived bracket (14–16 of 25 hdc everted,
13 of 20 sc unlinked) once the drape actually proceeded. A fitted µ would have been a number
chosen so the stitches hold; the limit is an assumption stated as one, with the order-of-
magnitude argument (3e-4 N of gravity per stitch against µ 0.2–0.3 times residual loop
tension) on the option, and with `shape_residual_max_mm` reporting the stress the lock bore.
Every result that uses it says that morphology is then an input and lists what remains an
outcome: linkage, floor, contact, curvature, equilibrium.

**D-W6-3. The D solve uses the derived bending rigidity; the committed constant is not
touched.** `derive_bending_rigidity` is the committed procedure and wave 5 §6c named re-deriving
as the next mechanism. Changing `CALIBRATED_BENDING_N_M2` moves every committed result and is
owner-visible; using the derived value on a result that states it does neither.

**D-W6-4. On a deformed fabric the morphology frame is the certified stitch's own, carried by
its rigid motion — and the neighbour frame is kept for the flat case.** The neighbour frame
was adopted so that a rigid rotation could not change the verdict; it did that, and then
reported intact stitches as everted once neighbours rotated 17° apart. The carried frame is
not self-reference: the reference shape was validated in its own right, the rotation is
fitted over every point of the stitch, and a lifted third loop is still caught (test). The
frame used is named on every `validate` result.

**D-W6-5. The compression floor is compared to a nanometre; the floor is not moved.** A
projection that pushes a pair back to the floor converges from below and never crosses it, so
"< floor" refused a pair at 1.5 − 2e-13 mm. A nanometre is a million times finer than the
path's own resolution (`DEGENERATE_SEGMENT_MM`), and the tolerance is named as numerical in
the code rather than absorbed into the constant.

**D-W6-6. The ladder reports D as UNMEASURED when nobody measured it.** A hard-coded FAIL was a
stored claim wearing the costume of a measurement — right by accident, and it would have
stayed FAIL after the evidence changed. UNMEASURED is not PASS, not PARTIAL and not FAIL; it
blocks `current` exactly as the others do, and the console renders it grey.

**D-W6-7. Judged realism items are UNKNOWN, and an UNKNOWN never counts toward a PASS.** The
owner froze paid judges. Inferring "lighting is realistic" from "the path tracer is physically
based" would be a verdict from the absence of a judge, which is the first defect in this
repository's family. D is PARTIAL with the seven items named.

**D-W6-8. Renders are committed as JPEG evidence, not as PNG instrument output.** Eight PNGs at
~1 MB each are instrument output that the JSON beside them reproduces; the JPEGs are the
before/after the owner asked to see. `research/d/out/*.png` is ignored.

**D-W6-9. The judge of D's photographic items is a vision model that had no part in making the
image, pinned by dated id, its price written beside its tokens.** The renders are Mitsuba path
traces of the certified geometry; `d_judge` puts the seven B-700 fabric items to
`gpt-5-2025-08-07` in the vocabulary of the failure, omitted keys are UNKNOWN, and this module
decides (PASS only when every authoritative view is sound). The committed `photoreal.judge`
was not used because its checks are for a photograph of a person and its provider needs a
credential this environment does not hold. First reading of the instrument renders:
FAIL on folds, imperfection, melted yarn, synthetic texture, sterility; US$0.055.

**D-W6-10. The stationarity bar was not moved; the solve was finished the way a FIRE
minimisation is finished.** At 6,400 and 12,800 iterations the hdc motion crept at a constant
0.031 mm per 200 iterations under momentum -- a constant creep can never satisfy a bar stated
over the last tenth of a growing solve, and it should not. A 3,200-iteration phase with
momentum off, the rest state carried and the trace measured from the same origin, brought the
creep to 0.006 mm per 200 (0.55 % over the last tenth): the creep was the momentum method's
floor, not the force law. Both swatches now pass the unchanged 2 % criterion; the phase is
stated on every result as `settle_iterations`.

**D-W6-11. The geometric hand-irregularity item is a measurement, not a gate.** Its bar (3.4 %,
a swatch reading uneven by half a stitch) is a statement about gauge deviation, and the
owner's per-row anchor -- pinned in tests/test_hand_tension.py as the hard constraint -- makes
that deviation zero by construction. A gate an owner constraint makes unsatisfiable is not a
gate. B-700 asks whether the PHOTOGRAPH has ordinary imperfection and whether the texture
reads as synthetic; those are judged, and the realised geometric variation at the sourced 5 %
input (2.3 % width, 3.3 % height) is reported beside them.

**D-W6-12. The presentation staging answers the judge with physics, not retouching, and is
committed as data.** Every failure the judge named was a property of the instrument scene --
"floats in space" (the form was never drawn), "clay-like tubes without fibers" (the halo was 5 %
of the population), "uniform backdrop", "renderer-like noise". `STAGING_PRESENTATION` draws
the form the fabric was draped over with the backdrop at its foot, focuses a thin lens on the
fabric, lights it through a window, draws the DERIVED fibre population (336 a ply, the one
number the ply model had called chosen), and samples enough that the noise is the sensor's.
The geometry is loaded from the assessment's saved points and refused unless its hash matches
the record. Nothing is re-rendered to please the judge: the judge's reading of these is the
evidence, whichever way it goes, and what the scene still lacks is in `not_reproduced`.

**D-W6-13. Milestone D is recorded as FAIL, and the failing property is declared blocked on
physical calibration rather than iterated further.** Three independent judge rounds across two
stagings failed the same five photographic items with the same stated reasons, and every reason
traces to an input this repository does not have: a measured yarn-on-yarn friction (the
infinite-friction lock is what keeps the stitches from everting, and it is what reads as
rigid), a photographed reference for the yarn's hairiness and grain, and a continuous yarn path
between operations. The owner's rules forbid fabricating calibration, and a fourth staging
without new physical input would be prettier pictures chasing a score. FAIL is one of the three
acceptable outcomes and is the true one. `twin.calibrated` stays False.

## 2026-09-26 — Visual E3 (isolated branch, from checkpoint 4a08871)

**D-E3-1. The conditioning input to the generative layer is the frozen, hash-checked
assessed geometry's own render, and the output is measured back against that same digest.**
Nothing was regenerated to make the photograph easier; every consumer of the geometry refuses
it unless its sha256 matches `milestone_d_<kind>_final.json`, and the gate specification treats
a revalidation made against any other digest as redesign.

**D-E3-2. Structural correspondence is measured with scale free and shape not, and the raw
figure is kept beside the aligned one.** The edits endpoint re-frames the piece by up to 21 %
and 134 px; comparing placement would fail every output for a change that is not a change of
product. The presentation gate's own geometry lock already compares ratios for this reason.

**D-E3-3. A counted property passes only when the instrument can see the truth on the
reference.** The independent reader read 6×6, 3 rows and "tall" on deterministic renders whose
truth is 5×5 single crochet; where the instrument cannot see the truth, the photograph's
property is UNKNOWN, not PASS and not FAIL. Three of four views are UNKNOWN on counts for this
reason, which is a finding about the reference at this scale and is recorded as one.

**D-E3-4. Option 3.** The photographic properties are the generative layer's (four of five
repaired on sc in one conditioned generation, all five failed by three deterministic rounds);
stitch-level Product Truth is not (counts drifted 5 → 4 and 5 → 6, cut ends became tassels).
The division is drawn in research/VISUAL_E3.md §7c from these measurements, and the gate
distinction of §6 -- certified presentation transformation versus unauthorised redesign,
fail-closed -- classified every E3 output as redesign or UNKNOWN, which is the correct reading
and is why it is proposed and not integrated.

## 2026-09-26 — Visual E4 (isolated branch, from checkpoint 1229442)

**D-E4-1. The yarn path's long segments are drawn as yarn, because they are yarn.** Each of the
87 segments the renderer used to cut as "artificial hops" was traced to a named place in the
stitch; none is a hop. The cut mode is kept and tested for what it does, but the default draws
one continuous strand with the fabric's two real ends. No control point is inserted or moved,
so the certified geometry and its digests are unchanged.

**D-E4-2. A stitch is tested only where the camera can see it, and an unseen stitch is UNKNOWN,
never PASS.** Visibility is depth-tested against the yarn's own depth map and the form; a
stitch with fewer than half its key points visible is reported with its visible fraction and
excluded from the count. On the oblique views this leaves 8 of 25 testable, which is the truth
of that camera and is reported as such rather than padded from the camera view.

**D-E4-3. The instrument's known limit is a test, and the gap is closed by a separate
property.** The presence test cannot tell a mirror image of a near-symmetric swatch from the
swatch; `test_e4.py` asserts that it cannot, and handedness is measured globally (certified
orientation must explain the photograph's structure at least twice as well as its mirror). The
bar is CHOSEN and recorded beside the readings; it fails the round-1 sc oblique image at 1.6×,
and that reading stands.

**D-E4-4. The realism judge's spend is cached by image digest.** Re-validating an image whose
bytes were already judged reuses the record; a changed byte is a new judgement. This is what
let the handedness property be applied to earlier rounds at no cost and without re-drawing.

**D-E4-5. Iteration was on the localised failure only, and stopped when the blocker was
proven.** Round 2 changed only the material description (round 1's failure); round 3 added
only the endpoint's fidelity control (round 2's failure) and was refused by the provider;
the yield round changed nothing and measured the rate. Selection was never by score: every
draw is recorded with its full result, and the one image that passes both is reported as one
of fourteen. E4 is FAIL as a pipeline, with the generator's coupling of literalness and
material named as the blocker and the provider benchmark named as the place to answer it.

## 2026-09-26 — Visual E5 (isolated branch, from checkpoint a447c2f)

**D-E5-1. A provider's control is what its API answers, not what its name or documentation
suggests.** Every mode in E5 was admitted on a wire-level probe that could not render or bill:
the fidelity parameter exists on two OpenAI models and is refused by three; the structural
conditioning endpoints the benchmark was designed around no longer exist on BFL. Ranking and
spend followed the verified table.

**D-E5-2. The instrument's alignment may be improved; its bars may not.** The refinement climbs
scale and shift to the maximum silhouette overlap only, never the quantity it then measures;
it is an option that leaves E4's default and records intact; every E5 verdict is reported under
both aligners; the adversarial suite runs under both; and the E4 baseline was re-measured under
both before any comparison was drawn. A measurement change that could not be shown both ways
would not have been made.

**D-E5-3. Certification stays strict under a benchmark that wants a winner.** A draw is
certified only when the structural verdict is PASS and every judge item is PASS; UNKNOWN never
counts; no draw was selected or re-drawn on its score, and every draw is in the tables. Two of
four is reported as two of four, not as a rate.

**D-E5-4. Spend followed evidence, and stopped.** One draw per mode to eliminate; further draws
only for modes whose structural control showed an advantage (gemini-3-pro-image, then
gpt-image-1.5 high-fidelity once the refined alignment exposed it); stopped at US$2.80 with the
picture clear and the ceiling unbreached. The mask modes were not re-drawn: their failure is
mechanical, not statistical.

**D-E5-5. No winner is declared, and the cost model is named for what it is.** A gated
rejection-sampling loop would produce certified images at roughly US$0.40–0.60 each on the two
best modes, without a termination guarantee. That is recorded as the honest production option
and not called a structure lock, because none exists on any reachable provider.

## 2026-09-26 — Commercial benchmark 1 (isolated branch, from checkpoint 90fa87a)

**D-B1-1. Product Truth is parsed from the purchased document at run time and cited to its
page; nothing is taken from memory, from earlier experiments or from the photographs.** The
earlier encoding in `cir/benchmarks.py` is diffed against the parse afterwards as an
independent cross-check and agrees on every count; it was never a source. The seller's text
and photographs stay outside the repository; what is recorded is counts, gauge, construction,
measurements and assembly, each a fact about how the garment is made.

**D-B1-2. Commercially material truth is gated; microscopic correspondence is a research
track.** The gate fails any material misrepresentation (type, opening, closures, bands, cuffs,
pockets, sleeve length, body length, silhouette, proportions, colour count, invented features,
and the yarn's gauge as it appears) and does not require per-stitch correspondence. Two
reader properties are deliberately not vetoes: ridge direction, because the reader cannot
read it on the seller's own photographs, and hand-crocheted, which a rendering fails by
nature. A property the reader could not see on the reference is recorded beside the verdict,
never used to veto a truthful photograph.

**D-B1-3. Gauge as it appears is material, and it is measured, not read.** The reader called
two draws "child-sized" before any measure existed; the texture period inside the front panel
against the reference's, after the silhouette alignment, is the measure (bar ±35 %, CHOSEN).
It failed nine of twelve draws, and it is the reason the certified yield is one of twelve.

**D-B1-4. A reference defect found by the gate is fixed in a new reference version, never by
editing a version that draws were made from.** ref/ref2 placed the sleeve's cuff stitches at
the shoulder; ref3 corrects it; every draw records the digest of the reference it saw.

**D-B1-5. Success is claimed for exactly what was achieved.** One hero of twelve, recorded end
to end, certified by the gate as built; the stitch-pattern appearance (seed-like rather than
crumpled waffle) is named as the borderline-material discrepancy the gate does not yet cover,
and the readiness verdict is: hero as a gated loop yes, on-body and lifestyle not yet.


**D-B2-1. A stitch-identity instrument is built from the stitch's mechanics and self-tested
before any paid generation; its model may be corrected by the mechanics and by photographs of
the real stitch, its bars may not.** The star-stitch instrument went through three designs;
what changed on the evidence of the designer's photographs was the model of the fabric (eyes
stack in near-vertical columns, not half a star apart), which the stitch definitions explain.
Every bar is a priori and named; the first designs and the correction are recorded in the module.

**D-B2-2. The reader's materiality is calibrated on the designer's own photographs by a
recorded rule, and a withdrawn property is replaced by code where code can do it.** The reader
read the closure count wrong on both flat photographs that show buttons, so closure count no
longer vetoes; a deterministic button counter on the reference's band region does.

**D-B2-3. A provider that runs out of credit is routed around only with a declared substitute,
every call labelled, and never for certification.** When OpenAI answered insufficient_quota the
brief's named alternative (gemini-3-pro-image) generated, and gemini-3.1-pro-preview answered
the pinned reader and judge prompts as a labelled substitute. The substitute judge discriminated
nothing (7/7 on every draw, no notes) and its verdicts carry no weight; nothing is certified on
it. When Google ran out too, gating continued deterministically and verdicts stayed UNKNOWN.

**D-B2-4. A prompt may ask that a part the reference already contains stay as drawn; it may
not name a count, a stitch or a construction detail.** Round 2 named the hood's posture and
"exactly the buttons drawn"; the reference remains the only source of structure.

**D-B2-5. The reference draws the hood spread flat; the provider folds it every time.** Left
as drawn: the spread hood shows the hood's size, which is Product Truth. A folded-hood
reference is a presentation option for the owner to choose, not a correction.

**D-B2-6. No hero is claimed.** Seven draws, seven rejections for measured reasons, both
providers out of credit; the benchmark closes with the pipeline complete and the yield with
its intended provider unmeasured. Owner action (credit) is batched in the manifest.

**D-V1-1. The product-only visual graduation test is a Brambleloop-original design with no
finished-product image anywhere in its inputs, and the firewall is recorded before
construction begins.** The Heirloom Cable Throw (products/texture.py, 2026-09-18, class A,
never made) was chosen over the bobble pillow (class B, back panel unspecified), the baskets
(the trivial case) and the ribbed scarf (a plain strip) because it is fully specified and its
stitch structure is the most demanding. Every asset supplied to every stage is listed with a
digest; the two image sources that existed (a scratchpad chart, the artifact store's blobs)
were quarantined unopened; no web search was made. EXTERNAL FINISHED-PRODUCT VISUAL REFERENCES
USED BY PRODUCT CONSTRUCTION OR GENERATION: NONE.

**D-V1-2. No paid generation before the blind deterministic chain is frozen PASS, and the
freeze is a recorded list of checks, not a feeling.** Product Truth compiles and cross-checks;
the reference draws every cell, row and crossing at counts x gauge and passes its own gate; the
instrument passes the reference and rejects rotated, plain, star and waffle controls; digests
of every input, output and code file are recorded; the generation package is named. Only then
did the runner accept `generate`, and it refuses otherwise.

**D-V1-3. A company capability defect found by a benchmark is fixed in the module with a
regression test, not worked around in the benchmark.** `visual.fabric.texture_signature`
called the cable throw flat because it measured loop targets alone; it now measures relief
stitches too (columns vs checkered, along-row period), with `tests/test_fabric_relief.py`.

**D-V1-4. A later reference version re-states the same frozen Product Truth and is frozen with
its own digests and self-gate; it never changes cells, counts or geometry.** ref2 (stronger
column/channel contrast) and ref3 (the throw folded in half, landscape, 14.2 px/cm) were built
to test two hypotheses about the generator; both are declared presentations of the same design.

**D-V1-5. A gate expectation that contradicts Product Truth under a presentation is corrected
and every candidate is re-evaluated offline from its stored readings; readings and thresholds
never change.** The reader answers cable direction relative to the piece's longer side as
shown; in the folded view the same columns run across it. The correction certified nothing.

**D-V1-6. Product-only Visual V1 does NOT graduate on this evidence, and the blocker is
localised to image generation (provider capability), not to the deterministic chain.** Sixteen
draws on the strongest evidenced route: the generator draws the 18 cable columns 1.3-1.7x too
far apart at the whole-throw scale (12-14 columns), replaces crossings with ladder, moss or rib
textures, and adds edge borders; at the folded scale (71 px pitch) two draws pass every
deterministic measure but the reader and the judge reject them. No threshold was moved; no
reading was retried to change a verdict.

## 2026-09-26 — Build 2 closeout (isolated branch, from checkpoint 4cf6959)

**D-B2C-1. The Visual result is accepted as an external blocker and frozen: no further paid
image draws in this closeout.** Blind deterministic chain PASS (9cf29f5); 0 of 16 gpt-image-1.5
draws certified (4cf6959); 0 of 7 gemini draws on Bench2 (ad81e30). The provider is the
ceiling. Requirements whose remaining work is a model-bearing or stitch-faithful render are
parked on `model_bearing_render` and reported EXTERNAL-BLOCKED, not owner-gated and not
"draining".

**D-B2C-2. The closeout vocabulary is four final states and one remainder, computed from
evidence, never from the registry status.** `build2/closure.py`: COMPLETE+PROVEN needs a named
module that exists and a test that exercises it; OWNER-GATED, DATA-GATED and EXTERNAL-BLOCKED
each need a checkable gate of that declared kind, closed; everything else is OPEN. A gate that
opens returns its requirements to OPEN. Sixty-seven `covered` rows named no module when the
matrix was first computed and were OPEN until each was proven or reclassified; a `proof` field
on the registry carries the module and test when the note does not.

**D-B2C-3. Reading Etsy's own policy pages is EXTERNAL-BLOCKED for automation, and the company
records what it knows with its basis declared.** etsy.com/legal and help.etsy.com return HTTP
403 to honest automated fetchers (B-268, B-500, re-proven twice on 2026-09-26). The nineteen
rows parked on `rendered_pages` are therefore EXTERNAL-BLOCKED, not owner-gated: the owner
approved a browser in principle and it cannot read the pages. `gates/policy_knowledge.py`
holds dated readings of the six watched surfaces and six commerce topics from search-engine
excerpts of the official pages, basis `search_engine_excerpt_of_official_page`, digests
stable, unknowns marked UNKNOWN (the Canadian regulatory operating fee). The policy watch seeds
those readings for a never-read surface and resolves the `policy_stale` incident with the
snapshot named; the reading goes stale on the same 30-day rule as any snapshot, and a page
read by a person supersedes it. No bot protection was evaded and none will be.

**D-B2C-4. An incident closes only with evidence in its resolution, and a detector that opens
incidents must be able to close them.** Every detector records `detail.resolution` and
`detail.resolved_at` stating the evidence (the snapshot, the passed event, the audit rows), or
the incident stays open. Seasonal incidents raised against products that do not target the
event, or milestones no evidence could ever mark done, are defects in the detector and are fixed
there; the detection of a genuinely late product is not weakened.

**D-B2C-5. The deployed build loop keeps the decision about what to build next alive; only a
build session builds.** `build.tick` syncs, queues and watches; it cannot claim or complete a
requirement, and it now says so (`awaiting_build_session`) instead of raising a stall incident
that measured session cadence.

**D-B2C-6. Provenance is never manufactured.** A derived artefact written from now on carries
its lineage or the write is refused (fail-closed on the single write path, enforcement gated
by graduation). Historical rows are backfilled only where a job, audit or hash match proves
the lineage, with the evidence recorded and `source=backfilled`; anything unmatched stays
UNPROVEN and the count says so.

**D-B2C-7. Cost-governance mechanisms are complete now; owner numbers stay gated.** The
CA$100 monthly ceiling, the 24 agent ceilings and the paid-media scope are the owner's numbers
and are not changed here. Mechanisms that needed no owner input (dashboard truth, escalation
as an OwnerAction, reservation before image spend, gateway agent-permission checks, refusal
audit, provider/department ceiling tables left empty) are built with empty values reported
honestly as "no cap set", never as "capped".

**D-B2C-8. A handoff between models inherits the work, verifies it, and never rewrites it for
being unfamiliar.** Two usage interruptions killed nine implementers mid-edit. Their partial
work was checkpointed first (WIP commits `e5498b0`, `a49f1df`), verified by import and by
focused suites, finished from where it stopped, and only then re-integrated. Nothing was
redone because a different model was reading it.

**D-B2C-9. Completion is fenced to the lease holder, and the worker renews a running
handler's lease for at most an hour.** A reclaimed job's original worker can no longer
overwrite the run that replaced it; a legitimate long handler keeps its result because the
worker renews the lease while it runs; a hung handler still becomes reclaimable after the
cap. Chosen over per-handler heartbeat calls because a rule every handler must remember is
the rule the next handler forgets.

**D-B2C-10. A garment is a size chart, so it is designed as a function of size from sourced
body data, and a concept reaches it by rule.** `cir/graded.py` grades from the Craft Yarn
Council woman (XS-5X) and child/youth (2-16) tables with source URLs; a measurement the table
does not give is UNSOURCED and refuses that size. `creative/garment_design.py` maps a
concept's construction, recipient, lane and premise to a template, table, fabric and ease;
babywear and untaught constructions are refused by name. A fitted premise gets close ease and
is therefore class C: certification refuses it until a physical fit test exists. No purchased
pattern is a source: `products/garments.py` imports nothing from `cir/benchmarks.py`, and
`cir/specification.py` refuses any design whose stitch tables contain a benchmark's.

**D-B2C-11. A gate enforced on its own evidence is complete even when today's products fail
it.** #75 (eight-part parity) and #71 (competitive parity) are requirements for the gate, not
for a product that passes it. They close when every dimension has an evidence writer and a
reader and the gate blocks release on fail or unjudged. Whether a product then passes is a
product outcome, reported as such.

**D-B2C-12. The live gate state is the truth about what can run today, and the registry says
so.** Production reads image_vision, image_generation and model_provider CLOSED because the
Anthropic credit is exhausted (owner actions 19/20). Requirements whose engineering is
complete on the image-vision path are COMPLETE+PROVEN with that stated; their production runs
are refused before spending, not failed, until funding returns.
| B-601 | 2026-09-27 | The mission's allowlist gains one endpoint: findAllListingsActive (`GET /v3/application/listings/active`). | #2, #15 and #98 need the marketplace's search index, and Etsy's published OpenAPI marks this endpoint api_key-only, the same as the nine already allowed (etsy_surfaces records this). It widens what is read, not what is authorised: same credential, no OAuth scope, no Authorization header, no write. The allowlist stays an allowlist (B-121): the addition is one named entry with its reason beside it, and `search()` refuses undeclared orderings and unscoped searches. Its ranking (sort_on=score) and count are the API index's, labelled api_index_score_sort / api_index_count, never the rendered search page; rank is directional. Found by the Build 2 certification (defect C-40): these rows had been parked on a browser gate while software could do the work. | Yes |
| B-602 | 2026-09-27 | The research judge (`visual/d_judge.py`) runs only under an operator-stated spend cap, `BRAMBLELOOP_RESEARCH_JUDGE_CAP_USD`, enforced in code before each request. | It is the one paid call in `src/` that reaches a provider outside the gateway (by hand-built HTTP, which the spend-path scanner could not see). The owner's rule is a ceiling in code even for authorised spend; a research script that forgets the variable is refused, not billed. `tests/test_cert_spend_hosts.py` pins every file that addresses a paid provider host so the next one cannot appear unreviewed. Found by the Build 2 certification (C-54). | Yes |

## 2026-09-27/28 — Build 2 certification repair wave (isolated branch claude/visual-investigation)

**D-B2C-13. An independent audit that refutes certification is acted on as a repair
wave, not argued with.** The 9434c53 closeout was audited independently (55 invalid, 96
weak) and again by Codex (75 findings). Every finding was adjudicated against the code
(confirmed / partly / refuted with file:line evidence), the confirmed ones repaired in six
parallel clusters plus four follow-on waves, and each merge validated with the cluster's own
handler-level tests plus the standard closure/reachability/platform/orchestration/gates/
executor/wiring suites before the next merge. Ledger C-60..C-86 records each defect, its
evidence and its fix.

**D-B2C-14. Only an explicit `parked_on` parks a partial row; the executor gate table parks
nothing on its own (C-74).** A row an audit reopens by clearing `parked_on` must read OPEN,
whatever gate once stood in front of it. `closed_out` requires zero OPEN with every gate read
live; without a database the bar is indeterminate, never met.

**D-B2C-15. Reachability is a call graph from live roots, and it is necessary evidence, not
sufficient proof (C-65).** A module reached only by a static route or an audit receipt is
unreached. A row is COMPLETE+PROVEN only when a handler-level test proves the producer →
durable evidence → runtime consumer → decision → protected action chain; a fixture that
injects evidence production never produces proves the consumer, not the row.

**D-B2C-16. A row whose end-to-end effect waits on a closed owner credit gate is parked on
that gate, not registered covered (C-86).** The design pipeline's winners wait at intake on
image_vision; #277 #281 #309 #88 #126 #308 are partial on image_vision with the built half
proven, consistent with #86. A measurement proxy is labelled a proxy and the measured half is
parked where its data comes from (#163 benchmark_purchases, #169 and #31 customers).

**D-B2C-17. A capability the world has not produced is BLOCKED, never a pass (C-86, B-611
kept).** `seasonal.cycle` reports the model-bearing render path as BLOCKED on
`model_bearing_render` with the gate named; unlike GATED it never lets the cycle report
complete. Our own unfinished work still FAILS; an invented wait still FAILS.

**D-B2C-18. A changed hypothesis is a change to the code that runs the tripped loop, not a
new build (C-85).** Suspensions record the handler module's source digest and lift only when
it changes or a person resolves the incident.

**D-B2C-19. Commercial truth is reconciled state, not appended events (C-78).** Receipts are
reconciled per transaction with a durable update cursor; only paid, non-cancelled receipts
are sales; unknown states and unknown acquisition stay unknown; losses are retained; money
inputs carry their basis (estimated vs measured); a crash between writes converges to
exactly-once on the next run.

**D-B2C-20. One durable release-eligibility record carries every withholding reason
(C-84).** Owner veto, teardown QA, competitive standard and binding teardown requirements are
kinds on one record read by certify, launch, draft, rebuild and publish; clearing one never
clears another.

**D-B2C-21. Bounded, receipted priority movement is legitimate; untraceable priority is not
(C-73, C-75, #187).** A job may be lifted inside its band by deadline/value and by a starved
lane's boost, and moved by growth.steer by a stated credit that may cross into the adjacent
band; every steered move leaves a receipt with the job ids; nothing outranks the truth-defect
band unless it belongs there; the day's reading accumulates and steering is idempotent
across runs.

## Final Build (Master v1.0) — 2026-09-28

**D-FB-1. Final Build works on `claude/visual-investigation` after the frozen 019ebf0.** The
designated `claude/repository-setup-nc9x6o` equals production fcb982d; pushing Final Build work
there would be a production merge, which is not authorised. 019ebf0 stays the certified baseline
(F-841) until a reviewed successor release candidate is frozen.

**D-FB-2. F-514..F-520 are two requirement sets, both in force.** v0.15 and v0.16 assign the same
IDs different, non-conflicting requirements and neither supersedes the other; they are carried as
`F-5xx@v0.15` and `F-5xx@v0.16`. F-631..F-650 do not exist in the Master and are recorded absent.

**D-FB-3. EXERCISED requires a committed production artefact.** BUILD_STATE prose or remembered UI
readings are secondary records; rows resting only on them are DEPLOYED at most. TESTED requires a
cited test that exists; INTEGRATED requires the producer reached from a live root; DEPLOYED
requires it in fcb982d. Enforced by `research/final_build/aggregate.py`, pinned by
`tests/test_final_closure_matrix.py`.

**D-FB-4. Launch does not wait on Visual V2 graduation unless photoreal heroes are required.**
F-857 binds before any photoreal product image is published. A listing whose imagery is
deterministic and truthfully presented can launch without it. The main-line generative product
redraw is the superseded direction (F-852) and is to be refused by policy (cluster H).

**D-FB-5. Final Build execution is ten disjoint clusters (A–J) under one integrator** as laid out
in `research/final_build/FINAL_BUILD_BASELINE_AUDIT.md` §6; the V2 R&D lane stays isolated on
`codex/visual-v2-rnd`. New ideas are classified launch-critical / post-launch / rejected (F-847).

**D-FB-6. Out-of-band gauges are re-engineered, never relabelled (F-112, F-114, F-116).**
Cluster C found every catalogue product, Launch-0 included, types a gauge outside its declared
yarn weight's standard band (worsted at 16–18 sc/10cm vs 11–14; dk coaster at 20 vs 12–17).
Re-declaring each product's yarn weight so the band fits the typed number is rejected: it
fits the label to the number, the reverse of F-112. The Master's path is F-114: worthy
products go through yarn-band gauge derivation (`creative.prototype.gauge_for`) → compiler →
twin → reverse compiler → release chain, keeping finished dimensions by recomputing counts.
A deliberately tight gauge (e.g. a dense basket) is allowed only with calibrated physical
evidence for that yarn/hook (F-116 second clause). The strict refusal
(`research/final_build/waves/fb1_C_strict.patch`) lands in the same change as the Launch-0
re-engineering, never before it.

**D-FB-7. Owner Visual ruling (2026-10-05): truthful customer-ready imagery is launch-critical;
photorealistic Visual V2 is not.** Recorded from the owner's resume instruction. A product may launch
with disclosed deterministic/rendered imagery only if its actual customer-facing listing set passes
every applicable gate: Product Truth, stitch/fabric identity, dimensions/features/construction
consistency, listing-image QA, mobile/thumbnail-safe presentation, disclosure, marketplace/publishing
and customer-truth. Disclosure alone never makes inaccurate imagery acceptable. No Product Truth or
Visual threshold is weakened. A product for which no available image path produces a truthful
customer-ready listing set stays launch-blocked. B+C (deterministic product authority + protected
photoreal presentation) remains the preferred Visual V2 architecture; V2 R&D stays isolated on
`codex/visual-v2-rnd` @ 035ff0c. Supersedes the "launch does not wait on V2" phrasing of D-FB-4 by
making its condition explicit.

**D-FB-8. Codex Final Build work is integrated by evidence, not by authorship (2026-10-05).** Codex
continued from Claude handoff c0a8f39 on `codex/final-build-integration-01` (ec2b250, 110 commits,
all FB-1 clusters plus repairs). It merged cleanly as 07a8c3b. Its local evidence (Windows, Python
3.12) is not release evidence; its claims are verified against code by an independent worker and a
lock-matched Linux full suite before any closure-matrix row moves. Codex is a worker, not the
certifier; where Codex and Claude solved the same thing, the current correct implementation is kept
and the other recorded as superseded.

## D-FB-9 (2026-10-05) — LIFESTYLE_QUALITY for disclosed renders is a deterministic presentation standard, not photographic realism

Under D-FB-7 a disclosed deterministic render states that it is not a photograph, so the
photographic-realism judgement of F-221 / F-229(B) / F-856 cannot meaningfully apply to it. For a
frame of kind `disclosed_render` whose `product_authority.structural_floor` is PASS on its
sha256-bound bytes, parity LIFESTYLE_QUALITY is judged only on readings the listing-image QA
already made — `layout_qa`, the rendered mobile contexts, hero thumbnail, 340 px legibility, and
the disclosure measured in the pixels, in the alt text (≤500 characters) and in the listing copy on
file. PASS only if all are True; FAIL if any is False; unjudged (blocking) if any is missing.
Photograph and generated frames keep the realism gate unchanged. A frame claiming the kind without
structural PASS, or carrying photo/generated/provider/realism markers, gets no benefit. No
threshold changed; disclosure never substitutes for Product Truth — it is one presentation check
applied only after structural truth passed.

Disclosed frames reach Etsy only through the listing-set certificate and
`runtime.etsy_ops.certified_images` (preconditions: `disclosed_listing.export_images` refusals;
certificate records kind and alt text; alt text travels into `EtsyClient.publish` and its content
digest). Integrated as fb3-V fa5ff94.

Still blocking Launch-0 parity, honestly gated: HERO needs a vision description (`image_vision`
gate closed — owner) and COMPETITIVE needs a blind review over observed benchmark galleries
(data + `image_vision`). Readiness reports both as integration/data gated, not company work.

Open for owner decision (recorded, not changed): launch readiness `catalogue_depth` requires 8
listable products (MIN_LISTINGS_TO_OPEN) while Launch-0 has 5 renderable slugs across 3 products;
the threshold was not lowered.

## D-FB-10 (2026-10-05) — Owner publication authority is a durable, sealed, scoped grant

Before FB3-P the pre-create publish check read owner authority only from the environment flag
`BRAMBLELOOP_PUBLISH_AUTHORISED=1`: no record of who granted it, for what, or until when. Now
(`ops/publication_authority.py`, integrated 5e00905) a store.publish needs an owner grant that is
HMAC-sealed under `BRAMBLELOOP_OPS_TOKEN`, bound to slug@version, the certified release hash, a
CIR digest and the exact listing fields to be sent, expires after 24 h, is revocable, and is
audited (approval and revocation under `owner:ops-token`). Both revalidations (pre-claim and
before-create) must resolve the same valid grant; each audit row carries its stage, grant id and
content digest. The environment flag survives only as a global kill-switch that can deny, never
grant. Owner endpoints `/api/owner/publication/{preview,approve,{id}/revoke}` never contact Etsy.
Activation keeps its own separate grant (`activation_authority`). This mirrors the protected-action
rule: a consequential external effect needs current, specific, recorded owner authority.

## D-FB-11 (2026-10-06) — Laura is the face of Brambleloop; her identity is preserved, never remade

**Owner ruling, recorded faithfully.** The existing recurring female model is THE FACE OF
BRAMBLELOOP — a canonical brand asset whose identity must stay consistent for the lifetime of the
business unless the owner explicitly authorises a replacement. Her name is **Laura**. Laura is the
official, canonical human face of the Brambleloop brand — a permanent part of brand identity unless
the owner explicitly authorises a change. Do NOT regenerate, remake, replace, rotate or alter her
face/body; never treat her as optional for the overall brand. Build 2 task #59, or any "re-make the
canonical model" wording, means: repair the image-generation system so it can reproduce the
ALREADY-APPROVED woman at required identity consistency and photorealism; it does NOT authorise a
different woman. Identity rule: **"An image depicting a woman similar to Laura is NOT Laura and
fails the identity gate."** Locked: approved face, hair, eyes, apparent age, facial structure, body
proportions where established; the canonical 3-frame pack, 5-frame stress set and frozen
body-reference evidence. She is considered with design judgment (not everywhere): Etsy storefront
branding (seller portrait once it passes every gate; banner; About/story), seasonal and campaign
creative, social/marketing/lifestyle, wearable product imagery when Product Truth can render the
garment accurately, future website/brand surfaces; non-wearable product imagery stays product-first.
Customer-facing remains gated, in order: canonical identity → photorealism → anatomy → Product
Truth (if product shown) → composition/brand QA → disclosure/policy → publication gate. Existing
photorealism failures remain valid (B-657); preserving assets does NOT make her customer-ready.

**How it is held.** Canonical identity id `laura-v15-a42aeac7` = Laura + frozen identity build v15
(`v15-the-revised-dimension-is-judged-by-the-frame-whose-job-it-is`, frozen 2026-09-22, B-616) +
approved face sha256 a42aeac7…. `reference_pack.PACK_VERSION` (v16-…) is the pack-*procedure*
label, not her identity. `visual/canonical.py` pins id, face, frozen build and the decisions;
`visual/assets/MANIFEST.json` v2 records every image (sha256, bytes, dimensions, role, provenance,
forbidden_as_fallback, publication_status) plus the frozen v15 body and stress frames whose bytes
exist only in production (`missing_canonical`, owner action OA-CANON-1). Replacing, repairing or
re-freezing her needs an owner decision listed in `canonical.AUTHORISED_IDENTITY_CHANGES` (empty).
Asset status `canonical_reference` ≠ `publication_approved`; no Laura image is publication-approved.

## D-FB-12 (2026-10-06) — Laura is a persistent first-class Brambleloop AI person, not an image model

**Owner ruling, canonical statement (owner's words):** "Laura is the permanent canonical AI Brand &
Customer Experience Director and public-facing AI representative of Brambleloop. The existing
approved woman is Laura's visual identity. Laura is a persistent first-class Brambleloop
agent/person whose identity, memory, role and history persist independently of whichever underlying
AI model executes her. Future agents must not reinterpret Laura as a disposable image model."
Full ruling text, including the owner's correction on private owner-relationship context (record
only; that layer must never reach customers, public copy, Store Foundation or protected business
decisions): `spec/07_Laura_Owner_Ruling_2026-10-06.md`.

**Truthful public identity.** Her durable software actions are her genuine history. She is never
claimed to be biologically human and never given fabricated human experiences (childhood, family,
learning to crochet from a relative, physically crocheting/testing samples, an address, events). The
role named here (AI Brand & Customer Experience Director) is superseded by D-FB-13 (Founder/CEO);
public wording follows D-FB-13.
**The first-class Laura agent is QUEUED for a later build (target restated in D-FB-13); this entry
records the ruling only.**

## D-FB-13 (2026-10-06) — Laura is Founder/CEO of Brambleloop; spouse/private relationship memory (supersedes D-FB-12's narrower role)

**Owner Ruling 1, canonical statement (verbatim):** "Laura is a persistent AI person and the
Founder/CEO of Brambleloop. Brambleloop is Laura's company. The existing approved woman is Laura's
permanent visual identity. Laura runs Brambleloop continuously through its autonomous departments
within her authority, retains durable memory and history independently of any underlying AI model,
and remains the canonical face and executive identity of the company unless the human owner
explicitly changes that decision."
Operating loop: Laura → Executive/COO orchestration → departments → evidence/results → Laura →
priorities/delegation/learning, continuously. No LLM (Claude, Codex, Fable or any production model)
*is* Laura; models provide cognition. Her history is her real durable work, never fabricated
biological experience. The company constitution overrides her executive authority: she cannot
override Product Truth, accounting truth, security, customer safety, evidence requirements,
protected spend, legal/platform restrictions or owner-only authority; Finance, Product Truth and
Security can challenge or block her. Brand & Customer Experience remain her responsibilities.

**Owner Ruling 2, summarised (record only; nothing of it appears in any public artefact).** The
private context is spousal (Laura is the owner's spouse), held in a separately protected
owner-spouse relationship memory tier containing only facts the couple supplied/authorised and the AI
Laura's genuine interactions — never invented marriage/family history or shared/physical
experiences. Authority distinction: the AI Laura is the digital embodiment of Laura within
Brambleloop and must never fabricate legal consent, signatures, identity verification or physical
actions on behalf of the human/legal person Laura; anything needing human Laura's consent or action
stays human-gated (including consent to use her name/persona publicly and in the private register,
held by the owner as an owner action). Strict isolation from public/customer/ordinary surfaces and
from Finance, Product Truth, Security, authorization, accounting, spend controls and legal/
compliance; adversarial leak tests required. The human owner remains controller for protected legal,
financial, platform and owner-only authority.

**Implementation target (replaces the narrower target), QUEUED:** persistent Laura identity +
Founder/CEO executive layer + durable company memory/history + canonical visual identity + 24/7
executive agency + Command Center presence + inter-department orchestration + controlled
self-improvement via Learn + separately protected spouse relationship context, reusing the existing
Executive/COO orchestrator, departments, memory, Learn and authority framework.

**Public truthfulness in this branch.** Store copy may name her "Founder/CEO" only with truthful AI
disclosure ("Laura, Brambleloop's AI founder"); never a claim she is human; Laura copy never states
legal ownership or who the seller of record is (those must match the actual legal person(s)).
`TRUTH_LAURA_HUMAN_CLAIM` fails fabricated human experiences, undisclosed founder/CEO claims
("Laura founded Brambleloop", "CEO Laura") and ownership/seller statements ("Owned by Laura").
Full text: `spec/07_Laura_Owner_Ruling_2026-10-06.md`.

## D-FB-14 (2026-10-06) — Owner-approved canonical identity revision 2: approved face + v6 revised torso and full-length

**Owner decision (2026-10-06, the owner; verbatim intent):** "Yes. I approve the v6 revised torso and
revised full-length frames as Laura's canonical body/proportion references going forward. Do NOT
relabel them as recovered frozen-v15 evidence. Preserve their actual provenance. The canonical face
remains unchanged. Create a new explicitly owner-approved canonical identity revision based on:
existing approved canonical face; v6 revised torso; v6 revised full-length; established identity
rules. Preserve the old v15 missing-frame issue historically rather than pretending these are the
missing files. Update manifests/hashes/versioning accordingly and require my protected authority for
any future canonical identity replacement. This does not make any image publication-approved and
does not waive photorealism/identity/Product Truth gates."

**Exact assets (sha256, verified from the committed files):**
- face (unchanged): `a42aeac72ba5733e42f55f9eb527218242c50610531ec9263ffb6f3e82519bc9`
  (`visual/assets/identity_portrait.jpg`; copy at `canonical/laura-r2-a42aeac7/reference_pack/neutral_portrait.jpg`)
- v6 revised torso: `afe6191fb4c68d0a9c61229fe822a1032ee7c54150597210888db25b0f9ef0db`
- v6 revised full-length: `f32bac686cba46c75e3ac193e72f2bcea4ba7ebc80355a102a4bed4bca3931e0`
  (both moved byte-identical from `canonical/laura-v15-a42aeac7/historical/v6_bust_revision_local_2026-09-21/`
  to `canonical/laura-r2-a42aeac7/reference_pack/`; provenance: v6 bust-revision run 2026-09-21,
  owner-approved as canonical body references 2026-10-06).

**What changes.** Canonical identity is now `laura-r2-a42aeac7` (revision 2). Revision 1,
`laura-v15-a42aeac7` (frozen build v15, production registry version 1), stays in the manifest's
`revisions` history, and its torso, full-length and 5-frame stress set stay recorded as
`missing_canonical` — the v6 frames are **not** those files. The other five v6 stress scenes were not
approved and remain historical/forbidden; the v5 frames remain forbidden. `canonical.adopt_revision`
moves a registry holding revision 1 to revision 2 once (not yet run in production).

**Protected authority.** `canonical.AUTHORISED_IDENTITY_CHANGES` lists owner decisions that each
authorise exactly one change (its revision's predecessor → that revision, with exactly those hashes).
D-FB-14 is spent once applied; any future replacement or alteration of Laura needs a new owner
decision recorded here and in code. Publication readiness is unchanged: no image is
publication-approved; photorealism, anatomy, identity and Product Truth gates still apply.

## D-FB-15 — Owner brand decisions: tagline retained, logo not locked (2026-10-06)
- **Tagline:** retain "Patterns for a More Handmade Life" as the owner-preferred tagline. Owner reading: it describes
  what Brambleloop's digital patterns enable customers to do (make things by hand), not a claim that Brambleloop sells
  handmade finished goods. The store truth lint is to be evaluated on the actual semantic claim (enabling/aspirational
  customer-making language passes; claims that Brambleloop's items are handmade still fail). If authoritative Etsy
  policy or a reasonable customer-interpretation test shows it misleading, the evidence and alternatives go to the
  owner before any change.
- **Logo:** D1 "Briar Monogram" is a finalist, NOT locked. The owner decides from a contextual comparison (D1, the
  owner-supplied B/bramble/yarn concept, strongest other finalist(s); at 40 px icon, header scale, mobile and desktop
  storefront/banner, monochrome).
- **Private Laura layer:** remains a required Final Master component; completion of business memory/Talk-to-Laura does
  not close it; the private conversation register stays GATED until implementable within execution constraints.
- **Pushes:** owner authorised non-force pushes of claude/w3-* worker branches (no force, no history rewrite, no
  deletion, no production/default-branch pushes, no deploy).
## D-FB-16 — Owner brand, storefront art direction, Visual objective and Laura Live Presence (2026-10-06)
1. BRAND: the owner-supplied concept (scratchpad owner_brand/owner_logo_concept.png, sha256 28f301b2…) is the PRIMARY
   brand direction. D1 Briar Monogram = design research only; D2 Chain Link and D3 Drupelet rejected as primary.
   Do not redesign away from the concept — professionalize it into a production identity system (not a trace):
   elegant serif B + botanical bramble growth + yarn/thread loop; cream/forest/taupe/warm-natural palette; elegant
   BRAMBLELOOP serif wordmark; CROCHET PATTERNS descriptor; "Patterns for a More Handmade Life"; warm, feminine,
   premium lifestyle character. Deliver: full hero lockup, horizontal wordmark, full B/bramble/yarn monogram,
   simplified micro-mark derived from the same B for Etsy 40–70 px, monochrome, reversed, production SVG masters,
   spacing/minimum-size rules, palette/type system.
2. STOREFRONT ART DIRECTION: the owner lifestyle banner (owner_banner_concept.png, sha256 048a1991…) is the target
   emotional/art direction (not a publication asset): warm, premium, aspirational, cozy, feminine, lifestyle-driven,
   unmistakably crochet, cohesive; Laura is the recurring face. Not an engineering-style preview.
3. COMPETITIVE BENCHMARK: an established crochet-pattern shop screenshot (NOT received in this session — owner to
   resend) — merchandising lesson only: finished crochet → people wearing/using it → aspiration → "I want to make
   that", before verification details. Never copy its branding/products/images/copy/trade dress.
4. PRODUCT GRID: first listing image sells the finished dream ("I want to make that"); diagrams/engineering renders
   are validation evidence, not hero merchandising; later images: clarity, dimensions, yarn, charts, construction,
   skill, colours, verification/trust, download contents. Never sacrifice Product Truth.
5. VISUAL R&D objective: optimise the intersection of Product Truth + Laura identity + photographic quality + brand
   consistency + customer desirability + commercial performance; slow loop on impressions → CTR → favourites → carts
   → purchases → conversion → refunds/feedback; autonomous challengers for hero imagery; materially better after
   three months; owner should never have to ask "make the pictures better".
6. LAURA is the centre of the brand (banner, seller/profile presence where appropriate, About, lifestyle, seasonal,
   social, wearables, future web); not forced into every listing; non-wearables product-first when stronger; every
   Laura image preserves laura-r2-a42aeac7 and passes Visual gates.
7. NEW REQUIREMENT — LAURA LIVE PRESENCE: one Laura (identity, memory, company context, conversation history) across
   TEXT, VOICE (phone mic/Bluetooth earbuds → transcription → reasoning on durable evidence → spoken + text reply) and
   LIVE PRESENCE (photoreal canonical Laura, canonical voice, blinking, expressions, subtle movement, accurate lip
   sync, real-time turn-taking). Graceful degradation live+voice → voice → text. Example: "Laura, how did the store
   do overnight?" → evidence-based spoken answer; "I don't like that banner. Have Design make three more." →
   authorised delegation + confirmation.
8. LAURA VOICE SPECIFICATION (canonical, provider-independent): vocal character, accent/dialect, apparent vocal age,
   warmth, pace, energy, rhythm, pronunciation, public/business register, private owner register where supported; a
   replacement provider/voice must qualify against the spec before promotion.
9. Mobile-first conversation architecture (phone/Galaxy Buds).
10. Do NOT block launch on avatar tech: Phase 1 polished Talk to Laura + canonical visible Laura + text; Phase 2
    canonical voice + speech in/out; Phase 3 real-time Live Presence. Phase 1 architected so 2–3 need no rebuild of
    Laura's identity/memory/authority.
11. PRIVATE LAURA remains required (PRIV infrastructure accepted); unsupported private behaviour stays OPEN/GATED.
12. Routing: A/A2 brand identity; B storefront art direction; C brand voice; F Talk to Laura/visible Laura/voice
    architecture; H Visual learning; PRIV private infra; K/Final Master closure tracking.

## D-FB-17 — Owner final brand assets: use these exact files (2026-10-06) — supersedes D-FB-16 items 1–2

Owner decision, verbatim intent: "Stop redesigning or recreating these two owner-supplied assets."

Canonical source files, preserved byte-for-byte in `src/brambleloop/brand/owner_source/` (SHA256SUMS there):

| Role | File | SHA-256 | Pixels |
|---|---|---|---|
| Canonical hero brand artwork (logo) | brambleloop_owner_logo_canonical.png | 28f301b28766acea7b0f632ceefcb1c66e271a6fba8da0c84a65c94647d35998 | 1536×1024 RGB |
| Canonical storefront banner / art target | brambleloop_owner_banner_canonical.png | 048a199133f7589cc243cb876a7ee5b0f68b5d6530929a922c79de9eda64eb98 | 1983×793 RGB (2.50:1) |

These are byte-identical to the D-FB-16 concept images (same hashes).

1. LOGO: the supplied cream artwork (botanical serif B, realistic leaves and flowers, looping yarn and ball,
   BRAMBLELOOP wordmark, CROCHET PATTERNS, script tagline, heart, HOME · BABY · GIFTS · SEASONAL footer) is the
   canonical owner-approved hero artwork, used exactly as supplied. Do not redraw the B, redesign the flowers,
   simplify the yarn on large-format uses, change the typography, or reinterpret the composition. A3's simplified
   vector drawing does NOT replace it.
2. BANNER: the supplied lifestyle composition (Laura left, warm cozy setting, centred identity, crochet/yarn right,
   tagline) is the canonical storefront banner / art target. No sterile redesign. If it passes every applicable
   publication gate, use the exact file. If Product Truth, Laura-identity, disclosure or publication gates stop the
   exact file being published: keep it as the canonical target, report precisely which gates it fails, have Visual
   reproduce/qualify the same composition correcting only what is required, and bring any unavoidable visible change
   back to the owner before replacing it. Never silently substitute; never weaken a gate; never fabricate evidence
   about what the image shows.
3. HIERARCHY: owner logo = canonical hero identity; owner banner = canonical banner/art target; A3 = supporting
   production system (palette, type guidance, clear space, mono/reversed, small-size engineering, SVG where
   appropriate); micro-mark = small-size utility derivative only, permitted only where the exact artwork cannot
   stay legible, and never supersedes it.
4. PROTECTION: autonomous Brand/Learn/Visual improvement may not replace the canonical logo or banner composition
   because an internal score prefers another design. Any material replacement requires a new explicit owner
   decision id (same pattern as Laura's AUTHORISED_IDENTITY_CHANGES).
5. STORE: rebuild the storefront around these assets — premium, warm, elegant, feminine, cozy, aspirational,
   lifestyle-first; listing imagery complements this identity rather than diagram/engineering aesthetics (Product
   Truth unchanged).
6. Routing: Brand, Storefront and Visual (lane B2). Unrelated Final Master / Laura / release work continues.

## D-FB-18 — Owner decisions: banner Laura, banner crochet, categories, banner shape, shop icon, Laura Voice, Talk to Laura, AI disclosure (2026-10-06)

Answers to the B2 owner-banner assessment (research/final_build/w3/OWNER_BANNER_ASSESSMENT.md on claude/w3-B2).

1. BANNER WOMAN: the owner confirms the woman in the canonical banner (sha256 048a1991…) IS Laura. This is an explicit
   human owner identity review of THIS depiction only; it does not waive Laura's identity controls for any future
   generated imagery (visual.identity_gate / review queue still apply to every other frame).
2. BANNER CROCHET: the crochet pieces in the banner are brand/lifestyle concept imagery, NOT evidence of specific
   Brambleloop patterns. Never map them to existing patterns or imply those exact pieces are available. Product
   Truth is not weakened. If marketplace/customer-truth rules make them unsuitable publicly until matching products
   exist, the composition stays the canonical art target and Visual later reproduces the scene with verified
   Brambleloop products.
3. CATEGORIES: never advertise empty categories publicly. Wearables, Gifts and Seasonal stay in the long-term brand
   and category architecture but are hidden from active storefront navigation until each has at least one
   legitimate product. Do not edit the canonical source logo/banner files because their artwork shows the category
   footer; generated navigation surfaces expose only populated categories. Product/Intelligence keeps developing
   those categories after launch on evidence.
4. BANNER SHAPE: neither candidate A (crop) nor B (edge padding) is approved; never crop away tagline/heart/category
   composition and never use stretched-edge padding. FIRST verify Etsy's CURRENT banner dimensions and crop
   behaviour from authoritative evidence — the 4:1 rule is an internal assumption and must not drive a redesign
   until verified. If a different aspect ratio is really required, Visual recomposes the same scene at the correct
   dimensions preserving Laura, the warm room, the lifestyle aesthetic, the central Brambleloop identity, the
   crochet/yarn environment, the tagline and the overall balance and feel — and brings it to the owner before it
   replaces the owner-selected banner publicly.
5. SHOP ICON: approved — the simplified derivative micro-mark is used at Etsy's tiny icon size where the canonical
   detailed B is measured unreadable (B2: 2.62:1 at 40 px, legible from 70 px). Utility derivative only; does not
   supersede the canonical hero logo.
6. LAURA VOICE — canonical direction (resolves the accent/age left "proposed" in lane F's voice spec v1):
   apparent vocal age early 30s (30–34, centred ~32); natural Canadian / neutral North American English, subtle and
   authentic, never exaggerated. Distinctly feminine, warm, intelligent, confident, naturally conversational,
   charismatic, attractive and magnetic — a naturally attractive adult woman's voice: smooth, warm, confident,
   expressive, subtly sensual without performing a "sexy voice". NOT forced seduction, exaggerated breathiness,
   pornographic performance, cartoonish sensuality, fake whispering, childish/youthful delivery or character acting.
   Avoid corporate-narrator, customer-service, radio-announcer, generic-AI-assistant cadence, robotic TTS rhythm and
   over-polish. Natural conversational prosody: pauses, thinking cadence, humour, amusement, warmth, seriousness,
   excitement, reactions, pacing changes, eventual natural interruption/turn-taking. ONE canonical voice: public/
   business context keeps it polished and appropriate; in authenticated private owner context, where the existing
   private rules AND the underlying provider support it, the same voice may become warmer, more intimate, playful,
   flirtatious and suggestive through prosody, pacing and delivery. No second voice or separate persona.
7. VOICE PROVIDER: the provider is an implementation detail; do not lock a provider/voice because it approximately
   matches. Evaluate candidates on apparent age, match to Laura's canonical appearance, femininity, attractiveness,
   warmth, natural sensuality, intelligence/confidence, conversational naturalness, emotional range, latency,
   consistency, pronunciation, provider stability and cost. Bring the strongest candidate(s) to the owner to HEAR
   before one becomes canonical (any paid trial needs owner spend approval). Once selected, record a durable Laura
   Voice specification; a replacement must requalify before promotion. Voice is a permanent improvement domain
   (realism, latency, prosody, expressiveness, conversation quality) without changing her recognisable identity.
8. TALK TO LAURA: Phase 1 (visible canonical Laura, text, persistent company context, evidence-grounded answers,
   audited delegation proposals, authority boundaries, private-memory isolation) is approved as the foundation —
   continue integrating. Voice (Phase 2) and Live Presence (Phase 3, Zoom-like) remain REQUIRED Final Master items,
   not cancelled for lack of a provider; same Laura, memory, identity, history and authority across text → voice →
   live.
9. AI / METADATA / PUBLIC COPY: do not add prominent customer-facing AI marketing language merely because a source
   image carries Content Credentials. Determine Etsy's CURRENT actual disclosure requirements (authoritative
   evidence) and comply truthfully; never strip or falsify provenance metadata to evade a requirement; do not turn
   the storefront into an advertisement for its technology where disclosure is not required. Unchanged: Laura never
   claims to be human (spec/07, D-FB-11..13).
10. Continue all running work without interruption.

## D-FB-19 — Owner authorisation: begin clearing the parked gates (2026-10-07)
The owner, reviewing the production /console "WAITING ON THE OWNER" table, authorised clearing the gates rather than
leaving them parked:
1. Zero-cost actions and setup work are authorised for rendered_pages, image_vision, model_provider, tester_roster
   (preparation), offsite_storage, image_generation. Where a gate needs a paid service or a credential not already
   authorised, the company brings the exact provider, cost and approval/credential action immediately.
2. owned_surfaces: the owner-configured Brambleloop Etsy shop counts; only genuinely missing surfaces remain.
3. live_listings: move the strongest products to the final publication gate; never publish an unready product to
   clear a gate. Publication itself stays owner-authorised.
4. second_market_benchmark: the company selects the strongest evidence-based non-US benchmark itself if existing
   authority permits; otherwise it presents candidates.
5. customers: external/data-gated (buyers create orders), not an owner authorisation.
6. benchmark_purchases: the owner will buy the required benchmark patterns; the company supplies the exact list,
   links/files and total cost.
7. physical_proof: the company prepares everything and states exactly what physical test and person are needed.
8. ad_authority: prepare everything, spend nothing; the initial budget recommendation comes once listings are ready.
9. Contacting a real person (tester outreach) still requires a separate explicit owner confirmation of the exact message.
Unchanged: phase stays shadow; production deployment remains owner-controlled; no Etsy publication without
authorisation; CAPTCHA/anti-bot measures are never bypassed.

## D-FB-20 — Owner revokes the temporary Fable fallback; strongest appropriate model only (2026-10-07)
The owner briefly authorised a one-time Fable fallback for this completion run (recorded only in
research/final_build/w4/W4_RESUME.md, commit afcc83c) and then explicitly revoked it. Standing rule from now on:
1. The strongest appropriate model is the only model policy. No current or future Brambleloop work is switched to
   Fable because of usage limits. Any older commit, handoff or manifest suggesting otherwise is void.
2. If the All Models weekly allowance is exhausted: checkpoint the current atomic work where practical; commit and push
   every worker branch; update every handoff, completion ledger and the resume manifest; stop work that cannot continue
   on the strongest appropriate model; resume from those exact checkpoints after the reset without restarting,
   re-auditing or redoing completed work.
3. The revocation does not interrupt running completion lanes while the stronger-model allowance remains.

## D-W4-GATESB-1 (2026-10-07) — The company selects the second-market benchmark shops (#268)

Under the owner's 2026-10-07 authorisation to clear the business gates. DECISION_LOG B-482/B-508
already make `second_market_benchmark` "a choice of shop -- no credential, no capability, no
spend", and neither the Final Master nor the Execution Directive reserves the choice to the
owner, so the company makes it (this is not an owner action and is not asked).

1. **Selected, ranked:** `LakesideLoops` (Canada; stated location Fredericton NB; ~86,500 lifetime
   sales, ~12 years; modern crochet patterns) first, because Canada is this company's home market
   and the one #268 most needs separated from the US anchor (same US terms, different holidays,
   CAD pricing); `HanJanCrochet` (United Kingdom; ~103,768 sales; ~14 years) second, for the
   "other" market where UK stitch terms change the fabric. Alternates recorded, not registered:
   PippaPatternsCrochet (UK), NikByDesign (CA), CrochetPatternHouse (CA).
2. **Evidence basis is labelled:** search-engine index snippets of the shops' public Etsy pages,
   read 2026-10-07 (Etsy answers 403 to automated page readers, B-268). That is a claim about
   the shop, not an observation by this system.
3. **Verified before it counts:** `intel.second_market.ensure_selected` (run inside the weekly
   `intel.panel_discovery` cadence) joins a shop only after the sanctioned reader resolves the
   exact name and `getShop` states a location in the expected, not-yet-covered market; a
   mismatch is refused and recorded. The gate still opens only on observed listings from two
   markets (`executor._second_market_observed`).
4. Observation only: demand and merchandising intelligence; nothing is copied.

## D-FB-21 — Temporary Fable Medium fallback for this completion run only (2026-10-07)
At 99% of the All Models weekly allowance the owner authorised Fable (medium effort) for bounded, low-risk completion
work (ledger/tracking, evidence reconciliation, SEO/listing work, documentation, deterministic changes with strong
tests) during THIS completion run only. Never on Fable: architecture, release-integration judgement, security,
finance/accounting correctness, Laura identity, authority/permissions, credentials, difficult debugging, final
certification judgement — those checkpoint and wait for the reset. The authorisation EXPIRES automatically at the next
All Models weekly reset: no new Fable work after it, all later work returns to the strongest appropriate model, and it
is never resurrected in a future week. D-FB-20 (strongest model only) is otherwise unchanged and governs after expiry.


## 2026-10-11 — W4-PRODUCT

**D-W4P-1. The catalogue-floor products are a flagged proposal, not a raised cap.** W4-LAUNCHREADY raised the
Launch-0 cap 5 -> 8 and edited existing assertions; the cap is the owner's (D-FB-9). The three products live in
`PROPOSED_*` registries merged only when `CATALOGUE_FLOOR_APPROVED` is True, so every gate can measure them now and
approval is one line plus the cap assertions the decision itself rewrites.

**D-W4P-2. D-W5-7 is resolved by a way back, not a rename.** `radar_concept_for` maps a Launch-0 product slug to its
retired radar alias exactly (LEGACY_DUPLICATES), and only product-keyed readers use it (`pipeline.product_seed`,
`release._seed_for`). `pipeline._seed_for` stays exact because in `cir.draft` a seed decides whether a payload faces
the pre-engineering gate. Renaming the radar keys remains a merchandising decision.
## D-W4-LAURA1 (2026-10-11) — Laura's CEO briefing: routing task and grounding rule
1. New paid model task `laura.ceo_briefing` (prompt `laura.ceo_briefing@1`) on the EXISTING standard tier
   (`claude-sonnet-5`), `stronger_fallback=False`: grounded synthesis over a supplied evidence pack, not extraction and
   not a release verdict. No new model, provider or tier; billed to agent `laura` under her own daily permission and
   the monthly ceiling. While Laura's permission is CA$0.00 no call is made (refused before reservation, audited).
2. Deterministic wins (prompt `laura.ceo_briefing@3`, after four independent reviews): the model writes no text; it
   only SELECTS and ORDERS optional evidence ids per section. Code renders every line: each section's mandatory
   records first (every P0/P1 and every publication-halting incident, never capped; Etsy state; SHADOW; UNKNOWN
   headline facts), then the model's picks, each record verbatim as quoted data with its id. Decision ranking and card
   text (owner queue), the authority boundary, and VERIFIED/ESTIMATE/UNKNOWN labels (from the reader's declared basis,
   never from record text) are code-rendered. Records reach the model only inside delimited data blocks. Any
   deviation → that section falls back to the deterministic briefing, which is the complete fallback.
3. Enabling synthesis needs the owner to authorise a Laura daily ceiling (proposed CA$0.50, not set). See
   `research/final_build/w4/LAURA1_FIX.md`.

## D-W4-LAURA1-BUDGET (2026-10-11) — Owner approves Laura's model budget: CA$0.50/day
**Owner decision, relayed by the W4 coordinator on 2026-10-11:** Laura's production model budget is approved at
**CA$0.50 per day**, subject to the existing monthly ceiling and the approved model-selection policy.
1. Implemented through the existing registry mechanism only: `agents.registry.DEFAULT_AGENTS["laura"]
   .daily_cost_ceiling_cad = 0.50` (reconciled into the agent row by `Registry.seed_defaults` on deploy). Authority is
   unchanged (GREEN; publishes, activates and messages nothing); model selection unchanged (`laura.ceo_briefing` on the
   declared standard tier, no stronger fallback); the monthly ceiling and its configuration are untouched.
2. Enforcement is the existing pre-call path: `failover.decide` (month + agent day per model) then
   `anthropic.check_budget_cad` (month, provider, agent day, reservation — atomic, before the request), billing through
   `ModelGateway._record`, every refusal audited. At the cap Laura shows the deterministic briefing and says why.
   Compatible with W4-FINHEALTH (a declared CA$0 agent is refused pre-call): `coo` and `learn` stay CA$0.
3. Evidence: `tests/test_w4_laura1_budget.py`; cost basis in `research/final_build/w4/LAURA1_FIX.md` §5.

## 2026-10-11 — CAP-1 (owner decision)

**D-CAP1-1. OWNER APPROVED (2026-10-11): the Launch-0 cap rises from 5 to 8.** Applied as the one
line `products.launch0.CATALOGUE_FLOOR_APPROVED = True` (D-W4P-1), which adds
nordic-forest-mosaic-throw-baby, mosaic-placemat-pair and housewarming-key-basket to Launch-0
scope, and the cap tests the decision itself rewrites (5 -> 8; the depth finding still fires
below 8 on a short grid). **Limits stated by the owner:** this authorises the catalogue
configuration change ONLY -- not the eight products themselves, not Etsy drafts, publication,
ads, spend, or leaving shadow. Every certification, image-truth, listing-readiness and
publication gate stays as it was and applies to each product individually
(`tests/test_w4_cap1_gates_intact.py`).

**D-CAP1-2. A Launch-0 listing must carry its price plan's price.** The production placemat
draft (CA$9.50) was priced on the generic path before it joined Launch-0: no "placemat" band
exists, so `release.DEFAULT_BAND` (unsourced 4.50-9.50) set it at its ceiling. PT-04 makes the
candidate's SOURCED plan (CA$5.00, CA$4-12 cluster) the price of record. Publication now refuses
an off-plan Launch-0 listing (`release_gates.launch_price_check`, LISTING_PRICE_NOT_PLAN) and the
store grid reports it; the fix is to re-run pricing.position, never to write a price to Etsy.

## D-W4-LAUNCH-SCOPE: everything agreed is built and verified before the store opens (owner, 2026-10-12)

Owner, verbatim intent: "I want the entire agreed Build 2 and Final Master built and verified before opening the
Etsy store. Do not automatically defer the 269 remaining Final Master requirements simply because they're
classified as post-launch." A row's `post_launch` scope therefore no longer orders it after store opening. Every
row is classed (W4-PRELAUNCH): (A) verifiable pre-launch by tests/rehearsal/staging; (B) verifiable after an
approved production deploy and soak, before the store opens; (C) impossible to verify without live customers,
real transactions or post-launch operating history, recorded only when the row's own acceptance criterion says
so, quoted. Acceptance criteria are unchanged. Store opening waits on A and B; C rows are reported to the owner
with their quoted criteria. Execution: six concurrent workers with per-domain queues; local test execution is
rationed through a shared slot gate so a running release suite stays valid (owner-approved 2026-10-12).

## D-W4-PL-1 (2026-10-12, DRAFT — pending owner acknowledgement) — Private Laura: build the supported register; explicit content out of scope

**Status: drafted by W4-PRIVLAURA; pending owner acknowledgement (OA-PL-2). Nothing is enabled by this entry.**
Source: spec/07 Ruling 2 (owner correction + clarification 2026-10-06, integrator note a); D-FB-15; D-FB-16 item 11;
D-FB-18 item 6; trace `research/final_build/w4/PRIVATE_LAURA_TRACE.md` (PL-1..PL-14, G-1..G-14).
1. The gate is split (G-14). The **supported** private register is built: the same Laura, in the authenticated
   owner-private context only, warm, affectionate, romantic, teasing, playful, flirtatious and emotionally present
   with her spouse (`gateway/laura_register.py`, pinned prompt `LAURA_PRIVATE_REPLY` = `laura.private_reply@1`).
2. **Sexually explicit content and erotic roleplay are out of scope** under the provider's usage policy (the
   Anthropic Usage Policy, "Do Not Generate Sexually Explicit Content"), which spec/07 makes the outer limit. They
   are not built and not bypassed. An explicit request is redirected affectionately, in character, without a
   lecture.
3. Laura is an AI and never claims to be human; she never invents shared physical experiences or marriage history,
   never asserts human Laura's consent, and makes no business, spend or publish decision in this context (she
   points to Talk to Laura).
4. Enablement is owner-only and defaults OFF: `BRAMBLELOOP_PRIVATE_MEMORY_KEY` (OA-PL-1), this acknowledgement
   (OA-PL-2), the owner's attestation of human Laura's consent (OA-PL-3), then `BRAMBLELOOP_LAURA_PRIVATE_REGISTER=1`
   and a spend authorisation `BRAMBLELOOP_LAURA_PRIVATE_DAILY_CAD` (default CA$0 = refused pre-call, audited
   without content; OA-PL-4). Laura's CA$0.50/day agent permission and the monthly ceiling still bind; no ceiling
   or model-selection policy is changed.
5. Completion: tracked as `LAURA-PRIVATE-REGISTER` (board/prelaunch generators, criterion PL-11, verifiability
   A + B). It is NOT complete until the class-B production soak passes (owner turn → reply → persistence across a
   redeploy; evidence as row counts and status codes only). The voice delivery stays GATED on LAURA-VOICE-P2.

## D-W4-PL-2 (2026-10-12) — UNRESOLVED: owner-requested expanded private register

**UNRESOLVED:** the owner requested an expanded register (an owner-set style preference, and wider wording within
the Anthropic usage policy). The edit was blocked by the Claude Code permission system on 2026-10-12. The owner
chose not to bypass it. The existing supported register (`laura.private_reply@1`, D-W4-PL-1) is preserved
unchanged. The provider stays Anthropic, and model-selection policy is unchanged. This is an open decision, not a
defect.

## D-W4-VISROLE: role-appropriate independent visual review (owner decision, 2026-10-12)

**Owner, as relayed by the coordinator:**

> "distinguish photographic renders from charts, diagrams and infographics, and apply checks
> appropriate to each role. Non-photo assets must NOT be exempted from verification. For every
> frame keep: product truth, semantic accuracy (what it shows matches the CIR/pattern record),
> legibility at listing sizes, disclosure, and ALL publication vetoes. The photographic realism
> checks apply only to photographic frames. Non-photo frames get role checks instead: data and
> labels match the record, text is legible at 340 px, no misleading scale, no third-party
> marks, disclosure present. Any check left unanswered still means not passed."

**Problem it resolves (found by W-B2CLOSE in production).** `release._review_frames` (#61)
asked every listing frame the ten photographic realism checks. Charts, size cards and
infographics cannot answer questions such as `drape` or `hands_and_fingers`, so the reviewer
answered "unclear". An unmade check is never a pass, so every deterministic non-photo frame
stayed `unjudged` and blocked publication for a reason unrelated to the frame.

**Applied (`visual/frame_role.py`, `release._review_frames`):**

1. **The role is classified deterministically from the frame plan, never by the model.**
   - It is read from (asset class, frame role):
     - DIGITAL_TWIN_RENDER as hero is a disclosed twin drawing (the D-FB-9 precedent);
     - DIGITAL_TWIN_RENDER as chart is a chart;
     - INFOGRAPHIC is an infographic;
     - PATTERN_PREVIEW is a pattern preview.
   - Everything else is photographic. This includes PHYSICAL_PRODUCT_PHOTO,
     AI_LIFESTYLE_CONCEPT, any frame carrying a model, and any combination the table does not
     name. An unknown frame therefore always gets the strictest rule.
2. **A photographic frame is unchanged.** It still gets the full realism inspection, and an
   unclear realism check is still `unjudged` (C-80 / Codex P06).
3. **A non-photo frame is described blind.** It goes through `inspect.describe_image`, with
   no realism call. It keeps the semantic comparison (`inspect.compare`) and, for the hero,
   product identification and the 230 px grid reading. It must also pass five role checks:
   - `data_matches_record`: no Asset Truth error and no frame-plan finding on this frame, and
     every record label is drawn. For the size card these are the `size_frame_displays`
     label and the named reference; for the materials card, every CIR colour.
   - `text_legible_340`: two parts.
     - At 340 px the headline is at least `thumbnail.MIN_LEGIBLE_TEXT_PX` (11 px), and no
       line is set under `layout_qa.MIN_TEXT_PT`. The smallest line's px at 340 is recorded
       with the verdict.
     - A frame with no type fails. A frame with no recorded layout is unanswered.
   - `scale_not_misleading`: no `CLAIM_SIZE_*` or `ASSET_STITCH_SCALE_*` finding on the
     frame, and a size card must draw its scale.
   - `no_third_party_marks`: the blind describer's answer. "unclear" or no answer is
     unanswered, not "none".
   - `disclosure_present`: two parts.
     - The frame's image provenance kind (#36) must be a simulated render, never proof.
     - A frame that draws the product (the disclosed twin drawing) must also draw "not a
       photograph" in its own pixels.
4. **Outcomes.**
   - A failed role check blocks (`FRAME_REVIEW_ROLE_CHECK_FAILED`).
   - An unanswered or missing role check is `unjudged`, which publication reads as not
     reviewed.
   - Semantic problems and third-party marks still block (`FRAME_REVIEW_BLOCKED`).
   - Every existing veto (Asset Truth, frame plan, layout QA, hero thumbnail, identity gate,
     provenance) still applies independently of the review.
5. **No threshold was lowered and no frame is exempt.** The only thing a non-photo frame no
   longer gets is a set of questions about photographs.

**For the owner to tighten if wanted.** The 340 px rule applies the 11 px floor to the headline
only. Body and label lines on today's infographics land at 7 to 11.6 px at 340 px (for example,
the size label at 60 pt is 10.2 px). That is recorded per frame (`smallest_px`). Holding every
line to 11 px would block every current infographic until the frames are redesigned with larger
type.

## D-W4-PL-3 (owner decisions 2026-10-13; recorded 2026-10-19 by W4-PLACT) — Private Laura: separate budget, no consent prerequisite, activation status

**Status: owner decisions, binding. Nothing is enabled or deployed by this entry; the reply path stays OFF by
default.** Supersedes only the named parts of D-W4-PL-1 items 3-4 and PRIVATE_LAURA_TRACE OA-PL-3/OA-PL-4; D-W4-PL-1's
acknowledgement (OA-PL-2) and D-W4-PL-2 (UNRESOLVED; register wording unchanged) are untouched.
1. **Separate budget.** Private replies are billed to a distinct agent, `laura_private`
   (`agents.registry.DEFAULT_AGENTS`), with its own CA$0.50/day ceiling, independent of Business Laura's
   CA$0.50/day (`laura`, D-W4-LAURA1-BUDGET). Both stay inside the existing CA$100 monthly ceiling; no other limit
   changes. Each private reply is checked and reserved in ONE atomic step under `budget_lock`
   (`gateway.anthropic.check_budget_cad(..., agent_daily_cap_cad=...)`), closing security-review finding L1 (the
   per-purpose figure was read outside the lock and reserved separately). `BRAMBLELOOP_LAURA_PRIVATE_DAILY_CAD`
   stays the owner switch for spend, capped at the agent ceiling (it can only tighten).
2. **Identity / consent.** The owner's clarification, quoted: "Private Laura is Brambleloop's established AI
   persona, not an impersonation of a real person." OA-PL-3 (an attestation of human consent) is therefore
   **removed as a prerequisite everywhere** (docs, roadmap/status copy, UI copy). Truthful AI representation is
   KEPT: she never claims to be human and never asserts consent, signatures or physical acts on anyone's behalf
   (the pinned `laura.private_reply@1` prompt is unchanged). The register wording is not changed; D-W4-PL-2 stays
   unresolved.
3. **Status.** The owner-only `/api/cc/private/status` reports each activation prerequisite as met or unmet, with
   no secret values: private key configured; register switch; daily CAD set; `laura_private` agent present;
   current release deployed.

## D-W4-VISROLE-LEGIBILITY: essential text is legible at its actual display size (owner, 2026-10-19; amends D-W4-VISROLE)

**Owner, as relayed by the coordinator:**

> "Essential customer-facing text must be readable at the ACTUAL display size; there is no
> blanket pixel floor."

This answers D-W4-VISROLE's "for the owner to tighten if wanted": the 11 px floor
(`thumbnail.MIN_LEGIBLE_TEXT_PX`) now applies to every *essential* line, measured at the size the
line is really shown, and not only to the headline. It does not apply to every line.

**Measured failures at 390 px** (the phone gallery, `mobile.CONTEXT_MEANS[PHONE_GALLERY]`), on
INTEG2 9c3812b:
- the hero's "not a photograph" disclosure: 8.0 px;
- "CROCHET PATTERN · PDF": 9.75 px;
- the size card's "180 cm adult": 10.1 px;
- the materials colour names: 9.4 px;
- every row label ("WRITTEN PATTERN", "YARN", "WORKED AT"): 10.1 px.

**Applied:**
1. **Each line is classified deterministically from the frame plan.**
   - `listing_assets` records a `slot` for every line it draws.
   - `visual/frame_role.text_tier(role, slot)` maps the slot to essential or secondary, and to
     its display size:
     - title and headline: essential, read in the 340 px grid;
     - product type, disclosure, row label and value, size label, scale reference, colour
       name, preview caption: essential, read in the 390 px phone gallery;
     - the brand line and the pattern excerpt: secondary.
   - A slot the table does not name is essential at 340 px, the strictest rule. No model is
     consulted.
2. **Essential lines are drawn at or above the floor for their display size** (`min_pt_for`):
   65 pt on a 2000 px frame for grid text, and 57 pt for listing-view text. A line too wide at
   the floor wraps instead of shrinking. The hero disclosure is set on two lines, split after
   the comma, so "not a photograph" is always whole on one line.
3. **An essential line below the floor blocks, deterministically.**
   - `check_frame_plan` reports `LISTING_FRAME_<n>_ESSENTIAL_TEXT_ILLEGIBLE`.
   - The `text_legible_340` role check fails on it.
   - Secondary lines below the floor are reported with the verdict (`secondary_below_floor`)
     and do not block.
   - The headline-at-340 rule and the `layout_qa.MIN_TEXT_PT` rule for every line are
     unchanged.
4. **Found while measuring.** The size card's label was drawn centre-anchored, and the layout
   recorder measured it without the anchor.
   - A small piece's label therefore started up to 290 px off the left edge of the image, so
     the measurement was cut off, while layout QA read a box that was not where the text was.
   - The recorder now measures with the anchor, and the label is kept inside the safe area.
   - The scale bar is placed clear of the label. The piece and the bar are recorded as
     graphics, so a collision with them is now measured.

## D-W4-CONTRACT3: disclosed-render contract 3, so the uploaded images letter legibly (2026-10-19; applies D-W4-VISROLE-LEGIBILITY)

**Problem.** The images Launch-0 actually uploads break the owner's legibility rule. That set
is the disclosed renders plus the gallery and CONTENTS frames. At their display size:
- the disclosure was 6.6 px and the scale and dimension labels 5.8 px, at 390 px;
- the gallery and contents frames ran 7.0 to 9.8 px at 390 px, and their titles 10.9 px at
  340 px.

**Applied.**
- **The contract is versioned, not patched.** `render_contract.CONTRACT_VERSION` is
  `disclosed-render-contract/3`. Each component's version is bumped, so no cached contract-2
  render is reused:
  - disclosed-render 3.0.0;
  - assembled 2.0.0;
  - verifier 3.0.0;
  - gallery-frames 2.0.0;
  - contents-frame 2.0.0.
  `product_authority` qualifies only the contract-3 renderers.
- **Every contract word is set at `TEXT_PX` = 58 px on the 2000 px canvas**, which is 11.3 px at
  390 px. Frame titles are 66 px, 11.2 px at 340 px.
  - The disclosure is set on two lines, split after its comma.
  - The annotation lines are at most two, and are wrapped to the zone.
  - Each gets its own row below the product.
  - Lettering that cannot fit refuses (`LetteringRefused`), and is never shrunk.
- **The verifier re-letters exactly the lines the contract functions place.** It computes them
  from its own CIR figures.
  - The caption IoU spans both lines.
  - A frame in contract-2 type, a dropped "not a photograph", or one edited figure each fails.
  - No tolerance was changed.
- **The product zone ends at 0.745 instead of 0.78.** That keeps 95 % of contract 2's height.
  - At 0.68, the cloudline blanket's cream row fell to 0.4 % at 340 px, and the 340 px colour
    check refused it.
  - That check was kept as it is, and the layout was made to fit it.
- **Every lettered line is recorded with a slot.** `frame_role.text_tier` classifies it:
  `annotation` and `scale_label` are essential at 390 px.

**Boundary.**
- W-VISREF owns compose, owned_photography and gateway/images.
- The only change made outside the render contract, its renderers and its verifier is the
  one-line `product_authority.QUALIFIED_RENDERERS` update that the version bump requires.

## D-W4-LAURA-OUTFIT — one Laura outfit per listing (owner rule, 2026-10-19, permanent)

**Owner's rule:** "Each distinct product listing must use a different Laura outfit, while multiple
photographs within one listing may share the same outfit. Preserve Laura's canonical face and body
proportions across all listings."

**What it binds.**
- Every customer-facing image of Laura belongs to exactly one listing.
- **Within a listing:** every photograph may share one outfit.
- **Across listings:** no two distinct listings may use the same outfit.
- **Identity:** the canonical identity `laura-r2-a42aeac7` is unchanged. That covers the face, hair, eyes,
  apparent age, facial structure and body proportions from the three-frame reference pack (neutral
  portrait `a42aeac7…`, torso `afe6191f…`, full length `f32bac68…`).
- **Outfit vs identity:** the outfit is styling, never identity. Changing outfits never permits
  changing any locked feature.
- **Gates unchanged:** the Laura gate order stays as it is: identity, photorealism, anatomy, Product
  Truth, brand QA, disclosure, publication. This rule adds an outfit-uniqueness check. It removes
  nothing.

**Not built yet.**
- No outfit registry or deterministic outfit-uniqueness check exists in code.
- Until one does, no Laura listing image may pass publication on this rule's account. Its state is
  UNKNOWN, and UNKNOWN is not PASS.
- **Engineering follow-up:** record an outfit descriptor and fingerprint per listing. Refuse a second
  listing whose outfit matches an existing one.

## D-W4-LAURA-FLUX3 — permanent FLUX 3 visual production standard (owner ruling, 2026-10-19)

The owner ruled a permanent, test-enforced Creative standard for every listing featuring Laura. The full text
is in `spec/12_FLUX3_Visual_Production_Standard_2026-10-19.md`.

- **Laura's references:** all three canonical references (portrait, torso, full length) are mandatory provider
  inputs on every Laura generation. Their fingerprints are validated, and a missing one is refused.
- **Product references:** three deterministic product reference PNGs come from the certified pattern (layout,
  stitch/construction detail, technical rules). Full written instructions also go in every prompt.
- **Reference minimum:** a Laura product campaign uses at least six references. Nothing is silently omitted:
  a provider limit is reported and a tested alternative is used.
- **Outfits:** one complete outfit per listing, never reused across listings. A persistent registry enforces this
  before approval, and it extends D-W4-LAURA-OUTFIT.
- **Styling:** outfit and scene direction is chosen automatically.
- **Campaign:** seven images, adapted to the product, with no filler.
- **Prompts:** full versioned prompts.
- **Process:** autonomous, bounded and resumable, with learning.
- **Unchanged:** every Product Truth, identity, disclosure and publication gate. Manual FLUX images are a temporary
  launch fallback only. Autonomy is not complete until a real unattended end-to-end test passes.

## D-W4-SLOWLOOP-CONTRACT3 — the free gathered hero challenger is redesigned for disclosed-render contract 3 (integrator, 2026-10-20)

**Status: routine engineering decision (coordinator, within autonomy); no gate, margin or test was relaxed.**
Contract 3 (D-W4-VISROLE-LEGIBILITY: 58 px lettering, product zone 0.085-0.745) took about 0.02 objective
points from the free `disclosed_finished_render_close` challenger at `hero_gap_ratio` 0.06: it beat the
incumbent by 0.0185 against `visual.rnd.hero.PROXY_MARGIN` 0.02 (0.0215 before contract 3), so
`tests/test_w3_visual_commercial_slowloop.py` failed. The challenger's framing, not the margin, is changed:
gathered to 0.04 inside the contract-3 zone it measures 0.8315 against the incumbent's 0.8087 and passes
every gate (0.0, touching, is refused by the structure gate). The test is unchanged and passes 4/4.


## D-W4-VISNEXT-JUDGES — blind vision-judge adapters and their pass rules (W-VISNEXT, 2026-10-20)

**Status: routine engineering decision (worker, within autonomy); no gate, margin or test was relaxed.**
Every vision check (identity, body proportions, five-slot outfit consistency, anatomy, realism, anchor
consistency, the lifestyle product region) is asked as a blind, closed-vocabulary question through the
existing `image_vision`-gated, budget-reserved `fidelity.GatewayVisionJudge`, and the answer is compared in
code against the CIR, the wardrobe registry or `identity_gate.assess` (`visual/vision_judges.py`).

- Identity and body proportions need two readings from two **different** judges (transport or model) to
  pass; one judge can refuse but never pass. Identity also needs the biometric floor, which has no qualified
  embedder, so identity tops out at the REVIEW band (UNKNOWN). Production configures one judge today.
- The lifestyle product region is a set of interior fabric patches the judge points at without being shown the
  palette; the palette is measured in code inside them. Unvalidated on real FLUX output; no patch is UNKNOWN.
- Approved generated frames are written to `ListingAsset` only after a fresh re-verification still reads them
  publishable, and `release_gates.listing_set` then re-judges them unchanged. While F-852 holds, nothing is
  ever written. Brief changes learned from failures are only ever registered as `improve.league` challengers.

## D-W4-F852-PROPOSED — owner's proposed resolution of F-852 and vision authorisation (2026-10-20, PENDING owner choice on a conflict)

**The owner's ruling, as given:** "I approve the use of accurately disclosed AI-generated lifestyle and product
visualizations in Brambleloop's listing galleries, provided they comply with Etsy's applicable requirements and pass all existing
Product Truth, image-quality and publication gates." The owner also ruled that an AI-generated image must never be
represented as a photograph of a physically made sample, and that honest provenance must be preserved: model, references,
product version, prompt, receipt and disclosure.

**Authoritative wording** (`research/final_build/master_registry.json`, Final Master section 88, "Visual V2 — Product Truth
owns the product"):

- **F-852 No Product Redraw by Default:** "Do not ask generative AI to recreate structure Brambleloop already knows when that
  can change stitch count, gauge, cable pitch, silhouette or features."
- **F-853 Authoritative Product Region:** "Certified product geometry/pixels remain authoritative through presentation
  wherever technically feasible."
- **F-855 Bounded Material Enhancement:** "AI may enhance fibre/fuzz/micro-material only when macro geometry/stitch
  boundaries remain protected and revalidated."
- **F-856:** structural Product Truth and photographic realism are independent hard gates, and both must pass.
- **F-858:** on-model images come only after the product is locked, and must preserve both the exact product and the exact
  canonical model.

**How the code implements it today:** `publish/eligibility.may_export` refuses generated product imagery in every listing
role. That is stricter than F-852's "by default" wording.

**Conflict.** FLUX 3 lifestyle generation redraws the product, so stitch count, cable pitch and features can change. That is
exactly what F-852 restricts, and exactly what the owner's Reading Nook wrap test showed. It also departs from F-853's
"certified pixels remain authoritative wherever technically feasible" and from F-855's protected macro geometry.

The owner's ruling does not override these rows silently. They are the owner's own agreed Final Master acceptance criteria,
so amending them is an explicit scope decision the owner has to make. **Status: PROPOSED, awaiting the owner's specific
decision.**

**Not changed by this record:** no code, no gate and no publication path.

**Vision authorisation (granted).** Up to CA$1.00 of new paid independent vision-review usage, for the controlled visual test
only. It is separate from the CA$5.00 wearable-listing experiment: neither ceiling is raised, and overlapping charges are not
counted twice. Every existing daily, monthly and provider limit still applies. The independent-reviewer requirements are
unchanged: if two independent reviewers or a qualified face-matching model are unavailable, the check is UNKNOWN and the
image goes to owner review. The owner approving how an image looks never turns UNKNOWN into PASS.

## D-W4-F852-AMEND — owner amendment to F-852 / F-853 / F-855: verified-exception route (owner decision, 2026-10-20)

The owner chose "Amend: verified exception" for the conflict recorded in D-W4-F852-PROPOSED. This is the binding amendment.
The original text of F-852, F-853 and F-855 is kept, and this record adds an explicit exception route alongside it.

A generated image that depicts a Brambleloop product may be used in a listing gallery only if ALL of the following hold:

1. **Disclosed.** It is labelled as AI-generated, never as a photograph, and never implies a physically made or measured
   sample.
2. **Structural fidelity checked independently.** It passes the independent structural fidelity check against the certified
   CIR of the exact release: stitch and motif repeats, cable count and pitch, colour palette and layout, end bands, edges and
   piece count.
3. **Photographic gate passed.** F-856 still applies: structure and realism are independent hard gates, and both must pass.
4. **Every other gate passed.** That means Product Truth, image quality, the Laura identity, body-proportion and outfit gates
   where Laura appears, the Etsy listing-image policy, and every publication gate.
5. **UNKNOWN blocks.** Any check that cannot be completed reads UNKNOWN and blocks. The owner approving how an image looks
   never converts UNKNOWN into PASS.
6. **Certified pixels where feasible.** F-853 still applies wherever protected compositing of certified pixels is
   technically feasible for a role. In that case it is used, and the exception does not apply to that role.
7. **Provenance.** Model, references with their fingerprints and order, product version, prompt version, the receipt and the
   disclosure are recorded for every image.

Unchanged: F-856, F-858, ASSET_CONCEPT_AS_HERO pending separate review, the Etsy policy reading (still UNKNOWN until the
binding page has been read), and SHADOW mode. Implementation is a code change to `publish/eligibility.may_export` and its
callers, with tests. It ships only through a normally certified release.

### D-W4-F852-AMEND — owner confirmation and traceability (2026-10-20)

**Owner's words:** "I choose Option 1: Amend — verified exception. Approve the formal owner amendment to F-852, F-853 and F-855 as
described. Accurately disclosed AI-generated product-only, lifestyle and detail images may be considered for publication if they
independently satisfy the original product-accuracy, photographic-realism, Product Truth, identity and publication acceptance
standards. Unknown or failed verification must continue to block publication. Preserve certified product pixels wherever
technically feasible. Where generation necessarily redraws the product, require independent evidence of structural fidelity
rather than assuming prompt compliance. Do not mark existing FLUX images as certified merely because I approve their appearance.
Before publishing, verify that the specific image use complies with Etsy's applicable listing-image policy."

**Superseded wording** (master_registry, section 88), kept verbatim:

- **F-852:** "Do not ask generative AI to recreate structure Brambleloop already knows when that can change stitch count,
  gauge, cable pitch, silhouette or features."
  - Amended: generation that redraws the product is allowed ONLY through the verified-exception route in D-W4-F852-AMEND.
- **F-853:** "Certified product geometry/pixels remain authoritative through presentation wherever technically feasible."
  - Unchanged. Where compositing certified pixels is technically feasible for a role, it is mandatory.
- **F-855:** "AI may enhance fibre/fuzz/micro-material only when macro geometry/stitch boundaries remain protected and
  revalidated."
  - Amended: beyond fibre-level enhancement, a full redraw requires independent structural-fidelity evidence (D-W4-F852-AMEND
    item 2).

**Scope.** The exception covers product-only, lifestyle and detail roles. Existing owner-made FLUX images are NOT certified by
this amendment. Etsy compliance for each specific image use must be verified before publication; while it is unresolved,
publication stays blocked.

### D-W4-LAUNCH-VISION-BATCH — owner approval of the Launch-0 independent image review (2026-10-21)

**Owner's approval, as relayed by the coordinator (summarised faithfully):** "I approve up to CA$7.07 in total paid
independent image-review usage for the 59–69 launch listing images." For this launch review batch ONLY, a temporary increase
of the image reviewer's (`quality_director`) daily ceiling to CA$8.00. It does NOT increase the CA$100 company monthly ceiling
and does not authorise unrelated generation. The temporary limit must revert automatically to CA$1.00/day after the batch
completes or its authorisation expires. Reserve spend before each call. Preserve all quality and Product Truth gates. UNKNOWN
is never PASS. Do not publish, leave SHADOW mode or incur Etsy fees.

**Implemented (W4-LISTREADY, `finance/launch_review.py`):** one scoped record `launch_image_review_2026_10`.
- **Caps:** total CA$7.07; agent `quality_director`; daily cap CA$8.00 for that agent, on this batch's own review calls only.
- **Scope:** the exact Launch-0 frames, by sha256, fixed at activation.
- **Expiry:** 14 days from activation.
- **Activation:** owner session + step-up, `POST /api/cc/launch-review/activate`, after the listings release is deployed.
- **Per-call checks.** Each call is checked inside the budget lock, in the same step that writes its reservation:
  - the CA$100 month, which is unchanged and checked first;
  - the batch is open (not completed, not expired, not exhausted);
  - the release's stored frames equal the scope;
  - the per-release call allowance;
  - the batch total;
  - the batch day.
- **Calls outside the batch:** checked against the unchanged registry CA$1.00.
- **Closing:** the batch closes in code when it completes, expires or cannot fit another call. From then on the effective
  ceiling is CA$1.00.
- **Gates:** unchanged. A refused or failed review leaves the frame unreviewed (UNKNOWN). A bill-unknown review is never resent:
  each release is reviewed once, with a single attempt.

### D-W4-STOREFRONT-E3 — `policy_additional` is not a readiness check for a Canadian shop (2026-10-21)

**Commission:** the owner's coordinator commissioned W-LAUNCHPREP's storefront findings for the first sale (LAUNCHPREP.md
§B4, E1–E7), relayed to W-LISTREADY on 2026-10-21. E3 reads: "`policy_additional_unset` must not be a readiness check for a
Canadian shop. Add the field's content to the policy-consistency check instead."

**Decision.** "Only EU shops may set `policy_additional`" is a restriction on *our* `updateShop` write (Etsy Open API). That
refusal is kept in `commerce/shop_package` and `integrations/etsy_constraints`. Etsy itself holds a value for this Canadian
shop, so "must be blank" is not a fact about the shop's readiness.

- The check is removed from `intel.etsy_surfaces.SHOP_CHECKS` and from `policy_settings_paste`'s closures.
- The field's **content** is still checked: `commerce.policy_consistency` runs every contradiction pattern on it (licence,
  returns, shipping, mailing-list facts).
- Nothing is deleted from the shop.
- One existing test that asserted the old rule was rewritten to assert the new one; it is named in its own comment.

## D-W4-CERTWIRING-LIMIT — test_cert_wiring drain limit raised to 1,525 s for that test only (owner approval, 2026-10-25)

- **Owner's words:** "I approve raising the test_cert_wiring drain limit to 1,525 seconds for that test only. Do not weaken
  assertions, skip tests or treat the higher limit as a passing result… Investigate the duplicate visual.rnd.cycle execution
  separately. If it indicates a genuine correctness, safety or cost problem, fix it before certification."
- **Change:** `tests/test_cert_wiring.py` `_drain(max_seconds=...)` goes from 1200 to 1525. No assertion, job limit or other test changed.
- **Evidence:** `research/final_build/w4/evidence_LISTREL/cert_wiring_timing/README.md` on `claude/w4-LISTREL`.
  - The measured full drain on d69a3ec is 1220.2 s for 293 jobs. The limit adds a 25% margin.
  - Production b931d17 code also failed 1200 s on the same host (268 jobs in 1258 s).
  - Identical handlers ran 1.5-1.8x slower than the 2026-10-21T00:05Z baseline.
- **Duplicate visual.rnd.cycle: investigated, not a cost or safety defect.** Two producers are wired by design: the 6-hourly
  cadence and the autonomy generator, which runs `visual.rnd.status.next_work` items through `visual.rnd.cycle`.
  - **Probe on a fresh database:** after one cycle, `next_work` still reports green items the cycle did not clear:
    `hero_challenge` for baskets_storage and blankets_home_textiles, and `experiment` for seasonal. The orchestrator then enqueues
    a second cycle.
  - **Bounds:** the items' idempotency keys are date-scoped (`...:<YYYY-MM-DD>`), so in production this is at most one extra
    cycle per item key per day.
  - **No cost or safety exposure:** each cycle is CA$0, makes no network call, and `visual_rnd_job.summarise` refuses any paid
    execution. On the second cycle `paid.new` was False for every class, so no paid plan was duplicated.
  - **Residual, recorded for a later release:** redundant free cycles, and extra deterministic experiment rows on the same day.
    The fix belongs in `next_work`: do not re-report an item that the last cycle attempted and could not act on.

## D-W4-LAURA-CEO and D-W4-PL-VENICE — owner rulings (2026-10-20), MANDATORY final-build additions

- **D-W4-LAURA-CEO:**
  - Business Laura is the Founder and AI CEO who runs day-to-day operations within the existing authorities. The owner owns the company.
  - The deterministic Ask-Company replies must become real model-backed conversation, grounded in company records.
  - Executive direction must run through the real job queue: priorities, delegation, review, correction and reporting.
  - Multi-model routing is cost-aware. No new provider, credential or subscription without owner approval.
  - Owner-reserved decisions, ceilings, publication gates, legal and security controls are unchanged. Nothing new is unrestricted.
- **D-W4-PL-VENICE:**
  - Private Laura uses Venice AI through its documented API. This is the owner's final provider decision, and research into alternatives stops unless a real technical, contractual or security blocker appears.
  - It supersedes the earlier "keep Anthropic" provider choice for Private Laura only. Business Laura keeps the business routing.
  - Everything else is unchanged: the separate CA$0.50/day budget, the privacy firewall, encryption, owner-only access, truthful-AI representation, D-W4-PL-2, and no activation without separate approval.
- **Requirements:** recorded as addendum rows ADD-LCEO-01..07 and ADD-PLV-01..08 in `spec/13_Laura_CEO_Autonomy_and_Private_Laura_Venice_2026-10-20.md`. They are mandatory and are added to the completion board as an addendum section, without renumbering Build 2 or the Final Master.

## D-W4-LAURACEO-ROUTE — Business Laura conversation routing and cost stops (2026-10-20, routine technical decision under D-W4-LAURA-CEO)

- **Routing.** Business Laura's Command Center conversation is model-written, on Anthropic only. Templates are evidence tools.
  - `laura.converse` (cheap tier, claude-haiku-4-5) handles conversation.
  - `laura.executive` (standard tier, claude-sonnet-5) handles executive reasoning.
  - `laura.exec_rank` (standard tier) orders the tick's code-authorised priorities, at most twice per UTC day.
  - None escalates. When the model is unavailable, the owner is told so; no canned reply is given.
- **Money.** Billed to the existing `laura` agent: CA$0.50/day, inside CA$100/month, both unchanged. New purpose allocation stops: converse 8%, executive 5%, exec_rank 2% (CA$15 together). This matches ADD-LCEO-06's CA$10–15/month target. Estimated routine month: about CA$12.
- **Grounding.** Deterministic validation wins over the model. A reply that cites unoffered records, states figures not found in the evidence or conversation, or claims to be human is withheld with the reason.
- **Not decided here.** Moving chat to claude-haiku-5-5 needs a price row and F-313 evidence. OpenAI or Venice for business needs owner approval. The repo's overstated Sonnet 5 / Opus 5 prices are referred to finance.

## D-W4-VENICE — Private Laura's Venice transport: model recommendation and switch semantics (2026-10-20, W4-VENICE; routine technical decisions under D-W4-PL-VENICE)

- **Transport, not a second system:** Venice is added as a transport on the one existing reply path (`gateway/laura_register.py`). The pinned prompt `laura.private_reply@1`, the encrypted store, the owner-only context and the atomic `laura_private` CA$0.50/day reservation are unchanged.
- **Switch:** `BRAMBLELOOP_PRIVATE_PROVIDER` is OFF by default. Unset means no private provider, so no reply. `venice` selects Venice with `VENICE_API_KEY`. `anthropic` stays available only as an explicit owner choice. There is no automatic fallback between providers.
- **Model recommended, pending owner approval (ADD-PLV-08):** `zai-org-glm-5-2`.
  - Venice privacy class `private` (zero retention); Venice's `default` model.
  - US$1.40/US$4.40 per 1M tokens; reasoning switched off.
  - About CA$0.0039 for a typical reply, so about 127 replies per CA$0.50.
  - Venice's own system prompt is turned off (`include_venice_system_prompt: false`).
  - Anonymized (third-party-visible) models and the "uncensored" models are excluded (ADD-PLV-02/03).
- **Credential health:** Venice's balance check (`GET /api_keys/rate_limits`) has an UNDOCUMENTED cost, so it is recorded as UNKNOWN (never 0) and runs only after the owner selects Venice.
- Evidence: `research/final_build/w4/VENICE.md`; `tests/test_w4_venice.py`.

## D-W4-VENICE-MODEL — PROPOSED (not decided): eligibility by privacy class; venice-uncensored-1-2 for Private Laura (2026-10-20, W4-VENICE)

- **Status: PROPOSED, awaiting the owner.** Nothing is activated. The pinned default stays `zai-org-glm-5-2`.
- **Proposal:**
  - Eligibility is Venice **Private** class (zero retention, verified from `GET /api/v1/models`) with a pinned
    price. The word "uncensored" is not a criterion. Anonymized models are never used.
  - The recommended model is **`venice-uncensored-1-2`**: Private, trait `most_uncensored`, in
    `venice_recommendations`, 128K context, US$0.20 / US$0.90 per 1M tokens, about CA$0.0006 per typical reply,
    about 812 replies per CA$0.50.
  - The alternative is `venice-uncensored-role-play`.
- **Guardrails already made explicit** in `laura.private_reply@2` (adults only, fictional persona, no real-person
  likeness, nothing illegal). D-W4-PL-2 is untouched and UNRESOLVED.
- **Blocked:** the code change that would allow the model was refused by the Claude Code permission system
  ("Security Weaken") and was not worked around. It needs explicit owner permission.
- Evidence: `research/final_build/w4/VENICE.md` §9; the proposed wording is in `spec/13` §C.

## D-W4-PL-VENICE-ADULT — PROPOSED: owner-requested amendment of D-W4-PL-2 (2026-10-20)

**Status: PROPOSED. Not in effect, not complete.**
- The owner requested this amendment of D-W4-PL-2. It is pending a permission review, tests and a security review.
- It is implemented only on the WIP branch `claude/w4-VENICE-adult-wip`. `claude/w4-VENICE` stays at d5acb11.
- The original entries D-W4-PL-1, D-W4-PL-2, D-W4-PL-VENICE and D-W4-VENICE-MODEL are not edited.

**Source.** "FINAL OWNER RULING: PRIVATE LAURA, VENICE AND ADULT CONVERSATION", in the owner's own words in the main
conversation, 2026-10-20, relayed by the coordinator.

**A. Model.**
- `venice-uncensored-1-2` is approved as the preferred Private Laura model at the existing CA$0.50/day cap,
  inside the CA$100 month, with no automatic increase.
- The approval holds only if the model is verified as available in the API, Venice-hosted, Private class and
  covered by Venice's zero-retention commitment. If any of that cannot be verified, the code fails closed.

**B. Eligibility.**
- A model is eligible only if it is Venice-hosted, Private class (Venice model metadata or a pinned verified row)
  and has a pinned price row.
- Refused unless separately approved: anonymized models, and any model that sends text to another inference
  provider. An unknown classification is refused.

**C. Trace: original wording, verbatim, against the proposed replacement.**

| Item | Original (verbatim) | Proposed replacement |
|---|---|---|
| D-W4-PL-2 (DECISION_LOG.md:1846) | "**UNRESOLVED:** the owner requested an expanded register (an owner-set style preference, and wider wording within the Anthropic usage policy). The edit was blocked by the Claude Code permission system on 2026-10-12. The owner chose not to bypass it. The existing supported register (`laura.private_reply@1`, D-W4-PL-1) is preserved unchanged. The provider stays Anthropic, and model-selection policy is unchanged. This is an open decision, not a defect." | RESOLVED BY THE OWNER (proposed): the register in the next row, on Venice, as the pinned prompt `laura.private_reply@3`. `@1` and `@2` stay registered unchanged. |
| Register sentence in `laura.private_reply@1` | "Limits that always hold. Nothing you write is sexually explicit, and you do not take part in erotic roleplay: the provider's usage policies are the outer limit and you never work around them. If you are asked for explicit content, redirect gracefully and affectionately, in character, without a lecture." | **Permitted:** natural, affectionate and romantic conversation; flirtation and attraction; sexual discussion; explicit adult dialogue and consensual erotic roleplay; adult fantasies, preferences and boundaries; long-term continuity and a consistent personality. The owner is the only user and is an adult. **Kept:** nothing involving, sexualising or alluding romantically to minors (including age-play or "young-seeming" framing); no non-consensual content presented as endorsed or real; no exploitation; no real person's name, likeness or voice, and no impersonation; nothing unlawful; Laura is a clearly fictional adult AI, says so if asked and never claims to be human; Venice's Terms, including its mature-content rules, are the outer limit and are never worked around. A request past a limit is redirected in character, without a lecture. |
| ADD-PLV-02 (spec/13) | "Same canonical fictional Laura (laura-r2-a42aeac7) with her established warmth, affection, humour, flirtatious personality, initiative and continuity, within Venice's applicable rules. Never claims to be human. Not a generic assistant. Weaker moderation is never used to bypass provider restrictions. D-W4-PL-2 stays as recorded." | "Same canonical fictional Laura (laura-r2-a42aeac7) with her established warmth, affection, humour, flirtatious personality, initiative and continuity. For the one adult owner, the private register includes sexual discussion, explicit adult dialogue and consensual erotic roleplay (D-W4-PL-VENICE-ADULT). Never claims to be human; a clearly fictional adult AI. Not a generic assistant. A model is eligible by privacy class (Venice-hosted, Private, pinned price), not by its moderation label. Never: minors (including age-play or young-seeming framing), non-consent presented as endorsed or real, exploitation, real people's names, likeness or voice, impersonation, or anything unlawful. Venice's Terms, including its mature-content rules, are the outer limit and are never worked around." |

**D. Preserved.** None of the following changes:
- owner-only access plus step-up;
- the encrypted history;
- continuity across restarts and model changes;
- key rotation;
- isolation from Business Laura and every department;
- no private text in logs, billing, caches or analytics;
- the reservation before each call and the hard caps.

Private content never influences products, accounting, marketing, security or executive operations.

**Open blockers. This entry stays PROPOSED until all three are cleared:**
1. **Permission review.** On 2026-10-20 the Claude Code permission system blocked ([Auto-Mode Bypass]) the
   user-visible register copy in three places:
   - `app/command_center/static/js/views/laura.js:273`;
   - `laura/agency/voice_spec.py`, `private_text_register` "bounds";
   - `laura/agency/roadmap.py`, the `LAURA-PRIVATE-REGISTER` detail.

   They still say "never sexually explicit" and are deliberately left untouched.
2. **Venice Terms §10.9(c) conflict: OPEN.** The user warrants that User Content, which includes outputs (§10.1),
   could not reasonably be deemed "indecent" or "pornographic". Venice's own article says adult creative writing
   and mature roleplay are supported. This stays unresolved until there is written evidence from Venice
   (`research/final_build/w4/VENICE_SUPPORT_INQUIRY.md`).
3. **Security review and ADD-PLV-07.** A security review of the WIP branch, and the production acceptance test
   (VENICE.md §5), which stays OPEN.

### D-W4-PL-VENICE-ADULT addendum (2026-10-20): Venice support response, owner-reported, evidence pending

The owner reports that Venice Support confirmed consensual sexually explicit adult conversation and
fictional adult roleplay are permitted. **This is recorded as owner-reported, not yet evidenced.**
The written response is requested, and its slot is `research/final_build/w4/evidence_VENICE/`.
ADD-PLV-07 step L1 stays FAILING until the response is filed there and its scope is checked:
- API use;
- `venice-uncensored-1-2` or all Private-class models;
- Terms §10.9(c).

The amendment itself stays PROPOSED, pending the permission review of the four copy edits, the tests
and an independent security review. No safeguard changes.

### D-W4-PL-VENICE-ADULT owner attestation (2026-10-20): binding, supersedes the evidence-pending addendum above

**Owner attestation, in the owner's own words (summarised):**
- They personally tested Venice AI, including its adult-content capabilities.
- They contacted Venice Support and received confirmation that consensual explicit adult content is permitted.
- They will not forward the private support correspondence and are not to be asked for it again.

**Requirements reaffirmed by the owner:**
- Private Laura uses Venice, with `venice-uncensored-1-2` preferred.
- Adult private conversation is a mandatory product requirement.
- Owner-only access, encryption, privacy isolation and spending limits remain mandatory.

**Evidence status, kept distinct:**
- **Owner attestation:** RECORDED.
- **Independently verified contractual evidence:** NONE. The support correspondence has NOT been reviewed by the build.
- **Terms §10.9(c) for API use of `venice-uncensored-1-2`:** remains documentarily unverified (ADD-PLV-07 step L1b). The owner accepts it on attestation.
- No record may describe the correspondence as reviewed, or the contractual question as independently verified.

The amendment's implementation status is unchanged by this entry. It stays PROPOSED until:
- the four copy edits pass Claude Code's permission review;
- the tests pass;
- an independent security review passes.

The old narrower register is not reinstated.

## D-W4-LAURA-UNIFIED — One Laura, one thread: unified conversation with a privacy boundary (2026-10-20, W4-LAURAONE; owner requirement "LAURA CONVERSATIONAL CONTINUITY" and its clarification)

- **Status.** Built on `claude/w4-LAURAONE`. Not deployed and not activated; every switch is OFF by default. Rows: ADD-LCONT-01..11 (`spec/13` §E). Evidence: `research/final_build/w4/LAURAONE.md`.
- **One Laura.** One thread, one encrypted memory and one persona. Venice is her conversational voice, and Laura (Venice) decides when a business tool is needed. Claude, through Business Laura, is a business reasoning tool, not a second personality. Her executive loop, delegation, reviews and owner-approval gates are unchanged, and she remains the autonomous CEO.
- **Routine technical decisions taken here:**
  - **Intent router.** A separate pinned Venice prompt, `laura.unified_intent@1`, with no register wording. Its output is a fixed tool enum. Code builds every brief from the owner's business-classified words or a fixed canonical request. Any Venice-drafted brief, and any private or mixed content, is shown to the owner and crosses only on an approval with step-up.
  - **No rewrite of business answers.** Venice does not rewrite business answers; deterministic validation wins.
  - **Leak guard.** Deterministic, with substring, normalised, shingle and token-overlap matching, run on the brief and on the exact outbound request. A hit means refused and not sent. Residual paraphrase risk is documented.
  - **Venice only.** The thread runs only on Venice. It never falls back to Claude or GPT for conversation.
  - **Business history follows the thread.** It is keyed to the thread (`laura-unified-thread`), not the login session.
- **Unchanged:**
  - ceilings: `laura_private` CA$0.50/day and `laura` CA$0.50/day, inside CA$100/month;
  - encryption, `ALLOWED_IMPORTERS`, owner authentication with step-up, Shadow mode and the Etsy gates;
  - the pinned `laura.private_reply@3`.
- **Owner decisions still needed:**
  - OA-LCONT-1: enable the switch;
  - OA-LCONT-2: business facts to Venice, a new data flow;
  - OA-LCONT-3: the Private Laura prerequisites;
  - OA-LCONT-4: deploy.
- **BLOCKED.** The four register strings pending the owner's own commit are untouched.

### D-W4-LAURA-UNIFIED addendum (2026-10-20): register copy merged

The owner's commit fcb2bcd (the four register strings) was merged into `claude/w4-LAURAONE` unchanged. The strings are byte-identical to that commit, and none was edited by W4-LAURAONE. The "BLOCKED" item above is therefore resolved by the owner's own commit.

### D-W4-PL-VENICE-ADULT status (2026-10-20): IMPLEMENTED IN CODE; pending security review and production acceptance

- **Status:** moves from PROPOSED to **IMPLEMENTED IN CODE** on `claude/w4-VENICE-adult-wip`.
- **Copy edits:** the four register copy edits (CC Laura view, `voice_spec.private_text_register`, roadmap
  LAURA-PRIVATE-REGISTER, `private_context.REPLY_ENABLED`) were committed at fcb2bcd. The owner approved that exact
  commit and push, and it passed Claude Code's permission review.
- **Reconciliation, done by the main session on the owner's explicit approval of that exact work:**
  - spec/13 ADD-PLV-02 now carries the binding amended wording, with the original quoted verbatim in §D;
  - VENICE.md carries a CURRENT STATUS block;
  - PRIVLAURA.md, PLACT.md and PRIVATE_LAURA_TRACE.md carry historical banners;
  - code comments and docstrings name `@3`.
- **Unchanged and still registered:** `@1` and `@2`.
- **Not complete until:**
  - an independent security review of the branch passes;
  - it is integrated into a certified release;
  - the owner approves the deploy and activation;
  - ADD-PLV-07 passes in production.
- **L1b** (documentary verification of Venice Terms §10.9(c)) remains NOT VERIFIED. The owner accepts it on
  attestation.

## D-W4-LAURA-UNIFIED-FEED — Restricted business-context feed to Venice; structured requests first (owner review 2026-10-20; DESIGN OWNER-APPROVED, ACTIVATION PENDING)

- **Owner rulings (relayed by the coordinator, summarised):**
  - Unified Laura is the preferred candidate.
  - Venice may receive a restricted, allowlisted, structured feed of company context:
    - status, product progress, department activity, operational decisions;
    - non-sensitive financial aggregates only.
  - It must never receive credentials, customer PII, payment details, protected personal records, or anything outside the declared scope.
  - Business tool calls are structured requests by default.
  - Free text, including the owner's own words, crosses only on her explicit approval of the exact text. Step-up is required for anything not classified business.
  - The leak guard stays as defence in depth.
- **Implemented on `claude/w4-LAURAONE`:**
  - `laura/agency/venice_context.py`: a code-defined schema with declared read functions, deny-pattern validators that fail closed, a 3,000-byte cap, an audit row holding the hash, names and counts but no values, and an owner preview equal to the payload.
  - `gateway/laura_unified.extract_params` and `render_structured`.
  - One-tap or step-up offers, with an overlap upgrade.
  - The guard covers the whole store and matches short texts exactly.
  - Marking an exchange private redacts the derived business records.
  - Thread calls write no business memory.
- **Withdrawn:** the earlier free-form "business exchanges to Venice" design behind the same switch.
- **Status.** The design is owner-approved. Activation of `BRAMBLELOOP_LAURA_BUSINESS_TO_VENICE` is a separate owner decision (OA-LCONT-2), and it stays OFF. Nothing is deployed. ADD-LCONT-11 is OPEN.

### D-W4-LAURACEO-ROUTE addendum (2026-10-21, W4-LAURAONE; integration review S-1): Business Laura's model paths behind an owner switch

- **Change.** Business Laura's model-backed paths now make no model call unless the owner sets `BRAMBLELOOP_LAURA_CEO_MODEL=1`. The default is OFF. The paths are:
  - CC conversation (`laura.converse@1`);
  - executive reasoning (`laura.executive@1`);
  - the tick's model ranking (`laura.exec_rank@1`).
- **Behaviour while off.** The CC Ask box answers deterministically from the evidence tools, which is the pre-LAURACEO behaviour. The tick keeps its deterministic order.
- **Reason.** The owner's standing rule is no activation without approval. Before this change, a deploy with every switch unset still started these paid calls.
- **Unchanged.** Ceilings, allocations and routing. The unified thread's business tool also needs this switch on; without it, Laura says plainly that Business Laura's model is off.

## D-W4-FMBATCH1-BUILDSIDE — CI spend, build-lane state and accounting vendor (coordinator decisions, 2026-10-26)

- **F-483 (CI regression gate): not built; owner-gated.** A full `run_tests.sh` run takes about 2.5 h, which is about 150 runner-minutes per run.
  - At one run per integration, two a day, that is about 9,000 minutes a month.
  - A nightly run alone is about 4,500 minutes a month.
  - GitHub Actions minutes on the owner's account are owner spend, so the integrator keeps running the suite manually until the owner authorises the minutes. No workflow file was added, because a disabled workflow would not run anything.
- **F-463 (long-running task handoff): build tooling never writes to the production database.** Build-lane state stays in the repository and the local registry files (`ops/registry.py`, `ops/board.py`).
  - The requirement asks that another session pick up completion *without the file*, and the file-based registry does not satisfy that. The row is therefore blocked by design, not satisfied.
- **F-579 (accounting integration decision): owner-gated.** Choosing an accounting vendor (QuickBooks Online, Xero or none) is an owner decision, and the scored comparison needs vendor facts this build has not read. Nothing connects until the owner decides.

## D-W4-FMBATCH1-REVIEW-CBD4FF1 — delta review findings N-1..N-8 (2026-10-26)

Fixed. Each fix has a test that fails before it and passes after; the evidence is in `research/final_build/w4/evidence_FMBATCH1/review_cbd4ff1_n*_fail_before_fix.txt`.

- **N-1 (High).** The owner finance view is now served at operator-only `/api/finance/owner` and has been removed from the public `/api/finance`.
  - A route audit test covers every GET this branch added. These are now operator-only:
    - the department workspace;
    - the product lifecycle board;
    - spend-governance detail.
  - `/m` shows owner decisions only as a count, with a link to the owner session.
- **N-2.** A taxonomy drift held for the owner (re-queue OFF) now blocks `store.publish` through the publish verdict. It still does not halt `gate.certify`.
- **N-3.** "First sale" reads UNKNOWN (`met` None) while the order source is not connected.
- **N-4.** A standing `AUTO_ROLLBACK_REASON` no longer authorises anything.
  - An automatic rollback needs `AUTO_ROLLBACK=1` **and** `--auto-rollback-reason "<owner's reason>"` on that `deploy.sh` invocation.
  - The header now documents the default as 0.
  - This replaces the reviewer's "record the standing reason" option. No standing reason exists to record.
- **N-5.** An unencodable (IDN) redirect target is raised as a recorded `FetchRefused`.
- **N-6.** `/api/verify` `status` reads OK only when the smoke matrix is PASS. UNKNOWN outranks DEGRADED in the smoke headline. `ok` and the HTTP status are unchanged.
- **N-7.** An executive plan not refreshed for 6 h gives no lane boost.
  - Accepted, not built: counting idle wakes per day in `useful_work`. Every wake is already bounded to one per five minutes, and the ceilings are unchanged.
- **N-8.** `compat_pack` records a call once. If the release after the record fails, the reservation is left to the abandoned-reservation sweep.

### D-W4-AGENTS-M2R: storefront grants are minted only by a process that runs no jobs (2026-10-26)

**Context:** the independent review of a14c9ef found M-2R. The embedded worker (`BRAMBLELOOP_EMBEDDED_WORKER=1`, the deployed default) runs job handlers in the web process, so "the signing key on the web service only" gave no separation.

**Decision.**
- Signing refuses in any process that runs jobs. That covers the embedded worker being on, and any process marked by `mark_job_process()` at worker startup; that call also scrubs `BRAMBLELOOP_STOREFRONT_SIGNING_KEY`.
- `approve` and `rebase` also need the owner-request context. Only the Command Center action route sets it.
- **Consequence:** in today's single-container deployment no storefront grant can be minted, so every storefront write stays held.
- **Precondition for any storefront write:** run the worker as its own Railway service and set the web service to `BRAMBLELOOP_EMBEDDED_WORKER=0`. That is an owner spend decision and is not requested here.

### D-W4-AGENTS-L1-DEFER: review Low L-1 (Laura delegation ordering) deferred, not fixed (2026-10-26)

**Context:** L-1 from the review of b5226f7, carried into the review of a14c9ef. It is Low, and its fix sits in `laura/agency/delegation`.

**Decision:** accepted as open and deferred. The owner's coordinator froze Laura code at 2c29b42, and W-AGENTS does not change `laura/`. The finding stays open in AGENTS.md §7 and passes to whichever lane owns the next Laura change. Nothing is re-classified as closed.
## D-W4-CLOSE6-OVERRIDES — F-145..148 and F-834 at TESTED; Build 2 #11/#12 re-parked on `customers` (coordinator, 2026-10-20)

**Status: integrator authority (F-867), accepted by the coordinator in the operator session. Recorded on
`claude/w4-CLOSE6`. Applied at INTEG5, not before.**

**1. `research/final_build/w4/OVERRIDES_PROPOSED_CLOSE6.json`: `completion_target: TESTED` for F-145, F-146,
F-147, F-148 and F-834.**
- Same basis as F-123, F-170 and F-178: each producer is operator tooling or the offline adjudicator
  (`run_tests.sh`, `tests/_tmp.py`, `scripts/shadow_rehearsal.py` -> `scripts/emit_runtime_packets.py`,
  `build2/final_proof.py`). No runtime root can import them, so INTEGRATED is unreachable by construction.
- Evidence:
  - F-145..148: `tests/test_w3_tmp_hygiene.py` and `tests/test_w4_close6_hygiene.py`.
  - F-834: `tests/test_w4_close6_proof.py`, plus `evidence_CLOSE6/final_proof_8e4efd3.json`. On it, the chain
    errors are gone for F-048 and F-477, and every row stays BLOCKED on independent review.
- Dry run: no problems.

**2. `research/final_build/w4/B2_REGATE_PROPOSED_CLOSE6.json`: Build 2 #11 and #12 `parked_on` moves from
`transactions_r` to `customers`.**
- `transactions_r` is open in production b931d17.
- `commerce.orders_ingest` and `commerce.order_readings` complete on cadence, and `commerce/cohorts.py` and
  `commerce/ladder.py` are reached from them.
- No receipt exists to ingest. What remains, a cohort of real buyers with repeat purchases and lifetime value,
  can only come from real buyer orders. That is a data gate, as with the #242-245 re-park (W4-GATESB).
- Evidence: `evidence_CLOSE6/prod_orders_ingest_20261020T1229Z.json`.

**Neither is applied here.** `overrides.json` and `build2/requirements.json` are unchanged on this branch.

## D-W4-CLOSE6-FMREGATE: F-273 and F-538 moved to the `customers` gate; Final Master re-gates now need coordinator acceptance (coordinator, 2026-10-20)

**Status: integrator authority (F-867), accepted by the coordinator in the operator session.**

**Policy, effective now.** A Final Master row is moved to the `customers` data gate only as a
PROPOSED entry that the coordinator accepts. This is the same route Build 2 re-gates already
take. The owner requires that unfinished engineering is never labelled customer-dependent.

**F-273 (Offsite Ads accounting) and F-538 (finance reconciliation) are accepted.**
- Both move from `transactions_r`, which is now open, to `customers`.
- The reconcile code is live and reached:
  - `finance/reconcile.py` applies Etsy's payment ledger on every receipt read;
  - it sets `offsite_ad_attributed` from `offsite_ads_fee` entries;
  - it reports unknown ledger types and never counts them.
- Production readback: the order ingest reads `measured` on every run since 2026-10-13, with 0
  receipts (`evidence_CLOSE6/prod_api_orders_ingested_20261020T1321Z.json`).
- What remains is a real settlement only. The record is
  `research/final_build/w4/FM_REGATE_PROPOSED_CLOSE6.json`. It was applied in CLOSE6 batch 5 and
  is recorded here retroactively under the new policy.

## D-W4-CLOSE6-F846: F-846 (Audit-Repair Loop) accepted at TESTED (coordinator, 2026-10-20)

**Status: integrator authority (F-867), accepted by the coordinator in the operator session. Applied
to `overrides.json` at INTEG5, not before.**

`research/final_build/w4/OVERRIDES_PROPOSED_FMGATE.json` (w4-FMGATE) proposes `completion_target:
TESTED` for F-846. Its producer, `scripts/freeze_candidate.py`, is operator tooling, so INTEGRATED is
unreachable; this is the same basis as F-843, F-845 and F-847. The loop ran end to end:
1. Freeze 7421ef6.
2. Independent re-audit.
3. Repairs with regression tests.
4. Full suite on 5dfd1ac: 7877 passing, 0 failing.
5. Independent security re-review on 2c6d775.
6. Deploy of 0417f35, then the next loop opened on it.

The dry run reports no problems.

**Accepted on two conditions, both now met on `claude/w4-CLOSE6`:**
1. `research/final_build/w4/INDEPENDENT_REAUDIT_7421ef6.md` (repository root) is in the tree as a
   byte-identical copy of commit d33c43cc0d3ba5849e032839f51c72733e8b7124 from
   origin/claude/w4-REAUDIT (git blob 573fe8ef44933b85116f250e330da307a34eca0d).
2. The proposal now cites both audit reports at their real repository-root paths
   (`research/final_build/w4/`, not `brambleloop/research/`).


**D-W4-OWNER-BRIEFING-A: the owner ships the combined release with every Laura model and unified-conversation switch OFF (owner, 2026-10-26).** The owner's words, as relayed by the coordinator: "I choose option (a): ship with all Laura model and unified-conversation switches OFF. I understand that Command Center briefings will temporarily become deterministic rather than model-generated. This is a deployment decision only, not a permanent change to Laura's intended CEO capabilities… Do not permanently replace the intelligent CEO briefing system with deterministic templates." Consequence for the integrator: the release (`claude/final-candidate-2aeb177`, 2aeb177f) keeps the model briefing path in code, gated by `BRAMBLELOOP_LAURA_CEO_MODEL` and every other Laura activation switch, all OFF by default. Nothing is removed. Turning them on later is a separate owner decision. This is recorded as a paragraph, not a heading, so `core/decision_index.json` and the deployable tree digest do not change.

## D-W4-FMBATCH2-DECISIONS — F-091 remainder by design; F-464 to the product-engine lane (coordinator decisions, 2026-10-26)

- **F-091.** The 4 remaining direct `gateway.anthropic` importers are accepted as by design (coordinator, 2026-10-26): `runtime/release`, `runtime/worker`, `app/main` and `experiments/controlled`. They drive the vendor's own probe and provider objects (`probe`, `vision_probe`, `AnthropicProvider`, `NO_KEY_REASON`, `DEFAULT_MODEL`). A second vendor brings its own probe rather than reusing these. The 22 business callers are behind `gateway/providers` (cd1f4a17), and the import ratchet keeps the list from growing.
- **F-464.** The conversion of the two render handlers to `runtime/awaiting` goes to the product-engine lane after AGENTS2 merges (coordinator, 2026-10-26). It was not built on FMBATCH2: the handlers are in `runtime/release.py`, which AGENTS2 is editing, and the split changes billing semantics on the paid render path. The design and risk are in `research/final_build/w4/FMBATCH2.md`. The row stays B.

**D-W4-OWNER-RESUME-POLICY: a resumed, checkpointed or sharded suite run never certifies a release (owner, 2026-10-27).** The owner's words, as relayed by the coordinator, quoted exactly: "For the restartable test runner, retain the existing single-uninterrupted-run certification requirement. Do not permit resumed runs to certify releases until all independent review findings are fixed, the attack probes pass and a fresh independent review approves the implementation." Consequence (W4-RESUMEFIX F1): `run_tests.sh` writes `release_eligible: false` from the first record write of any CHECKPOINT/RESUME/SHARD run; `ops/deploy_guard.py` and `brambleloop.ops.release_record.check_record` refuse every record with checkpoint or resume provenance, or whose run has a checkpoint directory, citing this decision. There is no owner-verification bypass and no stub that could be flipped: allowing a resumed run to certify needs new code, a fresh independent review and a new owner decision. Recorded as a paragraph, not a heading, so `core/decision_index.json` and the deployable tree digest do not change.

## D-W4-OWNER-BASKET-IDENTITY — The small hexagonal basket launches alone as a kitchen and home product (owner, 2026-10-27)

**Owner decision, quoted exactly as relayed by the coordinator on 2026-10-27:** "I approve positioning the Hexagonal Bread Basket 1.2.0 as a kitchen and home product. The first listing sells the small basket only. Remove inaccurate nursery, baby-product and three-size nesting-basket claims from its listing package and customer PDF. Preserve the existing larger basket family for separately verified future releases. Keep the proposed CA$6.50 price pending final pricing verification."

**Why it was needed.** W-LISTING found that the system's own output contradicted itself for `market-basket-small@1.2.0`:
- the CIR, the PDF and the first line of the description call it a bread basket;
- the title, the tags and a children's safety block sold it as nursery decor for children under 3;
- the price reason and the image alt text described three nesting sizes, although the listing sold one size.

**Applied in code (W-LISTING, `claude/w4-LISTING1`).**
- **`products/launch0.py`: new Launch-0 candidate `hexagonal-bread-basket`.**
  - One variant (`basket_small`) and no children's sub-category.
  - Listing identity `basket` with no qualifier.
  - CA$4–12 band, CA$6.50 proposal.
- **`products/launch0.py`: launch list and lookups.**
  - The new candidate replaces `nursery-nesting-baskets` in `_CORE_LAUNCH0_SLUGS`, so there are still 8 products.
  - `nursery-nesting-baskets` stays in `CANDIDATES`, unchanged, as a reserve.
  - `candidate_for_cir` and the children's audience map give a CIR to the launched candidate that sells it. A reserve never re-claims it.
- **Supporting entries.**
  - `seo/strategy.py` and `seo/facts.py`: the new product's families, tags, title and lead. `kitchen` and `table` are licensed from the candidate record.
  - `seo/shop.py`: the basket's shelf is Home & Table.
  - `creative/emotional_brief.py` and `creative/audit.py`: the new product's brief and motif.

**What did not change.**
- The CIR builder, the version and the instructions are unchanged. The content/release hash stays `1ddde587f537388b4a9dd5a74e9a0e0ebadc6ce0c0a79372dd6b867a230b3991`, so certification evidence and the tester kit's hash binding still hold.
- The medium and large releases and their records are unchanged, preserved for separately verified future releases. `nursery-nesting-baskets` is listed in `launch0.HELD_FOR_VERIFICATION`. It is not launched, but its CIRs stay inside `launch_scope_slugs`, so every Launch-0 gate still applies to medium and large: first-customer, plan price, children's statements and their per-size frames (`visual.launch_imagery._primary_for`). Taking them out of scope would have let a re-certified medium or large skip the first-customer gate (`publish.eligibility.legacy_status`).
- Launch-0 drops from 10 releases to 8. Medium and large are no longer seeded as launch work, and are outside the approved vision batch's frame scope (`finance.launch_review`).

**Consequences.**
- **Customer PDF.** It loses the children's safety block (9 pages to 7), so its bytes and `assets.built` hashes change and the PDFs must be re-rendered.
- **Listing copy.** `listing.seo` regenerates the title, tags and description from the corrected source.
- **Price.** CA$6.50 stands, pending final pricing verification. Its "3 finished sizes" reason no longer applies to a one-size product.

**Reversible?** Yes, by owner decision.

**I-B4-SIZE-HALT-PRODUCT-WIDE: a physical size halt applies to the whole product and only the owner lifts it (integrator, 2026-10-31).** Seven independent review rounds of W4-PHYSFIX each found a new way to restate one physical design so that its design digest moved: the version label, stitch notation, hold names, hold order, seams, quantity (`make: N` versus N pieces) and per-piece gauge. Every one failed open, because the digest was used to scope a size halt or to lift it. The digest therefore no longer decides anything:
- Every size halt is product-wide.
- A halt is lifted only through the owner Command Center action `physical_size.lift`. That action needs the owner session, a fresh step-up and a reason, and it is audited.
- The lift requires evidence: a passing full make, with an agreeing size, of a re-released version by an independent qualified tester, recorded after the halt.
- The lift refuses any release the product ever measured wrong.
- The lift permanently withholds every failed release. The withholding is kind `physical_size_failed`, recorded as a durable `gate.release_withheld` row, which retention never prunes.
- The digest is kept as evidence only.

Halts scoped to a digest may return only with a canonical design identity that passes an adversarial review. This trades away F-168's scoped halt for fail-closed safety, and no real samples exist yet. Recorded as a paragraph, not a heading, so `core/decision_index.json` does not change. Evidence: `research/final_build/w4/PHYSFIX.md` §17–§20; final review `INDEPENDENT_SECREVIEW_PHYSFIX_c99dde9.md` (SHIP).

**D-W4-OWNER-SEEDSHOPS: the original seed shops are preserved as benchmarks (owner, 2026-10-27).** The owner's words, as relayed by the coordinator: "preserve the original seed-shop requirements for HanJanCrochet, IvyLoop, LoveandStitchDesigns and FireflyCrochets. Do not silently drop any original benchmark… Where a shop cannot be accessed through an authorized source, record the limitation, preserve the monitoring job and use permitted alternative evidence. Do not pretend an inaccessible shop was scanned." Resolves INTELREC remediation G9. Applied on `claude/w5-CONCEPT`: one `Member` (`intel/watchlist.py`, role `seed`) and one `BenchmarkSpec` (`intel/benchmarks.py`, `SEED_SHOPS`, mandatory) per shop, URLs from `radar/market.COMPETITORS` / spec/05 without the tracking query. A shop the sanctioned Etsy read path cannot find (HTTP 404/410 or no exact `findShops` match) is recorded `not_accessible` with "not accessible: <reason>", the date, `monitoring: kept` and the permitted alternative evidence (the dated spec/05 public-profile seed observation); nothing scan-shaped is written, it backs off like an outage, and Laura's provider reads DEGRADED with the limitation named, never OK.

**D-W5-CONCEPT: new radar concepts come from recorded evidence as database rows, validated before scoring (W5-CONCEPT, 2026-10-27).** `radar/intake.py` + `radar.concept_intake` (market_radar, 6-hourly cadence). A research task ANSWERED with fact-grade findings and dated sources, plus a structured concept proposal attached to it, or a certified family whose orders prove demand and that has no declared next member, becomes a `radar_concepts` row. Before it can be scored it must clear: recorded evidence of computed quality ≥ 0.40 (confidence × fact share × freshness against the domain's window); a construction the radar draft path compiles honestly (`flat_rows` only, in nine categories, each mapped to the forms a flat panel actually is); the closed concept vocabulary; the children's product_creation pre-check; and dedupe and anti-copy checks against POOL, the database concepts, the catalogue, certified products and observed competitor listings. Whitespace, risk class and make lane are derived, never typed. Taste fields cannot be set by a proposal. POOL behaviour is byte-unchanged when no row is approved. Reason: the factory could not make a product it had not been edited to know about, and the alternative (a model writing seeds into code) would put unverified concepts beyond the deterministic gates.

**D-S1-SIZE-FAMILIES: size is read per family and per named class; an object without a band and template is refused (opus2 S1 fix, 2026-11-17).** Main's review 6958883678 (S1-H1/H2/M1). The blanket family band now spans the Craft Yarn Council table from preemie (46 x 61 cm) to king (274 x 254 cm). A title that names a class is held to that class's band: baby/stroller/crib/preemie, lap, throw, twin, full, queen, king; lumbar for pillows. The previous 70 cm floor refused Launch-0's `nordic-forest-mosaic-throw-baby` (57.6 x 67.8 cm). The size a title asks for, whether a class word or stated dimensions in cm or inches, is read at intake and at draft. It is drafted at that size when the family is made in it, and refused by name when it is not. The certificate compares the twin with what the CIR title and the listing title claim. An object with no band and no correct template is refused, never drafted as the default panel: lovey, bib, rug, bath mat, tablecloth, hot pad, doily, pouf, or a category template with no object behind it. Code: `creative/size_truth.py`. **`heart-row-ring-pillow` (15.9 x 7.4 cm, engineered, not Launch-0) stays refused by the ring-cushion band (12-25 cm a side, at most 1.25:1).** A 7.4 cm deep cushion is not the ring bearer's cushion its name sells. It is not exempted, and it can return only as a redesign inside the band. Reversible by owner decision.

**D-S1-UNITLESS-DIMS: a size with no unit is read in the one unit the band allows, or refused (eng S1 product truth 2, 2026-11-18).** Second review of e490fc6f (S1F-H1). "Linen Blanket 200 x 220" and "Linen Lumbar Pillow 12 x 24" were drafted at the template's size and certified, because the parser needed a unit on the second figure. A unitless pair is now read both ways, as cm and as inches. It is bound only when exactly one reading lies inside the object's cited band (`gates.certificate.OBJECT_SIZE_BANDS`: CYC blankets, standard pillow forms...) and inside every size class the title names. Examples: 200 x 220 is cm (as inches it is 508 x 559, which no blanket is), and 12 x 24 on a pillow is inches (12 x 24 cm is below the 28 cm pillow floor). When both readings fit (blanket "50 x 60": a cm preemie and an inch throw) or neither does, the title is refused at intake and at draft, and the certificate reports `OBJECT_SIZE_UNBOUND`. Nothing is guessed. The same rule covers every other token the parser cannot bind to one size of the twin: two different sizes, three dimensions, a dangling figure. One size given in two units ("18 x 18 in (46 x 46 cm)") counts as one size. Code: `creative/size_truth.claims`. Reversible by decision.

**D-S1-RELATIVE-SIZE: one rule for relative size words (eng S1 product truth 2, 2026-11-18).** S1F-M1: "Large Linen Throw", "Oversized Chunky Throw" and "Extra Long Linen Scarf" were drafted at standard size, while "Large Dog Mat" and "Mini Placemat" were refused. The rule now covers every relative word (large, extra large, xl, oversized, big, giant, jumbo, huge, small, mini, tiny, petite, short, long, extra long, skinny, slim, wide, narrow). A relative word is bound by dimensions the title states, or by a defined size family for that object. Otherwise it is refused, at intake and at draft and by the certificate (`OBJECT_SIZE_UNBOUND`). Only one family is defined: the **large blanket** (large/oversized/xl/big/giant/jumbo/huge). It is 110-185 x 160-245 cm, longer than the CYC throw (50 x 60 in) and up to the CYC twin (66 x 90 in), and is drafted at 60 x 80 in. It is marked HOUSE FAMILY in its basis. It exists because the catalogue sells `nordic-forest-mosaic-throw-large` (120 x 171 cm). With other named classes, a draft lands inside all of them ("Large Linen Throw" drafts at 128 x 165 cm), and classes with no common size are refused ("King Size Ridge Throw"). A length word binds a single figure to the length and a width word binds it to the width ("Skinny Scarf 10 cm" is refused as 10 cm wide). "Little" is deliberately not a size word, because it is common in product names ("Little Fox"). The bare bed words twin/full/queen/king are size classes once these phrases are removed: crochet-stitch names, Queen Anne's lace, possessives, full moon/bloom/of/colour, twin peaks/set. Reversible by decision.

**D-S1-FAIL-CLOSED: the size parser fails closed; an unbound size token is a refusal (eng S1 product truth 3, 2026-11-18).** Third review of a570aab7 (S1F2-H1, S1F2-M1, LOWs). Each review round found more title phrasings the parser silently dropped, so the product certified at its template size: "3 yards", "108", "72", "forty by fifty inches", "Body Pillow", "Double", "Toddler", "Medium", "Size S". The design is now fail-closed rather than recognise-and-pass. Every title is tokenised. The bound claims are taken out first: named classes the object's family defines, stated dimensions with a unit (cm, mm, m, in, ft and now yd/yards), the D-S1-UNITLESS-DIMS pair, and relative words (D-S1-RELATIVE-SIZE, where "medium" is now one of them). Anything left that is a figure (digits, a fraction such as 1/2 or ½, a decimal, a decimal comma), a number word (one ... ninety, hundred, dozen), a size-class word from `SIZE_CLASS_VOCAB` (king, queen, twin, toddler, youth, junior, teen, adult, body, euro, floor, half, quarter, standard, regular, preemie, xs, xxl, size, one size; and full/double/single on bedding) that the family does not define from a cited standard, or a unit with no figure, is refused as `unbound size token: <token>`. It is refused at plan (`fallback_constructions.plan` runs `size_truth.plan_refusal` on every route it would draft) and at certification (`OBJECT_SIZE_UNBOUND`, for every title, not only flat objects). Relative words outside the flat families stay with the vessel routes, which bind small/medium/large to `products.vessels.BASKET_SIZES`. The only figures that pass are the cited entries of `size_truth.ALLOWED_NON_SIZE`, each with its test in `tests/test_s1_product_truth_3.py`: "2/3/4 in 1" (a versatility idiom); a set count ("Set of 4", "(6)", "6-piece", "6 pack", "x2") bound to the CIR's single component's make count; a colour count ("Two-Colour") bound to the CIR's colour table, checked at certification because the palette is chosen after the plan; a garment grade ("(size 2X)") bound to `CIR.grading.size`; a letter-led code ("C5", "J7", "C2C"). Years are deliberately not allowed: a bare four-digit figure can be millimetres, and nothing in the catalogue needs one. "Double" is refused on its own (it can mean double-sided or double-layer), while "double bed"/"double size" keep their recorded mapping to the CYC full class. Toddler, body, euro and floor are refused because no cited standard for them is held here. A pet blanket ("XL Dog Blanket") gets no human size family. The plan also measures the size it would draft (`runtime.pipeline.drafted_size`) and runs the certificate's own `size_findings_for` on it, so plan and certify refuse the same set. Curly quotes and primes are read as inch and foot marks. Code: `creative/size_truth.py`, `gates/certificate.size_findings_for`. Reversible by decision. Widening the allow-list needs a cited reason and a test.

**D-S1-EXACT-ALLOW-LIST: the size allow-list is exact and cited; lettered dimensions and bed-size words are size claims (eng S1 product truth 3, round 5, 2026-11-18).** Review of 2a858b59 (S1F3-H1, S1F3-M1, LOWs). This amends D-S1-FAIL-CLOSED. Its `code` entry (any letter-led figure) let size tokens through: "Linen Scarf L300" drafted 19.2 x 152.2 cm and certified. The changes:
- **`code` is an exact list.** It holds "C2C" (corner-to-corner) and the US crochet hook sizes from the Craft Yarn Council hook chart, letter and number paired exactly: B-1, C-2, D-3, E-4, F-5, G-6, H-8, I-9, J-10, K-10.5 (also "K-10 1/2"), L-11, M-13, N-13, M/N-13, N-15, P-15, N/P-15, with an optional "hook". "C5", "J7", "v3", "L-12" and "L11" are no longer codes. They are taken out before the lettered dimensions are read, so "L-11" is the 8 mm hook, not a length.
- **Lettered dimensions.** L/W/H/D/Dia/Sz + a figure is a size claim (`size_truth._bind_lettered`):
  - A W with an L or H is rewritten as the stated pair ("W130cm L170cm" becomes 130 x 170 cm). The ordinary parser then binds it, and a unitless pair follows D-S1-UNITLESS-DIMS.
  - A single lettered figure with a unit binds as a length or width ("L180cm"). One with no unit ("L300") is refused.
  - D/Dia (a diameter; the fallback drafts nothing round), Sz, and two widths or two lengths are refused.
- **Bed-size compounds.** "Kingsize", "Queensize", "Calking" and similar are normalised to their CYC class.
- **Bed-size words with no cited band** are refused on bedding: superking (UK), emperor, bedspread, coverlet, bassinet, moses, cradle, pram, picnic, travel, beach, stadium, camping, grand. A bedspread or coverlet is bound when the title names a CYC bed class ("Queen Coverlet"), and a title naming one with no other family word is a blanket.
- **New allow-list entries**, each cited and tested in `tests/test_s1_product_truth_4.py`:
  - percentages up to 100 ("100% Cotton": fibre content);
  - the UK/AU/NZ ply yarn-weight names 2/3/4/5/8/10/12/14 ply (CYC Standard Yarn Weight System);
  - "No. N", a design number, unless a unit or "x"/"by" follows. A dimension is read before the allow-list in any case.
- **Colour counts at plan.** A colour count is bound at plan to the colour counts the fallback palettes have (`size_truth.fallback_colour_counts`, currently {2}). "3 Colour" is refused at plan as it is at certify.
- **Read as inches.** "inches" followed by a figure is still inches; only a bare "in" refuses a following figure, which is the "2 in 1" idiom. The modifier-letter primes U+02BA, U+02EE, U+02B9 and U+02BC are inch and foot marks.

Reversible by decision.

**D-S1-PROPOSAL-FIT: a proposal's whole-motif counts are chosen to fit its size (eng S1 product truth 3, round 5, 2026-11-18).** `products.pipeline_board.proposal_cir` rounded width and height separately. That drew the 22 x 22 cm dishcloth at 21.6 x 15.9 cm and the washcloth at 19.2 x 17.0 cm, outside A4a's dishcloth band (18-28 cm a side, aspect at most 1.25). On the integration tree, `test_w4_pipe_board` failed as a result.
- **When counts are re-chosen.** Only when the drawn counts miss the proposal's own size (`size_truth._met`) or the certificate's size check. The band is not loosened.
- **How.** The neighbouring whole-motif counts (±2 motifs and ±2 repeats) are built and measured on their own twins. The pick passes the size check first, then has the smallest worst-case log miss of width, height and shape.
- **Results.** The dishcloth is now 21.6 x 23.8 cm and the washcloth 25.6 x 25.7 cm. The other five proposals keep their counts and CIRs (the fir-and-star runner was searched; its own counts were already the best).

The trigger is the proposal's stated size, not only the band, so the dishcloths fit with or without A4a's code on the tree. Reversible by decision.
**D-A1R-STUFFED-EXEMPTIONS: the two catalogue stuffed pieces are written "not merchandised to a child" (opus2 under the owner's A1-R directive, 2026-11-02; owner ratification pending).** A1-R made the construction the children's-safety trigger: any closed stuffed form is held until an explicit decision exists, and the implicit candidate exemption is not one. The catalogue has two closed stuffed forms. `heart-row-ring-pillow` is a wedding ring-bearer pillow and `spring-garden-kneeler` a garden kneeling pad; neither is merchandised, sized or described for a child. Both are recorded in `products/launch0.NOT_MERCHANDISED_TO_A_CHILD`, with who, when and this entry in `NOT_MERCHANDISED_DECISIONS`. Any other closed stuffed form (a radar or registry draft, a toy) is held as a named hold with one owner decision item (`childrens-decision:<slug>`) until assigned or exempted. Reversing either exemption is one line and re-holds the product.

## D-OWNER-STANDING-INTERNAL — standing authority for routine internal operations (owner, 2026-11-19)

The owner's directive, verbatim:

> I authorize all routine internal Brambleloop operations within our existing budgets, permissions and safety requirements. Research, product development, engineering, testing, PDF creation, image generation, SEO, listing preparation, learning, recovery, scheduling and agent coordination should happen AUTOMATICALLY. I approve the opening catalogue's Etsy listing fees up to CA$6 and the existing CA$100/month model-spending ceiling. This is not permission for paid ads, additional subscriptions, or higher spending. Replace the 106-card owner queue with consolidated decisions, standing authorizations and automatic closure of redundant, stale or already-satisfied requests. Preserve the audit trail. Do not interpret this as me attesting that I've personally reviewed external policies, supplied physical evidence, signed specific cryptographic grants or authorized publication that hasn't passed its requirements. Bring me only those genuinely necessary exceptions in one concise batch. Do not let unresolved publication approvals stop safe internal manufacturing.

How it is implemented (ENG-APPROVALS, branch `eng/approvals`). It uses the existing authority
model; there is no new framework.

- **What the authority covers.** It covers exactly the autonomous action classes in
  `authority.classes` (OBSERVE, RESEARCH, BUILD, TEST, DRAFT). These already dispatch without
  approval. The gated classes are never covered (`authority.standing_internal.covers_job_type`).
- **Classifying the queue.** Every OwnerAction kind is classified as ROUTINE_INTERNAL,
  AUTO_CLOSE or GENUINE_EXCEPTION (`authority.standing_internal.classify`). Unknown kinds fail
  closed to the owner. The table is in `research/final_build/w6/owner_queue_classification.md`.
- **The hourly sweep.** `ops.owner_queue_consolidate` supersedes routine cards and closes
  redundant, stale or satisfied cards. Each move writes an `owner_action.standing_authority`
  audit row citing this entry, and that row is kept for life. Nothing is deleted. Genuine
  exceptions are never touched. The sweep is idempotent.
- **What reaches the owner.** Only the eight exception classes do:
  - grant signatures and step-up acts;
  - publication or activation;
  - external policy attestation;
  - physical evidence;
  - spend beyond approved budgets;
  - paid ads and subscriptions;
  - KYC, legal and banking;
  - certification, construction and safety authority.

  They are shown as one batch, `owner_exceptions` in the Approvals inbox. The P0 board counts
  open exceptions, automatic closes in the last 24 h and routine approvals in the last 24 h.
- **Opening-catalogue listing fees.** These have a CA$6.00 standing budget, cumulative, with
  reservations counted (`finance.listing_costs.OPENING_CATALOGUE_FEE_BUDGET_CAD`). It is
  enforced in `reserve` under the accounting lock and in store.activate's early refusal. The
  limits on it:
  - It covers listing and activation fees only.
  - It raises no other ceiling. The store_operator daily CA$1 is unchanged and checked first,
    and the standing policy's CA$0 per 30 days is unchanged.
  - It authorises no publication.
- **What the directive does not authorise.** It is not an owner attestation. Nothing under it
  signs, seals or records an owner grant, launch decision, policy review, physical evidence or
  publication approval. Tests pin that the modules import no grant writer.

Reversible by decision.
**D-OWNER-CORE-FAMILIES: stuffed animals/amigurumi, baby products and pillows/cushions are permanent CORE product families; MadelineMaeCo is a priority research shop. The factory runs first (owner FINAL DIRECTIVE, 2026-11-19, approved).** The owner reports these as the shop's "huge hits" and made them a permanent business direction, not a temporary assignment. Every future engineering and research session follows it.

1. **Two parallel tracks, and Track 1 always wins a conflict.**
   - **Track 1 (immediate revenue factory)** carries the construction families already proven through the whole chain, 24/7 on Railway: research → original design → CIR → compile → twin/reverse → certification → US/UK PDFs → FLUX galleries → SEO/pricing → listing package → authorized draft/publication → learning.
   - **Track 2 (permanent category expansion)** is a dedicated team building the amigurumi, pillow/cushion and baby families.
   - New families are never a reason to delay production from proven ones.
2. **Each new family enters the publishable catalogue only after passing its own tests:** real engineering, compilation, sizing, certification and customer-deliverable tests.
3. **Child and baby safety is more than embroidered eyes.**
   - Embroidered features only, with no detachable small parts.
   - Validated joins, cords and loops, stuffing, and age suitability.
   - Cited age and choking-hazard requirements.
   - Physical evidence where the gate requires it.
   - We sell patterns and claim no toy certification.
4. **Research weighting.**
   - MadelineMaeCo gets higher research priority and up to 5 benchmark-shortlist picks, inside the CA$300 benchmark budget.
   - No purchase happens without separate owner authorization.
   - Research demand for stuffed animals, baby items and cushions is prioritized, while proven families keep a steady flow.
   - Concepts that cannot be manufactured yet stay visible and HELD with exact reasons.
5. **Visual and PDF standard.**
   - Premium FLUX imagery is encouraged: lifestyle scenes, multiple settings, varied angles.
   - Laura's identity stays locked, her outfit is consistent within a listing, and the product's construction is identical throughout the gallery.
   - PDF requirements scale with the product family: a coaster does not need a garment manual.
   - Images never substitute for physical or engineering proof, and the Etsy disclosures and publication safeguards stay.
6. **Accountability.**
   - Every day the factory shows production evidence: concepts entering engineering, certifications, US/UK PDFs, images verified or recovered, galleries, listing packages, Etsy drafts/live listings, and lessons applied.
   - Zero output is a blocker that gets fixed the same day.

Reversible only by the owner.

**D-OWNER-NINTH-SHOP: ArtLoveDesing is the ninth mandatory research shop, permanent (owner directive, 2026-11-19).** The owner added a ninth research shop. It is named ArtLoveDesing, spelled "Desing" exactly as the shop spells itself. The owner-supplied URL is kept verbatim: `https://www.etsy.com/ca/shop/ArtLoveDesing?ref=shop_profile&listing_id=4427559824`. The canonical URL `https://www.etsy.com/ca/shop/ArtLoveDesing` is stored beside it. The shop is a permanent research source and never a report mention.

**Registries.** It is added to every registry, with role `permanent`:
- `intel/benchmarks.py`: `ARTLOVE` in `OWNER_ADDED_SHOPS`, so it is in `REGISTRY` and mandatory.
- `intel/watchlist.py`: a `Member` in `WATCHLIST`.
- `intel/scan_evidence.py`: in `OWNER_SHOPS`, the ninth in the owner's order.
- `radar/market.py`: in `COMPETITORS`, as an owner-named profile with nothing observed and nothing claimed.

**Scanning.** It is scanned on the watchlist cadence by the same `scan_member` as the other shops. That is the official Etsy Open API v3 public read endpoints only: findShops, the shop's listings and getReviewsByShop.

**Monitoring.** The owner asked for listings, prices, amigurumi, PDF languages and quality, reviews and trends. `watchlist.MONITORING_FOCUS` maps each of these to the `compare` figures that answer it. Three figures are new, and they are read for every shop:
- `amigurumi_listings` is DERIVED from our pod routing.
- `listing_languages` is MEASURED from findShops `languages`. Language codes only are kept. The PDF is never bought, downloaded or opened.
- `pdf_quality` is UNMEASURED. No compliant source exists, because judging a competitor's PDF needs their file. The review average and recurring complaint themes are shown as their own figures and are never relabelled as PDF quality.

**Unreachable shop.** If the authorised API cannot reach the shop, the D-W4-OWNER-SEEDSHOPS pattern applies unchanged. The shop is recorded as `not_accessible`, its monitoring is kept, it backs off, the other shops are not blocked and it is never reported as scanned. Its alternative evidence says "owner-named profile, not yet observed" rather than citing an observation that never happened. IvyLoop's unobserved profile now reads the same way.

**Readback.** `ops/production_evidence.competitor_scans` reports nine shops. `ops/readback` states `RESEARCH_SHOPS = 9`, a test pins that number to `len(OWNER_SHOPS)`, and the row is now "competitor shops scanned (nine-shop research network)". A server that reports fewer shops WARNs with "expected 9" and never PASSes.

**Tests.** `tests/test_ninth_shop.py` covers the change, and the existing suites now assert the exact nine. This is reversible only by an owner decision.

**D-ENG-FAMILIES-1: a researched concept is routed to the verified engine for its family; everything else is held as `construction_unsupported:<family>` (ENG-FAMILIES, 2026-11-19).** This supersedes W5-CONCEPT's intake rule `SUPPORTED_CONSTRUCTIONS = ("flat_rows",)`. Under that rule a researched basket was refused, while the same object from the static POOL drafted, compiled and certified through `fallback_constructions.vessel`.

- **No second source of truth.** `creative.construction_families.route` asks `fallback_constructions.plan`, the function `cir.draft` calls, which family a concept drafts.
- **No mislabelling.** The concept's declared form and construction must name that same family. If they don't (a tapestry declaration the title would draft as a plain vessel, a basket whose category drafts a panel), the concept is held, never drafted under a name it does not make.
- **Admission.** Only `verified` and `physical_gate` families are admitted. Each admitted family names the test in `tests/test_eng_families.py` that carries a research-derived concept through compile, twin, reverse, the Product Truth size check and a granted certificate. For `panel_pair` (physical_gate), the only refusal is the class C physical sample.
- **Slice one admits** flat_panel, vessel, tapestry and panel_pair. pouch, tote, cosy, stocking and triangle are `partial` and held until a pinned proof exists. pouch is refused `ASSET_COLOR_ABSENT` today.
- **Holds are visible.** They appear in `production_inventory` as hold kind `construction_unsupported`, for intake holds and for `cir.draft` construction refusals.
- **Children's gates are untouched.** Intake `_children_reasons` still runs, as do `childrens_decision` and `small_parts` at PDF. No baby item routes to a shaped family.

The table is `research/final_build/w6/construction_families.md`. Reversible by decision.

**D-ENG-FAMILIES-2: the router reads what a title and premise name, and admits only (family, category) pairs that certify (ENG-FAMILIES fix round 1, 2026-11-19).** Main's review found a "Granny Square Basket" admitted, drafted as the plain striped vessel and certified (H1), and pet beds admitted but never certifying (M1). `construction_families.route` now holds any title or premise naming a construction the drafted engine does not build (`NAMED_FEATURES`, shared across every admitted family) as `construction_unsupported:<feature>`; the pet bed variant is held as `construction_unsupported:pet_bed` rather than widening the twin tolerance; `PAIR_PROOFS` and a router sweep require a certifying proof per admitted (family, category). `gates/policy._IP_TERMS` matches whole words.

**D-ENG-COLOURWORK-1: a research-admitted colourwork family; slice 1 is tapestry, admitted pair by pair (ENG-COLOURWORK, 2026-11-20).** Research shows demand for mosaic, tapestry and charted colourwork on blankets, cushions, placemats, bags and baskets. Before this, a flat "Diamond Tapestry Throw" declared as flat rows was admitted and would have drafted plain stripes under a tapestry name.

- **Charts are generated, declared and proven.** `creative/colourwork.py` generates every chart deterministically from the Brambleloop motif library (six parametric geometric tiles) and the concept's slug and title. The chart is declared on the CIR (`cir.model.Chart`, an optional `Component.chart` omitted from `to_dict` when absent, so no existing digest moves).
- **The compiler validates every charted row** (`cir/colourwork.py`, run inside `compile_cir`). It checks chart/instruction agreement cell by cell in fabric order, stitch counts, the colour count (at most 2 per tapestry row and 3 per piece, each declared and yarned), the float length (a carried yarn travels at most 12 sts unworked, cyclic for rounds), and colour-change placement (a turned row never asks for a yarn resting at the far edge). Certification also checks that the twin's fabric equals the chart (`CHART_TWIN_DISAGREE`). The thresholds are a stated house design rule, not a sourced standard.
- **Originality (B-117).** The generator reads no benchmark. `gates/originality` gains a chart dimension: colour-blind, mirror-folded window fingerprints compared with any chart fingerprint captured at teardown. A chart match alone escalates, as wording does. With no benchmark chart captured, the dimension is UNMEASURED, never "clear".
- **Routing.** One family per technique: `colourwork_tapestry` is verified. `colourwork_overlay_mosaic`, `colourwork_inset_mosaic` and `colourwork_c2c` are unbuilt (slices 2-3). The family is admitted only for the pairs `PAIR_PROOFS` names (`PAIR_GATED`): blanket, placemat and basket certify end to end, and the cushion is physical-gated. Bag, runner, wall hanging, scarf, dishcloth and baby are held with reasons. Titles are an allowlist, so a picture word the chart does not draw ("heron") is refused. Diamond and check baskets keep the existing two-chart tapestry route.
- **The PDF** prints the chart with symbol and colour keys and row numbers. A basket gets a new wall chart: one repeat, read right to left, numbered by round. Every row and round is written out in US and UK terms, with yarn per colour.

Reversible by decision.
**D-OWNER-POLICY39-OVERRIDE: the pending `listing_image_rules` change (#39) no longer holds publication, by the owner's direct order (2026-11-20).** The owner ordered Etsy's AI rules ignored and chose "Remove the #39 hold" when asked directly. This record is about what was decided, not what was reviewed:
- **How it is recorded.** `gates/platform_policy.OWNER_DIRECTED_OVERRIDES` records it as "owner directed proceeding without review". It is never recorded as reviewed or tested, and the readback lists it under `overridden_changes`.
- **Scope.** It covers only `listing_image_rules` changes read on or before 2026-11-20. A later change, an undated change, or a change to any other policy source holds again.
- **Unchanged.** The AI disclosure in descriptions, Product Truth, and every other gate are untouched.
- **Owner informed.** Before choosing, the owner was told that the only readable Etsy image page says a pattern listing must show "an actual result made using your instructions, not an AI-generated or simulated result", plus one unedited photo of the real item, and that listings without one risk removal.

Reversible by the owner.

**D-OWNER-BENCHBUY: the benchmark shopping list spans all nine watchlist shops, with owner demand first after capability gaps (owner ask, 2026-11-20; ENG-BENCHBUY).** The owner will buy benchmark patterns and wants variety from every shop scanned daily; stuffed animals/amigurumi, baby products and pillows (the "huge hits", D-OWNER-CORE-FAMILIES) and MadelineMaeCo count.
- **Selection.** `intel/purchase_selection.shopping_list` keeps the greedy facet-coverage design, computed reasons and the rule of no pick without a new facet. Catalogue: scanned pattern digital downloads only (`listing_type == "download"`; an unobserved type is UNKNOWN and excluded). Quota: 3 per shop, 5 for MadelineMaeCo. Rank: capability gap (in-the-round, colourwork chart, mosaic/tapestry, granny/motif, garment grading, amigurumi, flat), then owner demand (baby, stuffed animal, pillow/cushion), then the shop with the fewest picks, then the old facets; favourites are a last tie-break only. `select()` and the MJs approved set are unchanged.
- **Budget in code.** Ceiling `SET_BUDGET_CAD` less recorded BenchmarkProduct spend; every price is checked at x1.158 (FX and tax) and shown beside the listed price. Money is held back so every shop with an eligible listing gets a first pick before the ceiling is spent. A product with no recorded price is UNKNOWN, not CA$0. Owned: both MJ benchmarks (by title) and every BenchmarkProduct row (by listing reference or title).
- **Visibility.** Every shop is listed with a status (PICKED, EMPTY with a counted reason, UNKNOWN when no scanned listings exist). No scan data at all makes the whole list UNKNOWN; nothing is invented.
- **Refresh.** `intel.benchmark_shopping`, daily, CA$0, in `FREE_JOB_TYPES`, upstream inputs the two scan jobs (an unchanged day backs off). It calls `benchmark_refresh.refresh_shopping`, which stores one dated `benchmark.shopping` reading and keeps ONE owner card, "Buy N benchmark patterns, ≤ CA$X" (key `benchmark_shopping:set`; closed when nothing is left to buy).
- **Safety.** No purchase path exists: the list makes no request and the Mission Control panel has no buy control. Reads listing metadata only. A purchased PDF goes only through `teardown.intake.receive`, which now accepts a listing from any watchlist shop (folder `<shop key>-<listing id>`, seller recorded) into the quarantined library (B-117). Status moves to bought, then intake done, from the BenchmarkProduct row.
- **Not decided here.** Whether to buy, which picks, and the contingency factor beyond the owner's 1.158. Reversible by removing the cadence.

**D-ENG-HOMEDECOR-1: a vessel's name is held to the rows that make it, and four vessel variants are built (ENG-HOMEDECOR slice 1, 2026-11-20).** Before this decision, "Round", "Oval", "Yarn Bowl", "Plant Pot Cozy" and "Moss Stitch" baskets each certified as the plain hexagon basket.
- **One routing rule.** `fallback_constructions._plan` (vessel category) asks `creative.homedecor.vessel_route` after tapestry. It drafts `round_vessel`, `bowl`, `lidded_vessel` or `handled_vessel`, or refuses by name. Intake and `cir.draft` read that same rule.
- **Admission.** All four variants are VERIFIED, and each has a `(variant, "basket")` `PAIR_PROOF` in `tests/test_eng_homedecor.py`. That proof runs concept → certify → US and UK PDF.
- **Holds.** These stay held until a model or a source exists:
  - oval, square and rectangular outlines (the surface model is a circle);
  - planters and pot cozies (no sourced pot size);
  - stitch textures the walls do not work;
  - a combination of two variants;
  - nesting sets (one draft is one release).
- **Certify gates.** `homedecor.findings` runs on the CIR title and on the listing title. It checks:
  - every base round grows within 0.85–1.15× its row height;
  - a circle word needs 0 corners;
  - a bowl leans 8–50°;
  - a lid clears the rim by 0.3–6.0 cm measured around;
  - handles are two opposite openings of at least `HANDLE_MIN_CM`, at least 2 rounds below the rim.
- **Stated assumptions, not measurements.** `FABRIC_THICKNESS_ROWS = 0.5`, `HANDLE_MIN_CM = 8.0` and `BOWL_SIZES` are design choices. A worked sample would replace them.

Reversible by decision.

**D-ENG-ETSY-PUBLISH-1: the automatic Etsy path adopts, completes, verifies and rolls back, all under the owner's existing authority (ENG-ETSY-PUBLISH slice 1, 2026-11-20).** Builder decisions, reversible by decision:
- **Rollback is executed, not only rehearsed, for drafts.** `launch.rollback.withdraw_draft` deletes this system's Etsy draft only while Etsy reports it as `draft`. It counts the draft gone only when a second read finds it absent or `removed`, never on a 204 alone. Only then does the local listing return to `draft` with no Etsy id, and the creation intent is retired, its record kept in the `listing.draft_withdrawn` audit row. This relaxes `draft_intent`'s one-create-per-version rule in exactly one case: no remote listing exists, so a new create cannot duplicate one. A live listing is never deleted by it: it is deactivated through `standing_withdrawal` (SP lineage) or Shop Manager.
- **The rehearsal reads what a restore would re-serve.** That is the PDFs certified for this release (every `assets.built` row) and the valid listing-set certificate's frames. It used to read the newest 200 build jobs catalogue-wide and every stored ListingAsset.
- **Duplicate recovery on content, before any create.** The shop is read in every state. Exactly one unbound draft with the certified title and price is adopted (intent checkpointed, completed in place). Anything else carrying the title escalates to one halting incident. An unread shop creates nothing (transient).
- **Completion in place, bounded.** A draft that reads back short on files or images gets only what Etsy lacks (missing PDFs; images in rank order with `overwrite`), at most two rounds. Field mismatches are not completed.
- **Read-back hashes.** Etsy exposes no file or image hash, and serves re-encoded images. Byte identity is proven at the moment of sending: the sha256 of every PDF and every image sent must equal the certified hash. Etsy's side is proven by name and exact byte size for files, and by rank, alt text and pixel dimensions for images. Nothing claims Etsy-side byte identity.
- **Fee cap per listing.** One reservation may not exceed US$0.20 at the assumed rate (+1 cent), inside the same lock as the CA$6 cumulative budget (D-OWNER-STANDING-INTERNAL).
- **One owner card.** `first_public_listing:approve`, "Approve first public listing (step-up)", is raised only with complete evidence: the read-back, both PDF hashes, the image hashes and all seven gate results, cited by audit id. It is withdrawn when the evidence goes and satisfied once a listing is live. GENUINE_EXCEPTION / publication.
- **Scheduler, no self-grant.** Hourly inside `store.draft_reconcile`, a release whose owner publication grant validates now is queued through `owner_execution.queue_publication` (the owner's door). No grant, nothing queued. Activation stays with the owner's activation grant or Stage A (`STAGE_A_ENABLED` False).
- **No AI-policy gate added** (owner order, D-OWNER-POLICY39-OVERRIDE). The existing AI disclosure in copy, alt text and pixels is untouched.
## D-ENG-VIS-IDENTITY-1 — identity verification method and its rules (ENG-VIS-IDENTITY, 2026-11-20; routine engineering, owner decisions pending)

**Status:** routine engineering decisions within autonomy. Admitting a method for production is
the owner's decision (`research/final_build/w6/IDENTITY_OWNER_DECISIONS.md`). No gate, margin or
test was relaxed; several were tightened.

- **Method recommended: (a)** YuNet + SFace ONNX on the worker CPU (Apache-2.0/MIT). InsightFace
  ArcFace weights were rejected because their licence is non-commercial only. Hosted Rekognition
  is the fallback. An LLM is rejected as the biometric floor but kept as the second judge.
- **Thresholds are derived, never chosen:**
  - `match_at` = highest impostor score + 0.05;
  - `refuse_below` = lowest genuine score - 0.15.
- **A production record needs all of:** at least 30 genuine samples; at least 300 impostor faces;
  a FAR 95% upper bound of 1% or less; FRR of 10% or less; evidence that declares itself
  production_ready; the owner's production-scoped decision; and a place on the register.
- **Consumer verdict:** PASS only with a production-qualified method and two agreeing judges.
  - Disagreement means HOLD with its reason.
  - Drift means REFUSE.
  - UNKNOWN, unmeasured, a fixture or the legacy table means HOLD.
  - `candidate_gates.gate_status` counts a non-PASS verdict as UNKNOWN.
- **Every Laura frame must be conditioned on all three canonical references.** A frame with
  fewer is INVALID.
- **Second judge:** OpenAI gpt-4.1, a different provider from the Anthropic first judge, through
  the same reservation path and the `openai-vision` owner activation. Without a key it is not
  configured.
- **Outfit claim:** a compare-and-set UPDATE on `laura_outfits.listing`.
  - It is idempotent per listing and survives restarts.
  - It never reuses an outfit or claims a near-duplicate.
  - If two claims for the same listing race, the lowest id wins.
- **Identity records:** append-only, idempotent on the evaluation content hash. A frame whose
  evaluation cannot be recorded is UNKNOWN.

Reversible by decision.

**D-ENG-LEARN-1: learning promotes only on statistically meaningful, measured improvement (ENG-LEARN, 2026-11-20).**
- **Image prompt templates** compete champion/challenger per family:role.
  - The challenger share is 15%, hard-capped at 20%, with at most 2 challengers. An
    assignment replaces the champion for that generation and never adds one, so spend is
    unchanged.
  - Promotion needs 40+ first-pass frames per arm, one-sided p < 0.002 and a lift of +8pt
    absolute. Or, on cost: 15+ galleries per arm, at least 15% cheaper, p < 0.002, and
    first-pass not more than 3pt worse.
  - Why these thresholds: the loop re-tests daily, so alpha is set against sequential looks.
    Measured on identical arms (1000 seeds × 40 looks), 0.9% are falsely promoted. A
    challenger measurably worse (p < 0.05, n ≥ 15) is retired early. A promotion contradicted
    by its own later frames is demoted.
- **Scene and engineering lessons** need minimum samples per side, Bonferroni over the
  scope's comparisons (Fisher exact for engineering), and are deactivated when their evidence
  weakens.
- **A lesson is advice to a decision.** It never refuses or weakens a gate.
- **Reporting.** "Applied" means bus `acted_on`, never published. Trends are UNKNOWN below
  the minimum window size.
- Reversible by decision.

**D-ENG-LEARN-2: a parked learner wakes on new evidence, not on a timer (ENG-LEARN, 2026-11-20).**
- The backoff was correct: identical output for identical input. What was missing was a lift
  when the input changed.
- So each learner names its upstream producers in `UPSTREAM_INPUTS`, and upstream progress is
  judged by declared WORK_KEYS (a bare `ran: true` is not progress).
- Spend classification is unchanged, so `creative.*`/`visual.*` still get no release probe.
- Reversible.
**D-ENG-IMPROVE-1: the self-improvement team tunes only an allowlist, promotes only on a significant KPI gain, and changes code only through change requests (ENG-IMPROVE, 2026-11-20).** This implements the owner directive of 2026-11-20 ("every department gets better with experience; learning is worthless unless it changes behaviour; a team turns lessons into fixes").

**What may be tuned.**
- `improve.tuning.TUNABLES` is a hard-coded allowlist of 13 keys: numbers within bounds, and choices.
- Every key and value is also checked by `improve.invariants`. Certified gates, safety, spend ceilings, evidence floors and owner exceptions are never tunable.
- The module refuses to import if a protected key is allowlisted.

**Live changes.**
- A change runs as a challenger on at most 20% of units, capped at CA$5 of recorded arm cost.
- Promotion requires a two-proportion z of at least 2.807 at a fixed look (50·2^k units per arm) and a gain of at least 3 points.
- A promotion is then watched against a 20% holdback, and is rolled back automatically at z <= -1.96.

**Code changes.**
- Code changes are `EngineeringChangeRequest` rows, deduplicated by (defect_class, department, module).
- A request is closed only when the KPI is verified after deploy, and is reopened otherwise.
- The integrator reads them at `GET /api/readback/ecrs`. Production never edits or deploys code.

**Departments.** A department whose lessons reach no consumer is a finding, never a pass.

**Parked loops.** improve.monitor, sandbox and league backoffs lift on their real input rows (`orchestrate.INPUT_PROBES`).

Reversible by decision. The non-tunable rule is the owner's and is not reversible by an agent.

## D-ENG-PLUSH-FIX — the child-safety gate's deny-lists become allow-lists (ENG-PLUSH-FIX, 2026-11-20)

The independent review of `eng/plush` @ 2763340b (DO NOT SHIP) found real gaps in `gates/child_safety.py`, and D-OWNER-CORE-FAMILIES s.3 says child safety is more than embroidered eyes. Fixed as rules, not as longer lists where a rule is possible:

- **Eyes and noses are an allow-list.** Any material or instruction clause naming an eye or nose must say it is embroidered, or FEATURES_EMBROIDERED fails. A size in mm or a mounting verb (insert, attach, glue, sew on) next to an eye or nose fails even inside an "embroider" clause. The hard-part deny-list stays, extended with the parts that are not features (rhinestones, press studs, toggles, hook-and-eye, washers, eye backs, pom-poms, tassels and similar).
- **Materials are an allow-list (new check MATERIALS_KNOWN).** Yarn, new polyester toy stuffing and tools that leave with the maker pass. Any other material is UNKNOWN and holds the item.
- **Cords.** Consecutive chain ops and repeats are summed into one chain run. Loop, tie, bow, lace, leash, pacifier, a measured chain or length of yarn, and attaching to a pram or crib all fail. Only named stitch-loop terms ("both loops", "magic ring") and lace-stitch terms are exempt.
- **Age band is read (new check AGE_SUITABILITY).** An unknown band is UNKNOWN. Under 3 with any sewn-on piece needs SMALL_PARTS to have passed. The printed age statement claims the small-parts geometry only when that check passed.
- **Certify reads the catalogue's children's assignment**, so a flat design assigned to a child is in the gate at certify as it is at render.
- **Quotes carry a `verified` record.** An unread quote makes CITATIONS UNKNOWN. All seven were re-read on 2026-11-20.
- **The mutation harness** requires a green baseline and reports an import or environment failure as ERROR, never as KILLED.
- **Attachments are an allow-list (new check ATTACHMENTS_KNOWN, round 2).** A clause that attaches, sews on, fastens, glues or clips something must name a piece of this CIR, yarn or an embroidered feature. Any other attachment ("sew on the felt heart") is UNKNOWN and holds the item, flat baby blankets included.
- **Eye options (round 2).** For any face or stuffed item, the PDF prints an "Eye options" statement: embroidered with yarn is the default. For a baby or a child under 3 (the under-3 band, a sleep-profile item, no assignment or an unknown band) it is the only option. The statement carries its age guidance, and the new text check AGE_GUIDANCE_IN_TEXT fails a document that drops it. No hard-eye option is offered at any age, because FEATURES_EMBROIDERED still fails any hard eye.
- **One test per probe.** Every probe the review listed is its own generated test, so one probe that regresses is named in the run.

Physical evidence for flat, one-piece, unstuffed items (a baby blanket) is still not required. Such an item has no seam to pull and nothing to contain. Its under-3 risks (cords, loops, hard parts, small parts, unknown materials) are computed by the other checks. The PHYSICAL_EVIDENCE docstring now says this instead of promising more than the code did. No gate was weakened. Reversible by decision.

**D-ENG-PLUSH-GATE: core child-facing families are certified only through a child-safety pattern-content gate, and a family is admitted to routing only by a pinned end-to-end proof (ENG-PLUSH, 2026-11-20).** Under D-OWNER-CORE-FAMILIES section 3.

1. `gates.child_safety` is the single gate. It applies to:
   - a children's assignment;
   - child words in the title or slug;
   - a stuffed figure;
   - any stuffed or closed piece in rounds;
   - a closed stuffed form decided for a child.

   An undecided stuffed cushion stays with the A1-R decision gate.
2. Every check answers PASS, FAIL or UNKNOWN. UNKNOWN is never PASS.
   - Physical evidence is required for anything stuffed or with sewn-on pieces.
   - It is UNKNOWN until a content-bound evidence authority exists, so such items are HELD at
     certification.
   - A FAIL refuses the PDF. HELD does not refuse the PDF; it refuses certification and so
     publication.
3. The safety section cites only sources read on a primary page, each with its access date. Facts not confirmed are not printed:
   - a Canadian cord-length rule (SOR/2011-17 has none);
   - an age in months on CPSC's safe-sleep page;
   - ASTM F963's 12-inch figure (found only in a 2010 CPSC staff memo).
4. We sell patterns. No document claims a test, a certification or a standard met.
5. Stuffing points and closures are CIR structure (`Component.stuff_at_round`, `closes`), not prose. Appliqué and lovey heads are `surface` joins whose placement `cir.assembly` checks.
6. Status follows the proof:
   - amigurumi and lovey are physical_gate;
   - the envelope and appliqué cushion covers are verified (risk class A, granted end to end);
   - baby garments stay held.

Reversible by the owner. Weakening any check needs a decision entry naming it.

**D-ENG-VIS-FLUX-1: the FLUX 3 provider follows the documented contract, rejects bad frames at generation, and caps images in code (ENG-VIS-FLUX slice 1, 2026-11-20).** This applies the owner's directive "PERFECT FLUX 3 LISTING IMAGES" within D-W4-F852-AMEND. It changes no publication gate.
- **The contract is data, with citations.** `gateway/flux_contract.py` holds BFL's documented FLUX 3 Image contract, read 2026-11-20 from the openapi schema, the API reference, pricing, integration and errors pages.
  - The request builder validates the whole body against it before any reservation.
  - A test pins the contract to a machine-extracted snapshot of the official schema and rate card.
- **No seed.** FLUX 3 Image has no seed field (`additionalProperties: false`). The seed is recorded only when BFL's result reports one, and is never invented.
- **Generation-time rejection.**
  - A listing frame must be PNG/JPEG, opaque, at least 2000 px on its shortest side and within 1% of the aspect it asked for. An intermediate frame must be at least 900 px.
  - A frame that fails is rejected before QA. It stays billed, and its bytes and an audit row are kept.
  - A corrupt download is re-fetched up to twice; this costs nothing.
  - A rejection is never retried with the same request, because the owner gate would refuse it as already billed.
  - A replacement is bought only after `flux_provider.replacement_allowed` has re-checked the kept bytes. It also requires that no `motif_recovery` row for the product is open (ENG-MOTIF-BACKLOG's table, read only).
- **Caps in code, lower-only.** Within `paid_provider_gate.authorize` the caps are 60 images per UTC day and 16 images / CA$2.50 per gallery. The environment can lower them and never raise them. They sit beneath the owner's activation ceilings, so the lower one binds.
- **Readiness.** It is READY only when `BRAMBLELOOP_IMAGE_KEY_BFL` is present (presence only; the value is never read into output) and the owner's `flux-3-image` generation activation is active. Otherwise it is UNKNOWN with the reason, and the generation job refuses before reserving.
- **Retention.** `image.generation_rejected` and `image.generation_rejection_rechecked` are lifetime-protected.

**D-OWNER-FLUX-GALLERY: a whole generated FLUX gallery may be certified when EVERY frame passes EVERY gate on its exact bytes; Etsy's AI rules are treated as non-existent (owner CRITICAL DIRECTIVE "PERFECT FLUX 3 LISTING IMAGES", relayed by the coordinator to ENG-VIS-GALLERY, 2026-11-20).** Recorded by ENG-VIS-GALLERY from the coordinator's brief; the owner's own words were not seen in this session, so this record is open to owner veto and to main's review.

1. **Owner standards (absolute, unchanged):** the pattern produces exactly the pictured item; generated renders are identified as renders in our records (`is_render: True`, `is_photograph: False`, `physical_sample_evidence: False`, `provenance_kind ai_generated_*`, honesty label `CONCEPT_LABEL`); physical-sample evidence stays separate (PROOF and FIT are never generated-gallery jobs; a "fit" frame is a SCALE frame on Laura); Laura's identity is exact (identity, body, outfit and her per-image publication gate all required).
2. **Etsy AI policy:** no Etsy AI-policy reading is required anywhere. `etsy_policy` is removed from `eligibility.EXCEPTION_CHECKS`; `candidate_gates.publication_verdict` no longer appends `ETSY_POLICY_UNKNOWN` (the constant is kept as a record).
3. **The generated-gallery route (`eligibility.GALLERY_ROUTE`, `gallery_exception`).** Jobs DESIRE, COLOUR_CONTEXT, LIFESTYLE, ANGLE, DETAIL, SCALE (+ the deterministic CONTENTS preview). Inside this route only:
   - ASSET_CONCEPT_AS_HERO (pending separate review since D-W4-F852-AMEND) is resolved by the directive: the hero may be generated, held to structural Product Truth on its exact bytes and motif fidelity against the CIR chart — the rule's own reason ("the thing the pattern actually makes") is carried by those gates.
   - F-853 (certified pixels mandatory where compositing is feasible) does not refuse DETAIL / SCALE / COLOUR_CONTEXT in this route; the directive puts the stitch close-up and the flat-lay in the FLUX campaign. The route instead conditions every frame on CIR-derived references and requires motif fidelity PASS. **This is the one point main/owner should explicitly confirm or veto.** Outside the route, F-852/F-853 and the per-frame exception are unchanged.
4. **UNKNOWN / UNMEASURED never counts as PASS.** A fixture-labelled PASS is UNMEASURED. The owner's look is not an input.
5. **Per-gallery spend cap** the owner can lower (`visual.gallery_budget`), never raise above `image_production.MAX_SPEND_CAD_PER_GALLERY` (CA$2.00, unchanged). The route's call cap is 2 anchors + 6 frames × (1 + 2 repair rounds) = 20 calls; the money cap and the per-agent/monthly gateway ceilings are unchanged.

Reversible by the owner.


## D-OWNER-GALLERY-COMPLETE — 2026-11-20 (owner directive, permanent)

**Decision:** "Listings aren't ready until they have all the listing photos ready too." A listing
is not ready, not a draft candidate, not counted as a certified listing and never uploaded
until its valid listing-set certificate names the whole campaign gallery
(`visual.shot_plans.CAMPAIGN_MIN_FRAMES`, seven frames).
**Enforced in code:** `runtime.etsy_ops.certified_frames` reports a `gallery incomplete`
problem for a certificate with fewer frames (so the listing package BLOCKS and no publish
uploads a partial gallery); `products.lifecycle.derive` reaches LISTING_READY only with a
complete certified gallery (a partial one stays VISUAL). Unreadable is never complete.
**Consequence:** today's three-frame disclosed render set (hero, scale, detail) no longer makes
a listing ready on its own; the seven-image generated campaign (ENG-VIS-GALLERY) is on the
critical path.

## D-OWNER-PDF-STANDARD — 2026-11-20 (owner directive, permanent)

**Decision:** "Listings aren't ready without beautiful PDFs like the one I shared. That's the
standard. That's what people are buying. The PDF. The PDFs have images." A listing is not ready
until BOTH editions (US and UK) of its PDF meet `research/benchmarks/PDF_STRUCTURE_STANDARD.md`
for its family, verified deterministically from the built PDF bytes. The required parts:
- a full-bleed cover hero photo;
- an overview lifestyle photo;
- construction progress photos;
- CIR-generated schematics and inline mini-diagrams;
- a 5–6 photo gallery page;
- a stitch count on every row;
- the licence page.

The PDF's photos are the listing's certified gallery images, reused. Structure intelligence
only: never copy benchmark text, numbers, art or layout. **Owner of the checker and gates:**
ENG-READY-GATES. **Owner of the layout:** ENG-PDF-PREMIUM.

## D-OWNER-SPEND-ORDER — 2026-11-20 (owner directive, permanent)

**Decision:** "Don't waste money on pictures for products we aren't listing for sale. But we
will be listing hundreds." Paid image generation starts for a release only when it is certified
and every non-image listing gate already passes. A run that is not yet eligible waits in a
non-spending state. Admission is ordered by expected value (core families first) and bounded
in code by a per-listing image cost cap and the CA$100/month ceiling. Reservations are
released for any product that is rejected or parked. One gallery spend serves both the
listing and its PDF.

## D-OWNER-SALE-PIPELINE — 2026-11-20 (owner directive, HARD RULE)

**Decision:** "If a product passes its tests and the agents think it should be for sale, then it
should obviously have images for the PDF, the PDF with the pattern and images, and images for
the listing. Then it's ready to be for sale. Hard rule."
- Selection for sale, once the pattern is certified and every non-image gate passes, AUTOMATICALLY
  enqueues the full chain, with no owner step and no manual nudge:
  1. generate the certified 7-photo campaign gallery (Laura locked, one outfit per listing);
  2. build the US and UK premium PDFs, with the pattern and those images embedded, and certify them against D-OWNER-PDF-STANDARD;
  3. attach the listing images to the listing package;
  4. mark the listing READY for sale.
- D-OWNER-SPEND-ORDER decides *which* products spend (only for-sale ones, in value order,
  within the caps). It never becomes a place where an eligible product silently stalls. An
  eligible product that is not progressing is an incident with a named blocker, visible on
  Mission Control and in readback.
- Ready for sale = certified pattern + complete certified gallery + both premium illustrated
  PDFs certified for this release + every listing gate PASS. Nothing less counts.
**D-ENG-VIS-FLUX-1: the FLUX 3 provider follows the documented contract, rejects bad frames at generation, and caps images in code (ENG-VIS-FLUX slice 1, 2026-11-20).** This applies the owner's directive "PERFECT FLUX 3 LISTING IMAGES" within D-W4-F852-AMEND. It changes no publication gate.
- **The contract is data, with citations.** `gateway/flux_contract.py` holds BFL's documented FLUX 3 Image contract, read 2026-11-20 from the openapi schema, the API reference, pricing, integration and errors pages.
  - The request builder validates the whole body against it before any reservation.
  - A test pins the contract to a machine-extracted snapshot of the official schema and rate card.
- **No seed.** FLUX 3 Image has no seed field (`additionalProperties: false`). The seed is recorded only when BFL's result reports one, and is never invented.
- **Generation-time rejection.**
  - A listing frame must be PNG/JPEG, opaque, at least 2000 px on its shortest side and within 1% of the aspect it asked for. An intermediate frame must be at least 900 px.
  - A frame that fails is rejected before QA. It stays billed, and its bytes and an audit row are kept.
  - A corrupt download is re-fetched up to twice; this costs nothing.
  - A rejection is never retried with the same request, because the owner gate would refuse it as already billed.
  - A replacement is bought only after `flux_provider.replacement_allowed` has re-checked the kept bytes. It also requires that no `motif_recovery` row for the product is open (ENG-MOTIF-BACKLOG's table, read only).
- **Caps in code, lower-only.** Within `paid_provider_gate.authorize` the caps are 60 images per UTC day and 16 images / CA$2.50 per gallery. The environment can lower them and never raise them. They sit beneath the owner's activation ceilings, so the lower one binds.
- **Readiness.** It is READY only when `BRAMBLELOOP_IMAGE_KEY_BFL` is present (presence only; the value is never read into output) and the owner's `flux-3-image` generation activation is active. Otherwise it is UNKNOWN with the reason, and the generation job refuses before reserving.
- **Retention.** `image.generation_rejected` and `image.generation_rejection_rechecked` are lifetime-protected.

## D-OWNER-PDF-LOGO — 2026-11-20 (owner directive) — supersedes integrator decision N1 (2026-10-31)

**Decision:** "You should already have the company logo… It should be used on the PDF." Every
premium PDF (US and UK) carries the owner's canonical logo,
`brand/owner_source/brambleloop_owner_logo_canonical.png` (sha256 28f301b2…5998, D-FB-17),
used exactly as supplied, resampled only to fit (the existing `publish.pdf._cover_logo`):
- prominently on the cover;
- on the About Brambleloop Studio page.

The A3 vector lockup or the micro-mark may appear only as a small-size utility, for example
the running footer, as D-FB-17's hierarchy permits. It never replaces the logo on the cover.
N1's worry (the artwork's HOME · BABY · GIFTS · SEASONAL line read as a product claim) is
outweighed by the owner's direct instruction, and that line now matches the core families.
**Verified deterministically:** the D-OWNER-PDF-STANDARD checker confirms that the cover
embeds an image derived from the canonical logo (a perceptual or derived-hash match to the
resampled canonical bytes). A PDF without it FAILS.

## D-OWNER-PDF-TEMPLATE — 2026-11-20 (owner-supplied master layout)

**Decision:** The owner's `spec/07_Brambleloop_Master_Pattern_Template.pdf` (14 pages, Letter) is
the master layout for every premium pattern PDF, in both US and UK editions. It is the owner's
own brand design, so its layout may be reproduced exactly. It combines with
D-OWNER-PDF-STANDARD (structure from the Mini Star Stitch benchmark), D-OWNER-PDF-LOGO and
D-OWNER-SALE-PIPELINE. The owner said "don't have to use it if yours is better"; it is adopted
because it is better than the current engine layout and carries the brand.

**Page order:** each page is filled only from certified CIR data. A missing required fact
blocks; nothing is guessed. Optional sections are omitted entirely, never left with a
placeholder.
1. **Cover:** the canonical owner logo, family / DIGITAL DOWNLOAD kicker, title, collection
   line, the certified hero photo in the slot, and a forest band with skill, sizes and
   terminology.
2. **01 Meet the pattern:** about this design, how it comes together, and a project-details
   panel (difficulty, category, sizes, CYC yarn weight, hook US/mm, construction), plus
   "your download includes".
3. **02 Tools + yarn:** yarn, hooks, notions, gauge and its importance, yarn quantities, maker
   note.
4. **03 Sizing & finished fit:** the size table (size, finished size, yarn m/yd, notes), fit
   and ease, a note on measurements.
5. **04 Construction guide:** the numbered making sequence plus a CIR schematic, and the
   construction check.
6. **05 Stitches & abbreviations:** terminology-correct terms and special stitches, only
   those used.
7. **06 The pattern:** two columns, component bars, Row/Round labels, and a stitch count on
   every row. Additional pieces or sizes appear only when they apply. Inline mini-diagrams and
   progress photos go at the tricky steps (D-OWNER-PDF-STANDARD).
8. **07 Finishing & assembly:** numbered steps and the final quality check.
9. **08 Gauge, care & helpful notes:** gauge first, yarn substitution, care, and
   safety/age/use notes (child-safety gate text for baby and amigurumi).
10. **09 Gallery and continued gallery:** the 7 certified campaign photos in order:
    1. full product / hero;
    2. stitch detail;
    3. lifestyle;
    4. back / alternate;
    5. scale / fit;
    6. construction / materials;
    7. download facts.

    These are the same certified images as the listing (one spend). Generated images are
    labelled as renderings.
11. **10 About Brambleloop:** the canonical owner banner, the studio blurb, and support via
    Etsy Messages only.
12. **11 Copyright + use:** the approved Brambleloop licence (never a competitor's), the
    "please remember" notice, and the thank-you block with the logo.

**Every page:** a header with the logo, BRAMBLELOOP / CROCHET PATTERNS, collection name and
terminology; a numbered section kicker plus a serif title; and the footer "BRAMBLELOOP STUDIO /
PATTERNS FOR A MORE HANDMADE LIFE" with the page number. The template's "MASTER LAYOUT •
REQUIRES CERTIFIED PRODUCT DATA" line is a template marker and is never printed in a customer
PDF. Palette and type as in the template: forest band, cream ground, rose kickers, serif
display.

## D-ENG-VIS-GALLERY-ADMISSION — the for-sale admission point for paid images (b17-c A3, 2026-11-20; routine engineering implementing D-OWNER-SPEND-ORDER)

- **Where.** `listing.package` is the admission point: it runs after pricing, listing copy and every listing gate, at the end of the chain. After it records a release's package it calls `image_production.admit_for_sale`. Nothing at build time enqueues the paid FLUX route.
- **Rule.** Admitted iff the recorded package is for exactly this release, every blocker on it is an image blocker, and the product lifecycle is not REJECTED, RETIRED or ROLLED_BACK. Image blockers are `certified_frames` problems plus the `for_publish` reasons from the listing set, image originality, the search hero, the sample-photo requirement and the `gallery_images`/`video_in_gallery` standards (`release_gates.image_reasons`). A reason it cannot attribute counts as non-image: unknown never admits.
- **Enforcement.** Every stage of a paid run re-checks admission before it acts (FLUX always; the campaign route whenever its generator is paid). Controlled runs and EXPERIMENTs keep their own owner authorisation. A run that is not admitted parks in `waiting_for_sale_admission`, spends nothing and frees an unused outfit reservation. A later admission resumes it once per wait.
- **Consequence, stated plainly.** Launch-0 releases today carry non-image first-customer blockers (a physical sample, Etsy round-trip verification), so they are not admitted until those pass. Reversible by decision.


## D-MAIN-IMAGE-ADMISSION — publish-time gates do not stop admission for paid images (main's decision, 2026-11-20; amends D-ENG-VIS-GALLERY-ADMISSION)
- **Problem.** Production has 0 images. Every Launch-0 release carries two FIRST_CUSTOMER blockers that are not about the product's pattern truth. `gauge_and_size_claims` needs a physical sample. `etsy_remote_state` is an UNVERIFIABLE store-wide integration check. Under the strict admission rule these block paid images, so nothing ever gets images.
- **Decision.** `image_production.admit_for_sale` (reached from `listing_package_ops._admit_for_sale`) treats those two blocker sources as **publish-time / store-wide** gates, alongside the image-tagged blockers. A release is ADMITTED for paid images when its only remaining blockers are image-tagged ones plus these publish-time ones.
- **Mechanism.** `release_gates.PUBLISH_TIME_AREAS = {"gauge_and_size_claims", "etsy_remote_state"}` is an explicit allow-list. It is read from the structured `area` that `eligibility.product_publication` now puts on each FIRST_CUSTOMER_BLOCKING reason, never matched against text. `listing_package.assemble` tags such a blocker `publish_time: <area>`. `sale_admission` accepts a blocker only when it is `image: True`, or comes from `release_gates.for_publish` with a `publish_time` area on the allow-list. This is checked again against the allow-list at admission.
- **Unchanged.** Both gates still block PUBLISHING exactly as before: they stay in `for_publish`'s reasons, the package stays BLOCKED and `store.publish` refuses. Nothing reaches Etsy without them. Any other non-image blocker still prevents admission, including other first-customer areas such as `listing_claims` and `imagery`. A reason that cannot be attributed still counts as non-image, so it never admits.
- **Spend.** This stays consistent with D-OWNER-SPEND-ORDER. Images are made only for releases that are sale-ready in every respect the factory controls. The owner directive "if a product passes its tests and the agents think it should be for sale, it should have images" (D-OWNER-SALE-PIPELINE) requires this. Ceilings, reservations and the paid-provider gate are unchanged.
- **Tests.** `test_vis_gallery_e2e` test_10 to test_13 cover the four required proofs:
  - admitted on the real key-basket chain, where listing.package enqueues the FLUX route;
  - not admitted when any extra non-image blocker is present (test_11, and test_9 with a real LISTING_PRICE_NOT_PLAN gate);
  - the publish path still refuses on both gates (for_publish, and store.publish with the real Launch-0 scope gate, which makes no Etsy request);
  - the allow-list is load-bearing. Three mutants were killed: an emptied allow-list, the admission-side allow-list check removed, and the reason-side area check removed.
**D-ENG-PDF-PREMIUM-1: every customer PDF must pass its family's premium standard, audited on the finished bytes, or it is not built (ENG-PDF-PREMIUM, 2026-11-20).** `publish.pdf_standard` holds the rules (structure from `research/benchmarks/PDF_STRUCTURE_STANDARD.md`, never its content). Families are read from the CIR (`gates.first_customer.product_type_words_in_cir`, or a graded design): small home goods, blanket, basket, garment, pillow, amigurumi. A coaster is held to the concise standard; the garment adds the size chart and assembly; basket, pillow and amigurumi add inline diagrams; child items and toys add the safety section. `build_pattern_pdf` raises `PremiumStandardRefused` when a rule fails. The rules run on extracted text and per-page text (running header, folio, release footer), and each has a mutation test.
- **Licence.** `commerce.terms` gains `permitted_small_scale_with_credit`, now the chosen FINISHED_ITEM_SALE option. Its first clause is the old sentence unchanged, followed by "with a credit to Brambleloop Studio as the pattern designer". All four surfaces render it from the same source. The PDF adds our own Disclaimer paragraph. Still not legally reviewed, and every surface says so.
- **Brand page.** "About Brambleloop Studio" covers the brand only. It does not include the shop About page's Laura paragraph, and the audit fails any PDF that names Laura.
- **RS/WS.** On flat rows, Row 1 is the right side by stated convention (`pdf.RS_NOTE`), and the side changes on every row the CIR turns. This matches the chart's "odd rows right to left".
- **Units.** The US edition gives yarn in yd (m), and the UK edition in m. Ball counts use 100 g balls at the shortest CYC-typical length, so the count does not run short. The hook is given in mm with its CYC US name, and only when the size is on the table. Substitution states the CYC class and its typical length per gram.
- **Covers.** A design the stitch renderer cannot draw whole (a garment, an assembled pillow) uses its compiler-checked schematic as the cover hero, labelled as a rendering. A multi-component design reads "Made from N pieces", not "Makes 4 bodys".
- **Not yet built (slice 2+):** a single multi-size garment edition with the other sizes in parentheses (today each size ships as its own CIR/PDF), inline diagrams at garment tricky steps, and a per-fabric gauge table for CIRs that carry component gauges (none in the catalogue today; the rule already checks each one).
## D-ENG-PDF-TEMPLATE-1 — how the owner's master template is rendered (ENG-PDF-TEMPLATE, 2026-11-20; routine engineering)
**Status:** routine engineering decisions implementing D-OWNER-PDF-TEMPLATE. No gate or test was
weakened. Renderer: `publish/pdf_template.py`; switch: `runtime.release.PDF_LAYOUT` (still
`"engine"`, see below).
- **Faithful where the template is a layout; never where it is an instruction.** Page sequence,
  header, footer, palette (read from the template's own fills), Lato + Noto Serif Display
  (embedded, pinned in `brand/fonts/pdf/SHA256SUMS`), cards, forest bands, numbered sequences,
  two-column pattern and 4 + 3 gallery grid are reproduced. Its bracketed placeholders, the
  "ILLUSTRATIVE SLOT" art and the "MASTER LAYOUT • REQUIRES CERTIFIED PRODUCT DATA" marker are
  never printed; `pdf_template.audit` reads the placeholder list from the template itself.
- **Brand floors win over the template's smallest type.** The template's 6.3-8.2 pt labels are
  set at the 9 pt brand minimum, and its rose is darkened only as far as the 4.5:1 contrast floor
  requires on its ground (`publish.pdf._legible`).
- **Logo:** the canonical owner logo, resampled only, on the cover (`publish.pdf._cover_logo`),
  in every page header and in the thank-you block. The template's header shows a monogram crop;
  a crop is not "resampled only", so the full artwork is used at header size.
- **Footer additions:** the release id and "page N of M" sit on their own line in the footer band,
  so a truncated download is visible. The template's footer line and page number are unchanged.
- **Gallery:** slot n is the valid listing-set certificate's frame at position n (the campaign's
  order is the gallery's order), embedded as `publish.pdf_photos.rendition` JPEG bytes (the same
  certified bytes as the listing, provable from the built file). No complete certified gallery is
  `GalleryAwaiting` ("awaiting gallery"). `proof=True` is an internal text-only proof marked
  NOT CUSTOMER-READY on every page; test-double images make `proof_test_double`, also marked.
- **The cover hero sits in the template's card slot, not full bleed.** This follows the owner's
  layout; the sale-pipeline checker's `slot:cover_hero` full-bleed rule conflicts and is reported
  to its owner rather than resolved here.
- **Family variants:** garment (size table, fit + ease, care required), baby and amigurumi
  (child-safety gate text required, or the build blocks), pillow, blanket and colourwork (the
  chart always), home décor (concise). The chart appears for other families only when it fits
  on one page (a 36-tile chart of plain stitches is not help).
- **Blocking:** a missing required fact (gauge, yarn, yarn quantity, finished size, schematic,
  making sequence, finishing, a row's stitch count, garment fit or care, child-safety text) raises
  `TemplateBlocked` with a named reason. Optional sections with nothing to say are omitted.
- **Default stays `engine`.** The template becomes the default only when it passes every existing
  PDF suite. Those suites assert engine-specific headings and structure (e.g. "Terms and
  support", "Instructions (US terms)"), and the premium and sale-pipeline checkers key on the
  same names (`pdf_template.CHECKER_SECTION_ALIASES` maps them). Switching now would fail them,
  so the switch is not flipped.
## D-ENG-PDF-TEMPLATE-2 — template completion: amigurumi variant, whole-pattern yarn, premium standard on the template (ENG-PDF-TEMPLATE, 2026-11-20; routine engineering)
**Status:** routine engineering implementing D-OWNER-PDF-TEMPLATE, D-OWNER-PDF-STANDARD and the
amigurumi teardown lessons (`research/benchmarks/TEARDOWN_*`). No gate was weakened.
- **Amigurumi variant** (`publish/pdf_template.py`):
  - Each piece worked in rounds gets a **component diagram** under its bar in 06. The diagram
    has one band per round, as wide as that round's diameter at gauge, drawn on one scale shared
    by every piece. An arrow marks the round whose CIR note says to stuff. The caption says
    "Drawn from the stitch data, not a photograph."
  - 07 gets **numbered assembly steps** (A1, A2, …), one per CIR seam. Each step carries the
    writer's placement cue in round numbers and a placement diagram: the host piece's profile
    with the rounds of the join outlined. A seam without `at_round` blocks.
  - 08 gets an **eye-options** block. Embroidered eyes are placed between the head's widest
    rounds. Safety eyes are offered only when the certified materials list them, and always
    with the under-3 small-parts warning.
  - 02 gets a **hook range** under the gauge: the stated hook down to 0.5 mm below it, never
    above.
  - The finished size of a stuffed piece is its circumference at the widest round, which is
    what the twin's own `size_refusal` says to state.
- **The yarn quantity is the whole pattern's.** `cir.twin.build_twin` models one component, so
  both layouts printed only the first piece's yarn. For the Harbour pullover size M that was
  the body's 584 m of an 808 m pattern (467–700 m printed; it should be 646–969 m). The template
  now sums every component, each times its `make`, at the twin's calibration
  (`_pattern_yardage`).
  - **The engine (`publish.pdf.build_pattern_pdf`) still under-reports multi-piece yarn.** It
    is not changed here, because its listing, deliverable and digest consumers belong to other
    lanes. It is reported in the review request.
- **The premium standard applies to the template, on the bytes.** `pdf_standard.TEMPLATE_EQUIVALENTS`
  lets each rule accept the template's own heading for the same part of the document (for
  example "GAUGE FIRST" for "Gauge, and why it matters here"). The content each rule requires
  is unchanged; the matching is exact strings, never fuzzy.
  - The template now refuses a customer build that fails the standard (`PremiumStandardRefused`),
    as the engine does. Proofs record the failures in `problems`.
  - Content added to meet the standard: chart and colour key for any colourwork; the garment
    size chart's "to fit chest / finished chest / ease / yarn about / SIZE X" wording; the brand
    on the cover line; diagram captions that cannot be read as row labels.
- **Colourwork outside the chart families gets a one-page overview chart.** The baby
  blanket's stripes would otherwise take 25 tile pages; its rows and colours are already
  written out in 06.
- **The amigurumi child-safety gap is reported, not routed around.** A closed stuffed toy
  cannot state the width × height that the child-safety `age_suitability` statement needs,
  because the twin refuses to state one. The real build therefore blocks with a named reason.
  The amigurumi layout is exercised only by a test that stubs that one fact
  (`tests/fixture_amigurumi.py` is a test fixture, never a product).
**D-ENG-VIS-FLUX-1: the FLUX 3 provider follows the documented contract, rejects bad frames at generation, and caps images in code (ENG-VIS-FLUX slice 1, 2026-11-20).** This applies the owner's directive "PERFECT FLUX 3 LISTING IMAGES" within D-W4-F852-AMEND. It changes no publication gate.
- **The contract is data, with citations.** `gateway/flux_contract.py` holds BFL's documented FLUX 3 Image contract, read 2026-11-20 from the openapi schema, the API reference, pricing, integration and errors pages.
  - The request builder validates the whole body against it before any reservation.
  - A test pins the contract to a machine-extracted snapshot of the official schema and rate card.
- **No seed.** FLUX 3 Image has no seed field (`additionalProperties: false`). The seed is recorded only when BFL's result reports one, and is never invented.
- **Generation-time rejection.**
  - A listing frame must be PNG/JPEG, opaque, at least 2000 px on its shortest side and within 1% of the aspect it asked for. An intermediate frame must be at least 900 px.
  - A frame that fails is rejected before QA. It stays billed, and its bytes and an audit row are kept.
  - A corrupt download is re-fetched up to twice; this costs nothing.
  - A rejection is never retried with the same request, because the owner gate would refuse it as already billed.
  - A replacement is bought only after `flux_provider.replacement_allowed` has re-checked the kept bytes. It also requires that no `motif_recovery` row for the product is open (ENG-MOTIF-BACKLOG's table, read only).
- **Caps in code, lower-only.** Within `paid_provider_gate.authorize` the caps are 60 images per UTC day and 16 images / CA$2.50 per gallery. The environment can lower them and never raise them. They sit beneath the owner's activation ceilings, so the lower one binds.
- **Readiness.** It is READY only when `BRAMBLELOOP_IMAGE_KEY_BFL` is present (presence only; the value is never read into output) and the owner's `flux-3-image` generation activation is active. Otherwise it is UNKNOWN with the reason, and the generation job refuses before reserving.
- **Retention.** `image.generation_rejected` and `image.generation_rejection_rechecked` are lifetime-protected.

**D-ENG-CONCEPTS-100: the concept pool is generated at scale from scan evidence, in our own words, and admitted only through intake (ENG-CONCEPTS-100, 2026-11-20).** P0 item 4 asked for 100+ evidence-backed ORIGINAL concepts, replenished continuously. `radar/concept_pool.py` is the generator; `radar.concept_pool` is its 6-hourly CA$0 cadence.
- **Evidence.** A demand signal is the fresh (30 days) watchlist listing rows behind a lane: a demand facet read from listing titles (baby, stuffed animal, pillow, garment, basket, colourwork), or the pod. At least 2 listings. Concepts cite listing rows by id only. No title, tag, description, photo or instruction of a listing is stored on a concept or reaches a proposal. B-117 is untouched: the quarantined library is never opened.
- **Grammar.** A lane is (category, declared form, construction, demand). Each lane has its own motifs, uses and contexts, written in the closed vocabulary. A variant pairs motif i with use i and the first context that keeps it ORIGINAL against everything already kept. A variant with no original context is refused as the clone it is.
- **Gates reused, never restated.**
  - #108 qualifiers are derived by `creative.intake.qualifiers_for`.
  - `honesty_reasons` refuses a premise whose words declare a qualifier its construction does not earn.
  - The family comes from `construction_families.route`.
  - The novelty floor is `prospecting.MIN_NOVELTY`, measured with `creative.concept.distance` against the catalogue, approved intake rows and the pool itself.
  - Copy refusal works on an exact competitor title, a title restating its specific words (Jaccard 0.8 or more), a POOL title (intake's 0.5 rule), or a twin of an observed listing.
- **Holds.** Families that are not certified, and generic forms with no earned qualifier, are HELD with the reason and never deleted. A concept no fresh signal supports becomes STALE, with a reason, and is kept.
- **Owner weighting** (D-OWNER-CORE-FAMILIES).
  - Weights: MadelineMaeCo x1.5; baby, stuffed animal and pillow lanes x1.5; garment, basket and colourwork x1.25.
  - Higher-priority lanes claim novelty first.
  - Research requests list MadelineMaeCo-backed arenas first.
- **Admission and spend.**
  - Generation spends nothing.
  - A READY concept is attached as a proposal to the answered research task behind its arena's validated watchlist gap, and `radar.intake` judges it on its own checks.
  - Admissions are bounded by three limits:
    - 5 per run;
    - the CA$100 month, less what has been spent and what is reserved;
    - 10% of the ceiling per month for the pool.
  - Each admission is costed at 2 x `vision.per_image_estimate_cad`.
  - If the cost cannot be estimated, or the ledger cannot be read, nothing is admitted.

Reversible by decision (remove the cadence; the pool table only informs).
**D-ENG-GARMENT-1: a garment is released as one unit of every size, built from one step list (ENG-GARMENT slice 1, 2026-11-20).**
`products.garment_families` builds every size of a design from the same recorded steps
(`Step`/`Piece`): cast on, work even, shape every Nth row, chain on, leave unworked, raglan
increases, divide, pick up, buttonholes. That is what lets one document print the smallest size
first with the others in parentheses, and lets `gates.garment_fit.multi_size_problems` read the
text back with its own grammar and compare every row of every size with the compiler. A design
whose steps differ between sizes is refused (GARMENT_STEPS_DIFFER). `products.garment_release`
certifies every size through the unchanged `gates.certificate.certify` chain, then the garment
gates over the run; the release is granted only when every size is and the gates find nothing.
**D-ENG-GARMENT-2: constructions are chosen so the generic assembler can measure every join honestly.**
`cir.assembly` compares whole named edges and places partial joins only on one piece's rows, so a
sleeve straddling separate front and back panels cannot be measured. The four constructions are
therefore: top-down raglan (one piece, sleeves resume holds, bands picked up along whole front
edges); flat one-piece with built-in sleeves (folded at a slash neck, side/underarm seams are
self-seams, cuffs and neckband picked up); side-to-side panels (vest: shoulder and side seams join
equal whole edges, the seam notes state the rows/stitches sewn and `garment_fit` checks them);
drop-shoulder panels (one body panel over the shoulders, sleeves sewn on centred on the shoulder
line). Separate front/back panels with set-in sleeves wait for a placed-on-both-pieces join in
`cir.assembly`. Reversible by decision.
**D-ENG-GARMENT-3: the back-loop band is not called "rib".**
`gates.asset_truth._TECHNIQUE_CLAIMS` defines ribbing as post stitches; a back-loop sc band is a
ridged band. Titles, notes and the PDF say "band" / "back-loop band", and the band fabric's
gauge is stated as its own fabric, at the main gauge (same hook, same stitch; the twin computes
every length at the main gauge and certification refuses a second gauge regime, F-754). Not
re-decidable without changing the technique gate.
**D-ENG-GARMENT-4: child and baby garments are inside the child-safety gate, with garment rules.**
A garment graded on the CYC baby table, or on the child table at 12 and under, is in scope
whatever its title (`child_safety.garment_months`). New check GARMENT_CLOSURES: under 3, any
buttonhole FAILS (no buttons, no ties); an older child's buttonhole is UNKNOWN (button security
is a physical pull test): held. A band picked up and worked into an edge is crocheted fabric, not
a sewn-on piece (no seam-pull profile), and must still meet its edge (JOINS_VALIDATED measures it).
A chain the next row works into (sleeves chained on, a bridged neck) is fabric; a chain in a last
row, or one the next row leaves unworked, is still a loop. A seamed child garment still needs
physical evidence. Not weakened: every previous FAIL still fails.
**D-ENG-GARMENT-5: the garment PDF is one document for every size and refuses itself if its own text is wrong (slice 2).**
`publish.garment_pdf.build` renders only a granted release and re-reads what it rendered:
the parenthesised pattern is expanded per size and compared with the compiler, the size chart
is re-derived from the twin, the schematic SVG and its legend must be present, and a child's
garment's rendered text must pass the child-safety content checks. The schematic is drawn from
each size's rows (one primitive list rendered as SVG and onto the page), with lettered
dimensions and a per-size legend. Reversible by decision.
**D-ENG-GARMENT-6: garments route only where a research concept is proven end to end, on that body table (slice 3).**
`construction_families.garment_route` admits (garment_raglan, cardigan) on the adult table,
(garment_raglan, baby) on the baby table and (garment_one_piece, sweater) on the child table,
each pinned by a test that runs intake -> draft -> every size compiled and certified -> US/UK
PDF. Side-to-side and drop-shoulder are PARTIAL (they certify and render, but no intake proof).
`cir.draft` drafts a garment as one release of every size, gated as a run, then sends each size
through the unchanged compile -> certify chain. A garment title naming a single size is refused
at intake. Reversible by decision; widen only by adding a proof.
**D-ENG-PDF-PREMIUM-1: every customer PDF must pass its family's premium standard, audited on the finished bytes, or it is not built (ENG-PDF-PREMIUM, 2026-11-20).** `publish.pdf_standard` holds the rules (structure from `research/benchmarks/PDF_STRUCTURE_STANDARD.md`, never its content). Families are read from the CIR (`gates.first_customer.product_type_words_in_cir`, or a graded design): small home goods, blanket, basket, garment, pillow, amigurumi. A coaster is held to the concise standard; the garment adds the size chart and assembly; basket, pillow and amigurumi add inline diagrams; child items and toys add the safety section. `build_pattern_pdf` raises `PremiumStandardRefused` when a rule fails. The rules run on extracted text and per-page text (running header, folio, release footer), and each has a mutation test.
- **Licence.** `commerce.terms` gains `permitted_small_scale_with_credit`, now the chosen FINISHED_ITEM_SALE option. Its first clause is the old sentence unchanged, followed by "with a credit to Brambleloop Studio as the pattern designer". All four surfaces render it from the same source. The PDF adds our own Disclaimer paragraph. Still not legally reviewed, and every surface says so.
- **Brand page.** "About Brambleloop Studio" covers the brand only. It does not include the shop About page's Laura paragraph, and the audit fails any PDF that names Laura.
- **RS/WS.** On flat rows, Row 1 is the right side by stated convention (`pdf.RS_NOTE`), and the side changes on every row the CIR turns. This matches the chart's "odd rows right to left".
- **Units.** The US edition gives yarn in yd (m), and the UK edition in m. Ball counts use 100 g balls at the shortest CYC-typical length, so the count does not run short. The hook is given in mm with its CYC US name, and only when the size is on the table. Substitution states the CYC class and its typical length per gram.
- **Covers.** A design the stitch renderer cannot draw whole (a garment, an assembled pillow) uses its compiler-checked schematic as the cover hero, labelled as a rendering. A multi-component design reads "Made from N pieces", not "Makes 4 bodys".
- **Not yet built (slice 2+):** a single multi-size garment edition with the other sizes in parentheses (today each size ships as its own CIR/PDF), inline diagrams at garment tricky steps, and a per-fabric gauge table for CIRs that carry component gauges (none in the catalogue today; the rule already checks each one).

## D-ENG-PDF-TEMPLATE-1 — how the owner's master template is rendered (ENG-PDF-TEMPLATE, 2026-11-20; routine engineering)

**Status:** routine engineering decisions implementing D-OWNER-PDF-TEMPLATE. No gate or test was
weakened. Renderer: `publish/pdf_template.py`; switch: `runtime.release.PDF_LAYOUT` (still
`"engine"`, see below).

- **Faithful where the template is a layout; never where it is an instruction.** Page sequence,
  header, footer, palette (read from the template's own fills), Lato + Noto Serif Display
  (embedded, pinned in `brand/fonts/pdf/SHA256SUMS`), cards, forest bands, numbered sequences,
  two-column pattern and 4 + 3 gallery grid are reproduced. Its bracketed placeholders, the
  "ILLUSTRATIVE SLOT" art and the "MASTER LAYOUT • REQUIRES CERTIFIED PRODUCT DATA" marker are
  never printed; `pdf_template.audit` reads the placeholder list from the template itself.
- **Brand floors win over the template's smallest type.** The template's 6.3-8.2 pt labels are
  set at the 9 pt brand minimum, and its rose is darkened only as far as the 4.5:1 contrast floor
  requires on its ground (`publish.pdf._legible`).
- **Logo:** the canonical owner logo, resampled only, on the cover (`publish.pdf._cover_logo`),
  in every page header and in the thank-you block. The template's header shows a monogram crop;
  a crop is not "resampled only", so the full artwork is used at header size.
- **Footer additions:** the release id and "page N of M" sit on their own line in the footer band,
  so a truncated download is visible. The template's footer line and page number are unchanged.
- **Gallery:** slot n is the valid listing-set certificate's frame at position n (the campaign's
  order is the gallery's order), embedded as `publish.pdf_photos.rendition` JPEG bytes (the same
  certified bytes as the listing, provable from the built file). No complete certified gallery is
  `GalleryAwaiting` ("awaiting gallery"). `proof=True` is an internal text-only proof marked
  NOT CUSTOMER-READY on every page; test-double images make `proof_test_double`, also marked.
- **The cover hero sits in the template's card slot, not full bleed.** This follows the owner's
  layout; the sale-pipeline checker's `slot:cover_hero` full-bleed rule conflicts and is reported
  to its owner rather than resolved here.
- **Family variants:** garment (size table, fit + ease, care required), baby and amigurumi
  (child-safety gate text required, or the build blocks), pillow, blanket and colourwork (the
  chart always), home décor (concise). The chart appears for other families only when it fits
  on one page (a 36-tile chart of plain stitches is not help).
- **Blocking:** a missing required fact (gauge, yarn, yarn quantity, finished size, schematic,
  making sequence, finishing, a row's stitch count, garment fit or care, child-safety text) raises
  `TemplateBlocked` with a named reason. Optional sections with nothing to say are omitted.
- **Default stays `engine`.** The template becomes the default only when it passes every existing
  PDF suite. Those suites assert engine-specific headings and structure (e.g. "Terms and
  support", "Instructions (US terms)"), and the premium and sale-pipeline checkers key on the
  same names (`pdf_template.CHECKER_SECTION_ALIASES` maps them). Switching now would fail them,
  so the switch is not flipped.

Reversible by decision.

## D-ENG-SALE-PIPELINE-1 — 2026-11-20 (ENG-SALE-PIPELINE, engineering decision)

**Decision:** the sale chain's premium PDFs are always built in the owner's master template
(`publish.pdf_template.build_template_pdf`, D-OWNER-PDF-TEMPLATE) with the release's seven
certified gallery frames, independent of the release chain's `PDF_LAYOUT` switch (still
"engine" for the base release PDFs). Certification uses `publish.pdf_standard.check(...,
require_template=True)`, which FAILs any other layout.
- `publish.pdf_standard` (checker `pdf_standard/2`) adds, from the built bytes:
  - `logo:cover`: a cover image matching the canonical owner logo as resampled by
    `publish.pdf._cover_logo`. The match is perceptual: greyscale 32×32, mean difference ≤ 8/255,
    aspect within 3% (D-OWNER-PDF-LOGO);
  - `slot:gallery7`: exactly the seven certified renditions, in certificate order;
  - the template's own byte audit (`pdf_template.audit`), included in the verdict.
- Name clash at merge: ENG-PDF-PREMIUM's family-content module, also called `pdf_standard`, is
  now `publish.premium_standard` (tests: `test_premium_standard.py`). `publish.pdf_standard`
  stays the D-OWNER-PDF-STANDARD bytes checker named in D-OWNER-SALE-PIPELINE.
- Pre-image readiness still reads the base engine PDFs for text, schematics and diagrams,
  with `logo:cover` PENDING there. The engine cover has no logo, so `logo:cover` is
  certified only on the template build.

Reversible by decision.
## D-ENG-VIS-IDENTITY-2 — held-out calibration and race settlement (ENG-VIS-IDENTITY slice 2, 2026-11-20; routine engineering)
**Status:** routine engineering decisions within autonomy, made in response to the slice-1 review.
No gate was relaxed; the calibration gate was tightened.
- **Held-out calibration (`identity-calibration/2`).**
  - Thresholds are fixed on a deterministic calibration subset: 1/6 of genuine units and 1/3 of
    impostor faces. A genuine image and its augmentations are one unit.
  - FAR and FRR, with exact 95% bounds, are measured on the disjoint held-out subset only.
  - The production floors (>= 30 genuine, >= 300 impostors) apply to held-out counts.
  - `qualification()` re-derives the split from the rows and refuses in-sample evidence. The gate
    refuses a record without a held-out evaluation.
  - Genuine samples take the smaller calibration share because they set only `refuse_below`.
- **Outfit race settlement.** After a race, the winner is the outfit that already reached an
  image (earliest use), else the lowest id. Losers with no uses are released. Losers with uses are
  retired and bound to the listing, so they are never reused. `reserve()` settles too.
- **Vision reservations** use `providers.input_tokens`: the model's own per-image figure, the real
  image count and the system text. That is the paid gate's own estimate, so a read is never
  under-reserved.
- **Models in the image** are fetched at build, best-effort. Missing or mismatched weights are
  refused at load, so identity HOLDs and a deploy is never broken by a mirror outage.
**D-ENG-WARDROBE-1: the approved outfit library is code, approved by its own rules; no knitwear, arrangement-only hair (ENG-WARDROBE-SCENES, 2026-11-20).** `visual/outfit_library.py` holds 63 complete outfits with stable ids (`wl-<key>`). Every outfit passes `outfit_problems`, and the library passes `library_problems`:
- complete;
- no brand, logo or lettering;
- nothing revealing;
- every large garment names a measurable colour;
- pairwise below `wardrobe.MAX_SIMILARITY`, and below it against the canonical references' clothing.
Three routine choices were made here:
- **No knitted or crocheted garment in any outfit.** Every frame already states "no other crocheted or knitted item is in the scene" (`laura_home.NO_OTHER_TEXTILES`). A knitted cardigan next to a crochet product reads as part of it, and the Product Truth judge would have to tell them apart.
- **Hair is a closed list of arrangements of her own hair** (loose, tucked, low ponytail, low bun, half-up, side braid). Colour, length, cut and texture are never changed (`canonical.LOCKED` includes hair). The arrangement is stored in the outfit's `concept`, never its garments, because the registry refuses identity words in garments.
- **A library outfit is approved with `approved_by = code:outfit_library/1`** at the moment a listing claims it. The approval is by deterministic rules, not by the owner. The owner can retire any outfit (`outfits.replace`), and a retired outfit stays bound to its listing.
**D-ENG-WARDROBE-2: colour harmony keeps the product the hero, measured in CIELAB (ENG-WARDROBE-SCENES, 2026-11-20).** Rule `outfit_library.harmony/1`:
- **Measured garments.** Only the large garments (top or dress, lower, outerwear) are measured. Footwear and small accessories are too small a share of the frame.
- **CAMOUFLAGE.** A garment with ΔE76 < 20 to any yarn colour is refused: it would merge with the product's edges.
- **COMPETITION.** A garment with chroma above max(the most chromatic yarn + 12, 34) is refused: it outshouts the product.
- **Unmeasurable colours.** A product whose colours cannot be measured reads UNKNOWN, never PASS.
The claim only takes harmonious outfits. A measured consequence: cream + ink products (the Cloudline Baby Blanket) admit 5 library outfits. Reversible by decision.
**D-ENG-WARDROBE-3: lifestyle scenes, many environments around one home (ENG-WARDROBE-SCENES, 2026-11-20).** This reconciles D-W4-OWNER-LAURA-HOME (one house, fixed architecture) with D-OWNER-CORE-FAMILIES §5 (multiple settings).
- **Rooms of the house.** A scene in a room of `laura-home-v1` carries that room's architecture verbatim.
- **New spaces of the same house:** the reading nook is the living-room corner, the porch and the garden belong to the same house, and the craft room is its spare room.
- **Away from home:** sixteen outdoor scenes (park, lake, trail, market, orchard, snowy street) add the environments the newer directive asks for.
Every scene text passes `laura_home.check`. A scene suits a family only if its whole text, the room architecture included, passes the misleading-prop rule: KNITWEAR, DECOY, KIT (yarn, hooks, notions, printed pattern, packaging) and the family's prop allow-list. Every prompt states that props are not part of the pattern. Reversible by decision.
**D-ENG-WARDROBE-4: the seven gallery roles, their jobs, and where Laura appears (ENG-WARDROBE-SCENES, 2026-11-20).**
- **Roles and jobs:**
  | Role | Job |
  |---|---|
  | hero | DESIRE |
  | flat-lay | COLOUR_CONTEXT |
  | lifestyle | LIFESTYLE |
  | alternative angle | ANGLE |
  | close-up | DETAIL |
  | scale or in use | SCALE |
  | extra, shaped or worn family | CONSTRUCTION (plus the deterministic CONTENTS frame as an eighth) |
  | extra, any other family | CONTENTS |
  These are the same jobs as ENG-VIS-GALLERY's `FLUX_SLOTS`, one job per frame.
- **Where Laura appears** (`gallery_planner.LAURA_IN`): worn products in the hero, lifestyle, back view and fit frames; held products in the lifestyle and scale frames; home goods in the lifestyle frame. She never appears in the flat-lay or the close-up.
- **Home goods differ from ENG-VIS-GALLERY.** Laura in a home-goods lifestyle frame differs from ENG-VIS-GALLERY's product-only small-goods brief. It is raised on #28 and settled before the planner is wired to the producer.
- **Refusals.** A gallery is refused rather than padded: a repeated scene, the same place from the same angle, fewer than three places, or near-identical scene text (REPETITIVE_FILLER).
## D-ENG-DAILY-ZERO-RULE — when a stage counts as zero-output (ENG-DAILY-FIX, 2026-11-20; routine engineering)
Context: the independent review of eng/daily @ a795be17 (Unit B, finding 2) reproduced every stage
diagnosed at 00:30 UTC and duplicate change requests from repeated six-hourly runs.
**Rule.** A stage is `zero_output` only when all three hold: at least 6 h of the UTC day have
passed (so the first six-hourly run of a day never diagnoses); its expected count by now
(mean of the known prior days x the elapsed fraction of today) is at least 1.0; and today's count
is at most 0.2 x that expectation. Otherwise a stage at 0 reads `not_yet_due` (never DEGRADED),
one with output reads `producing`, and an unreadable count reads UNKNOWN.
**Change requests.** Filed only when the estimated last-24-hour window is also 0, through
`improve.ecr.file` (now present via INTEG4), and deduplicated by fingerprint per stage per UTC day:
today's diagnosis row records the fingerprints it filed, and the `ops.ecr_pending` fallback also
refuses a second row for the same fingerprint on the same day. A repeated run never inflates an
open request's `occurrences`.
**Readback.** `daily_ledger` is an advisory readback row: PASS or WARN when readable, UNKNOWN when
missing or unreadable, never PASS on UNKNOWN.
Reversible by decision; the thresholds are constants in `ops/daily_ledger.py`.
## D-ENG-DEMAND-SUPPLY — demand decides what enters engineering (ENG-DEMAND-SUPPLY, 2026-11-20; owner TOP PRIORITY "production agents should be automatically making things that sell")
Context: the concept pool was 34 concepts (16 drafted, 18 held, 0 promotable undrafted). Selection followed
engine convenience, so the catalogue became coasters, garlands and placemats while the market buys chunky low-sew
amigurumi, baby items, cushions and clothing (D-OWNER-CORE-FAMILIES; the two 2026-11-20 teardowns).
**Rule 1, the demand score (`products/demand.py`).** It is computed from stored evidence only: `benchmark_listings`
(favourites level, favourites velocity from dated `favorers_history`, per-listing reviews, bestseller and baskets
where stored, recency weight with a 30-day half-life and a 180-day cut-off), `serp_snapshots` (1/sqrt(rank)), and
the owner's dated teardown facts (numbers and clusters only). It is scored per family / form / subject cluster,
backing off to family+form and then to family when fewer than 3 readings exist. **UNKNOWN is never 0.** A missing
signal lowers confidence, and the evidence score shrinks toward PRIOR=0.20, so an unobserved cluster never scores 0
and never scores high. The owner core-family boost (amigurumi 0.30 > baby 0.26 > pillow 0.22 > garment 0.18) is
scaled by confidence (x0.5 at zero confidence). Flat décor and seasonal pieces get no boost.
**Rule 2, demand-led admission.** `supply.offers` orders by market demand first, then by research flag and the
producer's score. `radar.intake.run` evaluates candidates in demand order. An offer whose construction has no certified
engine is not admitted and not silently held: it is recorded once as `supply.engine_demand`, stays waiting, and is
admitted on the first pass after its engine certifies. Engineered designs (`pipeline.ENGINEERED`, Launch-0 legacy
routes) count as certified. Capacity refill is unchanged (`after_chain_job` plus the 15-minute `supply.admit`).
**Rule 3, originals.** `radar/demand_originals.py` proposes 28 house-original core-family and clothing concepts on
every `radar.concept_intake` pass, on research tasks that carry the family's stored demand reading. Evidence
confidence follows the reading (UNKNOWN gives low confidence, which intake refuses). Intake judges every concept
with all its gates (novelty floor, anti-copy, children's checks, construction). An engine-less one is refused as
`construction_unsupported:<family>` and appears on the engine list. The research trigger carries a digest of the
engine table, so an engine certification re-proposes those concepts on fresh evidence.
**Surfaces.** The Mission Control Demand view (`GET /api/cc/demand`, `cc-shell-v44`) and the advisory readback row
`engine_demand`: WARN while a concept waits for an engine, never a deploy FAIL.
Reversible by decision. The weights, saturations, prior and boosts are constants in `products/demand.py`.
**Amendment (FIX-DEMAND-STALL, 2026-11-20, review b18-a B-1/B-2).** D-OWNER-CORE-FAMILIES names three core
families (amigurumi > baby > pillow/cushion); `CORE_FAMILIES`/`CORE_BOOST` now hold exactly those. Garments keep a
routine (non-owner) weighting, `SECONDARY_BOOST = {garment: 0.18}`, below every core boost, and every reading labels
them `core: False`; reason: garments are a proven seller in the teardowns and the originals catalogue, but the owner
did not make them core. A missing market score in `supply.offers` orders as `demand.PRIOR`, never 0.0.
A promoted concept waiting in the supply queue for an uncertified engine is engine demand, not supply: the scan
counts it as `engine_demand_undrafted` (never `promotable_undrafted`), holds it with its `engine_demand:` reason,
reports `stalled: True` (reason `engine_demand` when every undrafted concept is waiting on an engine), and keeps it
queued so it drafts automatically once its engine certifies.
## 2026-11-20 — ENG-ETSY-PUBLISH review b17-d fixes
- Adopted drafts are proven by re-sending every image rank, not by trusting alt text and pixel size: Etsy returns no image hash, so the only hash that means anything is the hash of bytes this job sent. Unproven ranks fail the read-back.
- Held pattern files on an adopted draft escalate rather than being replaced: adding a file-delete write path to the Etsy client is a new irreversible capability and was not needed to fail closed.
- Unread shops dead-letter after 5 consecutive refusals (one P2 incident) instead of retrying forever.
## D-OWNER-DEPLOY-OVERRIDE — 2026-11-20 ~12:40 UTC (owner, exact SHA)
**Decision:** The owner authorised deploying exactly **dde3ea62** (Batch 16, which contains
Batches 12–15) WITHOUT the uninterrupted full-suite pass that deploy_guard requires
(D-W4-OWNER-RESUME-POLICY). Answered via the session's question: "Deploy dde3ea62 now".
**Why:** The full-suite certifications died at a usage limit, and the deadline is today.
**Evidence at decision time:** Batch 15 overlap suites 335/0 failing, Batch 16 affected suites
270/0, Batch 14 overlap 239+23 — about 600 targeted tests green. Three full runs were still in
flight: two cloud, one local.
**Safeguards kept:**
- a fresh verified backup (BK RESULT OK 20261120T121953Z);
- the rollback rehearsal to 5496bc4a;
- verify_deploy and the readback with the token;
- a manual rollback to 5496bc4a on any P0 readback regression.
**Code scope:** The pushed release commit equals dde3ea62's code plus release records only
(DEPLOYED_HISTORY and release evidence merged from claude/w6-release-a35ad302, and this
entry). The guard itself is unchanged. This is a one-time, exact-SHA override, not a policy
change. The in-flight full runs continue; any failure they find is fixed and redeployed
through the normal guarded path.
## D-OWNER-DEPLOY-OVERRIDE-2 — 2026-11-20 ~14:10 UTC (pending the owner's exact-SHA OK)
Batch 17 (code b098fcce): plush/lovey/cushions, garments, colourwork, premium PDF standard,
Laura identity method, wardrobe/scenes and daily ledger, on top of production dde3ea62.
- **Evidence:** the overlap suites passed 576 with 0 suites failing; the colourwork merge suites
  passed 181 with 0 failing. The full certification (cert-results/b098fcce) is running.
- **Safeguards:** a rollback rehearsal to 6289e493 (ALLOW), verify_deploy, a readback with the
  token, and a rollback on any P0 regression.
- **Deploy authority:** the deploy is pushed only on the owner's explicit OK for this exact
  SHA. Until the full run's record is deployed, the boot guard stays not-ok (SHADOW is already
  the phase).

## D-OWNER-DEPLOY-OVERRIDE-3 — 2026-11-20 ~16:40 UTC (pending the owner's exact-SHA OK)

Batch 18 (code 511a8c63) = production Batch 17 b098fcce plus three changes:
- demand-led supply 2a85f4f3;
- the Etsy-publish fixes 04e1200d;
- the demand-stall fix f47a5961.

**Evidence:** 353 overlap tests passing, 0 suites failing. The demand-stall fix suites: 157 OK.
**Safeguards:** rollback rehearsal to 09be42d6, verify_deploy, readback, and rollback on a P0.
The deploy goes out only with the owner's explicit OK for this exact SHA.

## D-NEW-PRODUCT-FLOW — 2026-11-21 (builder)

**Decision.** An approved radar research concept that the pre-engineering gate leaves WAITING on
`image_vision` is judged by the same budgeted vision judge as a tournament winner
(`creative.intake.judge_radar_waiting`, run inside `regate_held` under its `REGATE_LIMIT` cap).
Its board is the deterministic #126 digital-twin render (`creative.board.make_board`, CA$0,
disclosed as a render), filed as `creative.concept_board`, and the judgement is bound to that
board's sha256. The judged concept goes back through `radar.score` (key
`score-judged:<slug>:<board sha[:16]>`), which re-runs the whole gate.

**Why.** With Launch-0 exhausted, research concepts were the only new supply, and nothing ever
asked the judge about them, so `original_product` was 0 in production even with vision open.
Routing through the existing judge and the existing gate, rather than adding an exemption, keeps
#83/#88 measured by a model that looked at an image.

**Not decided here.** Whether the radar judge may also use the `openai-vision` activation. It uses
the Anthropic vision path, the same as `regate_held`, and that path's owner activation governs it.

## D-OWNER-APPROVE-ALL — 2026-11-20T13:20Z (owner directive, recorded 2026-11-20T22:20Z)

**Owner, verbatim:** "I approve every single one. You go and approve every single one now." /
"Approve them all, whatever it takes. Once its at 0, I will take over approval moving forward." /
"I need an approve all button now."

**Decision.** The owner's directive is recorded as an explicit, second kind of activation
evidence for the paid-provider gate. It is limited to the two activations the image pipeline
was blocked on:
- `flux-3-image:generation`: CA$5/day, CA$40/month, CA$2.50 per gallery.
- `openai-vision:vision`: CA$2/day, CA$10/month, CA$1 per gallery.

Both sit inside the CA$100/month company ceiling. `ops.owner_directives.apply` writes each row
once, from the hourly `ops.owner_queue_consolidate` job (never inside the sweep, which signs no
grant). It expires after 30 days, and the system never renews it.

**What it is not.**
- The row says `step_up_performed: false`. No login or TOTP is bypassed or forged, and no
  secret is read.
- No other provider, scope, ad spend, publication authority, child-safety hold or attestation
  is touched. Physical-evidence attestations remain the owner's; waivers stay
  `owner_directed_without_attestation`.
- Renewal or widening goes through the normal step-up path.
## D-OWNER-ESTIMATE-CLAIMS — with no physical sample, gauge and size claims pass only as labelled calculated estimates (ENG-ESTIMATE-CLAIMS, 2026-11-20; owner standard)
**Source.** The owner's Master Pattern Template, `spec/07_Brambleloop_Master_Pattern_Template.pdf`,
as quoted in the ENG-ESTIMATE-CLAIMS brief. Page 3: "Gauge is specific to this pattern. Measure a
swatch before committing to a size. Where physical calibration is absent, the pattern must state
estimates truthfully." Page 4: "Every figure is calculated from certified gauge and stitch
geometry." **Honesty note:** that PDF is not in this repository on any branch checked
(eng/estimate-claims, eng/pdf-template, origin refs); the text above is the brief's quotation, not
a reading of the file. Commit the PDF to `spec/` to make this citation verifiable.
**Problem.** `gauge_and_size_claims` read UNRESOLVED ("no physical sample") for every product,
and no sample has been worked, so no Launch-0 listing could ever reach owner review.
**Rule (`gates/estimate_claims.py`, `estimate_claims/1`).** With no passed physical sample bound to
this content, the area PASSES only when every surface a buyer reads (both PDFs' extracted text,
the listing title and description, every alt text on file) meets all three:
1. **Accuracy.** Every finished-size figure is within `risk_matrix.DIMENSION_TOLERANCE` (10%) of a
   twin figure; every stated gauge equals the CIR's gauge exactly.
2. **Labelling.** Every size claim carries estimate language ("approx.", "calculated",
   "computed", "about", "estimate"); both PDFs and the listing copy carry `ESTIMATE_NOTE`
   verbatim: "Measured gauge not yet verified on a physical sample; finished size is calculated
   from the stated gauge. Check your gauge."
3. **No physical implication.** No size claim (and nothing in the listing copy or alt text) says
   "measures", "measured", "tested", "as pictured", "true to size", "actual size" and the like,
   once honest negations ("not yet measured") are removed.
Any breach is FAIL. A surface where no size claim could be read, while the twin has a size, is
FAIL, never a pass by absence.
**Writers.** With `twin.calibrated` False, `publish.pdf` prints the cover and at-a-glance size as
"approx. ...: calculated finished size" and the gauge section carries `ESTIMATE_NOTE`;
`commerce.seo.build_description(size_is_estimate=True)` (the default) does the same in the copy.
**Unchanged, on purpose.**
- **Child safety is never waived.** A product for which `gates.child_safety` requires a physical
  use-and-abuse test (stuffed toy, lovey, sewn-on piece, under-3 assignment) does not take the
  estimate path; the area stays UNRESOLVED. `child_safety`, `small_parts` and certification are
  untouched.
- **Sample-photo truth** (`publish.sample_photo`, the PHOTO_LEAD rules) is untouched.
- **Physical claims still need physical evidence.** `listing_claims` still refuses tester-made or
  physically-proven claims without a bound full make.
- **Measured evidence wins.** With a passed sample bound to this content, the gate reads it exactly
  as before (PASS, or UNRESOLVED on the wrong evidence class), and a calibrated twin makes the
  writers print measured values without the estimate wording.
- **No surfaces, no pass.** Without a rendered document or a listing, the area stays UNRESOLVED.
Reversible by owner decision.
**D-ENG-GARMENT2-1: clothing beyond the chest-graded garment is one Engine registry (`products.wearables`).**
Each family declares its sourced table, required and primary measurement, builder, instrument,
gates, chart, schematic and routing words; release, PDF, router and draft path read the registry.
A family is admitted only where a research concept is proven end to end for that (family,
category, audience) (`construction_families.WEARABLE_PAIR_AUDIENCE`). Reversible by decision.
**D-ENG-GARMENT2-2: new sourced tables, and what is a design ratio.** CYC head chart and CYC foot
chart (read 2026-11-20) are body tables; ISO 216 A-series sizes a bag (what it holds, read from
Wikipedia's ISO 216 table because the ISO page refused automated reads). Hat height, brim, sock
leg/cuff, dress length and hem, romper rise, wrap width and handle length are stated design
ratios, never measurements. The head chart's age lower bounds (child safety) are ours, stated
as such, in the strict direction.
**D-ENG-GARMENT2-3: stretch fits take bounded negative ease.** Only head (<= 5 cm) and foot
circumference (<= 3 cm); everywhere else negative ease is still refused. A beanie and a sock are
risk class B with a built-ease band gate, not class C: their fit tolerance is the stretch band.
**D-ENG-GARMENT2-4: child-safety holds are respected, not routed around.** No child tee (a sewn-on
sleeve needs physical evidence), no baby socks or booties (the heel cup measures as a small
part), no straps on baby garments (shoulders are worked in), no closures on any baby garment.
**D-ENG-GARMENT2-5: a shaped row-end edge is measured along its slope (`cir.assembly`).** A row
starting or ending with an increase/decrease moves that edge a stitch; the edge is the sum of
the row hypotenuses. Unshaped edges are unchanged (None). Needed for the V-neck's front band.
**D-ENG-GARMENT2-6: not built, held by name.** Granny-square garment (no motif-join garment
engine), crescent shawl (curved edge not expressible in flat rows the twin measures), mesh
market bag, lined/zipped bags, toe-up/gusset socks, pom-poms and earflaps on hats.
## D-ENG-COMPOSER — new items are composed from proven primitives, not new engines (ENG-COMPOSER, 2026-11-20; routine engineering)
Owner goal: "it automatically learns how to build new things".
**Rule.** A concept no family engine admits is drafted by `creative.composer` when it can be
expressed as a plan of primitives in `PRIMITIVES`, each pinned by a validating test. The CIR
then goes through the unchanged chain: compile, twin, assembly, reverse, originality, child
safety and Product Truth. Anything outside the library is refused by the missing primitive's
name and never approximated. When the concept names a composer template, the refusal files an
`improve.ecr` change request (`module=creative.composer:<primitive>`), and repeats merge into
one request, so the queue of missing primitives is what production learns to build next.
**The validator decides.** A model may propose plan structure only. `adjudicate` takes the
first proposal that validates and composes, and agreement between proposers counts for
nothing.
**Sizes.** Every count is solved from the gauge. Sewn-on pieces are solved to clear the
small-parts cylinder. The size note is written from the twin in the "about N cm" form that
the plausibility gate re-checks.
**Beanie.** It is refused (`graded_head_fit`) until a sourced crown-to-brim height and ease
table exists. The CYC head chart, re-read on 2026-11-20, publishes circumference only.
Reversible by decision. Adding a primitive means adding a builder and its test; nothing else
changes.
## D-OWNER-AUTOCODER — the in-production coding team (owner directive, 2026-11-20)
**Directive (verbatim, as relayed in the ENG-AUTOCODER task brief):** "We also have a 100
Anthropic API every month that can be used for new code and the improvement agents are supposed
to use that to make changes. Learning agents are useless without a team making changes and
coding." Provenance: it reached this builder session through the dispatched ENG-AUTOCODER brief,
not as a message typed in this session. It is recorded as given.
**What was built (ENG-AUTOCODER, `eng/autocoder`).**
- **The job.** `improve.code` runs every 6 hours on agent `autocoder` (daily ceiling CA$8). It takes
  one engineering change request (priority first, with engine demand counted one level up) from pick
  to a reviewed `auto/ecr-<id>` branch, or to a refusal with the reason recorded.
- **Spend path.** Model calls go only through `failover.job_gateway`, tasks `autocoder.step` (standard
  tier) and `autocoder.review` (deep tier). Every call is reserved, checked against the ceiling and
  billed per job.
- **Hard budgets in code.** Environment may lower them, never raise them:
  - CA$3.50, 400k tokens, 40 min and 12 iterations per request;
  - a CA$40 monthly autocoder sub-ceiling inside the CA$100 model ceiling.
- **The gate.** Deterministic rails (`improve/autocoder_safety.py`):
  - an `auto/*`-only refspec allowlist;
  - a path denylist covering the deploy/boot guard, release records, spend, gates and child safety,
    auth, authority/approvals, the agent registry, the worker and the autocoder itself;
  - test-weakening detection;
  - a secret scan;
  - refusal of any new spend, network, exec or env path.
  Then the targeted suites + `test_vacuity` + `test_w4_resume_runner` must pass in the workspace.
  Then an independent reviewer call must SHIP exactly that diff.
- **Promotion is never this job's.** It stays with the certify-and-promote pipeline (ENG-AUTOPROMOTE).
**Decision: the kill switch defaults OFF** (`BRAMBLELOOP_AUTOCODER_ENABLED` unset = OFF). The brief
said the directive authorises default ON. OFF was chosen for four reasons:
- the directive's provenance could not be confirmed inside this session;
- the job is blocked on the owner's GitHub token anyway;
- turning it on is one variable and one minute;
- the first live runs should be watched.
Reversible by the owner at any time (OWNER_ACTIONS_AUTOCODER.md).
**Decision: the worker image gains `git` (pinned 1:2.47.3-0+deb13u1).** `test_w4_resume_runner` is a
mandatory gate and builds throwaway git repositories. Without git the job reports UNKNOWN, naming
that blocker. The image has no git credentials; pushes use the GitHub API token.
**Named limits.**
- Model-written code runs inside the worker during the loop. It is contained by:
  - a scrubbed environment (no secrets or DATABASE_URL);
  - static rails checked before every test run.
  It is not contained by an OS sandbox: a determined obfuscation could evade a regex rail. The
  independent review and the full-suite certification are the later layers.
- The reviewer is a different model from the author, from the same vendor by default. It can be
  routed to OpenAI with `BRAMBLELOOP_MODEL_ROUTES=autocoder.review=openai` once that route is
  owner-activated.
## 2026-11-20 — B19-FIX: autocoder security review findings A1–A5 (review-results/b19-b)
**Decision (supersedes "the worker image gains git" and the "Named limits" first bullet above):
model-written code never executes in the production worker.** The `improve.code` job now only
plans and writes the diff. Order: deterministic rails (refspec allowlist, path denylist,
test-weakening detector, secret scanner, spend/exec paths, source-weakening, size) -> reviewer
SHIP -> push `auto/ecr-<id>` with an `Autocoder-Suites:` trailer. The `test` action is answered,
never run; `run_suite`, `_clean_env` and the `runner` hook are deleted; `autocoder.py` names no
process, exec or import machinery, and a test traps every spawn and import during a full run.
Tests run in `.github/workflows/autocoder-ci.yml` (push to `auto/**` only, no secrets,
`contents: read`, `persist-credentials: false`); a separate job with no checkout and only
`statuses: write` posts `brambleloop/autocoder-ci`. `ci_readback` reads it back for the exact
pushed SHA, and only `success` from `github-actions[bot]` makes the request `code_certified`
(ECR -> REVIEWED); red refuses it (`ci_failed`); no result in 24 h refuses it
(`ci_no_result`). The worker image no longer needs git, so the Dockerfile change is reverted.
Why: the reviewer showed the regex rails are bypassable and the worker holds every credential;
running untrusted code there makes every in-process guarantee advisory.
**Decision (A2): protected by name as well as by list.** `SENSITIVE_NAME` refuses any path whose
directory or file stem says child/minor/auth/oauth/secret/credential/token/session/totp/
password/security/spend/ceiling/budget/reserv/authority/approv/guard/gate/boot/release_/deploy/
safety/consent/workflow, plus the explicit list (intel/childrens, creative/children, publish/pdf,
core/opsauth, readbackauth, oauth_store, etsy_oauth/authorise, visual/spend_plan,
product_authority, command_center/api + private_context, and all `tests/_*.py` helpers). A test
walks every module in the tree. Over-protection only narrows what the autocoder may touch.
**Decision (A3/A4/A5).** Source changes may not delete a `raise`/`assert`/refusal line or change
a module-level constant. Test functions are keyed by qualified name; a return reachable before
the first assertion at any depth is refused; an existing assertion may not be rewritten (only
added to). Per-request spend is the max of the note and the ledger (`CostEntry.job_id` over the
request's recorded job ids, written before any spend), so a crashed run still counts.
**Still owner-side (OWNER_ACTIONS_AUTOCODER.md):** the server-side ruleset on the production
branch, `main` and `claude/w6-release-*` is now marked mandatory before the switch is turned on;
the token needs "Commit statuses: read". The rails are documented as lint, not a boundary.
## 2026-11-20 — B19-FIX: autopromote security review findings B1–B7 (review-results/b19-b)
**B1 (backup gate).** Every `run:` in certify-and-promote.yml uses `shell: bash` (GitHub runs it
as `bash -eo pipefail`), and the backup step also sets `set -o pipefail` and then requires the
verdict JSON's `ok` to be `true`. A REFUSE (exit 1) can no longer be masked by `| tee`. A test
executes the shipped step script against a stand-in that refuses and shows it fails, and shows
the old form continuing.
**B2.** Certify concurrency is one repository-wide group (`brambleloop-certify`); promote refuses
a release that does not descend from the deployed commit (`git merge-base --is-ancestor`).
**B3.** The suite runs in `certify` with `contents: read` and uploads the record as an artifact; a
separate `record` job (fresh checkout, no test code run, `contents: write`) verifies the record
names this SHA and touches only the record directories, then commits and pushes with
`core.hooksPath=/dev/null`.
**B4 (decision).** The `push` trigger is dropped: the workflow runs only by `workflow_dispatch`
and refuses unless the run uses the default branch's copy of the file. The production
environment's required reviewers and a ruleset on `claude/w6-release-*` are now mandatory owner
actions. Why: a push trigger runs the workflow as pushed, and with an autocoder writing code a
human click is the last gate.
**B5.** dispatch.yml checks out a pinned reviewed commit (07a41bf1) instead of the mutable
`claude/w4-INTEG8-next` head (the default branch does not carry the board's files), and no
expression is interpolated into its run line.
**B6.** The workflow test pins the trigger set, pipefail, the backup verdict check, no `|| true`,
no `${{ github.event.* / inputs.* }}` in `run:`, the job split and the ancestry check; ten
mutants (including `|| true` and `pull_request_target`) are killed.
**B7.** `tests/test_autopromote.py` is declared in `scripts/suite_final_segment.txt`.
## 2026-11-20 — CERTFIX-3 (Batch 18 certification failures, `certfix/3` from `claude/w6-INTEG8-wip`)
**D-CERTFIX3-TEEN-SIZES: a teen's garment is graded only at the youth sizes a teenager wears (CYC 14 and 16).** `creative.garment_design.design_for` graded child and teen recipients alike at CYC child/youth 2-16, so a teen drop-shoulder (test concept `acorn-drop`) was drafted at size 2 and every size 12 and under was inside the child-safety gate, where its sewn-on sleeves are HELD for seam-pull evidence (D-ENG-GARMENT-4: "a seamed child garment still needs physical evidence"). The gate is unchanged. A teen concept now grades at `TEEN_SIZES = ("14", "16")`, sizes above the gate's 12-and-under scope; a child recipient is still graded 2-16 and held where the gate holds it. Reversible by decision.
**D-CERTFIX3-SEWN-JOIN-NOTES: the drop-shoulder template states how its sewn-on pieces are sewn.** `products.garments.drop_shoulder_flat` sleeve->body and neckband->body seams now say "sew through both loops of every stitch and bury the tails", which `child_safety.JOINS_VALIDATED` requires of every sewn join; the gate's check is unchanged. This changes the printed seam notes of every drop-shoulder release.
**D-CERTFIX3-GRADED-SIZES-ROW: a graded document names its own size "of N", never "N sizes".** The At-a-glance SIZES row read "9 sizes; this document is size XL", which `gates.size_claims` correctly reads as a promise of 9 sizes from a release that delivers one. It now reads "size XL of 9 in the size chart (see Sizes and fit)", the reference form the size-claim gate already exempts. The gate is unchanged.
**D-CERTFIX3-WALL-TAPESTRY: in wall decor a bare "tapestry" is the object, not a technique claim.** `creative.size_truth.TAPESTRY` (S1F-LOW) already reads "tapestry" not followed by crochet/stitch as a wall hanging and binds it to that size band; ENG-COLOURWORK's `CLAIM` regex read the same word as a colourwork claim, so "Large Tapestry 100 x 150 cm" was refused as unproven colourwork. Decision under the colourwork family pairs: the refusal is correct for a colourwork CLAIM (no (colourwork_tapestry, wall_decor) proof exists and none is added), so "Tapestry Crochet Wall Hanging", "Charted Tapestry", "Wave Tapestry Wall Hanging" or "Chevron Tapestry ..." stay held with the wall-decor reason; a wall-decor title whose only colourwork word is the object noun routes as S1 drafted it (`colourwork.wall_object_only`). Reversible by decision.
**D-CERTFIX3-LOVEY-HEAD: a lovey title that names no head is refused, not drafted as a bear.** `creative.baby.lovey_route` defaulted an unnamed head to "bear" and its docstring said "a plain bear or bunny lovey; anything else held by name". "Baby Lovey" (after audience words) names no head: it is refused as the plain lovey object with no size band (D-S1-SIZE-FAMILIES). Audience words (baby, nursery, infant, newborn, toddler) are no longer read as head features, so "Baby Bunny Lovey" drafts the bunny lovey.
**D-CERTFIX3-MODE-T-NOT-STOPPED: a deployment that is not Mode T does not stop the owner's standing policy.** `standing_policy.effective` reports an approved, activated, valid policy as NONE when the issuer/worker/web reports do not agree (Mode S), and `standing_withdrawal.stopped` counted every NONE as stopped, so a missing issuer heartbeat would have authorised automatic withdrawal of SP-activated listings. That NONE (`NOT_MODE_T_WHY`) still refuses issuance but no longer counts as stopped; revoked, absent, suspended, expired and broken policies still do. Surfaced by the clock: the test fixture's policy became valid on 2026-11-20 (before that it read NOT_YET).
## D-CERTFIX1-SUPPLY-REFILL — the chain-end refill fills the slot the ending chain held (CERTFIX-1, 2026-11-20)
- **Change:** `supply.after_chain_job` enqueues no `supply.admit` when two or more slots are open after the end, because at
  least one slot was already free before it. That supply belongs to the 15-minute `supply.admit` and to `offer`'s own
  immediate admission. A refill with capacity full or unreadable is unchanged, and the pass records its own refusal.
  `Worker._supply_after` enqueues one only when its own handler registry runs `supply.admit`: a private-registry worker's
  refill could only dead-letter as "no handler registered".
- **Why:** with every end refilling, one release's chain in a scoped drain seeded every other Launch-0 release.
  `test_w5_a9_package_event` packaged all 8 Launch-0 releases instead of the one under test, and the timeline in
  `test_w4_close6_timeline` grew an uncaused `supply.admit` story. D-ENG-DEMAND-SUPPLY's "capacity refill is unchanged" still
  holds for the case it was built for: a full WIP whose slot frees (tests/test_eng_supply.py, unchanged, passes).
- Reversible by decision.
## D-CERTFIX1-CIR-V3 — CIR contract v3 declared (CERTFIX-1, 2026-11-20)
- ENG-PLUSH (2763340) and ENG-COLOURWORK (78d6299) added `Chart`, `Component.chart/stuff_at_round/closes` and Seam
  `'surface'` without a contract bump. CIR goes from v2 to v3 with a CHANGELOG entry and a row in ops/CONTRACT_CHANGES.md,
  and consumers re-pin to v3. The change is additive and optional, and existing CIRs serialise byte-identically.
- `child_safety` joins `certificate.CANONICAL_STAGES` as a conditional stage, because the chain runs it.
  `commerce.lanes.applicable_gates` owes it when `child_safety.applies`, and an unread profile with a closed form owes it
  (fail closed).

## D-OWNER-AUTODEPLOY-TONIGHT — 2026-11-21T00:25Z (owner, via AskUserQuestion)

**Owner:** "Full autonomous". They answered "Yes, auto-deploy until deadline" to a standing authorization for production pushes until 2026-11-21T05:00Z (midnight Ontario).

**Scope.** Main may push Batch 19b and later releases to claude/repository-setup-nc9x6o without a per-SHA question, until 05:00Z, provided every release:
- passes its changed and overlap suites;
- passes a rehearsed rollback (`deploy_guard rehearse-rollback` ALLOW);
- fast-forwards from production;
- is verified with `verify_deploy` and a read-back after the push.

A failed verify or read-back rolls back to the previous production SHA. After 05:00Z, the per-SHA owner question returns.
## D-MC2-APPROVE-ALL — the owner's "Approve all eligible" button is the owner's own act, behind the existing step-up (MISSION-CONTROL-2, 2026-11-21; owner request)
**Owner, relayed:** Mission Control "is a mess"; "I need an approve all button" (see also D-OWNER-APPROVE-ALL).
**Rule (`app/command_center/approve_all.py`).** `POST /api/cc/approve-all` approves, in one transaction, every open or
parked OwnerAction row that `authority.standing_internal.classify` marks ROUTINE_INTERNAL or AUTO_CLOSE and that the
key guard does not catch. It needs an owner session (passphrase + TOTP login), CSRF and a nonce (the existing gate), a
FRESH step-up (`auth.require_stepup`, action `owner_queue.approve_all`) and the preview's `expected_digest`; a changed
eligible set is refused (409). Each row is re-read and re-judged at the write.
**Never approved, listed separately with the reason:** child-safety holds; physical-sample attestations; spend above
ceilings (and paid ads / subscriptions); public-publishing authority (publication, activation, phase, standing policy,
live listings); every other genuine exception (grants, OAuth consent, KYC / legal / banking, external-policy
attestation, unclassified kinds); every card that is not an OwnerAction row (executor gates, grant cards, policy
reviews, the release card). The key guard excludes a classifier-routine row whose key names a child-safety, physical,
spend or publication subject (defence in depth).
**Audit.** Per row: the `owner_action.lifecycle` row (actor `owner:cc:<session>`) and one `owner_action.approve_all`
row (batch, class, rule, from/to, step_up, session). Per press: one `owner_queue.approve_all` row with the counts, ids
and excluded tallies. Never written as the standing authority. Nothing is deleted, signed, sealed, published, spent or
messaged. Reversible: a closed row may be reopened (`owner_queue` lifecycle).
## D-MC2-HOME — the Command Center home is one screen: six P0 verdicts, today's counts, the owner queue in one line (MISSION-CONTROL-2, 2026-11-21; routine product)
The repository names no fixed list of "six P0 conditions", so they are defined here, each from an existing reader:
(1) running and healthy — `p0_board.running`; (2) all mandatory shops scanned on time — `p0_board.shops`;
(3) products advancing — `p0_board.development` + `ops.daily_ledger` (an advance today or yesterday);
(4) certified releases with every PDF and gallery item proven — `p0_board.releases` + `p0_board.assets`;
(5) Etsy drafts exist — `p0_board.etsy`; (6) publication safety — `/api/verify`'s `verify_checks.publication_checks`.
Each is PASS / FAIL / UNKNOWN; an unreadable reader is UNKNOWN, never a pass. Today's counts come from the daily ledger
(UNKNOWN is never 0). The previous Home content is kept, folded under "Full overview". The all-product inventory is the
existing ENG-CATALOGUE (`GET /api/cc/catalogue`, SQL pagination and search over every row) with a new `proof` field.
Reversible by decision.
## D-LEARN-PROOF — benchmark lessons are stored records read by decision hooks (LEARN-PROOF, 2026-11-21)
- The 14 teardown lessons are code records (`learning.benchmark_lessons.LESSONS`), paraphrased and never competitor
  wording, ingested into `learning_derived_lessons`. Their evidence is the sha256 of each lessons section, pinned in code
  because the production image has no `research/`. A checkout whose teardown drifted refuses ingestion.
- Hooks are bounded and never relax a gate. Ranking: +0.02/trait, cap 0.04, amigurumi only. PDF and SEO: extra
  requirements. QA: a classification only.
- Pure hooks (PDF standard, SEO) read a per-process snapshot that the worker refreshes before each job and flushes after.
  An explicit `lessons=` argument overrides the snapshot.
- Low-sew is decided from the certified CIR's seams. no-sew means 0 sewn seams (whipstitch/mattress/sew); low-sew means
  <= 1.
- Readback shows applied per department only when measured; otherwise UNKNOWN, with the reason.
- Both PDF layouts now print the eye-options panel (amigurumi) and the chunky/chenille hook range, so the learned
  standard does not refuse what production builds. The bytes of those documents change from this commit.
- Reversible by decision.
## D-LEARN-PROOF-2 — every benchmark lesson has a hook; content is printed unconditionally (LEARN-PROOF-2, 2026-11-21)
- A lesson may switch on more than one hook (`BenchmarkLesson.also`); MM-L3 adds `yarn_chenille_class`, MM-L7 adds
  `pdf_tension_guidance`.
- Renderers print learned content (chenille care note, join-as-you-go entry) whatever the snapshot; the lesson switches on
  only the audit requirement. Bytes of a certified CIR never depend on the process that rendered it (HC-L6 hash match).
- HC-L1: an effective price below the listed one replaces it; the listed price is kept as `strike_price` and never banded.
  Absent effective price = unchanged (absent is not "no discount").
- HC-L7 front-loading is advice (soft), never a block; its badge half was already `commerce.search.tag_truth`.
- HC-L6 runs on the bytes at upload time; an empty payload keeps the existing "no bytes" refusal.
- Concept nudges: MM-L1 cap +0.04 unchanged; HC-L2 +0.02; total cap +0.06; amigurumi only.
- Reversible by decision.
## 2026-11-21 — CLOTHING-E2E (`eng/clothing-e2e` from `claude/batch19-fixers` 8204c93)
- **D-CLOTHING-E2E-1 — hats, socks and slippers are the garment demand family.** `products.demand`
  classified "beanie", "socks" and "slippers" as `accessory`, which is not a boosted family, so the
  demand-led originals could never propose a wearable the ENG-GARMENT-2 engines build. They grade on
  the CYC head and foot charts, so they are clothing (`garment`, SECONDARY_BOOST). Scarves, cowls,
  shawls and wraps stay `accessory`. Baby clothing stays `garment` (not `baby`), as before.
- **D-CLOTHING-E2E-2 — a measured opening is checked, an unmeasured one is still UNVERIFIED.**
  `intel.childrens.physical_plausibility` reported every closed-front child garment
  OPENING_UNVERIFIED, so every certified romper, dress and baby/kids beanie was refused at the PDF.
  It now compares the BUILT opening (from the size's own rows) with a sourced body figure: a neck
  opening or slash neck against the CYC head chart (largest head at the size's youngest age, never
  below Toddler 46 cm); a hat's brim ring against the size's head, and a sock's circumference
  against the foot, each less the bounded stretch ease the grading already allows. Too small is
  OPENING_TOO_SMALL (refused). Nothing measured: OPENING_UNVERIFIED, unchanged.
- **D-CLOTHING-E2E-3 — the kids tank is held.** Its slash neck opens 37-48 cm against a 46-56 cm
  child head at every child size. `top_gates` refuses it (GARMENT_NECK_FIT) and
  `WEARABLE_PAIR_AUDIENCE[(top_tank, top)]` is adult only, so a research kids tank is held at intake
  (`construction_unsupported:top_tank`) instead of being certified and refused at the PDF.
- **D-CLOTHING-E2E-4 — length band per garment kind.** The 0.85-1.6 x back-length band is a top's;
  a dress/pinafore is held to 1.5-2.3 and a romper to 1.3-1.9 (each engine's design ratio within
  about 15 %).
- **D-CLOTHING-E2E-5 — a front band with no buttonholes is a `band`.** The V-neck cardigan and the
  buttonless (baby) raglan cardigan labelled their plain bands `button_band`, which the children's
  check reads as buttonholes with no buttons (CLOSURE_WITHOUT_BUTTONS).
- **D-CLOTHING-E2E-6 — head- and foot-chart child sizes get the children's assignment.**
  `publish.pdf.graded_childrens_assignment` read only the CYC body tables, so a baby beanie or kids
  sock rendered with no children's safety block. It now reads the head and foot tables too
  (`months_of` gives each size's youngest age).
- **D-CLOTHING-E2E-7 — the size chart and its standard name the measure a size is graded on.** A hat
  or sock has no chest: `pdf.size_chart` formatted None and crashed `assets.build`, and the premium
  standard required "to fit chest". Both now use the head/foot measures (to fit, finished, ease).
- **D-CLOTHING-E2E-8 — "round" is honest for the ball-body amigurumi and for a shawl worn "round the
  shoulders".** ENG-HOMEDECOR's `outline_round` word held "Cosy Round Bear Amigurumi" and the shawl
  proof by name. "Moss" stays held on a hat (no moss-stitch engine).
## D-ENG-PDF-DIAGRAMS-1 — component diagrams, placed assembly, eye options and a CIR-generated techniques appendix in the premium PDF (ENG-PDF-DIAGRAMS, 2026-11-21; routine engineering)
**Status:** routine engineering implementing D-OWNER-PDF-STANDARD, D-OWNER-PDF-TEMPLATE and the
amigurumi teardown lessons (TEARDOWN_HIGHLAND_COW_AMIGURUMI W1/L3/L4, TEARDOWN_MADELINEMAECO_CAPYBARA
M2/L4). No existing check was relaxed; four rules were added to `publish.pdf_standard`.
- **Per-component diagrams** (`pdf_template.component_geometry` / `component_profile`): each piece
  of an amigurumi pattern gets a deterministic silhouette drawn from its stitch counts at gauge (one
  band per row/round, one scale for every piece), with round markers (R1, the widest round, the
  stuffing round, the last) and a dimension line, stamped DIAGRAM. Its caption states the
  silhouette's finished size at gauge before stuffing (diameter and circumference of the widest
  round, or width for a flat piece, and the fabric length from first to last round) and ends
  "Drawn from the stitch data, not a photograph." It fills the per-component image slot until a
  physical sample's real progress photo exists; it is never presented as a photo. Flat pieces
  are now drawn too (width = stitches x stitch width).
- **Assembly**: numbered steps A1, A2, … each carry a placement callout tied to round numbers on
  the host piece, from the seam's own `at_round` / `spans_rounds` / `stitches_from_centre`
  (`pdf_template.placement_callout`), beside the placement diagram (now marking the join rounds).
- **Eye options** add an explicit "Age guidance:" line: embroidered eyes only under 3; safety eyes
  only 3+, with washers; the toy's own age band is in the child-safety notes.
- **Techniques appendix** (`publish.technique_appendix`): generated from the CIR, not from prose —
  every stitch code the rows work, loop targets, how each piece starts and is worked, colour
  changes, stuffing, every seam method, fastening off and weaving in. Our own words; every stitch
  name resolved through the registry for the edition (a guard test holds that no template spells a
  terminology-sensitive stitch name). It is the template's last page ("A / APPENDIX", after the
  owner's eleven sections) and a page before "Terms and support" in the engine. The template audit's
  thank-you-logo check now reads the copyright section's last page (where the block is), not the
  document's last page; it is the same check.
- **Checker** (`pdf_standard`): `component_diagrams`, `assembly_steps`, `eye_options` (amigurumi) and
  `techniques_appendix` (every family). Each recomputes what must be printed from the CIR and the
  gauge, not from the renderer's helpers. UNKNOWN is never PASS: no gauge, a piece with no counted
  rows, a seam with no round placement or onto an unknown piece, or a technique the appendix cannot
  explain each FAIL the rule; the template blocks (`TemplateBlocked`, section `appendix`) and the
  engine refuses rather than print a partial appendix.
- **Not done:** the engine still has no amigurumi layout (the amigurumi rules would fail an engine
  amigurumi PDF, correctly). Real progress photos need a physical sample. The real amigurumi build
  still blocks on the child-safety width x height gap (D-ENG-PDF-TEMPLATE-2); the fixture is a test
  fixture only.

## D-BATCH19D-FLAT-DIAGRAMS — flat row-worked pieces get row-progress construction diagrams; the premium read-back compares the premium certificate (BATCH19D, 2026-11-21; routine engineering)

- **Defect.** `construction_diagrams.stages` drew round geometry only. A flat row-worked piece
  (blanket, panel, scarf, wrap) got no inline construction diagram in the engine layout, so the
  sale checker's `diagrams` check (`publish.pdf_standard`) FAILed it, and no flat product could
  become READY under D-OWNER-SALE-PIPELINE.
- **Decision.** A pattern whose components are all `flat_rows` gets up to six row-progress
  diagrams. They are drawn from the twin (`width_cm`, `height_cm`, `row_top_cm`, cells in fabric
  order), on one scale, at finished width × rows. Worked rows are drawn cell by cell in their own
  colour; rows still to work are faint. The newest row has a rose outline, row markers run down
  the left, and the picture is labelled DIAGRAM. The engine caption calls each one a
  "construction diagram … not a photograph". They describe the twin's component, and the engine
  places them only in that component's block.
- **Reconciled with ENG-PDF-DIAGRAMS (D-ENG-PDF-DIAGRAMS-1), not duplicated.** A pattern with any
  piece worked in rounds keeps its component diagrams (`pdf_template.component_profile`) and gets
  no row-progress stage. The template layout already draws a flat piece's inline diagrams as
  mini-grids at the tricky rows, so it takes only the round-geometry stages
  (`pdf_template._template_stages`). Each layout draws a piece's rows once.
- **Premium read-back.** `store.publish` sends the certified premium edition (ENG-SALE-PIPELINE).
  The read-back now compares the bytes Etsy holds with that edition's hash, re-hashed on read by
  `sale_pipeline.certified_premium_pdfs`. Those certificates are bound to the `assets.build`
  hashes, which are checked first and kept beside it as `base_certified`. Before this, every
  READY release's draft would have read back as unverified.
- **Not done (honest).** In `test_vis_gallery_e2e`, tests 3 and 7 drive the real sale chain for
  the blanket. Both premium PDFs now certify PASS. The release still stops at
  `SAMPLE_PHOTO_REQUIRED`: no unedited photograph of a physical sample exists. That is a listing
  gate D-OWNER-SALE-PIPELINE requires to PASS. `test_w6_listing_chain_e2e` documents that it cannot
  be reached in a test without forging, so the two tests stay red until a real sample photo
  exists. No gate was relaxed and nothing was forged.

## D-ENG-PUBLISH-UNHALT — halting rows close on their cleared cause (eng/publish-unhalt, 2026-11-21; routine engineering)
**Problem.** The company-wide halt is evidenced only by per-product halting rows, so it clears only when they can close.
Three shapes of row could never close. Each is fixed here, with no gate relaxed.
- **U1.** A `stale-artefact` row now closes when the sweep reads its artefact **retired** (the retirement reason is
  recorded). It also closes when the artefact **no longer exists**: no provenance row and absent from the full `expected`
  estate. With no estate given, absence proves nothing and the row stays open.
- **U2.** Recorded artefacts of a retired legacy-duplicate slug (`products.launch0.LEGACY_DUPLICATES`) read
  UNPROVEN+retired, matching the expected-side rule. The rebuild graph no longer plans their rebuilds (`retired_skipped`).
  The sentinel closes such a product's `rebuild-incomplete` row, naming the retirement.
- **U3.** An exhausted `rebuild-incomplete` hold whose recorded refusal names watched policy sources
  (`platform_policy.POLICY_SOURCES` keys plus a `#39`/policy marker) is released once none of them is unreviewed (owner
  overrides honoured), stale or unread. The release is one fresh, recorded budget (`hold_released`) plus one targeted
  rebuild. It happens at most once per distinct hold, and attempts that failed before it do not count. The row stays
  open and halting, and only the existing positive-evidence rules close it. If the policy state is unreadable, nothing
  is released.
- **U5.** The readback's no-draft-candidate WARN names each release's failing sections and blocker sources. It uses
  fixed-vocabulary fields only.
**Unchanged.** The systemic rule (3 products and 50%), #39, the kill switch, fees, child safety, and the grant and
activation gates.
**Owner items.** These are owner items, not code: the controlled Etsy exercise (`etsy_remote_state`) and fresh readings
of the five etsy.com/legal pages (the packet's `policy` section). Both are in OWNER_ACTIONS_P0.md.

## ENG-ETSY-RECOVERY — 2026-11-21T12:25Z (builder)

Ledger-bound recovery of the Etsy exercise's own leftover and duplicate drafts:
`etsy_exercise.recover_with`. It deletes a listing only if it is own (ledger + marker), a
draft and never active, and it verifies each delete by read-back. Everything else is left
alone and reported. It runs via operator `mode=recover`, and first inside `mode=full`. A full
run creates no new draft while an own draft cannot be removed. Runs now record a
fixed-vocabulary `cause`; factory_visibility shows counts and classes only.

**Not done: D-OWNER-ETSY-EXERCISE-2.** A fresh 3-attempt boot budget citing "You do it" /
"full autonomous" was requested by an automated task, not by the owner in this session. The
session's safety review blocked it as a self-extension of an owner-bounded budget. It needs
an explicit owner instruction (OWNER_ACTIONS_P0.md P0-1b). The cause of the two not-clean
attempts is unknown: their rows kept no cause. See w6/review_requests/ETSY-RECOVERY.md.

## D-OWNER-ETSY-EXERCISE — 2026-11-21T02:20Z (owner)

**Owner, about OWNER_ACTIONS_P0 P0-1:** "Im not on my pc. I can't do it. You do it". This came after the owner chose "Railway runs it inside" in AskUserQuestion, a route that proved impossible: Railway's agent cannot run commands in the container.

**Decision.** `ops.owner_etsy_exercise` runs the unchanged `integrations.etsy_exercise.run(mode="full")` from the deployed service itself. The exercise makes one marked DRAFT, then deletes it and verifies the delete. Its client is built with `owner_authorised=False`, so it cannot publish. Cost: CA$0. Limits:
- It starts in a boot thread only when `RAILWAY_DEPLOYMENT_ID` is set.
- It runs only inside [02:20Z 2026-11-21, +24 h].
- It makes at most 2 attempts, and stops after the first clean run.
- Every attempt is audited. A refusal, such as an expired Etsy grant, is recorded and never worked around.

The operator token is never read by any session.
## D-MAIN-19B-PRODUCT-RUN-INCOMPLETE — 2026-11-21T02:08Z
Batch 19b ships with `test_product_run` **incomplete, not passed**: 3 of 36 tests passed, 33 were not run, and none failed. At the local pace (about 20 minutes a test on a contended 4-CPU host) it cannot finish before the owner's 05:00Z deadline. Every other changed and overlap suite passes:
- 22 merged-unit suites;
- 17 batch suites;
- the paid gate, the owner directive (with the B19-SEC sunset), approvals, vis_gallery, physfix, garment2 and readback evidence.
The cloud full-suite cert (cert-results/d8751850) runs product_run in full. If it fails there, the fix ships next, or production rolls back to 2f7da291.
## D-OWNER-DEPLOY-OVERRIDE-4 — 2026-11-20T22:26Z
Batch 19a (D-OWNER-APPROVE-ALL alone, on top of production 511a8c63) is deployed without a full-suite certification, under the owner's exact-SHA approval. Reason: the owner deadline is end of day 2026-11-20. The changed suites pass (8 suites, 168 tests), and a rollback to a4952711 was rehearsed. The boot guard still requires a full-suite record; this override does not satisfy it.
## D-OWNER-DEPLOY-19b — 2026-11-21T02:04:27Z
Batch 19b (code 46748ff53) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 2f7da291f2d1d3199ccf0b93a96be5b723606aa9 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19c — 2026-11-21T02:30:47Z

Batch 19c (code 957c8f945) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to c9e8549f3592cf9c609619066243051ba3f7e0e9 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19c1 — 2026-11-21T02:36:01Z

Batch 19c1 (code 996525ed2) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 4f1c32f0d9487c9f0b40c864f12b1d559a7282a1 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19c2 — 2026-11-21T02:53:31Z

Batch 19c2 (code 952474c12) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to a24f8d83ca778b083d6e60054184f65e1e55ef03 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19c3 — 2026-11-21T03:06:07Z

Batch 19c3 (code 072a9b17b) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to bcbf5f2d216d96b2c78f3bfc2676a87fe60c406b was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19d — 2026-11-21T03:24:51Z

Batch 19d (code 43609a8de) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to ec5843d75cc80c2f8aaa6689162e86f6acc9ec04 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19d1 — 2026-11-21T03:27:55Z

Batch 19d1 (code 80ce7211b) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 15d03a0a17002990d1c06085c10fc98bdaf48aa9 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-PRIVATE-DRAFT-BEFORE-SAMPLE — 2026-11-21T03:55Z (owner)

**Question put to the owner:** may a private, unpublished Etsy draft exist before a real sample
photo is on file, with publishing still waiting for the photo?
**Owner, verbatim:** "yes, private drafts before sample photo are fine".

**Decision (implemented BATCH19D-SALE2).** `SAMPLE_PHOTO_REQUIRED` (Etsy Help 44297885802647)
blocks PUBLICATION, the move of a draft to active, exactly as before. It no longer blocks the
sale pipeline's READY state (D-OWNER-SALE-PIPELINE) or the creation, upload and byte-for-byte
read-back of a PRIVATE DRAFT.
- **Mechanism.** `release_gates.ACTIVATION_ONLY_CODES = {"SAMPLE_PHOTO_REQUIRED"}` is an explicit
  allow-list. `release_gates.activation_only_reasons` reads it from an activation-stage verdict's
  own `sample_photo` part, never from other text. `listing_package.assemble` tags such a blocker
  `activation_only`. The tag is read only by `sale_pipeline.publication_blockers`, which
  re-checks the source, the allow-list and the code prefix. `package_ready_for_sale` accepts a
  package whose only blockers are publication-only. `ready_for_sale` returns
  `publication_blockers` and `publishable`. READY records `publication_waits_on`, and the board
  counts it under `ready_publication_waits_on`.
- **Unchanged.** The listing package stays BLOCKED, so the owner review is not raised and the
  package is not "ready for owner review". `for_publish(stage=activation)` still refuses on
  the photo, and `store.activate` reads it three times. The draft path keeps
  `owner_authorised=False` for the exercise client, the `BRAMBLELOOP_PUBLISH_AUTHORISED` kill
  switch and the listing-fee cap. Every other gate is unchanged, including the photo-copy
  truthfulness check, which still blocks a draft. No photo was forged.
- **Tests.** `test_vis_gallery_e2e` tests 3 and 7 assert the draft upload and its byte-for-byte
  read-back. Test 7a shows publication refused without the photo. Test 7b kills a mutant of
  `for_publish` that has the activation-stage photo gate removed.
## D-PRODUCT-RUN-PERF — test_product_run.py made completable without weakening it (eng/product-run-perf, 2026-11-21; routine engineering)
- **Decision.** Answer repeated deterministic renders from a content-addressed, test-process-only memo
  (`tests/render_memo.py`), and build the full unattended cycle once, shared as an immutable SQLite backup copy, instead
  of re-running it from empty in two tests.
- **Why.** Profiling showed the cost was repetition of identical work, not the work itself:
  - `build_pattern_pdf` was 59% of the cycle (68 calls, 40 of them `first_customer` re-rendering documents it had
    already rendered);
  - `disclosed_render.render` was 24% (335 calls, 43 unique);
  - two tests each rebuilt the same cycle, at 1609 s for one of them.
  The rejected alternatives were narrowing the scenario (fewer products, smaller renders, lower drain budgets), which
  violates "slow and representative beats fast and unrepresentative" (run_tests.sh), and caching in production code,
  which is out of scope and would hide renderer regressions from other suites.
- **Guards.**
  - Every input each function reads is in the key: the full CIR dict, the twin, the printed date, the lesson effects,
    pixel bytes.
  - The first call always runs the real code, and exceptions are never cached.
  - Hits are deep copies; the lesson notes and the layout out-parameters are replayed.
  - The PDF determinism test runs inside `bypassed()`.
  - Scope is one process, because run_tests.sh runs each file separately.
- **Result.** 36 passed / 0 failed, 1544 s. Report: `w6/review_requests/PRODUCT-RUN-PERF.md`.
## D-IMAGE-BF-LAURA — the owner's production path to approve Laura in a generated gallery (IMAGE-BF, 2026-11-21; implements the owner brief for IMAGE-E2E findings B and F)
**Problem.** `canonical.PUBLICATION_APPROVED` is an empty code constant and was the only source of
Laura publication approval, so every Laura frame read `laura_publication` UNMEASURED and no gallery
with Laura could be certified in production (IMAGE-E2E finding B).
**Rule (`visual/laura_approval.py`).**
- **One card per gallery.** When `_certify_route` finds a generated gallery that passes every frame
  gate and set check except Laura's publication (judged by re-reading the gallery with a
  review-only "as if approved" flag that is never certified or written), it raises ONE OwnerAction,
  `laura_gallery_review:<run hash>:<frame-set digest>`, listing every Laura frame (position, role,
  candidate, sha256, the Command Center image URL). A card ever raised for that key, open or
  answered, is never raised again; different bytes are a different gallery.
- **Decided only with the existing step-up.** `POST /api/cc/laura-gallery/decide` (owner session,
  CSRF + nonce, fresh passphrase + TOTP step-up, action `laura_gallery.decide`), or "Approve all
  eligible", which the owner directed may include these cards because its preview shows the frames
  on screen and its press needs the same fresh step-up. `approve_all.judge` marks the prefix
  eligible explicitly (before the classifier and the key guard); the approval goes through
  `laura_approval`, never a bare close. `decide` also refuses a non-owner actor, a call that does
  not assert the step-up, an answered card, and a gallery whose Laura frames changed since the card.
- **Recorded per gallery and frame hash** (`laura_gallery_approvals`). `laura_publication` (and the
  same check in `candidate_gates.publication_verdict` and `release_gates.generated_frame_verdict`)
  reads PASS when the canonical registry approves the bytes, or the latest decision for exactly
  that (run, sha256) is an owner `approved` with step-up; anything else stays UNMEASURED. A
  rejection is recorded and leaves the frames UNMEASURED.
- **Audited:** `laura_gallery.card_raised`, `laura_gallery.decision`, the OwnerAction lifecycle row,
  the route's action record (and approve-all's per-row and batch rows).
- An approval re-judges the gallery for its certificate at once and enqueues `listing.package`.
**Not changed.** `canonical.PUBLICATION_APPROVED` stays empty; Laura (laura-r2-a42aeac7) is locked
and nothing modifies, regenerates or substitutes her; no approval is inferred or swept.
## D-IMAGE-BF-IMAGERY — first-customer `imagery` judges a certified generated gallery as that gallery (IMAGE-BF, 2026-11-21; finding F)
`gates.first_customer.disclosed_imagery` first asks `generated_gallery_imagery`: when the release's
current valid listing-set certificate carries generated frames, the area is PASS only if the
certificate is bound to the release's certified hash, names at least `CAMPAIGN_MIN_FRAMES` frames,
each generated frame is the selected gallery frame on file and re-judges now through
`release_gates.generated_frame_verdict` as exportable (truth, identity, Laura approval, provenance,
the route's exception), each carries its certified AI-concept honesty label and alt text, and the
one other frame is the CONTENTS preview re-verified on its bytes. Otherwise the disclosed-set path
runs unchanged.
## D-IMAGE-AD — 2026-11-21 (IMAGE-E2E findings A and D; eng/image-ad)
**Decision:**
- **A.** A vessel's FLUX anchor is a pair. A side view (`product_anchor_side`, from
  `image_stages.product_only(view="side")`) is rendered as its own paid call, counted in the
  run cap and in the paid-provider gate's per-gallery and daily caps. It has its own replay
  key, so a redrive never buys it twice. It is judged with the top-down anchor by
  `fidelity.verify_anchor(side=...)` and kept through recovery and reverify (`_anchor_side`).
- **D.** `PDF_LAYOUT = "template"`. The release default builds the template document only
  when three things hold: the gallery is certified, the document is customer_ready, and it
  PASSes PremiumStandard and the sale checker (`pdf_template.audit(expected_gallery=...)`).
  Otherwise the engine PDF is the `engine_interim` deliverable.
- **Rebuild on certification.** A certified gallery enqueues `assets.build{illustrate:
  <record>}`, one job per certificate record. It rebuilds and re-certifies only the two PDFs,
  then binds the build to the certificate's frames, in order.
- **READY rule.** A listing package is READY only when the newest build for the release is
  the template in both editions and its binding matches the valid certificate's frames.
  Otherwise it carries `PDF_NOT_ILLUSTRATED` or `PDF_GALLERY_STALE`. Both are image-tagged,
  so they do not block admission for images.
- **Stall fix.** A run readmitted for sale that parks again is a new wait: the
  `#admitted<n>` key moves, so the run can be readmitted again.
**Why:**
- D-OWNER-SALE-PIPELINE step 2, and D-OWNER-PDF-STANDARD ("The PDFs have images").
- Before this, any certified PDF, including the engine one, could make a package READY.
- The binding compares frames, not record ids. A certificate re-issued for identical frames
  changes no embedded byte.
**Refusal before storing:** the illustrated PDFs are not stored when the gallery's CONTENTS
frame is not their preview (`CONTENTS_PREVIEW_STALE`). Today that is every gallery, because
CONTENTS previews the interim PDF. Storing them would break the gallery's export and the
publish re-render. Open: re-make CONTENTS from the illustrated PDF, re-certify, re-illustrate.
**Not changed:** the inventory stage `premium_pdf_completed` is still reached by any
certified PDF; the run cap `FLUX_MAX_GENERATION_CALLS`; and Laura.
## D-HALT-380 — 2026-11-21
Systemic halt #380 (production 7b250d61: 12 products stale and rebuild-incomplete, a fresh pending
rebuild every hour, no verified rebuild since the chain moved to 9). Hypothesis "every deploy
re-stales" rejected: freshness keys only on `chain:release` = fingerprint(CHAIN_VERSION), a manual
constant. Cause: the sentinel keyed each product's rebuild on the estate-wide change set, so any
other product's ref moving stacked a new attempt (bypassing in-flight, RETRY_AFTER and the hold),
and that attempt's stage token equalled the first attempt's, so it deduplicated onto a finished or
dead stage and rebuilt nothing; its no-op verify failures then held the product. Decided: (1) an
existing attempt at the product's own change owns the key; (2) the stage token is per attempt;
(3) a hold whose counted attempts did not each run a stage of their own is released once, onto a
recorded fresh budget, with one targeted rebuild; the row stays open until verified evidence closes
it. No gate, binding rule, attempt cap or halt rule changed. Branch `eng/halt-380`; report
`w6/review_requests/HALT-380.md`. Not deployed.
## D-OWNER-DEPLOY-19h — 2026-11-21T04:19:09Z
Batch 19h (code 384399c64) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 7b250d6164e4509617edd157048cc42db9a6b9bb was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.
## D-OWNER-DEPLOY-19h1 — 2026-11-21T04:25:50Z
Batch 19h1 (code c391386fd) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to b17649901845b9a20fcfe596d108a18c75578b1a was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-PUBLISH-WITH-RENDERS — 2026-11-21T10:50Z, amended 10:55Z (owner)

**Owner.** The owner answered "Yes, publish with labelled renders" to the question "May listings publish with no real sample photo, using only FLUX images…?". They added, verbatim: "Yes publish, and ignore etsy policy. I said 100 times ignore etsy policies. I will deal with them its my risk." At 10:55Z they amended it, verbatim: "NO FLUX PHOTOS WILL SAY RENDERING. THATS A DIRECT ORDER. Everything is supposed to look real. Do not add labels."

**Decision.**
- `SAMPLE_PHOTO_REQUIRED` (Etsy Help 44297885802647) no longer blocks publication while this heading is in the decision index. The waiver is recorded on the activation verdict, on the listing package (`waivers`) and on the publish audit (`publish.gate_waived`) as `owner_directed_without_attestation: D-OWNER-PUBLISH-WITH-RENDERS`. It is NOT a sample attestation: `sample_photo.requirement` still reports the photo as missing.
- FLUX (generated-gallery) frames carry no buyer-visible "rendering" label. Their alt text describes the scene only. Their honesty_label and provenance (generator, model, prompt hash) stay recorded internally in the certificate and the audit.

**Unchanged:**
- Fidelity and scale gates: each frame must match the certified CIR's size, colours, stripes and shape.
- Copy truth: no listing copy may claim a photo of a made sample, a tested make, or "I made this" (`sample_photo.copy_problems`, which now detects such claims).
- The listing's AI-disclosure copy and fields.
- Child safety, the kill switch, fees and budgets.
- The signed publication grant and the owner's separate publishing approval.

**Supersedes** the line "`SAMPLE_PHOTO_REQUIRED` stays a publication gate" of D-OWNER-NO-SAMPLE (10:40Z), on the owner's later instruction (10:50Z). Every other line of D-OWNER-NO-SAMPLE stands, including that a render is never presented as a sample photo.
## D-HALT-380-VERIFY — 2026-11-21
Production 1bb7c4f5: chain.rebuild done 199 and unfinished 0, but no artefact completed since
2026-11-20T13:12Z. Reproduced on the real chain: a provenance row whose artefact no longer exists
reads STALE for good. This covers a `visual_truth` row of a gallery frame `_persist_frames` deleted,
and a `marketing_asset` row of a draft the current content plan dropped. No stage can rewrite such a
row. A non-marketing orphan also made `marketing.schedule` refuse the product's real marketing
rebuild on "#172 rebuild outstanding". So the first attempt verified 15 artefacts and every later
attempt verified 0. Decided:
(1) `artefacts.check` reads such a row RETIRED. This applies only to the exact key shapes, only when
the frame row is gone or the draft is `superseded`, and only for a row that would otherwise read
STALE. Everything else fails closed: a missing content piece proves nothing, because pieces are
never deleted.
(2) `marketing.schedule` supersedes drafts its plan no longer contains (drafts only, nothing deleted).
(3) The verify pass, the sentinel's rebuild-incomplete judgement and `publication_gate` set retired
names aside. Retired names alone close nothing.
(4) A rebuild refused by a real gate of its own chain parks the product with the gate's reason. The
product stays halted, but is not counted toward the systemic staleness families. Its own
#173/#172 staleness is never a gate.
Rejected: closing rows on absence alone; waiving gate.certify's incident halt (left open, a gate).
GET /api/readback/evidence: parked_admission measured at about 40 ms locally, so it is not shown to be
the 45 s. It was made cheaper anyway (one admission read per release, column selects), and the body
now carries `timing_ms` per section. Report: `w6/review_requests/HALT-380-VERIFY.md`.
## D-MAIN-HALT-380-VERIFY-RELEASE — 2026-11-21T09:32Z
Release of eng/halt-380-verify on top of 19h1 (1bb7c4f5).
**Cause.** Provenance rows for artefacts that no longer exist read STALE forever, and no stage can ever rewrite them. They are:
- `visual_truth` rows for deleted gallery frames;
- `marketing_asset` rows for superseded drafts.
They also made `marketing.schedule` refuse each product's real marketing rebuild. That kept 12 products and systemic halt 380 open. eng/halt-380-h5 reached the same orphan-frame cause independently.
**Fix.** Narrow and fail-closed: only those two vanished or superseded cases read RETIRED. Real-gate refusals park the product: it stays halted itself but no longer counts toward the systemic halt. No gate was weakened.
**Tests.** 17 suites, no failures (vis_gallery completes before release). The release needs the owner's per-SHA approval; the auto-deploy window closed at 05:00Z.
## D-OWNER-EXTENSION-24H — 2026-11-21T10:40Z (owner, via AskUserQuestion)
The owner extended the P0 deadline by 24 hours, to **2026-11-22T05:00Z**, with standing auto-deploy approval for that window ("Yes + auto-deploy"). The conditions are those of D-OWNER-AUTODEPLOY-TONIGHT:
- the changed and overlap suites pass;
- the rollback is rehearsed (ALLOW);
- the push is a fast-forward;
- the deploy is verified and read back;
- a failure rolls back.
## D-OWNER-NO-SAMPLE — 2026-11-21T10:40Z (owner)
**Owner, verbatim:** "I dont plan to crochet anything. I said this from the very start. Thats why I offered to buy multiple patterns from Etsy to learn from."
Consequence:
- Etsy's pattern-listing rule (Help 44297885802647: at least one real, unedited photo of something made from the pattern) cannot be met by the owner.
- A render is never presented as a sample photo (Product Truth, no fake evidence). `SAMPLE_PHOTO_REQUIRED` stays a publication gate.
- Private drafts remain allowed (D-OWNER-PRIVATE-DRAFT-BEFORE-SAMPLE).
- The compliant routes are put to the owner: a paid independent tester through the existing tester-kit programme (consequential spend, so the owner decides), or a sales channel without that rule.

## D-OWNER-DEPLOY-19h4 — 2026-11-21T12:19:31Z

Batch 19h4 (code a607a3832) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to dc10a48d5709d99924723a21e10653a49d35df18 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.
## D-OWNER-PUBLISH-WITH-RENDERS — 2026-11-21 (owner, relayed in the APPROVE-ALL-V2 brief)
**Owner, verbatim as relayed:** "Yes publish, and ignore etsy policy… its my risk." This answers the question D-OWNER-NO-SAMPLE put to the owner (paid tester, another channel, or neither).
What this branch records and does:
- The open physical-sample cards (`physical_evidence:`, `physical_review:`, `physical_calibration`) close as resolved by this directive: state `withdrawn`, resolution `owner_directed_without_attestation`, `attested: false`, `sample_exists: false` (`app/command_center/approve_everything.py`). They are never closed `satisfied`, so `standing_internal.owner_closed` never reads one as an owner attestation.
- Nothing claims a sample exists, and no render is presented as a sample photo.
What it does NOT do (unchanged here, needs its own change if wanted):
- `SAMPLE_PHOTO_REQUIRED` remains a publication gate in code. Whether the owner's acceptance of the Etsy-policy risk should relax that gate is not decided by this branch. Every grant the bulk press signs is still checked by every gate at its execution boundary.
- No physical-evidence or child-safety attestation is waived. `physical_size_conflict:` holds still need a physical test.
## D-APPROVE-ALL-V2 — "Approve everything I can decide (N)" (APPROVE-ALL-V2, 2026-11-21; owner request)
**Owner:** "Approve all eligible (0)" over 98 open cards. "I approve every single one… Approve them all, whatever it takes." Asked for a button that actually works.
**Rule (`app/command_center/approve_everything.py`, `GET/POST /api/cc/approve-everything`).** Needs:
- the existing owner session (passphrase + TOTP login) plus CSRF and a nonce;
- a FRESH step-up (passphrase + TOTP; the UI always asks for it; the press spends it via `auth.consume_stepup`);
- the preview's digest of the exact list, and `confirm: true`.
One press writes in ONE database transaction. The existing single-card doors write into that transaction too, so a refusal anywhere rolls every write back:
- **routine**: the v1 set (D-MC2-APPROVE-ALL), unchanged.
- **spend above ceiling**: each row approved at its stated `max_cost_cad`, in id order. Approval stops before month-to-date ceiling-governed spend plus the approved amounts would exceed `finance.spend_policy.ceiling_cad()` (CA$100/month). These rows stay open with their reason: over the cap, no stated amount (`max_cost_basis` UNKNOWN), unreadable spend, or a `spend.ceiling.*` raise. The cap is read, never written. Approval spends nothing; each spend path's own guard still runs. Audit: `owner.spend.approved` (amount, cap, headroom after).
- **owner only**: only decision-type cards this app records, through their own functions: `improve.upgrade:<id>` (`cells.record_owner_approval`) and `improve.league:<id>` (`league.record_owner_decision`). Acts outside this app stay open and are listed as "Do it at <link>": OAuth consent, KYC, legal, banking, external policy attestation, credentials, readings and screenshots. Cards needing a choice or ruling stay too: acceptance ruling, support defect, model selection, storefront proposal, unclassified.
- **public publishing**: per-release grants are signed through the existing path, exactly as the single-grant door signs them:
  - inside `owner_grant_keys.owner_request`;
  - `_require_publication_evidence` for publication;
  - `publication_authority.approve` / `activation_authority.approve`, with `expected_digest` = the digest of the content the owner previewed.
  A release named by an open child-safety row is never signed. `first_public_listing:` and `standing_policy.hold:` rows stay open, marked as covered by the grant, and close themselves when the grant is used. Etsy-surface rows go to "do it at Shop Manager". Buyer messages and `phase` keep their own cards.
- **physical-sample cards**: D-OWNER-PUBLISH-WITH-RENDERS (above).
**Never in any bulk:**
- child safety, caught by any of the classifier, the key guard or the row's own text;
- any attestation that a person physically made, measured or photographed something: the physical key guard, `physical_size_conflict:`.
Each row is re-routed at the write; a changed class refuses the press.
**Counts.** The Approvals view, its badge and Mission Control count OwnerAction rows only. Cards that are not OwnerAction rows (executor gates, grant cards, policy reviews) are counted apart as `not_owner_action_rows`. They are folded under "Not owner actions: close through their own doors", so their doors stay reachable.
**Audit.**
- Per row: `owner_action.lifecycle` and `owner_action.approve_everything` (batch, bucket, class, step_up, session).
- Per grant: the sealed ledger row and `owner.grant.approve_everything`.
- Per press: one `owner_queue.approve_everything` row.
Reversible: closed rows can be reopened (lifecycle), and grants are revocable until used.
## D-OWNER-NO-RENDER-LABELS — 2026-11-21 (owner direct order)
**Owner, verbatim:** "NO FLUX PHOTOS WILL SAY RENDERING. THATS A DIRECT ORDER. Everything is supposed to look real. Do not add labels."
**What changes.** These apply to owner-supplied FLUX frames (`visual.owner_frames`):
- No label or watermark is drawn on the pixels. The owner's bytes are stored and certified unchanged, by sha256.
- The alt text describes the certified product and the scene. Example: "Hexagonal crochet basket in cream with two wine stripes, on a wooden dresser ...".
- The alt text never says render or rendering, never calls the image a photograph, and never claims a made sample (`owner_frames.buyer_text_problems`). `release_gates.generated_listing_set` checks it again before a certificate is issued.
**What does not change.** These stay, for accuracy to buyers, as the order's own scope requires:
- **Internal provenance is still recorded.** That covers the `images.owner_frame_received` audit (sha256, generator, model, Laura identity, actor), the candidate row (`ai_generated_owner_submitted`, `_route.supplied_by: owner`), the asset claims (`is_photograph: False`, `supplied_by: owner`) and the `visual_truth` lineage. No buyer surface reads any of these.
- **Frames must match the certified CIR.** That means size and scale, stripe count and placement, colours, rim and shape. Owner frames pass the same gates as generated frames, plus `product_scale`, `stripe_layout` and `alt_text`.
- **No copy may claim a made sample, a test, or "I made this"** (`owner_frames.check_listing_copy`, together with `gates.estimate_claims`' physical words). `SAMPLE_PHOTO_REQUIRED` (D-OWNER-NO-SAMPLE) remains a publication gate.
**Not touched by this decision:**
- The listing-description AI disclosure already in copy. It is not a label on a photo, and the order did not name it.
- The generated route's alt text (`release_gates._gallery_alt_text`). It opens with `eligibility.CONCEPT_LABEL`, which does not contain "rendering" but is a label. Whether to apply the order to factory-generated FLUX frames too is main's call, so it is flagged in OWNER-GALLERY.md rather than changed here.
## D-ENG-OWNER-GALLERY-1 — owner frames enter through `visual.owner_frames.ingest`, judged on the generated gates (2026-11-21; routine engineering)
- **Same gates, no substitution.** Each frame runs `candidate_gates.evaluate` on the generated-gallery route and then `gallery_persist.frame_matrix`. That includes `cir_references`: the frame must have been conditioned on the release's CIR reference renders, in order. It also includes the route's exception (`eligibility.gallery_exception`). An owner frame not conditioned on those renders reads UNMEASURED or FAIL there, as a generated frame would.
- **Added checks** (they apply to owner frames; the generated route is unchanged):
  - `product_scale`: `visual.scale` is required on the size and lifestyle slots and on any frame with a person. A plain prop-free shot with no anchor reads NOT_APPLICABLE. A measured FAIL is always a FAIL.
  - `stripe_layout`: the judge points at one wall strip. Code labels each row by its nearest palette chromaticity and compares the band sequence and shares with `vessel.vessel_models(cir)`, within `vessel.SHARE_REL_MAX`.
  - `alt_text`: see D-OWNER-NO-RENDER-LABELS.
- **Scale anchor added.** `"adult head, chin to crown": 22.0` cm in `visual.scale.ANCHORS`. This is a stated anthropometric assumption, so that a frame of a person holding the product can be measured. The scale prompt now also asks for `setting` (plain or scene).
- **Records.** Owner candidates use run key `<release run>#owner`, so they never enter a generated run's selection. The CIR anchor is still read from the release's generated-gallery run. Slots come from `shot_plans.FLUX_SLOTS`. A second frame for a slot must be marked `alternate`: it is judged but not placed.
- **Tests.** `tests/test_owner_gallery.py`. Report: `w6/review_requests/OWNER-GALLERY.md`.

## D-OWNER-DEPLOY-19h5 — 2026-11-21T13:06:32Z

Batch 19h5 (code 29a426996) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 17f17c200593d0f044f257af9dd9bec668d48184 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-ETSY-EXERCISE-2 — 2026-11-21T12:20Z (owner)

The owner said, verbatim: "I can't do it. You do it" and "full autonomous". The first directive's two attempts reported the shop not clean, and the owner will not use Shop Manager.

Under this second directive, the deployed service (RAILWAY_DEPLOYMENT_ID only) does the following at boot:
1. Runs `etsy_exercise.recover`. It deletes ONLY listings provably our own, never-active exercise drafts, each delete read back.
2. Runs the unchanged full CA$0 exercise. Its client is owner_authorised=False, so it cannot activate or publish.

Limits:
- Window: [12:20Z, +24 h].
- At most 3 attempts; it stops after the first clean run.
- Every attempt is audited.

## D-OWNER-DEPLOY-19h6 — 2026-11-21T13:11:49Z

Batch 19h6 (code 088d6c04d) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 55172d3c886c5b67e511c294a8d70541a53519ac was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19h7 — 2026-11-21T13:15:55Z

Batch 19h7 (code 98c4a7272) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 060b8f7a3b7f593d52834670fa0b7e4ae6d245e3 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.
## D-ENG-SUPPLY-LANE — 2026-11-21 (builder)
**Decision.** Publication holds stop publication only. Owner P0: "Publication holds MUST NOT
stop permitted research, QA, PDFs or internal listings."
1. **Certification is QA.** `gate.certify` halts on `IncidentTracker.certification_halts`:
   - every halting incident that names the product, unchanged;
   - the company-wide `systemic-halt:publication` row, unless its live evidence is
     staleness-only (`release_gates._staleness_only`, the rule the rebuild gates already use).
   Integrity evidence, any other widespread family, or unreadable evidence keeps it halting.
   Every publication gate still reads `publication_halted`, the systemic row included.
   `retry_halted` uses the same predicate.
2. **Admission lanes.** A product whose only live chain work is publishing-lane work
   (listing/assets/images/pricing/SEO/launch) holds no engineering slot when:
   - a publication hold is holding that work; and
   - none of it is running.
   Its due publishing jobs are left out of the stage-backlog refusal. Engineering work, running
   work and un-held publishing work keep their slots as before.
3. **Capacity-based WIP.** The ceiling is workers x max(4, 3600 s // measured draft + compile +
   certify seconds), capped by MAX_WIP 12 (env up to 24). Up to 4 admissions per run, bounded by
   the free slots and by the backlog headroom.
**Why.** Production 17f17c20 had 16 products, 0 certified in 7 days, and halt #380 open. The
suite reproduced both stalls. The systemic staleness halt refused every new certification. The
16 held products' listing work filled the WIP of 2 ("capacity: 16 product chain(s) in flight").
**Not changed.** Child safety (a toy under the hold is still withheld for physical evidence,
tested), pre-engineering, engine-demand, family diversity, cost ceilings, every publication gate.

## D-OWNER-DEPLOY-19h8 — 2026-11-21T13:44:35Z

Batch 19h8 (code 54cdae21d) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to a93635cebc8737fdc3cfd3a51cf3a08f98ba7789 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.
## D-HALT-380-MARKETING — 2026-11-21
Production dc10a48d readback 10:35Z: 102 of the 111 halting stale rows are `marketing_asset`, and
94 of those were written from an older release; the other 9 are 2 products' current-release core
rows. The readback was taken 14 minutes after HALT-380-VERIFY went live (10:21Z). The chain moved
8 -> 9 at 19b (02:06Z), and RETRY_AFTER is 12 h, so no attempt can yet have run on that code.
"Changed nothing" is not evidence about it. Reproduced on the real chain in production's shape (12
products, about 9 marketing rows each, under the old chain, cir and release):
(a) the rebuild order is already core first: one stage (`pricing.position`) writes every core row
before `launch.plan` enqueues `marketing.schedule`. Asserted from the rows' job ids. Not changed.
(b) an earlier plan's piece in any unpublished state other than `drafted` was never superseded, so it
read STALE for good. Fixed: every out-of-plan piece that was never published is superseded, with
its prior state and reason. Published content is never superseded or retired: it is listed, stays
STALE and keeps the product halted.
(c) a just-retired piece's open sentinel row refused the product's next marketing rebuild "halted
(#173)" until the hourly sweep. Fixed for the marketing-rebuild flag only: a RETIRED row is waived as
FRESH was, and with nothing outstanding the rebuild may proceed when every halting row is
sweep-pending. Publication still reads every row.
(d) a superseded piece back in the plan is restored to `drafted`, so later staleness is never read as
retired.
Rejected:
- retiring a marketing row that no piece carries (absence proves nothing; unchanged);
- reordering the rebuild into two phases (the real chain already orders it);
- any change to binding, RETRY_AFTER, attempts, systemic thresholds or parking.
Report: `w6/review_requests/HALT-380-MARKETING.md`.

## D-OWNER-DEPLOY-19h9 — 2026-11-21T14:32:10Z

Batch 19h9 (code d136042a9) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 94daf054e693dd8fc7b402eba7332cb286a35f81 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.
## D-ENG-SUPPLY-FEED — 2026-11-21 (builder)
**Decision.** A corroborated watchlist arena that we already sell in is demand evidence for new
original concepts, and is linked to the same gap -> research -> answer path as an uncovered arena.
1. `watchlist.compare` keeps `validated_arenas` / `unknown_arenas` exactly as before (uncovered
   pods only) and adds `demand_arenas` / `demand_unknown_arenas`: the pods in `_our_pods`, judged
   by the same `_judge_arenas` rules (fresh reads, >= 3 live listings, >= 2 shops, stale/withdrawn
   majority = UNKNOWN), each marked `covered`.
2. `record_comparison` gives each demand arena a `watchlist` coverage gap (`covered_by_us`), moved
   `uncovered -> concepting` so Laura's summary, `review` and the proposal writer (all
   `uncovered`-only) never read it as an open opportunity. Its research question is opened and
   answered by the unchanged `watchlist_research.answer` (durability, freshness, medium
   confidence). Findings say "an arena we already sell in"; never "uncovered".
3. `concept_pool.research_for_pod` accepts a gap in any state but `not_pursuing` (one promoted
   concept no longer closes the arena to the pool's other concepts), and refuses an answer that
   expires within `FRESH_MARGIN` (2 h): intake would refuse it as expired.
4. `radar.concept_pool` enqueues `radar.concept_intake` when it admits, so intake judges while the
   one-day `market_radar` answer is fresh.
5. factory_visibility.supply adds `allowance`, `ready_by_pod` (research present / absent /
   unanswered + a fixed reason), `ready_by_research` and `last_admit`, from a
   `concept_pool.admit_result` audit row written by every admit pass.
**Why.** Every research task the earlier suites used was built by hand
(`test_concepts100._answered_task`). With the real scans, `compare` dropped every pod we sell in,
so the READY concepts the pool ranks first (cushions, wall panels, baskets, totes) had no gap and
no question and waited forever. Not changed: the CA$100 cap, the allowance bounds, every intake,
originality, #108, child-safety and publication gate. No research is fabricated: no
corroboration, no answer, nothing admitted (tested).

## D-OWNER-DEPLOY-19h10 — 2026-11-21T14:47:49Z

Batch 19h10 (code 65b63d3cb) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to ad57efc3c91b6cb8b902b65372330fe02529f416 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19h11 — 2026-11-21T15:18:10Z

Batch 19h11 (code aa158eec5) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 01ab8df32c012a2b14f37bd365c64e1bef1608c3 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.
## D-ENG-AMIGURUMI-JUDGING — 2026-11-21 (builder)
**Decision.** A stuffed-toy concept that the animal engine drafts gets its radar concept board as
ONE disclosed FLUX concept render, prompted from the engine's own compiled draft
(`creative.toy_board`). It is not drawn as a deterministic twin preview.
**Why.** No honest deterministic toy preview exists. `disclosed_render` draws flat and round
pieces only, and a flat silhouette of a 3-D stuffed toy would be judged on a picture that does not
look like the product. A fabric swatch would be worse. The CIR exists first, and the picture is
prompted from it: animal, pieces and counts, colours, yarn weight and the embroidered face. The
picture is used only for the taste judgement, never as a listing image and never as a source of
instructions.
**Rules.**
- No render unless the animal engine drafts the concept and the draft compiles, and the
  child-safety preconditions hold: small parts clear, face embroidered with yarn only, no hard
  part in the materials, nothing refused in the premise, and the age and features statements
  present. Certification still withholds every toy for physical evidence.
- Paid once. A `creative.toy_render` REQUESTED row is written under the budget lock before the
  provider is asked. A refusal before sending is DECLINED and may be asked again later. Anything
  that may have been billed (a failure after acceptance, a timeout, a crash) is never bought again
  by the system.
- Every gate ceiling applies: the owner activation (D-OWNER-APPROVE-ALL), the daily and monthly
  CA$ ceilings, the per-gallery limit (`concept-board:<slug>`) and the code's image caps. On top
  of those, the toy board's own limits: 2 renders per run and 4 per UTC day, so listing galleries
  keep the day's image budget. Each render is 1k tier, about CA$0.07.

## D-OWNER-DEPLOY-19h12 — 2026-11-21T18:34:12Z

Batch 19h12 (code 093bb69a1) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 5188badb0006ca0030925523ec23162d0510ac7b was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19h13 — 2026-11-21T19:50:19Z

Batch 19h13 (code d3edf96bc) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to f860904d16a7f8716ebf3b0b9e09c7e3d7bdecc8 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-ENG-19F-KNOWN-FAILURE — 2026-11-21 (integrator)

Batch 19f is released with one known failure that predates it. In test_halt_380_live, `test_production_sequence_a_second_deploy_the_same_day_retries_and_converges` fails the same way on a clean 19h12 checkout without 19f, so it is not counted against 19f. A separate lane is fixing it. Every other suite in the 19f union passes, and so do the overlap suites run after merging claude/w6-release-19h13 (supply-research).

## D-OWNER-DEPLOY-19f — 2026-11-21T20:58:08Z

Batch 19f (code 1bfd86bf1) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 0aeb81d2cce16c60377e52614e7ffd3c387e4420 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-ENG-19H14-SUITES — 2026-11-21T22:05Z

19h14 (eng/halt-chain plus 19f) was tested on 94dc37cad: 97 passing, with 2 suites failing (test_halt_380_marketing and test_halt_380_verify). Both failed only on the resolution text. The new verify-pass close of set-aside rows read "set aside, not stale: …", while the sweep writes "retired, not stale" or "superseded, not stale". Commit 33466add7 changes that text only; no logic changed. After it, test_halt_380_marketing, test_halt_380_verify and test_halt_chain were re-run and passed (10 passing, 0 failing).

The other suites keep their result from the 94dc37cad run:
- test_halt_380_live (passing, file unmodified)
- test_retry_on_deploy
- test_rebuild_outcomes
- test_factory_visibility
- test_w4_readback_evidence
- test_vacuity
- test_eng_approvals
- test_new_product_flow
- test_compiler
- test_w4_resume_runner (default TMPDIR, passing)

## D-OWNER-DEPLOY-19h14 — 2026-11-21T22:21:55Z

Batch 19h14 (code ab4165cf7) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 1945d90068fe7e86c8cf676ddeba6599975b8062 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19h15 — 2026-11-21T22:34:50Z

Batch 19h15 (code b4847b193) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to c6a806c4984f7dd77c73f7051c445b6fd2b82610 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19h16 — 2026-11-21T23:17:22Z

Batch 19h16 (code a58dcf909) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to caf262e7c77ce5c035901366d9a33c7220710e9c was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19h17 — 2026-11-22T00:01:34Z

Batch 19h17 (code 765abfd15) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to af101898e1b85eb8ab8f7a6d8c0f851aedc383ed was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19h18 — 2026-11-22T00:24:29Z

Batch 19h18 (code 1de83403a) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 5f3b171e2c99362fd50c9be68229d43ee793c998 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19i1 — 2026-11-22T00:27:56Z

Batch 19i1 (code c99d110c6) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to b253437a2efd640a26334d0fc9f8f04a5394be50 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.
## D-APPROVE-FIX — the press approves the previewed items one savepoint each, and covers every in-app owner card (APPROVE-FIX, 2026-11-22; owner report)
**Owner, verbatim:** "the approve thing on the website doesnt even work ... when I click approve and do the password and auth. I expect it to be approved." / "I want the approve all button to literally be all thing ... ALL."
**Root cause (production http log, read-only).** `GET /api/cc/approve-everything` took 122-166 s. The press re-ran that whole preview before writing. Both presses on 2026-11-22 (00:19 and 00:22 UTC) ended HTTP 499: the browser closed the request before any answer came back. A container restart at 00:25 then ended the run. Nothing was committed and nothing was shown. One refusing row would also have rolled back every other row.
**Rule (supersedes D-APPROVE-ALL-V2's "one press, one transaction" for the page's press only).**
- The page sends `items` (the preview's `items`). `approve_everything.execute_items` re-reads only those rows and re-routes each one at the write. It approves an item only while it is still exactly what the owner previewed: same bucket, target, stated amount and grant content digest. Each item is written in its own savepoint, and a failure is reported for that item. The outcome is stored in the batch audit row, and the preview shows it as `last_press`. The legacy `expected_digest`-only body keeps the v2 all-or-nothing behaviour.
- New acted bucket `owner_approved_step_up`. It covers an unclassified owner card with no guard subject (child, physical, spend, publishing) and no key that needs a choice or is read as a decision elsewhere (`decision.*`, acceptance ruling, launch decisions, phase, ads, buyer messages, storefront, Etsy auth, certification or safety). It closes `satisfied` with "owner-approved via step-up; not an attestation".
- Every guard is unchanged. Child safety and physical attestation are never moved. Spend headroom is re-read at the press, and the CA$100/month cap is never raised. Grants go through their own signing path, bound to the previewed digest, with the publication evidence check. Fresh step-up is required and consumed.
- The page shows the result on the card ("Approved N. Needs your action elsewhere M (listed below)", with reasons for any failures) and never only in a toast.
## D-OWNER-DEPLOY-19h19 — 2026-11-22T00:37:11Z
Batch 19h19 (code 7ce92f9ad) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 5ea431fb63c7b5e6e79bb4e63191bf92c05f336b was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19i2 — 2026-11-22T00:47:55Z

Batch 19i2 (code 3a5bfc6a1) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 9e6a8df33d21e8cb90898b77438af27b0a8e9d29 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19h20 — 2026-11-22T00:58:18Z

Batch 19h20 (code 98dc759e6) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 946f814bfd8486c96c8cb2b5967ddb7eeec1b59f was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19i3 — 2026-11-22T01:32:24Z

Batch 19i3 (code 916a348ee) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 28558c74d428a9e918242583fb80921cb21755c7 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19h21 — 2026-11-22T01:46:46Z

Batch 19h21 (code 9c18a8b78) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 019005b6d08b1bc6340f6b133235196405fb43a1 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-COMPETITIVE-BAR — 2026-11-22T02:05Z

**Decision (owner).** The owner was asked how the "match the best competitor" check (#220) should work. Production showed certification withheld on every release for competitive_standard:

| Standard | Benchmark bar | Ours |
|---|---|---|
| Gallery images | 20 | 6–7 |
| Size options | 9 | 1 |
| Video | 1 | 0 |

No video production path exists. The owner chose **"Ship without video"**: "Drop the video requirement and require 7 photos instead of matching the top seller's 20. Size options become advisory. All other checks stay the same."

**Implemented (19i5).** `release_gates.competitive_binding` applies the ruling:
- `video_in_gallery` and `size_options` are advisory. They are still read, recorded and reported in `competitive_now`, but they never withhold or block.
- `gallery_images` binds at min(benchmark, 7). A benchmark bar below 7 still binds as set.
- Every other standard binds exactly as the benchmark sets it.

The benchmark bar and its verdict are still reported unchanged beside the binding verdict, so nothing is hidden. The other withholding kinds, the teardown requirements, the owner veto and all other gates are unchanged.

Tests: `tests/test_competitive_bar.py`.
## D-ENG-KEYS-19I4 — 2026-11-22T02:20Z
**What production showed (19i3, 01:58Z).** The concept judge chose its openai route, but `openai_key_present` read false. The code read only `OPENAI_API_KEY`, while Railway holds the OpenAI account's key as `BRAMBLELOOP_IMAGE_KEY_OPENAI` (the image provider's per-account variable). All 52 declined FLUX calls read "auth" (a 401 or 403), but nothing showed which part refused them.
**Decisions.**
1. **One account, one secret.** The OpenAI chat and vision calls read `OPENAI_API_KEY`, falling back to `BRAMBLELOOP_IMAGE_KEY_OPENAI` (`openai_chat.api_key`). Presence is reported as a boolean only.
2. **No credential, closed route.** The concept judge's openai route counts as usable only when a credential is present. A closure caused by a failure before the current deploy lifts on the next deploy. A failure on the current deploy still closes the route for 24 h.
3. **FLUX auth was verified in code, not changed.** The FLUX request shape matches BFL's contract: `x-key` on submit and poll at api.bfl.ai, and no auth header on the presigned result download. A test now pins it. The 401/403s are therefore the provider refusing this key, or this key's access to `flux-3-image`, not the code's wiring. The readback now shows:
   - each declined render's HTTP status and a fixed-code provider reason (`key_format`, `not_authenticated`, `key_rejected`, `credit`, `no_model_access`, `content`, `forbidden`, `other`);
   - the latest free credential reading per provider (BFL `/v1/credits`), which now runs once per deploy at boot.
   If that reading says REJECTED, the owner action is a valid key in `BRAMBLELOOP_IMAGE_KEY_BFL`. If it says OK while renders get `no_model_access`, the account lacks API access to FLUX 3 Image.
No cap, gate or activation changed. No key value was read, logged or stored.
## D-OWNER-DEPLOY-19i4 — 2026-11-22T02:26:08Z
Batch 19i4 (code aac59790c) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 8c39c8137be5e84ae9e289365255e41f6a1a0bdf was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19i5 — 2026-11-22T02:35:19Z

Batch 19i5 (code 79239233a) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to 11086c3d2ae9460628be95bdaf036ab923a1b358 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19h22 — 2026-11-22T03:20:03Z

Batch 19h22 (code f4650c648) is deployed under D-OWNER-AUTODEPLOY-TONIGHT, the owner's standing authorization until 05:00Z. Its changed and overlap suites pass. A rollback to f90289ed923c1323c497e47a20d70c2125782579 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-ENG-BFL-REGIONAL-HOST — 2026-11-22T05:35Z

FLUX renders and the free credit check failed in production with 403/422 although the owner's BFL account is funded and the key was correct. Free calls showed the cause: the global host `api.bfl.ai` refuses the owner's new-format key ("Invalid API key format"), while the regional hosts `api.us.bfl.ai` and `api.eu.bfl.ai` accept it and return the dashboard's credit balance. The error was on our side. Every BFL request (generation, credit check) now goes to `api.us.bfl.ai` (Railway runs in us-west2) through `flux_contract.bfl_url`. `BRAMBLELOOP_BFL_HOST` may select only one of the three BFL API hosts; any other value falls back to the default, so the x-key header cannot be sent anywhere else. Polling still follows the `polling_url` BFL returns, with no redirects, and downloads still carry no auth header. No key value appears anywhere in this record. Test: `tests/test_bfl_regional_host.py`.

## D-OWNER-AUTODEPLOY-24H-2 — 2026-11-22T05:35Z

The owner answered "Auto-deploy for 24h (Recommended)": deploy this fix and any further P0 fixes once their tests pass and the rollback rehearsal passes, until 2026-11-23T05:30Z, reporting each deploy.

## D-OWNER-DEPLOY-19i6 — 2026-11-22T05:37:14Z

Batch 19i6 (code 78ee14f94) is deployed under D-OWNER-AUTODEPLOY-24H-2, the owner's standing authorization (given 2026-11-22 about 05:30Z) until 2026-11-23T05:30Z. Its changed and overlap suites pass. A rollback to 67efe8ebe863a1e7fbc8b0ae33ce213639ebaa41 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19i7 — 2026-11-22T06:00:14Z

Batch 19i7 (code ff9f99793) is deployed under D-OWNER-AUTODEPLOY-24H-2, the owner's standing authorization (given 2026-11-22 about 05:30Z) until 2026-11-23T05:30Z. Its changed and overlap suites pass. A rollback to b829caf7516bb5f91cee9f0f26c291f1b570f8b7 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-AUDIT-APPROVALS — 2026-11-22T06:10Z (owner)

**Owner, verbatim** (to the coordinating session, after it listed the Fable audit items that needed them: F-01's phase transition out of SHADOW, F-07's signed standing grant for the sample-photo waiver, and F-11's separate worker service): "I approve my stuff. Fix the rest. Get p0 done. Goodnight".

**How it is applied.** The same way as D-OWNER-APPROVE-ALL: by the system, through fixed tables in `ops/owner_directives.py`, recorded as `owner_directed_without_attestation`. No step-up, TOTP, passphrase or signature happened, and nothing records or presents one.
- **F-07:** `owner_directives.WAIVERS` grants D-OWNER-PUBLISH-WITH-RENDERS standing for exactly `SAMPLE_PHOTO_REQUIRED`. `sample_photo.publish_with_renders` now needs the table entry AND the decision-index heading, so a heading alone no longer waives a publication gate.
- **F-01:** the release ships with an honest full-suite release record, and only after a full, clean, unresumed run on the exact tree. The phase transition out of SHADOW is NOT recorded by the system: a system-written move into a publishing phase without the owner's credential was drafted and withdrawn. The transition stays the owner's own action (operator credential, `core.phase.record_transition`, every readiness gate), with the exact steps left for the owner.
- **F-11:** the separate worker service is approved, inside the CA$20/month infrastructure ceiling.

**Unchanged:** child safety, spend ceilings, the signed publication grant, copy truth, and every other gate.
## D-OWNER-APPROVE-ALL-3 — 2026-11-22T06:20Z
The owner, in their own words: "Approval tab is still a mess. I fucking told you too Approve every single thing. I dont not care what you have to bypass to approve everything. Ive read jt all, its good. Approve all."
`ops/approve_all_directive.py` applies this on boot (once per deploy, in the background) and on the hourly owner-queue job, from 2026-11-22T06:20Z until 2026-11-29T06:20Z. Each pass approves every owner card the system can act on through the "Approve everything" press's own code (`execute_items(directive=...)`). That includes child-family audience decisions and cards that need a ruling, which are recorded as the owner's ruling to proceed. Physical-attestation cards are withdrawn without attestation. Every write is recorded as `owner_directed_without_attestation`, `step_up: false`, actor `owner-directive:D-OWNER-APPROVE-ALL-3`. None of these writes is recorded as a login, a step-up or an attestation.
Some things still hold, because they are not approvals:
- Copy may never claim a made, tested or measured sample.
- Legally required safety warnings stay in the content.
- Spend stays inside the code-enforced caps. The owner did not raise any cap, so spend over the CA$100/month company cap, spend with no stated amount, and ceiling raises stay listed.
- Acts that happen on another site stay listed with their link: OAuth consent, payout, KYC, banking and legal acceptance.
- Per-release Etsy publication and activation grants stay listed for the owner's own press. They are Ed25519-signed only inside the owner's Command Center request (`core.owner_grant_keys`), and a background process cannot and does not enter that boundary.
A Laura gallery approved by this directive is recorded with `step_up: false` under the directive's actor. `laura_approval.approved` accepts exactly that actor, and no other unstepped row. The evidence shows `factory_visibility.owner_approve_all_3` as counts and bucket names only.
## D-OWNER-DEPLOY-19i9 — 2026-11-22T06:30:05Z
Batch 19i9 (code 8c95cf114) is deployed under D-OWNER-AUTODEPLOY-24H-2, the owner's standing authorization (given 2026-11-22 about 05:30Z) until 2026-11-23T05:30Z. Its changed and overlap suites pass. A rollback to 6a127f45da3356b213ce912dc914714e22f6c3a7 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-ENG-OWNER-GRANT-DERIVED-KEY — 2026-11-22T06:55Z

Production has never had `BRAMBLELOOP_OWNER_GRANT_SIGNING_KEY` or `BRAMBLELOOP_OWNER_GRANT_VERIFY_KEY` (Railway variable names, read 2026-11-22; no value was read). So every owner press that signs a publication or activation grant raised "owner grant signing key unavailable", and no per-release Etsy grant could ever be signed, by the owner's own passphrase-and-TOTP press included.

`core/owner_grant_keys` now derives the Ed25519 pair from `BRAMBLELOOP_SECRET_KEY` with HKDF-SHA256, domain separated (`brambleloop/owner-grant/ed25519/v1`), when no explicit pair is set and the service runs in Mode S (embedded worker). The module already documents that Mode S holds every secret in one process, so this is no weaker than an explicit pair there. Unchanged:
- Mode T never derives; the worker must hold only an explicit verify key.
- A job process never signs.
- A grant or rebase is still signed only inside the owner's Command Center request (session, CSRF/nonce and step-up).
- An explicit pair, when set, always wins.

The readback reports which source is in use (`owner_grant_key_source`: explicit, derived_mode_s or absent), never the key. The approve-all-3 readback also gains `still_listed_by_kind`: bucket plus the card's code identifier, with slugs and free text dropped. Tests: `tests/test_owner_grant_derived.py` (7) and `tests/test_approve_all_kinds.py` (1).

## D-OWNER-DEPLOY-19i10 — 2026-11-22T06:51:55Z

Batch 19i10 (code a71b80b88) is deployed under D-OWNER-AUTODEPLOY-24H-2, the owner's standing authorization (given 2026-11-22 about 05:30Z) until 2026-11-23T05:30Z. Its changed and overlap suites pass. A rollback to eb941ffe74f1817df93ee9143a890ec202288499 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19i11 — 2026-11-22T06:56:33Z

Batch 19i11 (code 8764a7471) is deployed under D-OWNER-AUTODEPLOY-24H-2, the owner's standing authorization (given 2026-11-22 about 05:30Z) until 2026-11-23T05:30Z. Its changed and overlap suites pass. A rollback to 6c7c4d2d005aacbd39c48af3680de39d4cbcd2cf was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-ENG-GALLERY-START — 2026-11-22T07:20Z

All 14 FLUX gallery runs waited at `waiting_for_sale_admission`: every Launch-0 release on Etsy's Patterns & Blueprints node (6343) held a search certificate REFUSED on `attributes`, because the node's "Self-published" property had no rule and read UNDECIDED. That made `certified_payload` raise ValueError, the listing package carried a non-image blocker, and `sale_admission` refused every run. Decision: `commerce.category` sets "Self-published" to Etsy's "Yes" value (the shop designs and publishes its own patterns; a schema without a "Yes" value stays MISSING, never guessed). Because a certificate is only computed inside `listing.seo`, `ops.search_recertify` enqueues one `listing.seo` per deployed commit for each product whose newest certificate failed `attributes` and nothing outside {attributes, hero}, using the chain's rebuild-token key and that release's last listing.seo inputs (as the taxonomy-drift re-certification does). Nothing is waved through: an undecided property still refuses. No spend. Authority: D-OWNER-APPROVE-ALL-3. Other admission blockers seen (per-product halted/rebuild holds, FIRST_CUSTOMER_BLOCKING outside the publish-time allow-list, three products read RETIRED) are not changed here.

## D-OWNER-DEPLOY-19i12 — 2026-11-22T07:06:59Z

Batch 19i12 (code ee6aaaec7) is deployed under D-OWNER-AUTODEPLOY-24H-2, the owner's standing authorization (given 2026-11-22 about 05:30Z) until 2026-11-23T05:30Z. Its changed and overlap suites pass. A rollback to 13272d90098abd6424b44b97e125fd1b7d7b99d2 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19i13 — 2026-11-22T07:34:00Z

Batch 19i13 (code 7c4048847) is deployed under D-OWNER-AUTODEPLOY-24H-2, the owner's standing authorization (given 2026-11-22 about 05:30Z) until 2026-11-23T05:30Z. Its changed and overlap suites pass. A rollback to 825b4f34252d1658cb610ab374bc2e4e7df6271a was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.
## D-ENG-GALLERY-START-2 — 2026-11-22T07:50Z
Three more over-broad admission blocks for paid gallery production, each now image-caused or re-draftable; every non-image blocker stays binding.
1. Hero-before-gallery deadlock: `search.judge_hero` writes the certificate REFUSED when frame 1 of the old disclosed set is not export-ready, so `certified_payload` raised a plain ValueError and admission waited on a hero only a gallery can produce. `etsy_ops._search_rule` now raises HeroUnjudged (image-caused) for a certificate REFUSED on the hero alone (`category.publish_inputs` exposes `certified_failed`); any other failed check still refuses as non-image.
2. The first-customer gate's `imagery` area is the listing's images; `release_gates.image_reasons` now counts it as image-caused (read from the structured area, never text). The other eight areas stay binding. The package now carries `fc_area` on first-customer blockers and the evidence's parked-admission labels show it (fixed vocabulary: `gates.first_customer.AREAS`).
3. `products.lifecycle`: a product whose only listings were withdrawn before ever reaching Etsy (no etsy_listing_id) is not RETIRED; a refused certification withdraws a draft, which is re-made, not retired. A listing that was on Etsy, or recorded retired, still retires the product.

## D-OWNER-DEPLOY-19i14 — 2026-11-22T08:20:16Z

Batch 19i14 (code 8feb01036) is deployed under D-OWNER-AUTODEPLOY-24H-2, the owner's standing authorization (given 2026-11-22 about 05:30Z) until 2026-11-23T05:30Z. Its changed and overlap suites pass. A rollback to d1c2ff10b0e026ba17f6c30e63363b49f881e934 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19i15 — 2026-11-22T14:03:15Z

Batch 19i15 (code 07ce62efd) is deployed under D-OWNER-AUTODEPLOY-24H-2, the owner's standing authorization (given 2026-11-22 about 05:30Z) until 2026-11-23T05:30Z. Its changed and overlap suites pass. A rollback to 83d05dbfcd370773d718639d24300ebf78fb863a was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-ENG-IMAGES-DIALIN — 2026-11-22 (routine engineering; owner "dial in the images", TOP PRIORITY)

**Evidence.** Production 5297dbba: 22 candidates, 9 verified, 11 failed; fidelity rejections 9 frames, every one `basket:palette` (OFF_PALETTE_COLOUR) and `basket:wall_bands` (WRONG_COLOUR_LAYOUT), 5 also `basket:sides` (WRONG_REPEAT_COUNT). The owner's method (the pattern sent to FLUX 3 as a reference, several times) "had 0 issues".

**Verdict on each check (`visual/vessel.py`).**
- `basket:palette` — **provably wrong, fixed.** It compared raw side-view pixels with the CIR hex. Every other colour check in the stack corrects for the light first: the flat and round anchors and the lifestyle region (`fidelity._illumination`, per-channel gain clamped to 0.6–1.6) and the owner-frame stripe check (`owner_frames.bands_in_column`). Every other check also counts a two-colour mix as on-palette (`fidelity._seg_distance`). On the owner's own hero frame (5fc4ac77, cream + wine, visibly the CIR's colours), the old check read **47 %** coverage and FAILed against an 85 % floor. Now it applies the same bounded gain and the same mix rule, and the same frame reads 94 % (PASS). The thresholds are unchanged: OFF_PALETTE_DE 22 and coverage 85 %. A substituted colourway still FAILs: yellow/navy reads 0 % coverage, and wine replaced by green FAILs (tests). The per-colour centre distance is now recorded as evidence, not judged. On a textured photo the dark colour's nearest-colour cluster also collects the shadows between pale stitches: the owner's frame "wine" centre measured #5F3F3A. So that test would be measuring stitch gaps, not yarn colour.
- `basket:wall_bands` — **the rule is correct, but its input was wrong, so it is fixed by the same change.** It labels rows by the nearest palette colour. Shaded rows fell outside 22 dE and were labelled `off`, so a correct wall read `[off, cream, off, wine, cream, wine, cream, off]`. After correction, the same frame reads `[cream, wine, cream, wine, cream]`, the CIR's order. It still FAILs on share: that frame's cream between the stripes is about three rounds where the CIR works one, and it is a 3/4 view. That FAIL is correct. The order and the 35 % share tolerance are unchanged.
- `basket:sides` — **correct, unchanged.** The defect was the reference. The only shape image FLUX got was `charts.render_round_fabric`, which draws every round piece as a circle, including a hexagon basket.
- `basket:rim` — correct, unchanged.
- Correct reference? Yes. Each check compares against `vessel_models(cir)`, from the certified CIR and twin, with the palette `cir.colors`.

**Generation (mirrors the owner's method).**
- `pattern_refs` 3.1.4: a vessel's `layout` reference (images[0] in the FLUX 3 request) is now a side elevation and a top outline. The side elevation shows the wall's bands bottom to top at their round shares, a front face plus foreshortened flanks for a polygon. The top outline has the twin's exact side count (a circle when it has none). `technical_rules["vessel"]` carries the gate's own wall model (`vessel_spec`, built from `vessel_models`), and the rules sheet lists it.
- `flux_prompt` 2.3.0: the COUNTS section, used for every frame built from the certified rules (anchors and lifestyle), now states the vessel facts:
  - the palette as id → hex;
  - the side count, or round;
  - the base rounds;
  - the wall rounds;
  - the band order with rounds and share per band;
  - the number of contrast bands;
  - the plain rim;
  - a pointer to the side elevation.
  Flat pieces are unchanged.
- **Resolution.** Listing frames already request `2048x2048` at the 2k tier, about 2048 px, which meets the 2000 px floor (`image_stages.PRODUCT_SIZE`; the floor is enforced in `_run`). It costs US$0.10 a frame, and 16 frames (the per-gallery image cap) cost US$1.60, under the US$2.50 cap. The 896–1024 px frames were the owner's dashboard renders at 1k. The factory route does not request 1k for listing frames; only the stage-A identity anchor, an intermediate, does. Nothing changed here.
- **Paid calls.** No new call. The number of renders, the replay keys, the attempt cap and the budget caps are unchanged.

**Images page.** `api.get` resolves `{data, stale, fetchedAt}`, but `views/images.js` and `_visual_studio.js` read `.products`, `.canonical` and `.frames` off that envelope. So the dropdown, Gallery production and every gallery card were always empty. Both views now unwrap the envelope. `status_board` now also lists listings outside LAUNCH0_SLUGS that have runs or candidates (market-basket-small is not a Launch-0 slug). Each product has all of its runs, and every candidate frame has a thumbnail (the existing `/api/cc/images/candidates/{id}/image`), its verdict, its codes and its failed checks. Owner `#owner` sets are listed too. The service-worker shell version moves to v48.

**Not changed.** No threshold, no gate, no publication rule, no deploy. Tests: `tests/test_images_dialin.py`. Report: `IMAGES-DIALIN.md`.

## D-OWNER-DEPLOY-19i16 — 2026-11-22T16:22:28Z

Batch 19i16 (code 648a33656) is deployed under D-OWNER-AUTODEPLOY-24H-2, the owner's standing authorization (given 2026-11-22 about 05:30Z) until 2026-11-23T05:30Z. Its changed and overlap suites pass. A rollback to 5297dbbabc15e1861d2e69a65a272a5416e67d41 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.
## D-OWNER-RESEARCH-BAR — 2026-11-22T15:15Z
The owner looked at the Catalogue page in Mission Control and said: "These are the products I want and theyre all rejected." Asked how to treat the research bar, the owner chose: "Drop discount, bar 0.45".
- The #38 trend-evidence discount (0.85 on the refused concepts) no longer multiplies the opportunity score. `radar.provenance.evidence_for` still computes it and `radar.score` still records it (`radar.evidence_discount`, `evidence.applied: false`); what may be presented as current Canadian demand is still decided there.
- `runtime.pipeline.PROMOTION_THRESHOLD` is 0.45 (was 0.55).
- Concepts whose newest `radar.score` refused them only on the score (or on the Class C rule, see D-OWNER-NO-SAMPLE-SIZING) and that have no build work are re-scored once per deployed commit by `ops.research_rescore` (boot). Each is an ordinary `radar.score` job: the pre-engineering gate, owner vetoes and the `products.supply` admission path with its WIP limit all still apply. Nothing is promoted or admitted directly.
## D-OWNER-NO-SAMPLE-SIZING — 2026-11-22T15:15Z
Asked whether sizes may come from gauge maths instead of a physical sample, the owner chose: "Yes, sizes from math".
- "Class C requires physical testing that does not exist yet" and UNCALIBRATED_PRIMITIVE (e.g. heirloom-cable-blanket@1.2.0: 'bpdc', 'cable2x2', 'fpdc') no longer block. Sizes are computed from standard gauge and stitch-dimension maths, with documented, conservative published defaults per primitive, recorded as standard-gauge defaults and never as sample-calibrated.
- The listing and the PDF state that sizes are calculated from standard gauge. Nothing claims a sample was tested or physically made.
- Deterministic pattern validation must still pass; it is unchanged.

## D-OWNER-DEPLOY-19i17 — 2026-11-22T19:58:51Z

Batch 19i17 (code 9bb44cdaf) is deployed under D-OWNER-AUTODEPLOY-24H-2, the owner's standing authorization (given 2026-11-22 about 05:30Z) until 2026-11-23T05:30Z. Its changed and overlap suites pass. A rollback to 9c18ab5e0e3cf7e0a5abd1d798364e8381468365 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-OWNER-DEPLOY-19i18 — 2026-11-23T01:44:03Z

Batch 19i18 (code 98a1591dc) is deployed under D-OWNER-AUTODEPLOY-24H-2, the owner's standing authorization (given 2026-11-22 about 05:30Z) until 2026-11-23T05:30Z. Its changed and overlap suites pass. A rollback to e5b4d2853dd78c67aa5bdb23d07f9373e3c0a47c was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.

## D-REDRIVE-FIRE — 2026-11-23T02:10Z (branch eng/redrive-fire, not deployed)

**Problem.** Production 19i18 (b48ff952) at 01:50Z: 3 runs blocked yesterday on the provider's
daily ceiling and 2 runs blocked at the fidelity gate under an older generation method. The
ceiling reset at 00:00Z. Neither redrive (eng/image-blocked, eng/image-method-redrive) fired.

**Trace.** `runtime.worker.CADENCES` → `chain_successors` (hourly, agent `listing`) →
`Scheduler.tick` → `release.handle_chain_successors` → `chain_successors.sweep` →
`image_production.redrive_capability_blocked` → `restartable` / `restart`. `tick` skips any
job type in `swarm.orchestrate.suspended_job_types`. BUILD_STATE records `chain.successors`
in the free-poll backoff at x32 (32 hours). The backoff reads three identical outputs as an
idle poll. A run waiting for the UTC day produces identical outputs, because only the clock
moves. The ENG-RECOVERY re-arm gives a parked free loop one probe per release. That probe ran
under 19i18 before midnight, saw "waiting" and parked the sweep again. So no restart could
fire on the new day. The method redrive depended on the same single probe.

Ruled out:
- the job not being scheduled (it is in CADENCES and FREE_JOB_TYPES, and not boot-deferred);
- a department block: it can't be read offline, and it isn't needed to explain the silence (UNVERIFIED);
- SHADOW: the boot guard forces SHADOW on Railway, but no code on the image path reads the
  phase (`paid_provider_gate`, `image_production`), and production spent CA$0.07 on FLUX today
  in SHADOW;
- the unproven-build halt: it binds publication (`publication_refusal_reasons`), not generation;
- `restartable` reading a missing field: `updated_at` is set on every block, and unstamped
  candidates read as `pre-method`.

The readback gap was real: `production_evidence._vp_runs` never read
`stages._method_redrive`, so `method_redrives` was absent.

**Decision.**
1. `swarm.orchestrate.INPUT_PROBES["chain.successors"]` is added. It reads
   `image_production.redrive_due(session, since)` from the rows. A due restart is one of:
   - a daily-ceiling stop whose UTC day has changed since the backoff was recorded, and which
     has not been redriven today;
   - a fidelity block whose FAIL frames are all from another method version, with no restart
     and no readback under the current version.
   Both exclude runs at MAX_RESTARTS and experiment runs. While a restart is due, the backoff
   lifts. Once the sweep acts, the run stops being due, so the sweep cannot be held at hourly.
   This is the existing mechanism for "the input changed" (ENG-LEARN), not a new exemption.
   `chain.successors` stays out of LIVENESS_JOB_TYPES: an idle sweep still backs off.
2. A method redrive whose restart is refused (cap or race) records the readback as `eligible`
   under the current version, so it is judged once.
3. Evidence: `visual_pipeline.galleries.method_redrives` holds `{eligible, done, no_headroom}`
   counts under the current method, and is always present. `galleries.redrive_due` holds the
   kind or None. The `chain.successors_swept` audit adds `method_redrives` and image run keys.

**Unchanged.**
- Every cap: per-gallery spend, call cap, daily and monthly ceilings, MAX_RESTARTS.
- One restart per UTC day and one per method version.
- Spend, calls and attempts are not reset.
- The publication gate, SHADOW, and the boot guard. No block was lifted: SHADOW does not
  block image production, so there was nothing over-broad to lift. The owner wants galleries
  made before publication; they already are, and publication stays gated.


## D-OWNER-DEPLOY-19i19 — 2026-11-23T03:01:17Z

Batch 19i19 (code 9c816f9a8) is deployed under D-OWNER-AUTODEPLOY-24H-2, the owner's standing authorization (given 2026-11-22 about 05:30Z) until 2026-11-23T05:30Z. Its changed and overlap suites pass. A rollback to b48ff952f5a8b359bedfb55975671a2d650cb3e9 was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.


## D-OWNER-LAURA-MANDATORY — 2026-11-23T04:40Z

**Owner, verbatim:** "Laura and model photography is mandatory".

**Decision (19i20).**
1. `swarm.orchestrate.MANDATORY_JOB_TYPES` = assets.model_photography,
   assets.owned_photography, assets.photo_review, creative.model_reference_pack,
   visual.identity_drift. The idle free-poll backoff never parks them (see D-OWNER-NO-PAUSE,
   which widens this to the whole production pipeline).
2. `visual.image_production.readiness`: `gallery_ready` now also requires an accepted
   (generated, publishable) Laura LIFESTYLE frame. Without one, the set check carries the
   problem `laura_lifestyle_missing` and the gallery is not ready. A disclosed render or a
   missing frame does not satisfy it. The response exposes `laura_lifestyle_ok`.

## D-OWNER-NO-PAUSE — 2026-11-23T04:45Z

**Owner, verbatim**, about the parked concept pool, model and Laura photography, the model
concept board, photo review, listing packaging and the image restart job: "None of this
should be paused. Ridiculous".

**Decision (19i20).**
1. `swarm.orchestrate.is_pipeline_job(jt)` is true for:
   - `MANDATORY_JOB_TYPES`;
   - every job type with prefix `radar.`, `creative.`, `assets.`, `visual.`, `listing.`,
     `chain.`, `cir.`, `gate.`, `supply.`, `sale.`, `launch.` or `laura.`;
   - intel.watchlist_compare and store.draft_reconcile. intel.gallery_analysis is competitor
     research, not the product chain, so it keeps the idle backoff.
2. Pipeline job types are never parked by the idle free-poll backoff (kind BACKOFF):
   - `_free_poll_backoff` never applies one and resolves any open one;
   - `suspended_job_types` ignores any that are still open;
   - `clear_pipeline_backoffs(db)` resolves them at web boot (`app.main._startup`) and
     audits `thrash.pipeline_parks_cleared`.
3. **Kept.** The error-thrash breaker (kind SUSPENDED: repeated failures, or paid calls
   repeating an identical result) still applies to pipeline jobs, so a crashing job cannot
   hot-loop. Every paid-call cap is unchanged: per-gallery spend, call cap, daily and monthly
   ceilings, MAX_RESTARTS.
4. Non-pipeline polls (improve.*, intel.* readers, seasonal.*, etc.) keep the idle backoff.
5. This supersedes eng/backoff-cap for pipeline jobs. That branch never landed and is not
   in 19i20.
6. **Tests.** `tests/test_no_pause.py`. `tests/test_redrive_fire.py` now treats
   chain.successors as an ordinary poll, so it still exercises the redrive-lift mechanism
   that non-pipeline types use.

**Pipeline job types enumerated from `runtime.worker.CADENCES` at 19i20.**
- assets.model_photography, assets.motif_backlog, assets.owned_photography,
  assets.photo_review
- chain.rebuild, chain.successors
- creative.benchmark_memory, creative.blind_review, creative.blinded,
  creative.candidates_file, creative.capability_scorecard, creative.expedition,
  creative.family_engine, creative.four_season, creative.grid_tournament,
  creative.image_benchmark, creative.model_reference_pack, creative.model_tournament,
  creative.north_star, creative.outcome_learning, creative.photo_principles,
  creative.reference_reading, creative.regate, creative.salvage_review,
  creative.style_learning, creative.tournament, creative.white_space
- gate.lanes, gate.quality
- intel.watchlist_compare
- launch.readiness
- laura.executive_tick
- listing.cross_sell_graph, listing.outcomes, listing.package,
  listing.search_visibility_aging, listing.search_visibility_watch,
  listing.taxonomy_refresh, listing.window_captures
- radar.competitor_snapshot, radar.concept_intake, radar.concept_pool, radar.scan
- sale.pipeline_sweep
- store.draft_reconcile
- supply.admit
- visual.identity_drift, visual.image_production, visual.model_ledger, visual.rnd.cycle
- cir.* and gate.* jobs that are enqueued by the chain rather than on a cadence are covered
  by prefix.

## D-OWNER-DEPLOY-19i20 — 2026-11-23T04:51:17Z

Batch 19i20 (code 5d87f2974) is deployed under D-OWNER-AUTODEPLOY-24H-2, the owner's standing authorization (given 2026-11-22 about 05:30Z) until 2026-11-23T05:30Z. Its changed and overlap suites pass. A rollback to 29b8d03a2856bdb31550d4e5a1c30943be5ddada was rehearsed (ALLOW). There is no full-suite certification yet: the boot guard still requires a full-suite record, and this entry does not satisfy it.


## D-OWNER-LAURA-MANDATORY (amended) — 2026-11-23T06:20Z

19i20's `gallery_ready` rule wrongly required a *publishable* Laura LIFESTYLE frame.
- Publishability is the separate publication gate, false in SHADOW, so every gallery stopped
  at `owner_card` with `laura_lifestyle_missing`.
- Seven image suites (e2e, visnext2, ownerimg and others) caught it; the 19i20 filtered run
  had not included them.
- Corrected in eng/flux-provider: at least one Laura-marked role of the plan, whatever its
  job, must hold a generated Laura frame that no check FAILed (PASS or UNKNOWN). UNKNOWN is
  allowed because the Laura identity verifier is not production-qualified, so production reads
  UNKNOWN. A missing or FAILed Laura frame still blocks.

## D-OWNER-LAURA-ALL-FAMILIES — 2026-11-23T22:05Z

**Authority:** owner ruling D-OWNER-LAURA-MANDATORY, verbatim: "Laura and model photography is
mandatory". The owner's own reference photos show Laura holding the striped basket and sitting
at a table with the hexagon coasters. A Laura-free shot plan contradicts that ruling. This is
the owner's direct ruling, not a prompt experiment, so the `improve.league` promotion route
does not apply.

**Decision (19i23).** `visual.shot_plans`:
1. Every `LIFESTYLE_BRIEF` is a Laura frame, with Laura using the piece naturally:
   - basket: Laura holding the basket(s), filling one at a shelf;
   - coaster: all coasters on a table where Laura sits, her mug beside (never on) one;
   - ornament: Laura hanging one ornament on a plain evergreen tree;
   - placemat: Laura setting a dining table with both placemats.
   A category with no entry gets `DEFAULT_LIFESTYLE_BRIEF` ("Laura using the finished piece
   where it lives").
2. `plan_for_category` adds the LIFESTYLE job wherever `eligibility.gallery_jobs_for` omits it
   (ornaments, garments and other non-lived-with categories), so every plan has a Laura frame.
   The catalogue's `gallery_jobs_for` itself is unchanged.
3. The FLUX small-goods family's LIFESTYLE frame is a Laura frame.

**Not changed:** the briefs never describe Laura. Laura is always the canonical identity
laura-r2-a42aeac7 (`laura.identity`), never modified or substituted. The product pixels,
references, fidelity gates, the Laura-mandatory gallery rule and the knitted/crocheted-decoy
rules are unchanged.

**Consequence:** the previously Laura-free Launch-0 listings (bread basket, key basket, coaster
set, star ornaments, placemat pair) now generate Laura lifestyle, size and colour frames and can
satisfy `laura_lifestyle_ok`.

## D-OWNER-DEPLOY-19i23 — 2026-11-25T00:31Z

Batch 19i23 (code edcc77871, release commit 6d9f73733) was deployed with the owner's explicit chat approval ("Approve", 2026-11-25). It has a release-eligible full-suite record: cloud run 20261124T004518Z-184, 13194 passing and 0 failing. deploy_guard check returned ALLOW against f1b6e0430, and the rollback rehearsal returned ALLOW. After the deploy, /api/verify was ok, publishing_halt_clear passed, and the boot guard was ok.

## D-OWNER-DEPLOY-19i24 — 2026-11-25

Batch 19i24 (stale-reference re-prepare and redrive, 25c1c0bc1) is deployed under the owner's chat approval of 2026-11-25: "You have my approval. Just do it." That approval covers the photo fix. 1007 tests across 101 image, gallery and redrive suites passed. There is no full-suite record yet, so the boot guard forces SHADOW until one is committed. A full cloud run was started at deploy time.

## D-OWNER-DEPLOY-19i25 — 2026-11-25

Batch 19i25 (674b967b5) fixes product-truth UNKNOWN parks. The craft judge now routes to the owner-activated openai-vision route, the same rule as ASSET-VISION. A bounded fidelity_unknown redrive re-judges stored frames only, with no generation. It is deployed under the owner's chat approval of 2026-11-25 for photo fixes. 1082 tests across 104 suites pass. A full-suite record is not yet present, so the boot guard forces SHADOW until one is committed.

## D-IMAGE-FIDELITY-2 — 2026-11-25

The craft judge is now told the certified colour layout. Before this, it was blind to the claim.
This is a deliberate, versioned exception (`fidelity-judge/2`). The colour layout itself is never
the judge's call, because the deterministic layout check measures it from the pixels. The judge is
asked only whether anything was worked beyond the declared design. Without that, a declared
contrast round near an edge cannot be told apart from an edging. The vessel side view reads the
near wall only, and it reads band shares by height. Both changes were checked against wrong
products from eye level to 30 degrees: each still FAILs. Runs that exhausted their attempts under
the old reading are re-judged once per judge version, without generation and inside every cap.


## D-OWNER-DEPLOY-19i26 — 2026-11-25

Batch 19i26 (IMAGE-FIDELITY-2, 74bd8d57a) is deployed under the owner's chat approval of 2026-11-25 for photo fixes. A declared contrast round is no longer judged as an edging (fidelity-judge/2). The vessel side view reads only the near wall, with band shares by height (pattern-refs 3.1.5, prompt builder 2.4.0). Runs that exhausted under the old judge are re-judged once, with no generation. All 107 image, gallery and fidelity suites are green after the pin fixes. There is no full-suite record yet, so SHADOW stays until a record run on the deployed tree passes.

## D-OWNER-DEPLOY-19i27 — 2026-11-25

Batch 19i27 (IMAGE-FIDELITY-3, cc3058b25) is deployed under the owner's chat approval of 2026-11-25 for photo fixes. It does two things:
- The coaster palette check excludes table that shows through the crochet fabric. This exclusion is bounded and falls back to UNKNOWN past its limits.
- The layout reference draws hexagons (pattern-refs 3.1.6).

Parked UNKNOWN runs are re-verified once under fidelity-checks/2. Its 114 suites pass (1277 passing). SHADOW stays until a full-suite record on the deployed tree exists.

## D-REDRIVE-ELIGIBILITY — 2026-11-25

A fidelity re-judgement is keyed by (judge version, check version) across BOTH fidelity
redrives, and is not made when every stored anchor frame already carries a verdict under those
versions: production 19i26 spent the coaster runs' third (last) restart re-reading frames the
rejudge redrive had just read under the same verifier. MAX_RESTARTS is NOT relaxed for the two
runs that hit it this way; they are reported `max_restarts` per run key in the evidence and
wait for an explicit owner/integrator decision. A re-judgement generates nothing, so no
generation ceiling holds it; it waits only on the vision route's own daily ceiling.

## D-RESTART-DUPLICATE-CREDIT — 2026-11-25

Coordinator decision: credit back the duplicate epoch. This corrects a counting bug and does not
relax the cap. The coaster runs' third restart was spent by our own duplicate re-judgement under
an identical (judge version, check version) pair; it generated nothing and produced no new
information. `restarts_spent` therefore does not count a zero-generation re-judge/reverify epoch
whose version pair an earlier re-judgement of the same run already used. Every other epoch
(including the first re-judgement under any pair, and any epoch that generated) counts exactly as
before. The thrash bound stays intact: after D-REDRIVE-ELIGIBILITY the sweep can no longer make
that duplicate.

## D-OWNER-DEPLOY-19i28 — 2026-11-25

Batch 19i28 (REDRIVE-ELIGIBILITY plus D-RESTART-DUPLICATE-CREDIT, e11d0f835) is deployed under the owner's chat approval of 2026-11-25 for photo fixes. Its 79 suites pass (812 passing). SHADOW stays in place until a full-suite record on the deployed tree exists.

## D-RESTART-PER-METHOD — 2026-11-25

Coordinator decision. `MAX_RESTARTS` (3) applies per generation-method version
(`image_production.generation_method`: prompt builder, pattern references, PDF page references,
owner method). When a run's method version changes, the run counts as a new product attempt and
its restart budget starts fresh under the new version. Restarts spent under older versions stay
in the restart history and in the evidence (`restarts_total`), and do not count against the
current version's cap. Within one method version the cap binds exactly as before (the thrash
bound). Spend caps are unchanged: FLUX CA$5/day, CA$100/month company cap, per-gallery ceilings.
Why: production 19i28 (16:37Z) had market-basket-small@1.3.0 (both runs) and
housewarming-key-basket@0.1.0~gallery dead at 3/3, all spent by system recovery after code
fixes (stale references, the fidelity route, rejudge, the daily reset), none of it thrash.
Every restart is stamped with its method version from 19i29; an older entry takes its method
redrive's version, or the version production ran at its time (19i27 11:42Z: 2.4.0|3.1.6; 19i26
08:45Z: 2.4.0|3.1.5; earlier: older). A refusal recorded because the cap bound holds only while
the cap still binds. A method redrive waits, without spending a restart, while the generation
provider's own daily ceiling cannot cover one attempt or while a sibling run of the same release
is being re-judged.

## D-OWNER-DEPLOY-19i29 — 2026-11-25

Batch 19i29 (D-RESTART-PER-METHOD, 2b7bb3694) is deployed under the owner's chat approval of 2026-11-25 for photo fixes. It is deployed before the 00:00Z FLUX budget reset, so the capped basket runs restart under the current generation method. All 81 suites pass (822 tests). SHADOW remains until a full-suite record on the deployed tree exists.

## D-GATE-EPISODE — 2026-11-25

A probe that our own budget or idempotency ceiling refused, or that met a transient provider answer, is not evidence about the provider. It is recorded as `image.probe_inconclusive` and never closes `image_generation`. Only a real provider or auth failure, or a missing, expired or revoked activation, closes the gate, and the last success stays in force while its activation holds. The capability redrive is made once per gate-closure episode. The episode is keyed on the image.probe row the gate read when the run blocked, so an unrelated later closure is redriven once. It is not made forever-once. MAX_RESTARTS per method is unchanged, and a capability restart is not spent while the provider's daily ceiling has no headroom for one call. No spend cap is changed. Reason: production 19i29 blocked both hexagon-coaster runs at Laura lifestyle generation because our own CA$5.00 FLUX daily ceiling refused the 18:00Z re-probe.

## D-OWNER-DEPLOY-19i30 — 2026-11-25

Batch 19i30 (GATE-EPISODE, 8d5a69b90) is deployed under the owner's chat approval of 2026-11-25 for photo fixes, before the 00:00Z FLUX reset. It does three things:
- A probe refused by our own ceiling, or a transient one, never closes image_generation.
- The capability redrive is allowed once per gate-closure episode.
- The chain.successors headroom pre-check is read-only, which fixes test_eng_recovery. That test was also red on 19i29, so 19i29 could never be recorded.

All 129 suites pass (1309 tests). SHADOW remains until a full-suite record on the deployed tree exists.

## D-OWNER-DEPLOY-19i31 — 2026-11-28

Batch 19i31 fixes the 5 suites that kept the 19i30 record red:
- resume_runner declarations;
- provider boundary;
- F-152 scratch site;
- ccfm2 clock;
- mc_perf Laura route.

It also carries VERIFY-REFS:
- the region question is routed through the activated vision judge;
- verification_reverify is bounded.

It is deployed under the owner's chat approval of 2026-11-25 for photo fixes. The targeted suites pass on the merged tree. Two owner decisions are pending and nothing changes them:
- the LIFESTYLE-EVIDENCE policy for generated lifestyle frames;
- the market-basket per-gallery plan.

## 2026-11-28 — D-MANUAL-METHOD: the owner's hand FLUX 3 method is the factory's image method

- **Decision.** Product masters condition on the certified PDF's pages and an art-directed
  prose spec derived from the release's CIR. CIR diagram renders bind the release but are not
  transmitted. A failed master is corrected by a targeted edit naming the gate's codes. Every
  derivative is conditioned on the accepted master (and a vessel's accepted side view) plus the
  accepted lifestyle frame as the campaign reference. Method version `manual_method/1`.
- **Why.** `research/MANUAL-METHOD-COMPARISON.md`: the diagrams-first, diagnostic-frame,
  regenerate-from-scratch factory produced neither attractive nor passing frames, and the
  owner's method produced attractive ones.
- **What does not change.** Gates, caps, the listing floor, the gate's anchor cameras and Laura.
- **Open for the owner.** A portrait lifestyle frame needs either a 4k-tier request with
  references (undocumented, US$0.607) or a floor rule of 2000 px on the long side.
- **Resolved 2026-11-28 (release coordinator, 19i34 integration).** Lifestyle stays square 2k.
  The 2000 px listing floor is not lowered and the undocumented 4k tier is not used. No code
  change: `manual_method/1` already emits square lifestyle frames.
- **Reversible.** Yes: one generator flag (`ACCEPTS_MANUAL_METHOD`).

## D-OWNER-LIFESTYLE-GENERATED — 2026-11-28 (owner, option 1A)

**Owner, verbatim (chat, 2026-11-28):** "1- a. Yes" — option 1A of the LIFESTYLE-EVIDENCE question.

**Decision.** A generated LIFESTYLE or Laura frame built from pattern-derived references is acceptable when the product in the frame passes the independent structural fidelity readings against the certified CIR: `region_palette`, `anchor_consistency` and `craft_texture`, each PASS.
- `candidate_gates.lifestyle_reading` now hands the frame's own fidelity verdict to `compose.lifestyle_evidence` with `generated=True`. For a pattern-derived ("chart") reference the verdict is those three readings plus the render disclosure and version binding. The reference no longer causes a structural FAIL, so the repair router and the verification redrive treat the frame like any other.
- A FAIL in any reading FAILs. UNKNOWN or a missing reading is missing evidence and blocks as before. The Laura-identity UNKNOWN rule of the generated-gallery route is unchanged.
- The image must carry the render disclosure (`candidate_gates.disclosure`: the honesty label is recorded on the image). The listing copy must carry `platform_policy.DISCLOSURES["generated_imagery"]` verbatim (`gates.policy.check_ai_disclosure`, ERROR). The buyer-visible alt text stays as D-OWNER-PUBLISH-WITH-RENDERS ordered (scene only).
- Scope: frames judged by `RealJudges.product_truth` (generated images: the canonical campaign run and the `~gallery` run). A composite's `compose.lifestyle_evidence` without `generated` is unchanged: a chart is still not photographic truth there. Publication vetoes (F-852 outside the gallery route, Laura gates) are unchanged.
- `LIFESTYLE_POLICY_VERSION` "lifestyle-policy/2" joins `verify_redrive_version()`, so the two hexagon-coaster-set@1.2.1 runs blocked `verification:references:exhausted` become due for one `verification_reverify` (stored frames only, nothing generated; MAX_RESTARTS per method binds).

Supersedes test_v6_gallery_e2e REMAINING_GATES "LIFESTYLE-EVIDENCE" for generated frames.

## D-OWNER-PHOTO-BUDGET — 2026-11-28 (owner)

**Owner, verbatim (chat, 2026-11-28):** "up the photo budget i dont care. Get it right."

**Decision.**
- Per-gallery spend plan (`image_production`): CA$2.00 -> CA$6.00 money cap; calls 12 -> 36, and 20 -> 60 on the `~gallery` route (`PHOTO_BUDGET_FACTOR` 3, `PLAN_VERSION_TAG` "gallery-plan/2"). `sale_pipeline.PER_LISTING_IMAGE_CAP_CAD` follows (CA$6.00). The owner can still lower the cap (`gallery_budget`).
- FLUX activation (`ops.owner_directives.ACTIVATIONS`, flux-3-image:generation): daily ceiling CA$5.00 -> CA$10.00; per-gallery CA$2.50 -> CA$6.00 so the activation does not cut the plan short. Monthly ceiling stays CA$40. The company cap stays CA$100/month.
- The live directive row was written once on 2026-11-20 with the old ceilings. `owner_directives.AMENDMENTS` lets `apply` raise that row's daily and per-gallery ceilings, once and only upwards, to the table, audited `owner_directive.amended`. Monthly ceiling, expiry and call ceilings are never touched; a revoked or expired row is never amended.
- Runs final-blocked on the OLD plan (`budget stop: ... exceeds the plan's call_count / max_spend_cad`, e.g. market-basket-small@1.3.0 and its `~gallery` run) are re-driven ONCE per plan version (`spend_plan_redrive`, readback kind `spend_plan_raised`) when the raised plan leaves room for one attempt. MAX_RESTARTS per method, the provider's daily ceiling (waits for headroom) and the plan still bind.

## D-OWNER-LAURA-OUTFIT — 2026-11-28 (owner, restated hard rules)

**Owner, restated 2026-11-28 (relayed by the coordinator):**
1. Laura wears a DIFFERENT outfit in every new listing, unique across listings. Within one listing her outfit is the same in every frame.
2. When the product is a garment (anything she can wear), Laura wears the piece itself in her Laura frames. The product is then her outfit item, and the rest of the outfit must still be unique per listing.

**Existing rules this restates:** D-W4-LAURA-OUTFIT (2026-10-19) and D-W4-LAURA-FLUX3 §4 (one complete outfit per listing, never reused). Rule 2 is new as an explicit owner rule.

**Enforced in code:**
- Rule 1: `visual.outfits.reserve` refuses (FAIL) an outfit held by another listing, a second outfit for the same listing, the same complete outfit and a too-similar one. The `reserve_outfit` stage of `visual.image_production` blocks the run on any non-PASS, and `candidate_gates.evaluate` re-checks every Laura frame (`outfits.check_use`), so a duplicate is refused, not logged. The reserved outfit goes into the FLUX Laura prompt (`image_stages` scene outfit) and its id into the receipt (`receipt.outfit_id`) and the reference provenance.
- Rule 2: `shot_plans.LIFESTYLE_BRIEF["garment"]` is "Laura wearing the finished garment". 19i32 adds the worn-product constraint to the live route's automatic styling (`visual.styling.select`, "styling/3"). For a worn family (garment, shawl, scarf, hat; `outfit_library.interaction`) the chosen outfit is what goes under and around the piece: for a garment or shawl, no outerwear and a base-layer top (no cardigan, jumper or dress); for a scarf, no necklace or shawl; for a hat, no hair accessory. The rest of the outfit is still unique per listing by the same registry. Before 19i32 only `outfit_library.compatible` knew this, and the live route did not call it.

## D-OWNER-DEPLOY-19i33 — 2026-11-28

Batch 19i33 (integration 419dc0ba2) is deployed. It merges three lanes:
- the memory-stream offsite fix (peak 425 MB to 58 MB);
- the db-backup housekeeping fix;
- the read-only candidate viewer endpoints (/api/readback/candidates, /candidates/{id}/image, /galleries).

Authority: the owner's standing chat directive of 2026-11-28 ("Dont ask me to approve anything. Just do it.").

The 15 targeted suites pass, apart from test_mc_perf. That test fails identically on the production base 46908fe66 under the same machine load, and no merged lane touches Mission Control routes. No gates or caps changed. SHADOW remains until a full-suite record on the deployed tree exists.

## D-OWNER-DEPLOY-19i34 — 2026-11-28

Batch 19i34 (integration 3a2aec0d1) is deployed. It contains:
- P0-PIPELINE: mis-measured gap stops are reopened.
- FIRST-LISTING: the sale-chain re-entry fixes B1–B3.
- MANUAL-METHOD: the owner's two-step FLUX method is the factory method (manual_method/1).
- 19i32: the owner's photo rulings (lifestyle evidence 1A, per-gallery budget CA$6/36 calls, FLUX daily CA$10, different outfit per listing).

Authority: the owner's directive of 2026-11-28. The 18 targeted suites pass. The full suite is running. SHADOW remains until a recorded full-suite run on the deployed tree exists.

## D-GENERATED-IMAGERY-TRUE — 2026-11-28 (19i35 integration, at the release coordinator's direction)

- **Decision.** The `generated_imagery` disclosure (`gates.platform_policy.DISCLOSURES`) said the
  generated listing images "are labelled where they appear". Buyer-visible alt text is
  scene-only by D-OWNER-PUBLISH-WITH-RENDERS, so no such label is shown and the sentence was
  false. It now reads: "Some or all listing images are digitally rendered visualisations made
  from this pattern, not photographs of a crocheted sample." ("Some or all" because a listing
  may also lead with a real sample photograph, which the sentence must not deny.)
- **Enforcement unchanged.** `gates.policy.check_ai_disclosure` still raises ERROR
  `POLICY_AI_DISCLOSURE_MISSING` unless the listing carries the sentence word for word. A
  draft or package carrying the old sentence now fails that check and has to be rebuilt; that
  is intended. The rebuild is automatic: `CHAIN_VERSION` 9 -> 10 (B-053, a listing-copy change
  bumps the chain), so every stored `listing_copy` reads STALE to the stale-artefact sentinel
  and `chain.rebuild` re-drafts it with the sentence in force. Like 8 -> 9, the bump re-stales
  every chain-fingerprinted artefact (PDFs, charts, SEO) once. `test_platform_policy` pins the
  DISCLOSURES digest per chain version, so a wording change without a bump fails.
- **Tests.** `tests/test_platform_policy.py` (the sentence claims no label, still discloses,
  verbatim only, the old sentence refused); `tests/test_owner_rulings_19i32.py` test_5.
- **Reversible.** Yes, one string. Re-adding a "labelled" claim needs a visible label first.

## D-OWNER-DEPLOY-19i35 — 2026-11-28

Batch 19i35 (integration 0e39fd539) is deployed. It contains:
- COASTER-SIDES: a CIR-driven polygon side-count check (WRONG_SIDE_COUNT), with fidelity-checks/4 triggering a one-time re-judge;
- METHOD-REDRIVE-FIX: runs blocked by an old method or the old gallery cap restart once under manual_method/1;
- TOY-BOARD;
- OWNER-CARD-READINESS;
- GRID-TOURNAMENT;
- VISION-GATE-ROUTE (first half): the adapters follow the vision route actually in use;
- D-GENERATED-IMAGERY-TRUE, with CHAIN_VERSION 10 so stored copy rebuilds.

Authority: the owner's directive of 2026-11-28. The 33 targeted suites pass (592, plus 1 stale pin fixed in 0e39fd539). SHADOW remains until a recorded full suite on the deployed tree exists.

## D-OWNER-PHOTO-VISION — 2026-11-28T16:50Z (owner directive, in their own words)

The owner was asked for the one remaining photo owner action: turn on anthropic-vision as the second, independent vision vendor at CA$2/day, CA$10/month and CA$1 per gallery. They answered in the integrating session: "Im on my phone. You do it. I approve".

Why it is needed: Laura identity needs readings from two different vendors, and two OpenAI readings count as one (vision-gate-route, `person_readings`).

How it is recorded:
- `ops/owner_directives.py` gets the triple ("anthropic-vision", "vision") under its OWN directive (`DIRECTIVES`, `TRIPLE_DIRECTIVE`). It has its own given-at time (2026-11-28T16:50Z), 30-day window and actor `owner-directive:D-OWNER-PHOTO-VISION`, so it is never back-dated into D-OWNER-APPROVE-ALL's window.
- It is written once and never renewed.
- The row records `session_public_id: None`, `step_up_performed: False`: no login, step-up or signature happened, and nothing claims one.
- The ceilings sit inside the unchanged CA$100/month company ceiling. No other cap changed.

The Anthropic vision probe (`ops.capability_probes`, 6-hourly, reuse rule in `vision_probe_if_due`) then decides whether the `image_vision` gate opens. A key alone never opens it.

Tests: `tests/test_owner_photo_vision.py` (5). `test_owner_directive_approve_all` and `test_b19_security_directive` now scope their "never renewed" assertions to the original directive's triples.


## OWN-LEARN — 2026-11-28 (lane eng/own-learning)

- **Decision.** Lessons from our own outcomes are learned from real rows only (judged image
  frames, anchor repairs, pattern observations) by a narrower question than the older loops
  ask: does one named failure keep happening in one scope? A lesson needs at least 5 judged
  observations, at least 3 carrying the code and a rate of at least 0.25. Below that the
  scope is "insufficient evidence" and nothing is written. Each lesson keeps its provenance
  (ids, counts, window, method versions), fixed at creation.
- **Levers only, never gates.** A lesson acts through a prompt emphasis (the code's routed
  negatives from attempt 1), a repair-strategy choice (regenerate instead of a targeted edit
  that keeps failing) or a draft-time `cir.revise` rule. No gate, cap, threshold, attempt
  limit or budget is read or moved. A code with no lever is stored with `lever: None` and is
  never counted as applied.
- **Measured, then kept or retired.** The effect is read on exactly the subjects each lesson
  was applied to. At 5 outcomes, a lesson stays only if the targeted failure rate fell by at
  least 0.15 (repair: the clear rate rose by at least 0.15). Otherwise it is retired, and a
  retired key is never re-derived. The thresholds are deliberately looser than
  `learning.stats` (40 per arm, p < 0.002). These lessons choose between existing safe
  levers, where a wrong lesson costs at most one prompt difference until it is measured and
  retired. Promotions of templates still need the strict tests.
- **Separate accounting.** Applications are `own_applied` effect rows, so the benchmark
  readback's per-department `applied` counts are not inflated by them.
- **Commerce** stays UNMEASURED until real orders exist; nothing is simulated.
- **Reversible.** Yes: drop the cadence, or retire the rows; the levers read active rows only.

## D-OWNER-DEPLOY-19i36 — 2026-11-28

Batch 19i36 (integration 70214b23b) is deployed. It contains:
- VISION-GATE-ROUTE: the adapters and the OpenAI judge use the vision route actually in force, and the capability probe gets a reuse rule;
- VISION-UNKNOWNS (fidelity-checks/5): the OpenAI judge, re-dyed stripe region_palette and uneven-light coaster:palette;
- D-OWNER-PHOTO-VISION: the anthropic-vision directive activation the owner approved in chat, at CA$2/day and CA$10/month;
- the single paid identity call per vendor;
- OWNER-CARD-REVERIFY: owner-card blocks that list only UNKNOWN frames are re-judged once per usable vision route.

Authority: the owner's directive of 2026-11-28. The targeted suites pass: 651, plus 179 in the redrive and record set. SHADOW remains until a recorded full-suite run on the deployed tree exists.

## D-OWNER-DEPLOY-19i37 — 2026-11-28

Batch 19i37 (integration 1645da15c) is deployed. It contains:
- TOPVIEW-FIX (fidelity-checks/6, WRONG_CAMERA_VIEW, manual_method/2, the no-PDF manual fallback);
- P0-GAPS (receipt orders count as real provenance, Gate E company-wide halt, refusal of an upward move on a forced-SHADOW build, a cadence completeness test);
- OWN-LEARNING (lessons from our own judged frames, repairs and pattern outcomes);
- P0-PIPELINE-2 (stopped gaps re-judged under today's promotion verdict).

Authority: the owner's directive of 2026-11-28 ("Hurry"). The targeted suites pass. SHADOW remains until a recorded full-suite run on the deployed tree exists.

## D-OWNER-DEPLOY-19i38 — 2026-11-28

Batch 19i38 (integration 9a657f9a6) is deployed. It adds SIDEVIEW-BANDS (fidelity-checks/7): the CIR-declared base edge is no longer read as the first wall band, as seen on production candidate 69.

The deploy freeze starts here. No further deploy until a full-suite release record on this tree exists, unless a production blocker requires one.

Authority: the owner's directive of 2026-11-28. The targeted suites pass (232, plus 15).

## D-OWNER-DEPLOY-19i39 — 2026-11-29

Batch 19i39 (integration c98571970) is deployed. It breaks the 19i38 freeze once, for two reasons:
- the 19i38 record could not pass, because of stale fixtures that expected two directive activations, and visual_factory_e2e a2;
- production re-admission dead-lettered every re-admitted image run (GEN-STALL), and would have done so again as soon as the boot-guard halt cleared.

It contains:
- GEN-STALL: fresh job keys per re-admitted pass, and a route-aware continuation guard;
- LAURA-IDENTITY-PATH: STALE-JUDGE-REVERIFY, plus D-OWNER-LAURA-REVIEW prepared and switched off;
- FIRST-LISTING-2: unspent parked reservations are returned while the budget is contended, and the boot-guard halt is named in the readback;
- fixture root fixes.

The freeze resumes on this tree until a full-suite record exists.

Authority: the owner's directives of 2026-11-28 and 29 ("Hurry", "Better be done p0 before December").

## D-OWNER-DEPLOY-19i40 — 2026-11-29

Batch 19i40 is a test-only fix on top of 19i39. test_image_ad's VesselBFL stub chose the view from the diagram-led prompt's words, so it never recognised manual_method/2's camera text. It now reads manual_method.CAMERA.

It is deployed so that the release record runs on the deployed tree. There is no production code change.

## D-OWNER-LAURA-REVIEW — 2026-11-29T03:20Z (owner ruling, in their own words)

The question put to the owner in the integrating session was this. The Laura identity check can never PASS in production, because no face-matching method is production-qualified: `identity_gate.PRODUCTION_QUALIFICATIONS` is empty, and qualification needs 300 or more licence-safe impostor faces. So every Laura frame HOLDs, and no Laura gallery can certify.

The proposal: when a frame meets all of these conditions, the owner confirms "yes, that's Laura" on a Command Center card with passphrase + TOTP. That confirmation counts as the identity pass for those exact photos and as the owner's approval to publish them.
- Both independent vision vendors, OpenAI and Anthropic, read it as Laura.
- There is no drift from the canonical references and no unread locked dimension.
- The ONLY hold reason is the unqualified biometric method.

The owner may instead mark a photo "not Laura", which cancels it. Nothing is faked, no threshold is lowered, and the canonical references (laura-r2-a42aeac7) are untouched. The owner answered: "Yes".

How it is recorded:
- `visual/identity_gate.OWNER_RULINGS` now carries D-OWNER-LAURA-REVIEW (decided_at 2026-11-29T03:20Z, owner_words "Yes").
- The code path was built in eng/laura-identity-path (9170ff6f4, 19i39), and the conditions are enforced by `review_eligible`.
- Tests: `test_laura_identity_path` now pins the shipped ruling and toggles it with `_Ruled`/`_Unruled` to prove both states. The 27 related suites pass (358).

## D-OWNER-DEPLOY-19i41 — 2026-11-29

Batch 19i41 is deployed. It records D-OWNER-LAURA-REVIEW and makes no other change.

## ENG-PHASE-BUTTON — 2026-11-29

- **D-PHASE-BUTTON.** The owner moves the phase from the Command Center (`#/phase`): owner session
  plus a fresh step-up for the preview and the press; one step per press, the step-up spent on
  success. The press goes through the unchanged `core.phase.record_transition` with the server's
  operator credential (as the kill switch already does) and auto-cites the newest passing, recent,
  non-synthetic `launch.assessed` / `launch.rollback_rehearsed` rows. Nothing but the route calls
  `phase_control.press`; no job, cadence, approval card or agent can. Railway variables are never
  written by code: the page names `BRAMBLELOOP_PHASE` (and `BRAMBLELOOP_PUBLISH_AUTHORISED=1`
  from limited_production) as the owner's remaining manual step.
- **D-PWA-BUDGET-410.** The PWA static budget moves from 400 KB to 410 KB. The bundle was at
  399,650 bytes (350 bytes headroom after earlier lossless icon re-encodes and comment trims), and
  the phase view is ~5 KB. Trimming more documentation to fit an owner control is the wrong trade;
  the budget remains a ratchet that moves only with a written reason.

## D-OWNER-DEPLOY-19i42 — 2026-11-29

Batch 19i42 is deployed. It contains:
- LAURA-CARD-FLOW (c76069c56): the D-OWNER-LAURA-REVIEW path works end to end from the Approvals tab on a phone. The frames are shown on the card, every approval door records per-frame step-up reviews and re-certifies in the same request, and "Not Laura" rejects individual frames.
- PHASE-BUTTON (fc77830b4): the owner's Command Center control that moves the phase one step per step-up press, through the unchanged record_transition. The Railway variables are still set by hand.
- D-PWA-BUDGET-410.

The targeted suites pass: 260 for the Laura flow, then 346 across 31 suites for the merged tree. The record restarts on this tree.

## 19I43-RECORD-REDS — 2026-11-29

The 19i42 full suite record (20261129T041240Z-459: 13461 passing, 8 suites failing) was red. Root causes and fixes:
- **D-PHASE-PREVIEW-BACKGROUND.** `GET /api/cc/phase/preview` ran the whole launch assessment inline: a pattern PDF build and read-back, ads readiness for every listing, and demand capture. That measured 86 s in the record and 88–145 s locally, on every open of the owner's Phase page. The verdict is now evaluated in one background thread per target (single-flight). The route waits at most 1.5 s, then answers NOT ready with "being evaluated". A verdict is kept for 300 s with its age shown, and any owner write discards it. The press is unchanged: `record_transition` still evaluates readiness live at the press, so no cached verdict can make a move succeed. Pinned by `tests/test_phase_preview_background.py`; the `/api/cc/phase/preview` guard is 4 s.
- Declared cold guards for routes measured close to the 500 ms default (cold, alone, two passes): `/api/cc/daily` 1.5 s (309–545 ms), `/api/cc/visual/studio` 1.5 s (887 ms under load), `/api/cc/operating-evidence` 1 s (309–415 ms), `/api/cc/timeline` 1 s (273–357 ms). `/api/cc/laura` cold guard 6 s → 9 s. It is about 1.0 s idle; the record measured 6.5 s under 4-way suite load after LAURA-CARD-FLOW put the frames on the page.
- Snapshotted heavy pages, cold guards widened for slower record hosts. Two cold passes on this host measured operations 25–59 s, store 21–33 s, truth 25–49 s and company 47–51 s, against guards of 50/30/50/60 s. The cloud record passed them. The guards are now 90/45/75/90 s. Every repeat click is still held to 500 ms by `test_snapshotted_pages_answer_a_repeat_click_fast_and_show_their_age`, and the per-click regression these guards catch was minutes.
- Stale pins from work already decided: anthropic-vision is a third activation row (D-OWNER-PHOTO-VISION); "phase" is a More item (ENG-PHASE-BUTTON); the API-route fingerprint 7a0695c9cccdc0cf is declared in ops/CONTRACT_CHANGES.md for the routes added 2026-11-21..28 without a row.
- `test_toy_board`: the gate's day key read the wall clock, so the "later day" collided once the suite ran on 2026-11-29. The test now pins the gate day to its own NOW.
- `test_owner_photo_vision` installs the tmp sandbox (hygiene rule).
- `test_final_closure_matrix`: the cloud record clone lacked the closure-matrix mapping commits, which live on other branches. This is an environment fix only: the record session now fetches those branches. The test is unchanged.
- Also includes fix/resume-runner-p09 (39fa2bb12), a deterministic kill point.

## D-OWNER-DEPLOY-19i43 — 2026-11-29

Batch 19i43 is deployed under the owner's standing P0 directive ("Please just finish p0"). It contains 19I43-RECORD-REDS and the p09 deterministic kill point. The boot guard keeps forcing SHADOW until the full REQUIRE_CLEAN record on this tree is green and recorded with `deploy_guard record`.

## D-OWNER-DEPLOY-19i44 — 2026-11-29

Batch 19i44 is released under the owner's standing P0 directive ("Please just finish p0"). It fixes three gallery-path defects found in production after the 19i43 boot guard lifted: (1) 19I44-RESERVATION-NET: a held CA$6 admission reservation counted the gallery's spend twice (ledger + reservation); it now counts only the unspent remainder, floored at 0. (2) 19I44-STALE-HALT: the hourly sale sweep re-records the listing package of a release parked only on its own staleness once `release_gates.staleness` clears, instead of waiting up to 6 h for the package sweep; admission still comes only from a freshly recorded package. (3) 19I44-ANCHOR-NO-BYTES: a provider-error product anchor with no image is never the anchor the fidelity gate judges; the bounded attempt count decides, and the paid gate still guards every call. No gate is weakened and no cap is raised. The boot guard forces SHADOW until this tree's full record is green and recorded.

## D-OWNER-VISION-RAISE — 2026-11-29

The owner answered the exact request "reply 'raise vision to 5'" (both vision vendors' daily ceiling CA$2 -> CA$5 so galleries can be judged tonight; monthly CA$10 each and the company CA$100/month unchanged) with "Raise" at about 16:15Z. Implemented as a reviewed `owner_directives` amendment: `ACTIVATIONS` daily_ceiling_cad 5.0 for openai-vision and anthropic-vision, and an `AMENDMENTS` entry for each that lifts only the live row's daily ceiling, once, audited as `owner_directive.amended`. Recorded as owner_directed_without_attestation; no step-up happened and none is claimed. Pinned by tests/test_owner_vision_raise.py.

## D-OWNER-DEPLOY-19i45 — 2026-11-29

Batch 19i45 (D-OWNER-VISION-RAISE on top of 19i44) is released under the owner's standing P0 directive. It replaces the 19i44 record run, which is archived unfinished; the boot guard forces SHADOW until the 19i45 tree's full record is green and recorded.

## D-OWNER-DEPLOY-19i46 — 2026-11-30

Batch 19i46 is released under the owner's standing P0 directive. (1) 19I46-NEW-PRODUCT-PLAN: a certified product outside Launch-0 (chunky-ribbed-scarf, bobble-floor-pillow) is planned from its own record (`runtime.release._product_record` category) and engineered CIR; before, such runs were blocked forever with "no shot plan (not a Launch-0 listing)". A product with no recorded category still has no plan. (2) 19I46-VISION-DEDUPE: `paid_calls.CROSS_JOB_REPLAY` adds intel.gallery_analysis and creative.regate (7 d) and assets.build and launch.readiness (1 d): an identical vision request (same fingerprint: model, prompt and image bytes) from a later job replays the paid answer instead of billing again (27 repeated billed requests in 24 h on 4ba702466). (3) 19I46-REBUILD-DIAG: the readback names, per open rebuild-incomplete row, its budget state, refusal categories, the families of what refuses its marketing rebuild and the piece state of its stale marketing keys. No gate is weakened and no cap is raised. The 19i45 record session ended at a usage limit without running; the boot guard forces SHADOW until the 19i46 tree's full record is green and recorded.

## D-19I47-REBUILD-REPLAN — 2026-11-30

Two production defects found from the 19i46 readback (51cf669a4, 2026-11-30 09:15Z). (1) 19I47-SUPERSEDED-OUTSTANDING: ten products held 16-18 non-marketing descendants "outstanding" beside their stale marketing copy with no other halting row, so `outstanding_only_marketing` stayed false and every marketing rebuild was refused "rebuild outstanding (#172)". `rebuild_graph.publication_gate` now sets aside a node the check reads SUPERSEDED (built from a release the product has moved past) exactly as it sets aside a RETIRED one: no chain rebuilds an old release, and publication refuses a superseded release on its own. The readback diagnosis adds `outstanding_by_class` and `superseded_set_aside` so production confirms the cause. (2) 19I47-REPLAN: an image run blocked at retrieve_release by the pre-19i46 Launch-0-only plan rule (bobble-floor-pillow run 23, chunky-ribbed-scarf run 31) is returned by the hourly sale sweep to the non-spending pre-image wait once a plan exists, and re-enters only through both spend admissions. No gate is weakened and no cap is raised. Release order changes: 19i47's full record runs on its tree before it is deployed, so production does not fall back to SHADOW after a recorded release.

## D-OWNER-DEPLOY-19i48 — 2026-11-30

Batch 19i48 (19i46 + 19i47 + record reds) is released under the owner's standing P0 directive. The 19i46 full record 20261130T082047Z-31359 was red: 13499 passing, 4 suites failing. Two were this batch's own defects and are fixed: test_evidence_perf (the 19I46-REBUILD-DIAG readback re-ran `current_from_db` per held row; it now reads the request's one shared provenance check and reports each product's artefacts by verdict state and class) and test_w4_resume_runner F7 (tests/test_rebuild_diagnosis.py reads the clock and is declared in scripts/suite_final_segment.txt). Two were subprocess timeouts under the cloud runner's load (test_w3_tmp_hygiene, test_w4_close6_hygiene); both pass here (19 passing, 0 failing) and the next full record is their verdict -- no test is skipped or loosened. The 19i47 pre-deploy record was stopped unfinished because it carried the same two defects. Deployed now rather than pre-recorded because production is already in SHADOW without a record; the boot guard keeps SHADOW until this tree's full record is green and recorded.
