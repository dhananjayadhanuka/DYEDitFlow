# TND Edit — project handover

Updated: **2026-12-08 (Asia/Colombo)**. This document is the continuation entry point for a new Codex session. It consolidates repository evidence and the owner's previous requests; it does not replace AGENTS.md or authorize new releases.

## 1. Start here

- Workspace: `C:\Users\Dhanuka_Dhnanjaya\Desktop\vidiyo editor` (PowerShell).
- Product: **TND Edit**, formerly DYEDitFlow. Offline Windows desktop video editor, currently a development prototype, **not v1.0**.
- Read AGENTS.md first, then this document, README.md and the latest dated sections of docs/STATUS.md. Consult docs/ROADMAP.md for the original broader direction.
- At this handover's initial inspection, working tree was clean on main, HEAD `22e887d`, aligned with the locally recorded origin/main. Remote: `https://github.com/dhananjayadhanuka/DYEDitFlow.git`. That is a local Git observation, not a fresh remote fetch. Recheck before edits/pushes.
- Last implemented request: larger portrait/landscape preview, Enlarge/F11, Restore/Escape and a draggable vertical preview/timeline divider. It was committed and pushed. No feature patch was left unfinished.
- The prior request to create PROJECT_HANDOVER.md had not produced a file. This document completes that missing continuation work. The current request is to understand and resume, not permission to invent a new feature scope.
- There is no database server, web service, API key, account system, installer, or automatic updater. Do not invent credentials or database migrations.

## 2. Owner preferences and standing decisions

- Speak to the owner in beginner-friendly Sinhala with English technical names. The owner often writes romanized Sinhala. Prefer acting within authorized scope to repeated permission questions.
- **UI starts in English every launch**; Sinhala is an explicit manual switch. Never persist Sinhala as the startup language without a changed requirement. Preserve authored text and filenames across language switches.
- Keep the private GitHub repository private. Tested source/docs changes may be committed and pushed to the verified origin/main (standing authorization dated 2026-11-12). No force pushes, fake/empty activity commits, history rewriting to exaggerate work, public releases, third-party messages or paid purchases are authorized.
- Preserve product compatibility: public name TND Edit; internal Python module `dyeditflow`; `.dyeproj` extension; legacy `%LOCALAPPDATA%\DYEDitFlow` recovery directory. Changing these needs a tested migration.
- Python/PySide6 owns UI/orchestration; FFmpeg performs native media processing. Do not rewrite in C++/Rust just to sound more advanced; consider native components only for measured bottlenecks.
- Owner's target laptop: i7-6500U, 2 cores/4 threads, 8 GB RAM, Intel HD 520 + Radeon R7 M340, SATA SSD. Favor basic 720p and modest preview/cache use. Smooth heavy 1080p60/4K is not promised. Proposed 300–500 MB installer size is aspirational.
- All editing must preserve original media. Use subprocess argument arrays, never shell-built media commands. Existing exports must not be overwritten silently. Source media, editable projects, caches, environments, logs and secrets stay out of commits.
- Keep source monitoring and rendered composition distinct. Rendered preview is **not real-time multitrack compositing**. Never claim bug-free status or clean-machine compatibility based only on unit tests.
- **AGENTS.md prohibits distributing or building an installer before dependency licensing and clean-machine checks complete.** Do not circumvent this by relabeling an installer.

## 3. Product requirements and actual scope

### Implemented

