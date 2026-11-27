# Release readiness audit — 0.67 (28.11.2026)

Scope: initial autonomous Presentation AI goals, benchmark specification and repository snapshot 240404e71d295f27b966f432feb0abac6cfc2ba5. GitHub Pages deployment succeeded; it is not evidence that tests passed. 94 files including 58 test files exist at this snapshot; current full-suite execution is unverified. Local clone failed due to DNS restrictions in the current environment. No comparison scores or percentage of readiness are asserted.

| Gate | Evidence / current state | Required acceptance evidence |
|---|---|---|
| Offline P0 | Local Python, Ollama and optional Diffusers integrations, browser assets bundled. Web Pages cannot run local Python directly. | Install on target PC, disconnect network, generate with real model, edit, save, reopen and export. Capture network trace and RAM/VRAM usage. |
| Content P0 | Plan, draft, review, lexical source/number checks, extractive fallback. | 5 benchmark cases × 3 real runs; no invented citations or changed source values, human check of meaning, units and period. Add real PDF/DOCX/XLSX article corpus and ungrounded prompt case. |
| Design P0 | 25 manual catalog compositions per README 0.60, 15 specialized automatic semantic formats, palette variants. 300 palette variants do not equal 300 compositions. | Count distinct full layouts; blind evaluation of readability, visual hierarchy, variety, consistency and manual corrections, compare identical inputs with Gamma. At least 100 distinct compositions if original design target is retained. |
| Editor P1 | Objects, groups, layers, guides, snapping, undo, resizing, spacing, images, text styling. | Regression on desktop/mobile and keyboard/touch; copy/paste, precision, selection, crop/rotation, charts, native objects. Compare task completion with Canva. |
| Images P1 | Local library, keyword ranking, model integration, background tools. | Real image-model run, meaningful image matching, non-destructive crop/masks, inspect exported graphics. |
| Import/export P1 | Document parsers, native PPTX, HTML show and print/PDF paths; project JSON. | Open test exports in Microsoft PowerPoint and LibreOffice; compare geometry, fonts, charts, notes, text, animations, PDF and portability. Verify PPTX import separately. |
| Scientific P1 | Evidence fragments, charts, specialized layouts, explicit relation diagrams. | Test actual complex articles, tables, scanned PDFs, equations and references. No fabricated relationships. |
| Reliability P0 | Local project persistence, history, tests exist. Hard limits include 100 slides, 40 objects per slide, AI count 5/10/15/20, input 20,000 characters, image generation queue 4. | Explain resource limits and make unnecessary fixed limits configurable; stress-test large projects and recovery. No artificial subscription limits. |
| UX P1 | Multi-pane editor, mobile layout, preview and review. | 5 untrained users complete generation/edit/export tasks without instruction; log failures and time. |
| Presentation P2 | HTML playback and effects. | Verify native PowerPoint animations and transitions, accessibility and offline show; distinguish native from browser-only effects. |
| Collaboration P2 | Not established; separate optional self-hosted mode. | Concurrent editing, persistence and recovery on user-owned server; no mandatory online account. |

## Ordered work
1. Establish repeatable automated regression, syntax checks and per-test logs; fix all failures before treating newer versions as stable.
2. Run real-model benchmark and human source audit; add actual scientific documents with difficult tables, equations and missing data.
3. Improve design using rendered results and blind comparison, build genuinely distinct templates rather than color permutations.
4. Finish editor operations, asset workflows, export compatibility and UX.
5. Verify offline installation, portability, large projects and optional self-hosted collaboration.
6. Re-run whole suite and benchmark on the release candidate. Do not assign numerical readiness until gates have measured outcomes.

Minimum comparator protocol in benchmarks/README.md: three runs per case and per product, same materials and count; blind ratings where possible, manual factual validation, elapsed time and edits; document hardware, model and competitor tier. Five cases × three runs × three products = 45 presentations if comparing both Canva and Gamma. These tests are planned, not completed.

The runner tests existing code without requiring actual Ollama/Diffusers model weights. Model quality, offline model operation and genuine PowerPoint visual compatibility require separate runs.
