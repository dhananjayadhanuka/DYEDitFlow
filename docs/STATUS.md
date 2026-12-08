# Status

Implementation requested in chat on 2026-11-11. Starting workspace was empty.

Initial feasibility prototype is in progress. No v1 claim, installer, GitHub repository or upload.

This opening statement describes the initial session. A GitHub repository was subsequently created and the user authorized tested commits/pushes; see the latest entry below.

Architecture: PySide6 UI and Qt audio/video playback of an FFmpeg-rendered preview. The same renderer normalizes trimmed clips, audio and fades and concatenates them for preview/export. Unicode titles are painted by Qt to a transparent overlay. This proves only a sequential render architecture; it does not establish interactive multitrack feasibility.

## Actual checks, 2026-11-11

- Windows execution environment: Python 3.14.3; source workspace initially empty.
- `python -m compileall -q dyeditflow`: passed before final documentation updates.
- `python -m unittest discover -s tests -v`: 4 model tests passed; 2 render integration tests skipped because dependencies were unavailable. Checks cover Unicode project round-trip, relative paths, source preservation, invalid trim/nonfinite input, missing media, unknown schema, and preservation of an existing save on validation failure.
- Fixed canonical-path handling after a test exposed a Windows short/long directory alias mismatch.
- Dependency install attempted in `.venv`: PySide6 6.10.1 and imageio-ffmpeg 0.6.0. Initial sandbox socket access failed; elevated retry reached package downloads. Download remained incomplete after several minutes on the available connection and was interrupted. No successful runtime installation is claimed. `setup.bat` retries installation.
- GUI launch, playback, render tests, audible sound, title shaping, export cancellation and preview/export parity: **unverified**. The integration tests are written but have not run successfully.
- Installer, clean Windows 10/11 tests, hardware performance, distribution licensing and GitHub backup: **not performed**.

## Next work

Visually inspect the updated GUI and listen to playback on the user's laptop. Then prototype overlapping multi-track video preview with synchronized audio and text before expanding the full timeline. This prototype is a starting point, not the completed product described by the original brief.

## Audio import and save clarification update

User screenshots confirm successful dependency installation and a running native GUI. User reported that audio could not be imported and mistook the video-import dialog for saving an output.

- Added a separate audio import button/list, MP3/WAV/AAC/M4A and other FFmpeg-supported audio input, trim/volume/fade, timeline start, overlapping audio mixing, and audio-only MP4. Long audio extends output with black video.
- Project format is now v2 with audio references; v1 migrates in memory. Existing saved projects are not rewritten until saved. Source video and audio paths cannot be overwritten by project saving/export.
- Renamed Save/Open/Export buttons to explain their purpose, added in-app import/save/export help and full saved-path status, and cleared empty clip properties and stale progress on edits.
- `.venv\Scripts\python.exe -m unittest discover -s tests -v`: **11 tests passed, none skipped**. Real FFmpeg-generated red/blue video, 440 Hz original audio, 880 Hz WAV music and silent video were used. Tested playable H.264/AAC decoding, trim/order, preview/export dimensions and duration, both original and added frequencies in the mix, delayed audio silence/onset, volume/fade, black tail, pre-cancelled render, existing-output protection, audio UI import/edit/undo/redo/save, audio round-trip and v1 migration. Headless QApplication was used for UI logic.
- Offscreen GUI layout snapshot generated at 1366×768; minimum width 1246 px. Offscreen font rendering displayed missing glyph boxes, so it does **not** verify native typography or Sinhala shaping. Native interactive visual/audio checks remain unverified.
- Full v1, installers, clean-machine Windows compatibility, audible playback, actual hardware performance, and cancellation during an active encode remain unverified. Previous initial-session skipped-test notes above are historical, superseded by these executed checks.

## Timeline and preview iteration — 2026-11-14