| Area | Behavior currently present |
|---|---|
| Media | Video MP4/MOV/MKV/AVI/WebM, codec-dependent audio import, file drops, multiselect. FFprobe metadata when found; FFmpeg stderr fallback otherwise. |
| Images/animation | PNG/JPG/JPEG/BMP/still WebP in the sequential video lane. Import asks Frames per image at current FPS (1 for frame-by-frame animation, initial default five-second equivalent). Drops default to five seconds. Image duration editing, split/reorder/duplicate/delete/save/range/export. No generated character motion. |
| Mouse photo timing | Gold right-edge handle; temporary geometry during drag, commit on release, Escape cancel; one undoable change. Whole-frame snapping, minimum one frame, max source end 86400 seconds. Zoom 5–2000 px/sec. Set FPS before animation timing. |
| Timeline | One sequential visual lane (video/images), separate independent overlapping audio and timed text clips. Ruler/clip seek, draggable yellow playhead, zoom/scroll, video reorder, audio/text movement, split Ctrl+B. |
| Edit controls | Fixed horizontal tool row above timeline: Split, previous/next, Duplicate, Delete, Mute, Trim area, Text, Voice, Undo/Redo. Rows horizontally scroll at narrow widths. Correct selected video/audio/text targeting. |
| Audio | Clip volume 0–2, mute, fades, source soundtrack detach, independent import/trim/split/move, WAV export. Import audio/music also accepts videos and adds only their soundtrack, not their pictures. No vocal/music isolation. |
| Selection | Clip-specific video/audio area selection by default; All tracks explicitly selects composition. No automatic loading/rendering while adjusting bounds. Load selected area confirms/render/plays just that area; bounded seek and stop at Out. |
| Extraction | Keep this piece trims the targeted clip only. Export range: clip-only or all-track mix according to scope; audio-target range produces WAV. Selected/all visual clips can be exported as separate MP4 parts. |
| Text/design | Global Unicode title, timed text clips, top/bottom colored bars and captions/emoji, font family/size/color/bold/italic/backdrop and five position choices. Shared Qt text paint for preview/export. Explicit Apply then render. |
| Portrait | Social portrait preset 720x1280 with top 23% / bottom 34% bars. Fits full original media inside remaining canvas, no cropping. Bars independently configurable; total max 75%. |
| Preview | Direct source monitor (no overlays/music composition); explicit rendered composition preview 360p/480p/720p. Click video toggles play/pause. Unchanged segment cache, 1 GiB session limit. Original media always used for final export. |
| Bigger monitor | Enlarge/F11 hides side panels/timeline temporarily; Restore layout/Esc restores splitter sizes. Vertical divider reallocates viewer/timeline height. Images refit original pixmap after resize. Aspect ratio preserved, export unchanged. |
| Export | H.264/AAC MP4, 1280x720 / 1920x1080 landscape and 720x1280 portrait UI presets, 24/30/60 FPS. Progress, elapsed/estimated time, cancellation, temporary staging then safe final rename. No watermark. |
| Persistence | Versioned JSON projects, relative media references, atomic saves, v1–v4 migration into v5, two-minute recovery snapshots, undo/redo (100 checkpoints). |
| UI/local launch | English startup/Sinhala switch; dark/light themes; blue/teal Light buttons and interaction states; fixed visible video/image/audio import panel. run.bat and local Desktop shortcut script. |

### Requested original direction still pending

- True simultaneous multitrack **video/image compositing**, image overlays/track management, synchronized interactive composition playback.
- Timeline thumbnails, waveforms, persistent proxies and heavy-media performance work.
- Crop/rotation/flip/scale/position/speed; color adjustments, grayscale/blur and other filters.
- Overlapping dissolve/slide/wipe transitions (current fades go to/from black).
- Text animation/typewriter/per-letter animation and formal manual subtitle workflows. Timed text exists but is not a full subtitle editor/import system.
- Recent projects, missing-media relinking, project/media ZIP packaging with traversal safety, backups, settings migration and persistent layout.
- More complete localization, better disk/memory estimation, broad real-media/native visual/audible QA.
- Reproducible compliant portable packaging, verified FFprobe bundle, clean Windows 10/11 tests, installer/update/uninstall tests.
- AI captions, background removal, AI animation/music generation, cloud collaboration, mobile and professional multicamera/4K workflows were outside initial v1 scope. The reported four-eye character animation artifact belonged to source animation, not an established editor rendering bug.

## 4. Essential workflow semantics

