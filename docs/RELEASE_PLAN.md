# TND Edit — concrete release plan

Current gates reviewed 2026-12-08; historical metrics below are dated separately. This is a preparation plan, not an installer-release approval or proof that all possible bugs are absent.

## Current gates

| Gate | State | Evidence / next action |
|---|---|---|
| Existing features and regressions | PASS for covered cases | 60 tests passed in 159.364 seconds through scripts/release_check.py on 2026-12-08; dependency check passed. |
| Completed synthetic export | PASS, bounded scenario | 60-second 640×360 moving-pattern input, 1080p/30 output with audio/bars/text; full decode and late selected-range export passed. Not heavy native-1080p benchmarking. |
| Cancellation / recovery | PASS for covered cases | Active encode cancellation, actual child app process termination after completed autosave, and simulated atomic replacement failure. Power loss mid-write not established. |
| License inventory | AUDITED; distribution gate OPEN | Actual FFmpeg is GPLv3+; matching sources/notices and the exact Qt/runtime bundle audit remain required. See DEPENDENCY_AUDIT.md. |
| Clean Windows 10/11 | BLOCKED by environment/access | Current host is an existing Windows 10 development environment. Hyper-V service exists but Get-VM remains permission-denied even via the available elevated tool. No clean environment was inspected or modified. |
| Portable test build | NOT STARTED | Resolve redistribution inventory/compliance first, then prepare a replaceable-DLL, one-directory test bundle. Do not upload/distribute before compliance is ready. |
| Offline installer | NOT STARTED | AGENTS.md requires licensing and clean-machine checks first. Do not call it done or create an installer before these gates pass. |

## Work sequence to finish a first private preview

1. **Finalize dependencies** — collect the exact redistributed component inventory, license texts/notices, corresponding-source delivery and build/version hashes. Review Qt DLL replacement/relink obligations. Keep system fonts unbundled. No paid license/certificate purchase is authorized.
2. **Prepare a local portable test folder** — reproducible PyInstaller one-directory configuration; include required Qt Multimedia plugins/runtime DLLs, FFmpeg/FFprobe and notices; exclude QtTest/unneeded modules, personal media, .venv and caches. Retain .dyeproj compatibility and legacy recovery paths. This is a test artifact, not a public release.
3. **Verify both clean OS targets** — use a fresh Windows 10 x64 and Windows 11 x64 test environment with no Python/dev tools, after the prior redistribution preparation. Follow CLEAN_WINDOWS_TEST.md. A second computer or an administrator-controlled VM is required. Do not enable hypervisor/security features or alter another machine without authorization.
4. **Correct failures and repeat relevant tests** — record actual OS/build, bundle hash, steps, logs and results. Include offline startup, edit, audio sync, save/reopen, frame text/emoji, export/cancel and recovery. Preserve sources.
5. **Only then build TND Edit Setup** — reproducible Inno Setup project, shortcuts, uninstall and manual update behavior; test installation, upgrade and removal on both clean OS targets while preserving user projects/recovery/settings. Do not claim code signing or clean-machine success without evidence.
6. **Deliver a labeled preview version** — verified installer, checksums, notices/source delivery, compatibility/known-limits notes, concise Sinhala/English instructions. Keep the GitHub repository private unless the owner changes that preference.

This sequence does not silently remove the broader original v1 roadmap. True multitrack video composition, waveforms/thumbnails, several effects and other unimplemented requirements still prevent a full original-brief v1 claim.

## Reproduce current checks

```powershell
.\.venv\Scripts\python.exe scripts\release_check.py
.\.venv\Scripts\python.exe scripts\release_check.py --inventory-only --report .cache/dependency_inventory.json
.\.venv\Scripts\python.exe scripts\generate_test_media.py --output .cache/new_clean_samples
```

Reports/media stay in ignored .cache. The sample generator refuses to overwrite its files/archive. No tests require personal videos. The release-check script never builds an installer or changes Windows settings.

Historical 2026-11-15 run: 50 passed in 93.337 seconds. Synthetic export + full decode + late-range work took 58.113 seconds; output 14,286,226 bytes, 1799 decoded frames (within the test's one-frame tolerance of nominal 1800). These metrics describe this generated scenario only, not all media or real-time playback.

Current continuation evidence: see ../PROJECT_HANDOVER.md. Still-image import/frame animation and larger preview are implemented; original v1 remains unfinished. No distribution or clean-Windows gate was closed by the 2026-12-08 test run.
