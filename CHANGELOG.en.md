# Vudgio · Change Log (English)

> This repo carries no separate version number; see the README for the current main state. This log records date sections per push batch; a dated section is the state of main at that time.

## 2026-11-27

### Unreleased · 2026-11-27 — The render gate gains a router: no browser, static tier

> Basis: one task card's — structural-analogy survey and graceful-degradation refit (2026-11-27).

- **Gap**: the mechanical gate had two tiers — `take_shots.mjs` opens a real browser and measures what is actually on screen, while `glass_audit.py` / `motion_audit.py` read source and measure the declarations themselves. There was no router between them: with no browser the render tier simply failed to start, and the static tier was never picked up automatically.
- **New `scripts/gate_router.py`**: probes `node` plus a browser (`CHROME_PATH` → platform defaults → PATH, the same order as `findChrome()`). Both present → render tier; either missing → static tier, with one line in the report saying "enhancement not enabled: missing X" and the five `RENDER_ONLY` items listed one by one under `lost`.
- **One set of truth**: both tiers emit only gate name, exit code and last summary line. The static tier never produces a number that only the render tier can measure — no overflow readings, no console-error counts.
- **Single-file targets run isolated**: `motion_audit.py` takes `--root` and walks a directory, so pointing it at the target's directory attributes a sibling file's findings to the target. A single-file target is copied into a temporary directory before the scan.
- **Three outcomes reported apart**: `pass` / `findings` / `incomplete` — "could not run" never impersonates "found something".
- **What is lost**: horizontal overflow, console errors and failed images, the rendered result of undersized type / tight leading / translucent text, dialog overflow and input zoom, and measured motion frames. None of these exist in source.
- **Untouched**: the existing 18 test files, `take_shots.mjs` itself, and the CI `quality-gate` aggregate job.

## v0.39.6 · 2026-11-25 — Motion parameters become a token layer (with the 0.39.4/0.39.5 prose rules now public)

- `scripts/emit_tokens.py`: `theme.css` (Tailwind v4 `@theme`) now carries `--ease-out` / `--ease-in-out` / `--ease-drawer` next to the colour ramp. In v4 the `ease-*` utilities read from the `--ease-*` namespace, so `class="ease-out"` and `var(--ease-out)` resolve to the same curve — with the namespace in place there is no excuse for picking a curve on the spot.
- New `scripts/motion_audit.py`: a static check for seven things — `transition: all`, `scale(0)` entrances, one-way `ease-in`, literal `cubic-bezier`, literal durations, animating layout properties (`width`/`height`/`top`/`left`), and transitions without `prefers-reduced-motion`. Every rule maps to an existing prohibition; no new thresholds. Exit 1 means findings; `--json` emits marker-card drafts whose fields line up with review-animations' `MARKER-CARD.md`. The prescribed `1ms !important` inside the reduced-motion block and `tokens.css` itself are not reported.
- `references/tokens.md`: two additions to the motion-token section — the theme namespace already carries `--ease-*` (hosts without CSS variables copy the same numbers into a native constant table, ⛔ filling them in per widget); a spring's `linear()` is stored as a token and referenced, ⛔ pasted straight into component styles. The audit entry point and the "static location only, no substitute for rendered acceptance" line are added too.
- `references/motion.md`: one sentence after the three easing tokens about the Tailwind landing point and the audit command.
- Criteria table gains a row (motion parameters bypassing the token layer / `motion_audit.py` / exit 1 on findings); CI and both READMEs move to 18 modules (new `tests/test_motion_audit.py`, 10 cases).
- Folded in: the 0.39.4 museum-colour "sample → derive → yield → verify" four steps and the 0.39.5 reader-perspective delivery note, previously recorded internally only.

## v0.39.3 · 2026-11-24 — Source entry: Astryx as a pointer (theme-as-token-layer, customisation ladder)

- `references/sources.md` gains a "new sources (pointer only, not internalised)" row for Astryx, Meta's open-source design system (MIT): two mechanisms — a theme is a set of CSS custom-property overrides that changes everything at once without forking or wrapping component source; and the five-step customisation ladder (use as-is → adjust tokens → `className` → own CSS → eject and own the source).
- ⛔ Explicitly not taken: its token values, the third-party typefaces of its seven themes, component source, version numbers or install commands (version follows its release page; hardcoding rots). Rationale and boundaries sit in the licence column of that table.