1. **Import** selects an existing file. **Save project** saves editable decisions, not a playable video. **Export video** creates MP4. Users previously confused these; keep wording clear.
2. Import buttons stay outside the scrolling media list. **Voice / Separate source audio** needs a video selection and moves a copy of its soundtrack parameters to a new audio clip, muting source video to avoid doubling. **Import audio / music** can choose another video without selecting an existing clip and does not mute anything.
3. Separate source audio copies the whole soundtrack, not isolated speech. Retain source video afterward because the audio clip references it. WAV export creates a standalone audio file when requested.
4. Audio/text are positioned independently. Shortening/reordering visual clips shifts subsequent sequential pictures, **not** music/text positions. Music or text extending after the visual sequence extends output with black. Trim them when this is unwanted.
5. Image duration is end minus start. For an unsplit photo use start=0/end=desired seconds. For animation use 1 or a few frames at import, then zoom/drag right edges. Arbitrary milliseconds cannot exceed FPS precision; 30 FPS frame is ~33.333 ms; 60 FPS ~16.667 ms.
6. Select area has priority over photo resizing. Turn it off to resize. The photo right-edge handle has priority when coincident with the playhead; body drag reorders. Fade must not exceed half a shortened clip's duration.
7. Selecting/adjusting an area never auto-renders. Load selected area explicitly creates its preview. All tracks is needed to preview/export the composite range including music/text/bars. Direct source monitoring omits those.
8. Split/partial ranges that cut applied fades are rejected rather than silently changing fade behavior; remove fade first, then reapply to resulting clips.
9. Separate-part MP4 exports preserve source trim/sound/mute/volume/fade, frame/global title style, but exclude independent music and timed text. Main export includes full composition.
10. Enlarge affects viewing only, not canvas dimensions. Save and reopen app after code updates; do not kill the owner's unsaved session or cancel an active export without instruction.

## 5. Architecture and repository map

| File | Responsibility |
|---|---|
| dyeditflow/__main__.py | `python -m dyeditflow` entry. |
| dyeditflow/branding.py | APP_NAME and legacy data directory constants. |
| dyeditflow/ui.py | Window, controls/localization/themes, selections/undo, QMediaPlayer state, imports, recovery, render QThreads. Most coordination lives here (~1600 lines). |
| dyeditflow/timeline.py | Custom QWidget painter, ruler/lane rectangles, mouse seek/range/drag/photo resize signals. |
| dyeditflow/model.py | Clip/AudioClip/TextClip/Project dataclasses, validation, split/range/detach, atomic JSON save/load/migration. |
| dyeditflow/engine.py | inspect_media, image detection, FFmpeg renderer, WAV export, progress/cancel and staging. |
| dyeditflow/cache.py | Bounded disposable segment caching; SHA256 metadata keys, eviction. |
| dyeditflow/parts.py | Independent clip export planning/batch progress/cancel. |
| dyeditflow/styling.py | TextStyle/FrameStyle, geometry, Qt transparent text image painting. |
| dyeditflow/design.py | Frame design inspector and explicit Apply/Preview actions. |
| dyeditflow/i18n.py | Static translations; some translations also assembled in ui.py. |
| run.bat / setup.bat | Existing environment launcher / network dependency setup. |
| scripts/create_local_shortcut.ps1 | Desktop TND Edit.lnk pointing to run.bat; refuses replacing an existing shortcut. Not installation. |
| scripts/release_check.py | Full tests + pip check + package/FFmpeg license/build/hash JSON inventory; no packaging/OS changes. |
| scripts/generate_test_media.py | Synthetic media, project, checksum manifest and ZIP in ignored .cache; refuses overwrite. |
| tests/test_model.py | Schema/validation/migrations/ranges/source protection. |
| tests/test_editing.py | Qt timeline/editor interactions, selection/seek/undo/translation/text/design/cache. |
| tests/test_render.py | Real FFmpeg audio/video/export/parts/cache/frames tests and real Qt source decoding. |
| tests/test_images.py | Images/mixed media/animation frame precision/mouse sizing/import visibility/enlarged preview. |
| tests/test_acceptance.py | Active cancellation, generated format import, recovery, shortcut/text editing, short cut ordering. |
| tests/test_readiness.py | Full synthetic 60-second 1080p export/decode/late range, killed app snapshot recovery, atomic failure. |

