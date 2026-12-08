# AI usage

Codex authored the Phase 00 scaffold, health endpoint, smoke test, scripts, dependency configuration, and documentation. Codex performed the local verification recorded in TEST_REPORT.md and docs/PHASE_00_REPORT.md.

## Phase 00.1 recovery

Codex restored the original scaffold from the Phase 00 archive, authored the Windows scripts, updated the documentation, and ran the repository, environment, PDF integrity, and application checks. PDF verification used local Poppler commands. The application smoke checks require no model or provider API calls. See [the recovery report](docs/PHASE_00_RECOVERY_REPORT.md).

## Phase 01

The user provided the phase requirements and the original book and task PDFs. Codex authored the extraction modules, schema, reference-edition geometry profile, tests, and documentation in this checkpoint. It compared local source pages to extracted artifacts and exercised the Windows pipeline. The extractor itself uses local PDF libraries and makes no model calls.

During the work, Codex evaluated the planned PyMuPDF 2.2 pin. The installer showed it would add ONNX Runtime and layout packages, so Codex chose the closer fit for typography and rasterization, PyMuPDF 1.26.7. An early test exposed that a corrupt PDF surfaced only a low-level stream error. Codex added the input-specific error message and verified it with the truncated-file test. See [the Phase 01 report](docs/PHASE_01_REPORT.md).
