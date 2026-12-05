# Manifest defect register

2026-12-02 — Initial register reconstructed from the current source and reported behavior. Keep resolved entries; add reproduction, root cause, fix, and verification evidence for each new defect. Historical entries below are not claims of completed regression testing.

| ID | Defect / trigger | Cause and corrective action | Status |
|---|---|---|---|
| M001 | Interactive render after BUILD edits may use stale source declarations | Existing metadata-only refresh introduced to resolve updated workflow. Retained on client. | Historical; retest |
| M002 | Unchanged manifest repeatedly refreshed after BUILD edit | Existing freshness marker prevents repeated refresh without touching unchanged manifest. Retained. | Historical; retest |
| M003 | Alternate BUILD configuration ignored | Server used hardcoded BUILD_Color_Relief.yml. Pass selected pipeline path explicitly to client helpers. | Fixed in source; integration pending |
| M004 | Consuming-step default hardcoded in refresh helper | Require explicit final_step_name from render configuration. Existing InputManifest.load default remains unchanged for compatibility. | Fixed refresh path; integration pending |
| M005 | GC_preview fails with Profile 'GC_preview' not found after Rayshader blend changes | Server refreshed preview manifest using production workflow when manifest mtime was older. Server now directly loads supplied manifest. | Fixed in source; integration pending |
| M006 | Render server regenerates manifests and imports LiteBuild | Move refresh machinery to LandWeaver; server only reads and validates. | Fixed in supplied server modules; full repository audit pending |
| M007 | Bookmark and point-inspection helpers depend on server refresh | Route through client-owned refresh and selected pipeline. | Fixed in source; integration pending |
| M008 | Switching workflows sharing the same profile/output may accept a manifest from another workflow | Existing mtime shortcut and marker do not establish workflow identity. Deliberately not redesigned in this tick. | Open |

## Regression contract

Before changing manifest code, review every entry and run the applicable checks. Do not mark a fix verified until the actual workflow passes. Preserve unchanged manifest mtimes, strict missing/invalid-manifest errors, and standalone mode.

- Production build; first Build Preview; repeat Build Preview; change blend settings and rerun. Server must not access a BUILD file (M003–M006).
- Interactive Center and bookmark previews; Full Render; changed BUILD and alternate BUILD filename; manual Blend inspection and Inspect Here (M001–M004, M007).
- Missing manifest: server must fail, not regenerate; client interactive refresh can generate it. Malformed manifest and wrong profile must fail (M005–M006).
- Unchanged manifest after BUILD edit: preserve mtime and avoid repeated refresh (M002).
- Standalone render: no manifest refresh. Config-only workspace: no pipeline required. Blend-only startup now requests selected pipeline for inspection (verify UX).
- Switch BUILD files with same profile and existing manifest; verify paths against selected workflow (M008, known open limitation).

## Current change boundary

No protocol, CLI, LiteBuild, manifest schema, or build-preview controller changes. Client refresh is synchronous, as was the original metadata-only operation on the server; actual Qt responsiveness is not verified. The existing freshness algorithm/marker format and profile-based manifest naming remain. Four client modules originate from earlier supplied archives; review diffs against current checkout before replacement.