### Render pipeline and playback state

- Inspect each source; validate project before render. Normalize visual segments to common size/FPS/aspect fit with audio, then concatenate and mix independent audio. Render overlays/bars/captions using shared geometry/painter.
- **Intermediate segments are MOV + PCM stereo 48 kHz**, with video timebase 90000. This fixes per-segment AAC priming/padding that duplicated tiny animation frames. AAC encoding occurs at final MP4 only. Preserve this behavior and exact-frame regression.
- Cache key includes clip dataclass, resolved source path, file size/mtime, output geometry/FPS and engine identifier including `pcm-mov-v1`. Cache storage filenames retain `.mp4` even for current MOV contents; restore reads into `.mov` and FFmpeg probes contents. This is an internal naming inconsistency, not a different codec. Changing it needs eviction compatibility consideration.
- Renderer uses `Popen` argument arrays, no shell, CREATE_NO_WINDOW on Windows. Threaded watchdog terminates on cancellation; partial staging is disposable. Main destination must be new. Batch cancellation retains and reports already finished parts.
- ui.py preview modes include none/source/image/project. Source has pending position and trim bounds; late Qt load/position callbacks must not reset a requested seek. Project range playback maps local rendered time to original timeline bounds. Stale callbacks are ignored for static-image monitoring.
- Text is rasterized with Qt installed fonts into transparent PNG layers; fonts are referenced by name, never bundled. Ensure a QApplication exists when using renderer in tests/scripts.

## 6. Database / persistent data structure

**No SQL/SQLite/NoSQL database exists.** The persistent data contract is UTF-8 JSON `.dyeproj`, schema version **5**. Media bytes are external references, not embedded. Images reuse Clip; there is no explicit image type column: supported extension/content inspection determines still-image behavior.

| Entity | Fields / meaning |
|---|---|
| Project | clips[], title (default empty), width=1280, height=720, fps=30, audio_clips[], text_clips[], frame, title_style; serialized version=5. |
| Clip | path, start=0, end=1 (source seconds), volume=1, fade=0, muted=false. duration=end-start. Sequential visual order is array order; no `at` or visual overlap. |
| AudioClip | All Clip fields + at=0 (absolute project start seconds). Source trim is separate from timeline position. |
| TextClip | text, at, end (both absolute project seconds), style. duration=end-at. |
| TextStyle | family='Nirmala UI', size=32 (output pixels), color='#ffffff', bold=false, italic=false, position='bottom', backdrop=true. Positions: top/center/bottom/top_bar/bottom_bar. |
| FrameStyle | enabled=false; top=23, bottom=34 (%); top_color='#ffffff', bottom_color='#eeeeee'; top_text/bottom_text empty; top_style/bottom_style nested TextStyle (dark bold text, positions in bars, backdrop false). |

- Top bar default style: size 38, color #111111; bottom size 34, color #111111. Family inherits Nirmala UI. Colors are #RRGGBB.
- Visual duration = sum visual clip durations. Project duration = max(visual duration, each audio at+duration, each text end).
- Clip numeric fields must be finite; start>=0, positive duration, volume 0–2, fade 0..duration/2, boolean muted, existing source file. Audio at 0..86400. Text 1..2000 nonblank characters, interval within 24 hours. Max 1000 clips of each category. Font family 1..128 chars, size 8..200, valid bool flags. Bars individually 0..50%, total<=75%.
- UI exposes listed three size presets; model independently accepts width in (720,1280,1920), height in (720,1080,1280,1920), fps in (24,30,60). Do not mistake this validation for arbitrary/custom resolution UI.
- Save calls asdict, version=5, converts paths relative to destination when possible (cross-drive stays absolute), creates parent dir, writes sibling temp file, flush/fsync, os.replace, cleans temp. Saving cannot replace referenced source media. Deliberate project save updates the chosen project; rendered output refuses existing names.
- Load rejects files >10 MB and unsupported versions. Accepts v1–v5, resolves relative paths, rebuilds nested style dataclasses and validates. Missing source file currently fails opening; no relink dialog.
- v2 added audio clips; v3 persistent mute; v4 timed text; v5 typography/frame styles. Legacy absent fields use defaults. New fields need migration tests.
- Recovery: `%LOCALAPPDATA%\DYEDitFlow\recovery.dyeproj` (tempdir fallback when variable absent); autosave every 120000ms only if dirty/nonempty and no job. Startup offers recovery. Shared single filename means concurrent app instances are not isolated.
- Undo/redo, selections, loaded ranges, UI language/theme/layout and session cache are not database records. No durable settings store currently exists. Session preview data uses TemporaryDirectory and cleanup.