- Added a scrollable graphical time ruler, sequential video lane, individual audio lanes, playhead/time entry, zoom, video drag/reorder, audio drag/move, and Ctrl+B split with undo/redo. Audio splits preserve timeline continuity and source trims. Faded clips require removing the fade before splitting to avoid changing their envelope silently.
- Added source monitoring without project rendering; the monitor is explicitly labeled as original-only and enforces trim bounds. Composite project preview remains rendered, and no real-time multitrack claim is made.
- Added 360p/480p/720p preview selection and disposable 1 GiB preview segment cache. Keys include media path/size/modification time and render settings. Exports bypass this cache. Full project preview replays without rerendering while unmodified. Cache disappears on app exit and can be cleared manually.
- `.venv\Scripts\python.exe -m unittest discover -s tests -v`: **17 tests passed** on this Windows/Python 3.14.3 environment. New tests cover split continuity/validation, timeline pointer events, undo/redo, source seek/stop boundaries via mocked player, cache budget/invalidation, real cached renders and export bypass. A title-only edit reused both normalized video segments: execute calls dropped from 3 to 1 in the generated two-clip test. This is a work-count observation, not a hardware speed benchmark.
- Native QA window with generated samples was launched and detected; Windows capture timed out on both initial and recovery attempts. Native visual/playback validation is therefore incomplete, not passed. No personal media was opened. Further interactive QA, performance measurements, transitions/video-layer compositing and installer validation remain outstanding.
- The old external brief path no longer exists; product direction is retained in docs/ROADMAP.md from the supplied conversation. AGENTS.md now records the user's standing commit/push authorization.

## Interaction corrections — 2026-11-14

Completed the user's pending requests after their explicit resume: direct timeline seeking (including cross-clip seeks before rendering), drag the playhead from any lane, English UI coverage, preview-image play/pause, audio timeline drops and matching import-button placement. Added immediate per-clip mute and Add/edit/remove text controls for the existing global title. Mute persists in schema v3, defaults false for older files, survives trim/split/undo, and is honored in source monitoring and the shared preview/export engine. Source scrubbing is paused, latest pending seek wins while loading; gaps display black. Direct source frames still exclude composited titles/music/effects as indicated by the preview label.

Validation: `.venv\Scripts\python.exe -m unittest discover -s tests -v` — **25 tests passed, no skips**. Added mouse-click/playhead-drag/drop tests; complete English widget-label/tooltip/placeholder scan while preserving a Sinhala user title; real Qt QVideoSink decoding of paused red/blue/red frames across two source files with trims; preview click toggle; mute/text undo and save/load; and real FFmpeg silence/unmute export checks. Fixed a duplicate seek emission exposed by the mouse test, and misplaced assertions in a newly added test during development. Final suite passes. Samples were synthetic; no claim of native visual QA, audible playback on the owner's media, or zero-latency seeking for all codecs.

The reference screenshot with video thumbnails/waveforms was discussed while the user paused development; thumbnails/waveforms were not implemented or claimed by this correction. Timed text tracks remain future work.

## Playhead reset fix and independent part export — 2026-11-14

Fixed the reported snap-to-start bug: repeated LoadedMedia status events previously reapplied the source trim start even when no seek was pending. Load handling now consumes only an explicit pending target, and late decoder positions cannot overwrite a paused scrub cursor. Playing resumes updating the cursor normally. Added a regression for repeated LoadedMedia/late zero positions and extended real Qt paused seeks to forward/backward seeks within one file as well as across sources, checking both decoded colors and actual player positions after settling.

Added Export selected clip and Export all clips separately. A background worker exports each video clip to an independent, uniquely numbered MP4 using the existing renderer and source trim/mute/volume/fades/title. These standalone clips exclude the separate music list, as labeled in tooltips/docs. Existing targets are checked before any batch render; completed files remain after cancellation and are reported. Original media/project timeline remains unchanged.

Validation: final full suite contains 27 tests, including actual independent red/blue exports from a split source, per-part duration/color, source and existing-output preservation, selected-part planning and pre-cancellation. No benchmark on a large personal video or native visual capture is claimed.

## Mouse range selection and English startup — 2026-11-14