## v0.39.2 · 2026-11-24 — Glass line back in place; collapsing bar on scroll, long-form paragraph length and refusal/interception folded in

- `references/motion.md` gains "Collapsing bar on scroll": on reading-oriented pages (long articles, docs, decks) a bar sitting on the line being read should slide up on scroll-down and return on scroll-up. Five criteria: (1) yield without disappearing — the whole bar `translateY(-100%)`, ⛔ animate `top`/`height`/`margin` and reflow every frame; (2) always visible at the top of the page (within about two bar heights, or on entry), ⛔ navigation gone the moment the page opens; (3) direction judged by accumulated travel, under 6px is not a turn, and the bottom-of-page bounce ⛔ counts as scroll-up; (4) about 300ms and interruptible, ⛔ replay from the start; (5) under reduced motion, cross-fade or keep it visible. ⛔ A tool workspace shell does not collapse its bar. One acceptance pass included.
- `references/type-and-polish.md` section 2 adds two long-form rules: bound paragraph length at both ends (⛔ one sentence per line, ⛔ a paragraph past eight lines; 150–200 Chinese characters as the yardstick; group by paragraph spacing, ⛔ indent or rules); long-form reading takes slightly looser leading and tracking (Chinese body 1.6–1.75, tracking 0 or about +0.01em), ⛔ tightening body text with negative tracking.
- `references/components-motion.md` section 4 gains "Refusal and interception" (previously shipped on its own as 0.38.2, folded into this release): (1) a refusal is a pause, not a loss; (2) an interception must show a way out; (3) scheduled reminders, background completions and approval receipts land in one inbox; (4) switching between personal and shared spaces states whose data is on screen. One acceptance pass included.
- **Restoration:** an earlier overwriting 0.38.1 sync erased the 0.39 index and records (`glass.md`, `glass_audit.py` and their tests were still on disk; only the index and the records were lost). Recovered and completed here: the glass clause in `description`, `glass_audit.py` in `allowed-tools`, the glass row in the criteria table, the "detected glass" routing entry, and both 0.39 changelog entries.

## v0.39.1 · 2026-11-23 — Windows output encoding, tighter CI gate

- `scripts/glass_audit.py` now sets both streams to UTF-8 like every other script: on Windows stdout through a pipe is cp1252, so printing ✓ or Chinese raised `UnicodeEncodeError` and a fully compliant page exited 1 (windows-latest in CI hit exactly this path).
- `.github/workflows/tests.yml`: top-level `permissions: contents: read`; `paths` now include `README.md`, `README.en.md` and `demo/**` (the README-reading and demo-reading gate tests did not previously trigger CI); the README's install check `scripts/selftest.py` runs in the core job; all three third-party actions are pinned to commit SHAs with the version kept in a comment.

## v0.39.0 · 2026-11-23 — Glass channel: criteria volume, mechanical gate, trigger-on-detect

- New volume `references/glass.md`: the criteria of record for glass surfaces — the three-layer structure (tint / edge / light), safe ranges for eight values (blur ≤12px, tint alpha .18–.40, edge .35–.70), a same-screen backdrop budget of 3, the T0/T1/T2 tiers with the four degrade signals, no per-frame blur animation, and an explicit list of what cannot be done (real-time reflection, continuous-curvature corners, true refraction only on Chromium).
- New script `scripts/glass_audit.py`: checks blur over the cap, glass stacked on glass, per-screen over-budget, blur without a tint, missing edge and inner highlight, translucent text on glass, `transition/animation` on backdrop-filter, always-on `will-change`, and missing or single-signal degradation; `--json` for machines, `--tokens` prints a compliant variable block. E-level exits 1.
- Routing gains a "when glass is detected" section: any `backdrop-filter`, `blur(...)`, translucent card, frosted overlay or glass panel triggers the gate → fix by criteria → re-run, without asking whether to use glass. Only the four failure modes are fixed (blurry, dropping frames, unreadable, grey mush); the user's design direction stays.
- The criteria table gains a row, and CI plus both READMEs now list 17 regression modules.