## 7. Setup, run, tests and operating rules

```powershell
Set-Location 'C:\Users\Dhanuka_Dhnanjaya\Desktop\vidiyo editor'
.\run.bat
# Equivalent developer entry:
.\.venv\Scripts\python.exe -m dyeditflow
# Current complete validation with a fresh, ignored report:
.\.venv\Scripts\python.exe scripts\release_check.py --report .cache/continuation-check.json
# Individual suites:
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_images.py -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip check
```

- Existing dependencies already installed on owner's computer; no setup rerun needed for source edits. A new development machine requires 64-bit Python, venv and requirements.txt (setup.bat needs Internet). Current pins: PySide6 6.10.1; imageio-ffmpeg 0.6.0. Previously validated interpreter: Python 3.14.3. Reinspect versions rather than upgrading automatically.
- Once dependencies exist, editing/rendering is offline. No subscription/trial timer was implemented.
- Desktop shortcut depends on project folder/.venv staying in place. Do not move/delete them. Source files also must remain available.
- Tests generate synthetic media and use offscreen Qt; isolate every test window's recovery path in its own temporary folder and suppress startup recovery prompt. Never remove the owner's real recovery file to make a test pass.
- release_check captures verbose report with local paths; keep it ignored. Generate sample ZIP using a fresh output name because script refuses overwrite.
- .gitignore covers .venv, __pycache__, pyc, build/dist/.cache, mp4/dyeproj/log. It does **not** blanket-ignore all image/audio/video formats, so explicitly inspect staged files; don't use blind `git add .`.
- In managed environments Git writes/network may need tool escalation. Verify actual remote and staged diff; no force push. In a push failure keep local commit and report actual status rather than claiming success.

## 8. Recorded test evidence and gaps

- 2026-11-15: release_check 50 passed in 93.337s, pip check clean. Generated 60-second 640x360 moving source exported at 1080p/30 and fully decoded; 1799 frames within one-frame tolerance of nominal 1800. This is not heavy native-1080p benchmarking. Process killed after completed autosave recovered snapshot; no power-loss-mid-write claim.
- 2026-11-20: full suite 56 passed in 125.074s; final image suite 7 passed after import-frame prompt. Exact 1-red-frame + 2-blue-frame output decoded to verify padding fix.
- 2026-11-21: theme UI suite 21 passed. Offscreen palette render had missing-glyph squares; native font appearance not established by that capture.
- 2026-11-25 soundtrack: render suite 14 passed in 30.122s, image suite 8 passed in 10.971s. Enlarged preview: image suite 9 passed in 14.376s and editing suite 21 in 3.489s; >40% viewer-height increase at 1366x760 covered.
- At 2026-12-08 inspection, **60 test methods** exist across six suites. Historical 50/56 counts are older snapshots, not a current total. A fresh release_check completed successfully for this handover; see the validation result below.
- Neither automated/offscreen tests nor development-host startup proves clean Windows 10/11 compatibility, audible human sync QA, every font/emoji/codec, target hardware performance, or absence of all bugs.

## 9. Known errors, fixes and open risks

