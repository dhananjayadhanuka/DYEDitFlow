# DYEDitFlow — development prototype

Offline Windows video editor under development. This is **not v1.0** and not an installer release.

## Run

Requires 64-bit Python and the dependencies below for development. After setup, editing and rendering do not require Internet.

On this computer, dependencies are now installed. Close/reopen the app using `run.bat` after source updates; setup does not need to be repeated. On a new development machine, run `setup.bat` first.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\run.bat
```

1. Import video clips using the button or drop files into the window.
2. Select a clip, set start/end seconds, volume and optional fade, then Apply.
   For music/voice recordings, use **Import audio** (MP3/WAV/AAC/M4A/FLAC/OGG/WMA). Select the audio row and set **Audio starts at** to its position in the project, then Apply. Trim start/end refer to the source recording, not the project position. Audio mixes with the video's original sound; reduce video volume or set it to zero to replace its sound. Multiple audio rows can overlap. Imported audio starts at zero by default. Audio ↑/↓ changes list order, not playback position.
3. Use the graphical timeline below the preview: click the ruler to position the playhead, drag video clips to reorder, or drag audio to change its start time. Each audio clip has a separate lane. The zoom slider changes time scale; scroll for longer projects. List ↑/↓, Duplicate/Delete and Ctrl+Z/Ctrl+Y remain available.
   Select a clip, place the playhead inside it and use **Split / Ctrl+B**. Splits snap to project frames and preserve audio timing. Remove fades before splitting, then apply fades to the resulting clips; this avoids silently adding a new fade at the cut.
4. Optionally add a Sinhala/English title shown across the whole video.
5. **Source ▶** plays the selected original clip directly, within its trim bounds, without rendering the whole project. This source monitor excludes titles, mixed music and effects. **Render preview** shows the complete edit including these changes. Select 360p/480p/720p independently of export size. Edits invalidate the project preview; unchanged normalized video segments are reused from a disposable session cache (1 GiB maximum). Changing preview quality or source file size/modification time invalidates matching cache entries. **Clear cache** releases cached segments. Exports always use original media. This remains rendered project playback, not a real-time multitrack compositor.
6. Save an editable `.dyeproj`; source files are referenced and must stay available.
7. Export to a **new** MP4 filename. Existing output files are preserved.

**Import opens an existing file.** It cannot save a new video by typing a new name. **Save project** stores editing decisions; **Export video (MP4)** creates the playable/shareable video. The saved project path appears in the status bar. Projects saved by this version use schema v2 and include audio references; old v1 projects still open, but older app code cannot open v2 projects.

Project duration covers all video and audio. If music runs past the final video, the remainder is black. Trim the music to the video duration to avoid this. Audio-only projects export an MP4 with a black background (and optional title).

720p/1080p landscape and 720×1280 portrait; 24/30/60 FPS; H.264/AAC; software encoding. Preview and export use the same composition implementation at different resolutions. No application watermark. Fades are to/from black, not overlapping crossfades.

## Implemented

Sequential video clips; overlapping imported audio with timeline start/trim/volume/fade; audio-only MP4; reorder; duplicate/delete; undo/redo; global Unicode title; rendered preview; export progress/cancel; atomic versioned project saves with relative media paths and v1 migration; two-minute recovery snapshots; partial Sinhala/English UI; dark/light themes. Automated render and UI logic tests have run; audible playback and full interactive visual QA remain to be checked.

## Still required before v1

True multitrack video compositing and interactive playback, image import, subtitles, transforms and filters, transitions, persistent proxy management, missing-media relinking, project ZIP packaging, recent projects, complete translations, layout persistence, settings migration, and further disk-space estimation. FFprobe is used if installed; the current development fallback reads FFmpeg metadata. An offline distribution must bundle a verified FFprobe build.

There is no installer yet. Windows 10/11 clean-machine compatibility, performance on the owner's laptop, audible playback, Sinhala font appearance and preview/export parity need actual testing. The currently downloaded FFmpeg binary and Qt packages require redistribution/license review and notices before packaging. Do not distribute this development folder as an installer.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

See `docs/STATUS.md` for actual validation results. Unit tests do not establish playback, export or installer compatibility.