## 2026-11-23

### Unreleased · 2026-11-23 — External code review (scripts)

External review (GitHub Copilot CLI, read-only), 0 high / 3 medium / 1 low, all in `scripts/`:

- `measure_reference.py`: `regions[].name` becomes an exported filename, so `../` or a separator could write outside `--out-dir` and overwrite another file. Names containing a separator or `..` are now refused, and the resolved parent is compared with the target directory before writing.
- `clip_audit.js` measures shadow extent per side: it used `blur + spread` only, so a large offset like `box-shadow: 100px 0 0` was missed and an already clipped shadow still reported `cut: 0`.
- `clip_audit.js` no longer substitutes the element rectangle for `clip-path`: `circle` / `ellipse` / `inset` / `polygon` use their real bounding boxes, and shapes it cannot resolve (`path()`, `url()`) go into `unknown` and force `ok: false` — not audited is not passed.
- `curate_media.mjs`: a failed per-object detail request from the Met or Rijks was dropped silently, so an incomplete aggregate looked complete; failures now travel back in `errors`.

## v0.38.1 · 2026-11-23 — Cards or list: choose before laying out

- `build-recipes.md` adds three selection questions before the list section: (1) is the user browsing or comparing — browsing suits cards, comparing suits a list, and comparing only works when the same field is aligned into a column (eight items, "which is the oldest": cards cost eight back-and-forth eye jumps, an aligned column is one sweep); (2) can each item stand alone — a cover, a title and the ability to open or drag it earn a card, while a line of text plus a toggle belongs in a divider-separated group; (3) is it a card inside a card — drop the inner border and separate by key plus divider instead. The test: switch the same data between both variants and see which finds the target faster; more than eight items with one field to compare is almost always a list.
- `build-recipes.md` card section gains a prohibition: ⛔ a card wrapping a line of text and a toggle; the existing "don't force cards" line stays.

> This file records **capability and criteria changes only**: what a version can do, how it differs from the previous one, and whether a threshold changed meaning.
> Internal archaeology (source relationships, brand history, per-date work logs and review process) is kept in an internal file and is not shipped with the package.

## v0.38.0 · 2026-11-23 — Field layering, boundaries, container widths, long tasks

- `build-recipes.md` form section gains "Field layering: show only what must be filled now": layer by frequency rather than by required-ness; collapsed ≠ hidden (entry visible with the default written out); conditional rows appear on a choice and vanish when the choice reverts; one level only. Acceptance adds: submit on defaults without opening "More options", no gaps or dead grey blocks after reverting, entry still whole at 375px width and 200% font size.
- `build-recipes.md` popovers: follow the trigger with CSS anchor positioning (`position-anchor` / `anchor()` / `position-try-fallbacks`), ⛔ no scroll-listener coordinate math (it lags a frame and visibly shakes while scrolling); unsupported browsers fall back to native `popover` placement or a one-shot `fixed` value, ⛔ never a permanent scroll listener.
- `layout-and-viewport.md` gains two sections: "Width follows the container, not the window" (`container-type` + `@container`; the test is dragging that container narrow-to-wide and watching it reflow itself, ⛔ window breakpoints as the only answer — desktop workbenches have a fixed window and variable panels) and "When a new feature is usable" (Baseline "newly available" ships on desktop with a fallback, ⛔ experimental features as the main path; three questions before adopting, including what the degraded state looks like).
- `motion.md` adds "Every boundary needs a carrier" after full-page transitions: at least one element must survive and visibly become the next beat, ⛔ plain old-out / new-in replacement; a run of motion must end in stillness (100–200ms starting range, a local convention, not a measured optimum); one camera only, and that third rule is for product films and scroll narratives only.
- `motion.md` performance red lines add "Long tasks" and "The pipeline": >50ms on the main thread is a felt stall — split it or move it to a worker; `width` / `top` trigger layout while `transform` / `opacity` stop at compositing, verified with DevTools purple (layout) and green (paint) markers rather than impressions.
- `workdir.md` "Continuing an old project" gains a three-part work record (goal, where it stands, evidence that can be re-checked) and its division of labour with the design log: the log says why a decision was made, the record says where things stand now.