| Item | Status / continuation guidance |
|---|---|
| VP9 D3D11 hardware setup error on owner's laptop | Mitigated: default QT_FFMPEG_DECODING_HW_DEVICE_TYPES=',' selects software policy; do not blindly re-enable hardware decoding. |
| Yellow playhead jumps to start after seek | Prior late load/zero position callback bug fixed with pending-position guards and regressions. Preserve state machine. |
| Delete targets old video rather than selected text; typing triggers shortcuts | Fixed via target-aware delete and editable-widget guards; retain tests. |
| Tiny animation frames duplicate due AAC priming | Fixed with MOV/PCM normalization; preserve exact-frame regression. |
| Tiny float duration creates invalid tpad scientific notation | Fixed: ignore extension <=1e-8 seconds. |
| Audio import inaccessible below media scroll | Fixed: three import controls in fixed panel. Voice is a distinct operation requiring a video selection. |
| Portrait preview too small | Enlarge/F11 and vertical splitter implemented; awaiting owner's native UX feedback. |
| PermissionError deleting recovery.dyeproj | Reproduced in prior tests against host recovery. Tests now isolate paths. App save/close still has recovery unlink calls; close path has no OSError guard, save can report failure after project already saved if cleanup fails. **Open code-level robustness follow-up**, not fixed by handover. Shared file also risks concurrent-window interference. |
| Cache suffix .mp4 despite MOV content | Current internal naming inconsistency; FFmpeg probing works in tested paths. Rename only with matching cache migration/eviction logic. |
| Fonts/emoji | System-dependent; no bundled fonts. Native Sinhala/emoji and preview/export parity still need visual QA. |
| Decode/import stalls | inspect_media is synchronous on GUI import path with 30s subprocess timeout; large photos fully decode in QImageReader. Large batches may block UI; benchmark and consider async metadata work. |
| Disk/performance | Renderer checks only 100 MB free before render, not a full estimate; PCM intermediates increase temp storage. No production long-session memory/disk benchmark. |
| Long audio/text after video | Intentional black tail; explain trimming rather than treating it as accidental black export. |
| Media file/path errors | Missing sources rejected, no relinker. Broad codec support remains codec/build dependent. |
| Docs drift | Older docs contain historical counts and feature narration. This continuation updated the release-plan current test gate/image status and README latest test count; dated evidence is retained. Always compare code and latest STATUS sections before assuming an old paragraph describes current scope. |

No fresh user-reported defect remains under active repair at the stopped commit. The risks above are not all verified current user-visible failures; reproduce and prioritize before changing behavior.

## 10. Installer and dependency gate — unfinished

No portable build or installer configuration has been implemented. Do not tell the owner installation is ready. Current local app use through run.bat is supported on the configured host.

Recorded audit (2026-11-15; revalidate exact bundle when packaging):

- PySide6/Essentials/Addons/shiboken6 6.10.1 wheel metadata: LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only. Actual Qt modules/plugins and transitive runtime inventory remain unaudited as a proposed bundle.
- imageio-ffmpeg 0.6.0 wrapper: BSD-2-Clause; included FFmpeg executable is a separate license matter.
- FFmpeg 7.1 Gyan essentials reports GPLv3+ with enable-gpl/enable-version3. Recorded executable SHA256: `2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3`.
- Applicable exact license/copyright/third-party notices and matching corresponding-source/build delivery must be prepared, including relevant libraries. Generic latest-source links are insufficient evidence of a match.
- Qt replacement/relink obligations and Python/runtime licensing need bundle-specific review. No legal clearance is claimed, no conclusion is made that the private app source must automatically become public, and no paid license/certificate purchase is authorized.
- FFprobe is not bundled. Audit chosen FFprobe alongside FFmpeg. Fonts remain system references.
- Clean Windows 10 and 11 tests **not executed**. Prior Hyper-V service existed but Get-VM was permission denied even through available elevation; no VM/settings changed. Owner has not established an alternate clean PC/VM in the chat. Do not assume one exists or bypass Windows security.

Required order: finalize component inventory/notices/source compliance -> reproducible local portable one-directory test bundle (planned PyInstaller; not implemented) -> execute clean Windows 10/11 acceptance with no Python/dev tools -> fix/retest -> only then create installer (planned Inno Setup; not implemented) -> verify offline install/upgrade/uninstall with user data preserved. No public publishing is authorized. See docs/DEPENDENCY_AUDIT.md, RELEASE_PLAN.md and CLEAN_WINDOWS_TEST.md.

