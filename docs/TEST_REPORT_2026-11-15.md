# Validation report — 2026-11-15

Latest result: **50 tests passed; no failures or skips**, via scripts/release_check.py. This validates the tested prototype paths, not a bug-free application or installer release. The original 47-test session below is retained; follow-up evidence is appended.

## Execution environment

- Windows 10 build 19045 (reported by Python platform).
- Python 3.14.3, PySide6 6.10.1.
- Bundled FFmpeg 7.1-essentials_build-www.gyan.dev.
- Qt UI checks run with the offscreen platform; no personal media used.

Commands:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip check
```

Full suite: 47 tests in 37.563 seconds, OK. Pip: `No broken requirements found.`

## Checks actually performed

| Area | Evidence and result |
|---|---|
| Video input | Generated MP4/MOV/MKV with H.264, AVI with MPEG-4, WebM with VP9 imported and reported expected metadata. Unicode/space-containing paths used. Malformed media rejected. |
| Audio input | Generated MP3/WAV/M4A/AAC metadata reads passed. WAV range export contains selected sound, expected duration and no unrelated video soundtrack. |
| Editing | Split/trim/reorder, independent audio selection, movement, duplicate/delete/mute/undo, area handles and explicit load behavior pass UI/model checks. |
| Timing | Twelve alternating 0.2-second video cuts exported in correct order through the final cut; each decoded sample has the expected color; total duration 2.4 seconds within tolerance. |
| Playback | Real Qt video-sink checks decode paused H.264 and VP9 source frames; seek positions match across sources. Selected-area start/stop/local-time mapping is covered by mocked-player regression checks. |
| Audio/video rendering | Generated tone/colored-frame tests check audio mixing, silence/mute/restore, detach without doubled sound, trims, fades, independent clips, selected areas and frames at expected times. |
| Titles/design | Timed text visibility, nested styling round-trip, bars/geometry/color consistency in export and preview, invalid-style rejection and cache invalidation pass. Actual emoji/font appearance is not newly verified by this test run. |
| Save/recovery | Unicode project round-trip, relative paths, old-version loading, safe invalid saves and autosave snapshot recovery via the recovery UI path pass. |
| Active cancellation | A generated two-minute source was being rendered at 1080p; cancellation requested after progress started. Worker stopped within the asserted ten-second limit, no final/partial output remained, and source bytes were unchanged. This was not a completed two-minute export benchmark. |
| Safety | Existing outputs and source media preserved; malformed media and invalid project/range/style values rejected by covered cases. |
| UI input | Caption typing/space/backspace/native undo does not play or edit media. Actual Delete key activation on the timeline removes the selected text clip and preserves video. |

## Bug found and fixed

The window's Delete shortcut called the older video/audio deletion method, so selected text clips were not deleted. It now routes to the selected clip's toolbar action and guards editable text/spin controls. Timeline clicks explicitly take keyboard focus so shortcuts target the timeline after editing captions.

The new acceptance tests initially reproduced the failure, then passed after the correction. The entire suite passed again after the fix.

## Not established by this report

- Clean Windows 10/11 installation without development tools; offline installer, upgrades and uninstall.
- Dependency/font/FFmpeg redistribution licensing and required notices/source compliance.
- Heavy camera footage, variable-frame-rate phones, very long sessions/projects or target-laptop performance under load.
- Native interactive visual QA, audible sync judged by a person, every installed font/emoji and all codec combinations.
- Power-loss/process-kill recovery; the covered recovery test reads an autosaved snapshot.
- Unimplemented roadmap features such as a true interactive multitrack video compositor, thumbnails/waveforms and several effects.

Do not label these pending items passed, or call this a production-ready v1 solely from this suite.

## Extended readiness run

Command: `.venv\Scripts\python.exe scripts\release_check.py`. Result: 50 tests, OK, 93.337 seconds; pip check passed. Local JSON contains package licenses, FFmpeg build/license output and its SHA-256.

New tests cover:

- A completed 60-second 1080p/30 H.264/AAC render with bars/timed text from a **640×360 synthetic moving-pattern source**, full output decode and a later 50–52 second range. Work after source creation took 58.113 seconds; output 14,286,226 bytes, 1799 decoded frames within the one-frame tolerance of nominal 1800. Source hash unchanged. Not a native-1080p camera/video benchmark or memory measurement.
- Actual termination of a separate Qt app process **after** its completed autosave, followed by successful recovery of text/media references. This supersedes the earlier blanket process-kill limitation but does not simulate power loss or a kill during the write itself.
- Injected atomic-replace failure preserving the previous saved project and cleaning the temporary save.

Synthetic clean-Windows input files and a ZIP were generated in ignored .cache. Dependency inventory was reviewed; distribution compliance remains incomplete. Hyper-V inventory access was denied by Windows even through the available elevated tool; no clean VM was started/changed. See RELEASE_PLAN.md for exact remaining work and CLEAN_WINDOWS_TEST.md for the prepared execution sheet.