## v0.36.0 · 2026-11-22 — Translated copy, colour area, evidence anchors

- `type-and-polish.md` gains "Translated copy and long strings": widths follow the text, action bars may wrap, key actions are never truncated, and the order is copy → layout → type size last. New **three-way check**: longest real translation + 375px viewport + 200% font size, with no clipped text, no colliding buttons and no horizontal overflow. ⛔ Never accept the source-language string as the test sample.
- `tokens.md` gains "Colour area": roughly 60 primary / 30 secondary / ≤10 accent; two colours near 1:1 means they are fighting to be primary, fixed by area and lightness, not hue. Measured by block or colour-cluster counts, ⛔ never "it looks a bit busy".
- `review-rubric.md` now requires a traceable anchor per finding (file + line, test name, commit or screenshot name); a finding without one counts as insufficient evidence.
- All three are criteria only; no new volume.

## v0.35.0 · 2026-11-22 — Destructive confirmation and scrubbed values

- New section in `interaction-feel.md`, "Destructive confirmation and scrubbed values", with four criteria: hold-to-fill, slide-to-commit, two channels for scrubbed numbers (drag and type), and swipe-to-delete with a way back (commit past the threshold, spring back below it, offer undo after).
- Two hard lines: release means cancel (leaving means nothing happened; ⛔ never wait a beat after release to catch a second press), and the finished state must settle into a static terminal state (⛔ no breathing, pulsing or sweeping afterwards). These four forms are for low-frequency actions only; high-frequency controls get no "effort" gesture.
- `motion.md`: tooltip warmth is shared per group — the first in a group waits ~300ms, siblings open at once, leaving the group resets it (⛔ never time each one separately).
- `components-motion.md`: states with real duration show progress against real elapsed time, end in a static terminal state, and failures stay failed with a reason.
- Acceptance gains one check: release a destructive gesture halfway and it must return to its place with nothing committed.

## v0.34.4 · 2026-11-20 — Validation timing, criteria corrected

- Field state expanded from four to six: `pristine` / `prefilled` / `editing` / `blurred` / `submitted` / `dirty-after-submit`. `blurred` means "lost focus" only — value emptiness no longer splits the state; empty values are judged by the rule layer.
- "Impossible by construction" values (letters in a phone field, 30 February) are handled as **input constraints**: the characters never enter, so there is no error state to show. Rejection must be reversible and explained; ⛔ never swallow the keystroke silently.
- Three easy-to-miss implementation points: skip IME composition (`compositionstart`→`compositionend`); normalise pasted input (full-width, separators, country code) before judging; async validation needs all four — cancel the previous request, compare the response against the **current** value, never treat a failed request as valid, settle before submit.
- Six acceptance items, including IME input and offline.

## v0.34.3 · 2026-11-20 — New volume: validation timing

- Added `references/validation-timing.md`: **when** to raise an error and when to clear it. Format errors on blur, required on blur, cross-field conflicts on the later field, and a full list on submit with focus moved to the first.
- Errors clear per keystroke on that field only. Async validation starts at 400–600ms, with sequence numbers plus cancellation.

## v0.34.2 · 2026-11-20 — Waiver path for the ambiguous hue band

- When a primary colour and a semantic colour fall inside the 15–40° band, a waiver can be registered: rationale ≥20 characters covering at least two of area / shape / position; the pair then reports `✓` with "N further pairs released by axis change", ⛔ never silently.
- A waiver that matches nothing is reported as a stale waiver. Unregistered pairs still warn.

## v0.34.1 · 2026-11-20 — Hue cap semantics fixed

- 20° is a **per-side endpoint budget** (total travel from lightest to 500), not "5° per step". Reading it as 5°/step cuts compensation by about 90% and collapses the ramp into one hue at different lightness.
- Two fold-point acceptance tests: the endpoint equals `min(natural endpoint, 20)` and the curve bends exactly once at 20; the total span equals `min(natural span, 30)` with one shared coefficient.

## v0.34.0 · 2026-11-20 — Hue capping becomes per-side proportional

- `hue_offset` returns the natural offset only; `ramp_offsets` applies two gates — per-side scaling to `--cap`, then whole-ramp scaling to `--cap-total`. Proportional scaling is order-independent and stable across base colours.
- New "hue stall" criterion: adjacent steps on the same side differing by less than 1° fail.