## 11. Recent commits and reference documents

| Commit | Milestone |
|---|---|
| 22e887d | Enlarged preview and resizable workspace; last feature commit before handover. |
| 789b71e | Import another video's soundtrack directly as audio. |
| 2dfc801 | Light blue/teal button palette. |
| f89f936 | Import controls always visible outside scrolling list. |
| b9744c2 | Mouse image-duration handles and accurate frame animation timing. |
| 00afed1 | Still-image slideshow with music/export. |
| 9b0568d | Local shortcut and everyday Sinhala guide. |
| fbb58f4 | Extended readiness tests and gated release preparation. |
| 2a19878 | TND Edit branding (internal names retained). |

Documents: README.md = usage/current scope (some historical statements); docs/STATUS.md = chronological evidence (later dated entries take precedence); docs/ROADMAP.md = retained broader direction (not all complete); docs/QUICK_START_SI.md = owner usage; docs/TEST_REPORT_2026-11-15.md = historical validation; docs/RELEASE_PLAN.md / DEPENDENCY_AUDIT.md / CLEAN_WINDOWS_TEST.md = unfinished release gates. Original external Downloads/AGENTS.md was missing on 2026-11-14; don't depend on it being available.

## 12. Next development steps, in priority order

1. Read this handover + AGENTS.md, inspect Git status/log/remote and do not disturb owner files or an active app session. Confirm latest validation result below and reproduce only checks relevant to new edits.
2. Complete a native manual smoke check of the last enlarged-preview request when safe: portrait/landscape, F11/Esc restoration, splitter resize, source/frame/composite seek/playback, no crop/output changes. Existing tests establish layout behavior only. Preserve an active export and unsaved edits.
3. Address recovery robustness as the next focused maintenance patch: isolate per-instance recovery or define ownership; guard cleanup errors separately from successful save/close; test permission-denied cleanup without deleting real recovery or hiding actual save failures. Review user-data preservation before implementation.
4. Reconcile stale roadmap/release-plan/README status statements (image import now exists, latest discovered suite is 60) without rewriting historical test claims. Keep this handover current after each accepted feature.
5. Improve reliability/performance where measured: async metadata import, photo batch order guidance, real variable-FPS/long media benchmarks, temp disk budget/clear errors. Don't silently expand to unsupported effects/features.
6. Progress dependency compliance and clean-environment availability. Prepare reviewable inventories/configs first; ask only for genuinely missing environment/access. Installer remains gated. Never report NOT TESTED rows as pass.
7. For original v1 completion, explicitly prioritize the remaining scope with owner: multitrack renderer/model changes and subtitle/transform/transition UX are substantial projects, not merely packaging. Preserve current project migrations and tested simple workflows.
8. Commit actual tested changes in meaningful units and push to the verified remote under standing authorization. Record commands/results/limits and update this handover. No need to ask again merely to push an already authorized tested change.

### Suggested first message in a new session

“Read AGENTS.md and PROJECT_HANDOVER.md, check Git status and latest test evidence. Continue the listed next steps, preserving existing projects/media and the installer gates. Tell me what you verified and what you will work on next.”

## 13. Handover validation result

Executed on 2026-12-08:

```powershell
.\.venv\Scripts\python.exe scripts/release_check.py --report .cache/handover-validation-2026-12-08.json
```

Result: **60 tests passed in 159.364 seconds**, dependency check passed, process exit 0. Generated 60-second export/decode/late-range workload: 90.132 seconds, 14,286,526 output bytes, 1799 decoded frames (existing one-frame tolerance). These are synthetic-case measurements, not real-time or native-1080p source performance promises. Verbose report remains ignored in .cache. No installer, dependency redistribution clearance or clean-machine test was completed.

Only handover/documentation was changed in this continuation. The next implementation task recommended is recovery cleanup/ownership robustness, followed by native enlarged-preview QA and the gated packaging work. This handover does not claim that maintenance patch is already done.
