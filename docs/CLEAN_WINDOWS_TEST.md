# Clean Windows acceptance — execution sheet

Status: **NOT EXECUTED**. Use separate clean Windows 10 x64 and Windows 11 x64 environments. Existing development-host tests do not satisfy this gate.

## Inputs to prepare first

1. Finalized dependency compliance package and a local portable test build (see RELEASE_PLAN.md). Do not create an installer before the clean-machine gate required by AGENTS.md.
2. Generated sample ZIP from scripts/generate_test_media.py; it contains a motion-test H.264/AAC video, a separate 880 Hz WAV, an editable styled project and hashes. No private media/fonts.
3. A safe project/export folder with sufficient free space. Record OS build, architecture, test-build checksum, date and tester.

## Portable tests (both OS targets)

| Step | Required result | Actual result |
|---|---|---|
| Confirm Python/dev tools absent; disconnect network after test files are obtained | App starts offline, no account/download required | NOT TESTED |
| Open supplied project | Relative media paths resolve; English UI; bars/captions visible in composite preview | NOT TESTED |
| Sinhala/English and light/dark switches | Text remains readable; authored captions preserved | NOT TESTED |
| Independent video/audio select, trim, split, move, mute, delete, undo | Intended clip changes; other tracks/sources remain intact | NOT TESTED |
| Range editing | No automatic load while selecting; explicit load previews only selection; seek/stop stay bounded | NOT TESTED |
| Source monitor and mixed preview | Play/pause/seek works; listen for timing and expected tone changes; design only appears in composite mode | NOT TESTED |
| Timed text and frame typography | Start/end, colors, font sizes and emoji verified visually; record missing-font fallback | NOT TESTED |
| Save, close, reopen | Project edits persist; sources unchanged | NOT TESTED |
| Export 720p/1080p and separate WAV/parts | Playable files, expected dimensions/duration/sound; no watermark; no silent overwrites | NOT TESTED |
| Cancel active export | UI returns usable; incomplete output not published; source preserved | NOT TESTED |
| Recovery | Force-close only the test app after autosave, reopen, recover the snapshot without overwriting the saved project | NOT TESTED |
| Longer real media with owner authorization | Record source codecs/FPS/resolution, sync, memory and elapsed times; no unsupported smooth-playback claim | NOT TESTED |

## Installer tests — only after prior gates pass

Install offline; verify shortcuts/start/uninstall entry; repeat a smoke edit/export. Upgrade over a prior labeled test version; confirm projects/settings/recovery are preserved. Uninstall the application and confirm user projects/exports are preserved. Record warnings and failures; do not disable operating-system protections to make a test pass.

Attach actual results and logs/checksums to a dated report. A row stays NOT TESTED until executed; do not fill it from code review or assumptions.