## v0.33.0 · 2026-11-20 — Hue rotation split into two meanings; palette gate

- Hue rotation now has two distinct meanings — single-side endpoint and adjacent step — ⛔ never one number for both.
- Added `scripts/audit_palette.py` with tests: contrast, cumulative hue travel and hue stall judged together; exit code usable as a delivery gate.

## 2026-11-20 — Focus visibility; hover vs. focus

- Focus must be visible (WCAG 2.4.7). ⛔ Never remove the focus ring for looks — that filters out keyboard and limited-mobility users.
- Hover is for pointers, focus is for keyboards; they do not substitute for each other. Touch paths are covered by focus or a menu. State checklists gained `:focus-visible`.

## 2026-11-18 — Five volumes rewritten

- Materials, style explorer, workdir, motion and visual language were rewritten in structure and wording; criteria and numbers untouched; shared lines dropped below 10%. Cross-references and `references/index.md` synced.

## 2026-11-18 — Squircle path script

- Added `scripts/squircle_path.mjs`: emits G2 corner paths for `clip-path` or SVG, with radius and smoothness computed from actual pixel size. Samples densely per corner, then respaces by arc length so points do not crowd at 45°.
- Two unusable approaches are documented: the `blur+contrast` glue filter blurs content; `mask: paint()` filling black does not clip.

## 2026-11-18 — Exit-code contract and shared layer

- Six CLI entries follow one rule: `0` pass, `1` criterion failed, `2` usage or input error. Runtime failures stay `1`.
- The three `.mjs` tools share `scripts/_cli.mjs` (exit constants, usage error, unified failure mapping); argument parsing stays per tool.

## 2026-11-18 — Light path, follow-up menu, convention conflict

- Added `references/light-path.md` for ordinary one-pager work: a six-line preamble confirmed once, batched screenshots, one review round, five delivery items.
- Delivery may end with 1–3 optional next steps, the first marked "recommended"; skipped for small edits, confirmation stops, and unattended runs.
- When a project already ships `DESIGN.md` or similar conventions, follow the project; state any conflict with these criteria in the delivery note.

## 2026-11-18 — Skeleton, naming and declaration cleanup

- Entry gained a "counter-examples (read first)" block of five, a "when to use / not use" pair, and a criteria ledger mapping tests to hard criteria.
- The volume index moved to `references/index.md` (seven groups); the main file keeps three common entry points.
- Scripts renamed to snake_case, verb + object: `take_shots.mjs`, `chrome_launcher.mjs`, `curate_media.mjs`, `prep_image.mjs`, `clip_audit.js`.

## v0.31.0 · 2026-11-14 — Architecture upgrade: end-to-end design contractor

- Scope widened from design judgement to end-to-end design work: pages, components, motion, design assets; no business logic, APIs or data layers.
- Seven-step flow, 13 Chinese commands, four page types (persuade / operate / read / experience).
- Seven new volumes: `routing`, `craft-floor`, `tokens`, `build-recipes`, `type-and-polish`, `interaction-feel`, `review-rubric`.
- Added `check_contrast.py` (WCAG 4.5 / 3.0 plus perceptual luminance) and `emit_tokens.py` (ramp, saturation compensation, hue cap, grey temperature; writes tokens.css / theme.css / tokens.json / DESIGN.md).

## Rollback and recovery

A cold snapshot is the rollback point; the goal is to restore the one broken file, not the whole directory.

1. Confirm the latest snapshot is usable before editing.
2. For a single broken file, restore **that file**. ⛔ Never overwrite the whole directory — it takes later criteria with it.
3. After restoring, run the suite: `cd tests && python3 -m unittest $(ls test_*.py | sed 's/.py//' | tr '\n' ' ') -q` (the list on disk is authoritative; ⛔ never paste an old string).
4. When two statements conflict, keep the one that explains why. If neither does, delete both.

## Boundaries

- ⛔ No whole-directory restore; `diff` before restoring.
- ⛔ No auto-updater that pulls a new version and overwrites the directory in place, and no scheduled job for one.
- ⛔ This file is not the version source; `version` in `SKILL.md` is.