Added Select range mode, bidirectional mouse-drag selection, teal interval overlay/ruler handles, In/Out entries, duration and clear control, and Export range. Dragging a range edge also seeks its source frame. Range export creates a separate project covering the selected time span, preserves video source trims/mute/volume and global title, intersects/rebases added audio, and leaves the user's timeline unchanged. Ranges cross video clip boundaries and do not require splitting first. A range edge cutting a faded clip is rejected with an explicit message rather than silently changing fade envelopes. Selections are temporary, single intervals; users can repeatedly select/export other sections.

App launches in English by default; manual Sinhala switching remains supported. Wrapped Properties in a scrolling pane so added controls do not force a tall window on small laptop displays.

### Follow-up for the owner's 1366×768 screenshot

The native screenshot exposed another height constraint from the media list, with Qt reporting a minimum window height around 770 and selection controls below the visible region. Wrapped the media library in a scrolling pane too, reduced the preview minimum height to 180, and moved the area-selection row above the timeline. Automated layout checks now assert minimum height <=680 and the control order. Renamed the controls Select area (drag) and Split at playhead so selection and cutting are distinguished.

The screenshot also showed VP9 D3D11 initialization failure. Qt software decoding is now the default via QT_FFMPEG_DECODING_HW_DEVICE_TYPES=, before Qt imports, respecting any explicit launcher override. This uses the documented [Qt configuration](https://doc.qt.io/qt-6/advanced-ffmpeg-configuration.html) and is a compatibility measure, not a speed claim. Extended the real Qt seek test with a generated VP9 WebM source; paused frames and positions decode successfully. Full suite: **30 passed**. The owner's long VP9 file and native interactive layout are still not directly tested.

## Selected-area playback and internal seeking

Mouse range completion now exits selection mode and automatically prepares/plays only the selected composition. It stops at the selection's Out point and can replay from In. Click/playhead seeking maps original timeline time to selected-preview local time and clamps to the range. Changing/clearing selection invalidates the rendered preview; ordinary clicks after completion navigate without redefining the range. First playback still requires rendering the selected area; no instant real-time compositor is claimed.

Full suite: **31 tests passed**. Added automatic-selection-completion dispatch checks and a selected-preview regression covering extracted duration/source trim, original/local time mapping, bounded seek, stop at Out, late-position suppression at end, replay and invalidation. Existing real selected-range video/audio export and Qt source-decoding tests remain passing; selected-area playback state assertions use a mocked player.

### Explicit load confirmation (supersedes automatic playback above)

Per the owner's correction, range dragging/handle adjustments and selection completion no longer trigger decoding, rendering or playback. Added Load selected area as the explicit confirmation action. Pending-area clicks move only the playhead; they cannot open source media. After confirmation the existing bounded playback/seek behavior applies. Changing the selection returns to pending. Explicit Play/Render preview actions can also request preview work; no work starts merely from changing selection.

Added a regression that repeatedly changes/selects/seeks a pending area, asserts zero source loads/worker starts, then verifies one correctly trimmed preview job after Load selected area. Full suite passed 31 tests before adding this regression; the subsequent targeted UI suite passed all 15 tests including the new regression. No native interactive test is claimed.

## Separate original sound and timed text — 2026-11-14

Added Separate source audio: a source-referencing AudioClip receives the video's exact trim/timeline placement, volume/fade/mute state, and original video sound is muted to avoid doubling. Existing audio operations (select/split/trim/move/mute/volume/undo) apply independently. No extraction/transcoding or source modification is needed to edit it. Exact duplicate separation and sources without audio are rejected. This is soundtrack separation, not AI vocal isolation; fades must still be removed before splitting as documented.

Added schema-v4 timed TextClip objects with validated content/start/end, separate Properties list, create/edit/delete/timing controls and purple draggable timeline lanes. Shared FFmpeg/Qt-overlay rendering displays each text only during its interval; range export clips/rebases text intervals. Global title remains supported. Timed text rows clear media selection so media editing shortcuts cannot accidentally modify the previous video/audio row. v1–v3 projects migrate with no timed text.

Validation: full suite **34 passed**, covering detach→split audio and timed text move/undo/save/reopen/range rebasing; actual before/after soundtrack RMS confirms no doubling; decoded frames confirm the timed overlay is absent before/after and present within its interval. Existing tests cover English UI and smaller-screen layout. A final guard update also permits text-only main preview/export. Native visual QA, font appearance, microphone recording, vocal isolation and hardware performance are not verified/implemented by this change.

## Independent media selection and audio-only export

Per the user's report that area selection highlighted video and audio together, default selection now targets the clicked media clip/lane. In/Out limits follow that clip's timeline span; the overlay and boundaries are painted only in that lane, with ruler handles retained. Selecting a new media clip clears the previous area; pending selection still does not load automatically. All tracks is an explicit opt-in for complete mixed-project range selection.

Added Keep this piece to trim only the selected Video/Audio clip, preserving source references and undo. Audio can subsequently move freely using its existing timeline drag/start property; the video model remains sequential. Audio-only range previews use a black canvas; separate Export selected audio (WAV) and Audio-target Export range produce PCM WAV with only that clip's trim/volume/mute/fades. This does not trim any other track or isolate vocals. Existing-output checks and staged publication protect source files.

Validation: full suite **37 tests passed**. Added independent audio selection/trim/move/undo/export wiring with video and other audio unchanged, pixel comparison proving audio highlight does not cover the video lane, and real WAV duration/frequency/overwrite-protection checks. The WAV contains the selected 880 Hz source and not the unrelated video's 440 Hz tone. Native interactive QA and performance on the user's long media remain unverified.

## Discoverable text creation

Added a prominent top-toolbar Add text action for the existing timed-text feature. New text uses the current playhead and the existing three-second default; Properties/timeline scroll to its controls and purple clip. A status hint explains timing and All tracks + Render preview for composited overlays; text creation never starts rendering. Clicking an existing text lane also focuses its controls. Targeted UI suite: **19 tests passed**, including direct toolbar creation, text/interval/selection and no-render assertions. No renderer changes were needed.

## Horizontal clip tools at the timeline

Moved the media-library Duplicate/Delete/order controls into a fixed timeline-adjacent horizontal editing row and grouped Split, mute/unmute, trim-area, timed text, source voice separation and undo/redo there. The row names the selected media/text clip, targets actions accordingly and disables irrelevant tools. Arrow controls reorder video or nudge audio/text by a frame. Controls are outside the media/property split panels; horizontal scroll containers for tools and range controls keep a narrow window usable instead of forcing it wider than the screen.

Targeted UI suite: **20 tests passed**. New regression exercises actual toolbar clicks for audio mute/unmute label, nudge, delete/undo, text-target deletion, unrelated-video preservation, panel placement and minimum width <=1366. Existing layout-height, English, text and independent-selection tests remain passing. An initial width regression exposed an oversized range row and was fixed with the horizontal container. No native visual/capture QA or renderer changes are claimed in this iteration.

## Reference-style frames and typography — 2026-11-14

Implemented independently colored top/bottom bars with percentage height controls, a 720×1280 portrait preset (23% top / 34% bottom), full-source aspect-fit between the bars, and independent Unicode/emoji captions. New validated TextStyle settings cover family/size/color/bold/italic/position/backdrop for bar captions, global title and individual timed text. Schema v5 safely round-trips nested styles and opens v1–v4 with default no-frame settings. Range projects deep-copy styles; timed-text content/timing edits preserve their typography. Standalone parts retain frame/global-title style.

Renderer uses the same geometry and Qt text painter at preview/export resolutions. Normalized preview-cache keys include bar geometry, preventing stale source framing after height changes; colors/captions remain final-composition work. Source media is never cropped/rewritten. Source monitoring deliberately omits the composition. Design Apply actions enable All tracks and never start an automatic render.

Refreshed dark/light UI colors, tabbed inspector (Clip & text / Frame design), Bars/Text style subsections, accent actions and a discoverable Frames & text button. Kept independent media selection and the timeline toolbar. Animation, freeform drag-positioning, missing-font warnings and font distribution remain unfinished.

Validation: full suite **42 tests passed** after renderer/model/initial UI work. After final inspector and style-preservation refinements, UI tests **21 passed** and model tests **8 passed**. New checks cover nested Unicode/emoji style save/load, independent range-style copies, invalid geometry/colors, preset/color/font/undo UI actions, no automatic rendering, retained text typography after content edits, rendered bar colors/content in export and 480p preview, and geometry cache invalidation. Existing audio, selections and real Qt VP9/source-seek regressions pass.

Generated a synthetic full-frame marker image, rendered a portrait MP4 and inspected its actual decoded PNG: full source corners remain visible; top/bottom captions and a colored smile emoji render with the available system fonts. Also generated/inspected a 1366×768 offscreen UI screenshot using locally loaded Segoe/Nirmala fonts; minimum window size was 893×680. QA files live only in ignored .cache; no personal media or font files were copied into the repository. The viewer in that UI snapshot displays the decoded export frame as a static QA image, not evidence of native live playback. Native interactive/hardware performance and all emoji/font combinations remain unverified.

## Validation session — 2026-11-15

Ran the existing 42 tests, then added five acceptance regressions: actual generated-format metadata import/malformed rejection; active 1080p cancellation from a two-minute source; autosave snapshot recovery and Delete shortcut; caption input/native undo isolation; and twelve alternating short cuts checked through the final output frame samples. Found and fixed selected-text Delete shortcut routing, added editable-input guards, and made timeline clicks take keyboard focus. A missing import introduced during the fix was corrected before the final run.

Final full suite: **47 passed in 37.563 seconds**, no skips. `pip check` reports no broken requirements. Environment: Windows 10 build 19045, Python 3.14.3, PySide6 6.10.1, bundled FFmpeg 7.1 essentials. Detailed evidence and pending gates are in docs/TEST_REPORT_2026-11-15.md. No installer build or distribution was performed.

## Product renamed to TND Edit — 2026-11-15

Owner chose TND Edit. Updated window/application/dialog names, default MP4 filename, setup/launcher display and current product documentation. Centralized the public name in branding.py. Kept the dyeditflow package, .dyeproj format, legacy DYEDitFlow recovery directory and existing GitHub remote stable for compatibility; no project/media migration or repository rename was performed. Historical test reports retain the former name.

Validation: existing UI tests **21 passed** and model tests **8 passed**; diff whitespace check clean. No renderer change or installer build was needed for the branding edit.

## Completion preparation and extended validation — 2026-11-15

Added three bounded readiness regressions: completed 60-second synthetic 1080p export/full decode/late-range render, actual separate app-process termination after autosave, and injected atomic-replace failure. All three passed. Added scripts/release_check.py for repeatable full tests + dependency/build/license/hash inventory; executed successfully with **50 tests passed in 93.337 seconds**, pip check clean. The export/decode/late-range workload took 58.113 seconds for the generated 640×360 source, output 14,286,226 bytes and 1799 decoded frames within the one-frame tolerance; this is not a heavy native-1080p/real-time performance claim.

Generated and verified portable synthetic media/project/manifest/ZIP through scripts/generate_test_media.py; all outputs remain in ignored .cache. Recorded GPLv3+ FFmpeg executable evidence and PySide/shiboken LGPL/GPL wheel metadata. Official-source licensing audit and the remaining corresponding-source/notices/bundle tasks are in DEPENDENCY_AUDIT.md; distribution clearance is not complete.

Prepared RELEASE_PLAN.md with concrete ordered gates and CLEAN_WINDOWS_TEST.md with unexecuted acceptance rows. Current host is Windows 10 with development dependencies; Hyper-V inventory remained permission-denied even through the available elevated tool. No VM/settings were changed, packaging tools installed, installer built or public binary distributed. A clean Windows 10/11 environment and redistribution completion are still required. Asked the owner which clean test environment is available; do not infer an answer.

Validation: full suite **30 tests passed**; subsequent targeted UI suite **13 passed** after the final live-range-preview and scrolling changes. Added drag/handle/default-English/export-wiring checks, non-mutating multi-clip/music range slicing and real MP4 range export with expected red/blue frames, one-second duration and retained music. Earlier source seek/export tests still pass. No claim of native visual QA or full CapCut feature parity is made. Prior commit b1e5250 was local-only after GitHub returned an empty reply; push status is reported separately in chat after attempting synchronization.

## Local everyday-use entry point — 2026-11-15

Created the owner's Desktop TND Edit shortcut using scripts/create_local_shortcut.ps1, which refuses to replace an existing shortcut. Verified its target and working directory. Started the configured local app: Windows reports a responding window titled TND Edit • Video Studio. This establishes local startup only, not interactive visual/audio QA or clean-machine compatibility. Added Sinhala quick-start instructions and corrected stale README schema/font/timed-text statements. No app engine changes; prior 50-test evidence remains applicable. Installer/distribution gates remain open; no installer was built.

## Still-image slideshow editing — 2026-11-20

Added Import images beside video import and automatic still-image detection for file/timeline drops. PNG/JPEG/BMP/still WebP clips start at five seconds; existing trim controls set duration (up to 24 hours source end). Clips reuse the sequential video lane and existing split/reorder/duplicate/delete/range/save operations. No schema change: v5 stores image paths and clip timings. Direct source seeking displays a static aspect-fit image, ignores stale player position callbacks, and Play/Render preview prepares timed composite playback. Export loops each still for the clip duration with silent source audio, mixing imported music via the existing renderer. Source images remain untouched. No animation/image overlay/motion/transition feature is claimed.

New integration checks decode actual output frames to verify image order and mixed image/video order, duration, audible sample energy, selected-range render, format coverage (PNG/JPG/JPEG/BMP/WebP), split/save/reopen/source preservation; UI checks import defaults, longer duration, static seek, undo and malformed-image rejection. The range test exposed tiny floating-point duration differences becoming an invalid scientific-notation tpad argument; renderer now ignores differences below 1e-8 seconds. Existing output preservation remains in effect.

Validation: full unittest suite **53 passed in 131.629 seconds**; after the final stale-position guard and mixed-media regression addition, image suite **4 passed in 12.649 seconds**. pip check and git diff whitespace check passed. No clean-machine or installer claim is made.


## Mouse photo duration and frame animation — 2026-11-20

Added a gold right-edge photo handle, horizontal resize cursor and temporary geometry preview; release commits a single undoable frame-snapped image-duration edit. Escape discards the drag. Handles take precedence over a coincident playhead; Select area retains its own selection behavior. Minimum one frame, maximum source end 24 hours. Later sequential video/photos shift; independent audio/text does not. Invalid fade shortening is rejected without changing the project. Timeline zoom reaches 2000 px/s and supports frame-scale ruler ticks. Import images now offers a cancellable Frames per image prompt; 1 supports frame-by-frame animation, default remains the five-second equivalent. File drops retain five-second defaults.

A real 1-frame red + 2-frame blue export regression exposed intermediate AAC padding shifting tiny clip boundaries. Normalized segments now use precise-timebase MOV with PCM audio, encoded to AAC only at final output. Cache keys invalidate the previous segment format. This uses more temporary audio disk space (48 kHz stereo PCM) but avoids per-clip AAC priming delays. No source media changes or schema changes.

Validation: full suite **56 passed in 125.074 seconds** with the PCM intermediate renderer and mouse editing; final image/animation suite **7 passed in 17.726 seconds** including import-frame selection/cancel added subsequently. Exact 3-frame red/blue output verified by decoding every frame. pip check and diff whitespace checks clean. No installer or compatibility claim.


## Keep media import accessible — 2026-11-20

Owner screenshot showed the media list scrolled with Import audio below the viewport, leading to accidental Separate source audio clicks. Moved video/image/audio import buttons into a fixed panel above the scrollable media lists. Audio action is explicitly labeled Import audio / music and accented, and remains covered by job-disable and translation handling. Existing separate-source-audio tool remains distinct inside media controls. No media/renderer behavior changed.

Validation: image/UI regression suite 8 passed in 10.181 seconds, including visible-region and actual button/dialog routing checks at both scroll extremes; editing suite 21 passed in 1.475 seconds. No owner project or running app was closed or changed.


## Light-mode button palette — 2026-11-21

Owner requested colored Light-mode buttons. Added pale-blue regular buttons with dark-blue text and border, blue hover/pressed shades, dark-teal accent actions with white text, explicit keyboard focus borders and muted disabled backgrounds/text. Inputs remain white. Dark mode retains its base/accent palette with explicit interaction states. Light-mode section headings use the darker teal accent for contrast.

Validation: editing/UI suite 21 passed in 2.071 seconds; git diff whitespace check clean. Offscreen rendering inspected for palette/layout; offscreen text rendered as missing glyphs in this environment, so that artifact is not evidence of native font appearance. No fonts, media engine or user files changed. Generated preview stays in ignored .cache.


## Import another video's soundtrack — 2026-11-25

Exposed video soundtrack selection in Import audio / music: the default filter now includes audio plus MP4/MOV/MKV/AVI/WebM, with separate audio/video filters and an explanatory tooltip. This uses the existing audio-only import path; no picture clip is inserted, no existing clip is muted, and source video remains referenced unchanged. Independent audio tools trim/split/move/volume/mute and WAV/main-MP4 exports remain available. Silent video is rejected. Updated README and Sinhala guide to distinguish this from separating an already-imported video soundtrack. No codec or renderer implementation changed.

Added a real generated-video regression exercising dialog filter, audio-only lane import, timing/volume edit, split, save/reopen, separate WAV and mixed MP4 sound decoding, silent-video rejection and unchanged source bytes.

Validation: render/audio suite 14 passed in 30.122 seconds; image/import UI suite 8 passed in 10.971 seconds. The new fixture initially used FFmpeg-invalid shorthand decimal arguments in the test decoder; corrected the test to explicit 0.25/0.15 and reran the render suite successfully. Diff whitespace check clean. No installer/clean-machine claim.


## Larger preview workspace — 2026-11-25

Added Enlarge/Restore layout control with F11 toggle and Escape restoration. Enlarged mode temporarily hides media/inspector/timeline while retaining viewer/playback; original splitter sizes restore without a project edit. Added a draggable vertical workspace divider between editor and timeline-controls panel. Native video uses explicit KeepAspectRatio; still monitoring now refits the original image on viewer resize rather than scaling an already-reduced pixmap. No export/renderer changes.

Regression verifies >40% viewer height gain at 1366x760, visible restore control, original-aspect still fitting, restored editing panels, adjustable divider and unchanged project/timing. Updated toolbar-order assertions to refer to the new timeline panel. Image tests now isolate recovery paths in their temporary directory; a pre-existing host recovery file initially caused close-time permission errors, and no host recovery was modified.

Validation: image/preview suite 9 passed in 14.376 seconds; editing suite 21 passed in 3.489 seconds. Diff whitespace check clean. Tests use offscreen Qt layout/interaction, not a claim of audible/native visual playback QA.


## Session handover and fresh baseline — 2026-12-08

The earlier requested PROJECT_HANDOVER.md did not exist. Created it in the repository root with owner requirements/decisions, actual features, remaining scope, architecture, schema v5 (no database), commands, known historical fixes/open risks, current Git milestones, release gates and next development priorities. Inspected source/test structures and repository docs; identified unguarded recovery cleanup as an open maintenance follow-up, not an implemented fix. Reconciled README/release-plan current counts and removed stale image-import pending wording while retaining historical evidence.

Ran scripts/release_check.py --report .cache/handover-validation-2026-12-08.json: 60 tests passed in 159.364 seconds, dependency check passed. Synthetic 60-second export/decode/late-range workload 90.132 seconds, 14,286,526 bytes, 1799 decoded frames within the existing tolerance. Documentation-only continuation; no clean-machine/native audible QA, installer, legal clearance or public release claimed.
