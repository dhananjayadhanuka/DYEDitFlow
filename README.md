# TND Edit — development prototype

Previously named DYEDitFlow. The app's visible name is now TND Edit. Existing `.dyeproj` projects, the internal `dyeditflow` package and `%LOCALAPPDATA%/DYEDitFlow` recovery location remain compatible. The existing GitHub repository is still named DYEDitFlow.

Offline Windows video editor under development. This is **not v1.0** and not an installer release.

Continuation guide: [PROJECT_HANDOVER.md](PROJECT_HANDOVER.md) consolidates requirements, architecture, project schema, known issues, validation and next steps for a new session.

## Run

For everyday use on this configured computer, open the **TND Edit** desktop shortcut or `run.bat`. See [Sinhala quick start](docs/QUICK_START_SI.md). The shortcut depends on this folder and its .venv remaining in place; it is not a standalone installation.

Requires 64-bit Python and the dependencies below for development. After setup, editing and rendering do not require Internet.

On this computer, dependencies are now installed. Close/reopen the app using `run.bat` after source updates; setup does not need to be repeated. On a new development machine, run `setup.bat` first.

The app starts in **English** on every launch. Select **Sinhala** from the language control when needed.

## Larger preview for reels and landscape video

Click **Enlarge** above the viewer (or press **F11**) to give the preview the editing workspace: side panels and timeline temporarily hide, while playback/seek controls remain available. Click **Restore layout**, press F11 again, or press Escape to return. This enlarges only the monitor; output resolution, aspect ratio, source media and project edits do not change. Portrait video uses the available height without cropping. Still-image monitoring refits from its original image when the viewer changes size.

In normal editing mode, drag the divider immediately above the clip toolbar up/down to share height between the preview and timeline. The normal layout is restored after enlarged preview. Save your work and reopen the app after updating to see these controls.

## Make a video from images

Use **Import images** above the Video list, or drop still images onto the timeline. PNG, JPG/JPEG, BMP and still WebP are supported. The import dialog asks for **Frames per image** at the current project FPS: use **1** for frame-by-frame animation, or leave the initial 5-second equivalent. File drops still default to five seconds. Clips follow the order supplied by the file picker. Reorder them in the timeline to set the desired sequence. Select an image clip, set **Trim start = 0** and **Trim end** to the number of seconds it should remain visible, then **Apply**. After splitting, duration is Trim end minus Trim start; source times do not select different frames of a still image. The maximum end is 86400 seconds.

**Mouse duration editing:** turn off Select area, zoom in using Timeline zoom (now up to 2000 pixels/second), and drag the small gold handle at the **right edge** of a photo clip. The outline and later video/photo blocks preview their new positions while dragging; release to apply one undoable edit. Timing snaps to whole project frames, with a minimum of one frame. The ruler shows finer ticks at high zoom and the drag readout shows frames/seconds. Escape cancels. Drag the clip body to reorder as before. Shortening a sequential clip moves later video/photos earlier; independent music/text stays at its own timeline time. Remove fades before shrinking below twice their fade duration. Choose project FPS before timing your animation; changing FPS later changes frame counts for existing durations.

Images share the sequential video lane: split, trim, duplicate, delete, reorder, selection/range export and project save/open work with them. Video clips can be placed between photos. Images fit inside the output while preserving their aspect ratio; uncovered areas are black unless frame bars cover them. Source seeking shows the still image. Use **Render preview** (or Play) to generate timed playback; add **Import audio** music, text or frame captions, then **Export video (MP4)** for the finished slideshow. Music longer than the image sequence extends the output with black, so trim music to the desired end. Source images remain unchanged and must remain available when reopening the project.

Animated GIF/WebP playback, image overlays, automatic photo motion/zoom and transition effects are not included. This adds still-image clips, not character animation. Existing schema v5 stores image paths/clip timings without a format change.

## Colored frames, captions, emoji and font styling

Click **Frames & text** above the viewer to open the new Frame design inspector. **Social portrait preset (9:16)** sets a 720×1280 canvas with reference-style top/bottom bars. The full original video is scaled to fit the remaining area, retaining its aspect ratio; it is not cropped or overwritten. Letterboxing can remain where the source and available area have different aspect ratios.

- **Bars**: enable/disable frames, set independent top/bottom heights (%) and colors. Total bar height is limited to 75% to keep video visible. Apply frame/Apply changes commits the settings.
- **Text style**: choose Top bar caption, Bottom bar caption, Selected text clip, or Whole-video title. Enter Sinhala/English/multiline text, insert or paste emoji, select font family, size (8–200 output pixels), color, bold/italic, position and optional text-background strip. Caption targets automatically use their corresponding bar. Selected timed text can be positioned at video top/center/bottom or inside either bar.
- **Apply changes**, then **Preview full design** to explicitly render the composite. Styling edits never start rendering automatically. This enables All tracks so the preview includes frames/captions. Source monitoring still shows the untouched original.

The inspector separates Clip & text from Frame design, with Bars/Text style subsections, refreshed dark/light colors and clear accent actions. Styles use the same Qt text painter and frame geometry for preview/export; preview font sizes scale with resolution. Emoji rendering depends on installed fonts/Qt; **Segoe UI Emoji** is available on many Windows installations. Font-family names are saved, not font files, and missing fonts on another machine may fall back. No fonts are bundled by this change. Font/color animation and typewriter effects are not implemented yet.

Projects now save as **schema v5** with frame/typography settings; v1–v4 open with default no-frame styling. Range exports preserve the frame and styled text in All tracks mode; standalone clip exports preserve the frame/global-title style. Media-only selection previews remain isolated; use Preview full design for composition styling.

Clip editing tools now live in a fixed horizontal row immediately above the timeline: selected-clip label, playhead time, Split, previous/next, Duplicate, Delete, Mute/Unmute, Trim area, Text, Voice (source-audio separation), Undo/Redo and zoom. Click the intended clip first; unavailable tools are disabled. The row stays outside the movable/scrollable media/property panels. On narrow windows, the tool and area-control rows scroll horizontally rather than forcing controls off-screen. Previous/next reorder video clips; audio/text move one project frame per click. Text deletion targets the selected text, not the previous media clip.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\run.bat
```

1. Use **Import video** directly above the Video list, and **Import audio** directly above the Audio list. You can also drop files onto the timeline; dropped audio starts at the drop position and appears in its own green lane.
2. Select a clip, set start/end seconds, volume and optional fade, then Apply. **Mute selected clip** immediately toggles its sound without changing its stored volume. Muting applies to source monitoring, rendered preview and export and supports undo/redo.
   For music/voice recordings, use **Import audio** (MP3/WAV/AAC/M4A/FLAC/OGG/WMA). Select the audio row and set **Audio starts at** to its position in the project, then Apply. Trim start/end refer to the source recording, not the project position. Audio mixes with the video's original sound; reduce video volume or set it to zero to replace its sound. Multiple audio rows can overlap. Imported audio starts at zero by default. Audio ↑/↓ changes list order, not playback position.
3. Use the graphical timeline below the preview: click the ruler or a clip to seek. Grab the yellow playhead line (within 7 pixels) and drag it across any lane to scrub without moving clips. A source frame is shown even without rendering the project first; cross-clip seeks load the corresponding source and latest requested trim-relative position, paused. An existing rendered project preview seeks within that composition instead. Drag a clip away from the playhead to reorder video or move audio. Each audio clip has a separate lane. Zoom/scroll, Duplicate/Delete and Ctrl+Z/Ctrl+Y remain available. Seeking beyond all video shows black.
   Select a clip, place the playhead inside it and use **Split / Ctrl+B**. Splits snap to project frames and preserve audio timing. Remove fades before splitting, then apply fades to the resulting clips; this avoids silently adding a new fade at the cut.
4. Use **Add / edit text** for a multiline Sinhala/English title across the whole video (up to 2000 characters). **Remove text** clears it. Text appears in **Render preview** and export; the direct source monitor excludes overlays. This control edits the global title; use Add text for timed text clips.
5. **Source ▶** plays the selected original clip directly, within its trim bounds, without rendering the whole project. This source monitor excludes titles, mixed music and effects. **Render preview** shows the complete edit including these changes. Select 360p/480p/720p independently of export size. Edits invalidate the project preview; unchanged normalized video segments are reused from a disposable session cache (1 GiB maximum). Changing preview quality or source file size/modification time invalidates matching cache entries. **Clear cache** releases cached segments. Exports always use original media. This remains rendered project playback, not a real-time multitrack compositor.
6. Click the preview image to toggle play/pause. Save an editable `.dyeproj`; source files are referenced and must stay available.
7. Export to a **new** MP4 filename. Existing output files are preserved.

### Save split sections as separate videos

Import a long video, move the yellow playhead to each cut and use **Split / Ctrl+B**. Then use **Export selected clip** for one selected video row, or **Export all clips separately** for all video clips. Choose an existing output folder. Files are named `source_part_001.mp4`, `source_part_002.mp4`, etc. Each is a standalone H.264/AAC MP4 with that clip's trim, source audio/mute/volume/fades and global title. Added music tracks are not included by these standalone-clip actions; use the main Export video button for the complete mix. Existing part files are preserved; choose a different folder if filenames already exist. Cancellation stops further parts and retains successfully completed files, which are listed in the message. Originals remain unchanged.

### Select and export just the wanted area

Enable **Select area (drag)** above the timeline, then drag from the desired start to end (either direction works). A teal overlay highlights the selected interval. Drag its ruler handles to refine it, or type exact **In / Out** times. The playhead/preview follows the dragged edge. **Export range** saves just that area to a new MP4 without changing the original timeline or media; no preliminary Split is required. Repeat to extract other areas. **Clear range** removes the highlight. Disable Select area to return to clip dragging/playhead navigation. **Split at playhead** is a separate action that cuts a clip at the yellow line.

Unlike standalone clip exports, range export includes overlapping added music, rebased to the selected interval, and the global title. Ranges may cross video clip boundaries but must stay within the video timeline and cover at least one project frame. If a range edge cuts through a clip with an applied fade, remove that fade first; the app reports this instead of changing the fade timing silently. Selection is temporary UI state and is not stored in .dyeproj. The Properties panel scrolls to keep the controls reachable on smaller laptop screens.

Selecting or adjusting an area does **not** load source frames or render a preview. Finish adjusting the range/handles/In/Out times, then click **Load selected area** to confirm and prepare/play just that part. The first playback waits for this selected-area render; this is not zero-latency compositing. Playback stops at Out. After loading, click inside the selected interval or drag the yellow line through a clip lane to seek; clicks outside clamp to In/Out. Preview positions map back to original timeline times. Press Play at Out to replay from In. Changing/clearing the range invalidates its preview and returns to pending selection, waiting for another explicit load. Enable Select area again (or drag ruler handles) to adjust it. Ordinary clicks do not redefine it.

### Use sound from another video

Click **Import audio / music** and choose an MP4, MOV, MKV, AVI or WebM file from the default audio-or-video filter. Only its soundtrack is added to an independent audio lane; its pictures are not added and existing video clips are not muted or changed. Select the audio row to trim, split, move, change volume/mute, or export WAV using the existing audio tools. Main MP4 export includes this sound with the edit. A video without an audio stream is rejected. Keep the source video available: the project references it rather than creating a separate audio file on import. Use Export selected audio (WAV) when a standalone file is needed. This imports the whole soundtrack, not isolated vocals/music.

### Separate and edit original audio

Select a video row and click **Separate source audio**. This adds a separate audio clip with matching source trim, timeline start, volume/fade and mute state, then mutes the video's own sound to prevent doubling. No source file is rewritten. Select that Audio row to split with Ctrl+B, trim, move, mute or change volume, independently of the video. Undo/redo restores these edits. A source without audio is rejected; an exact duplicate separation at the same position is rejected. This separates the full source soundtrack, not speech from music. Use main **Export video** or **Export range** to include the edited audio tracks; standalone clip export continues to exclude separate tracks.

### Timed text tracks

The top toolbar's **Add text** button opens timed text creation directly at the playhead. After adding, Properties and timeline scroll to the text controls/clip. Set its start/end and use **Edit text / apply timing**. To see overlays when working from a media-only selection, enable **All tracks** and explicitly use **Render preview**. Adding text itself does not start rendering.

In Properties → **Timed text clips**, click **Add timed text**. Text initially lasts three seconds from the playhead. Select its list/timeline row, change **Text starts at / Text ends at**, and use **Edit text / apply timing**. The timeline shows purple TEXT clips; drag them to move while preserving duration. **Delete selected text** removes one. Text displays only inside its interval in rendered preview/main export/range export. Overlapping titles draw in list order at the same lower-screen position. Font/color/position controls are available in Frames & text. Text animation is not implemented. The older **Add / edit text** control still changes the single whole-video title.

Current projects save as **schema v5**, including timed text and typography; v1–v4 migrate on opening. Older versions may reject newer schemas. Timed text extending past the final video extends output with black video. Selection of a text row clears video/audio selection to prevent accidentally editing a previous media clip.

### Independent video/audio area editing (current default)

Click the intended Video or Audio clip first, enable **Select area (drag)** and drag inside that clip's lane. The highlight covers only that target lane. Audio and video do not automatically share a selection. The target label (Video / Audio N) shows what will be edited; In/Out are bounded to that clip. Selecting a different media clip clears the old area. **Load selected area** still waits for explicit confirmation and previews only that clip's area (audio preview uses a black canvas).

**Keep this piece** trims only the targeted clip to the area, preserving its source reference/volume/mute and supporting undo. Other video/audio clips are not trimmed or moved. Audio keeps the selected part's original timeline position; move it by dragging its block or editing Audio starts at. Video clips remain sequential, so shortening one shifts later video placement without moving independent audio. Remove fades before partial area trims.

**Export selected audio (WAV)** exports the selected Audio row, or its active area, as a separate 48 kHz stereo PCM WAV. With an Audio target, **Export range** also opens a WAV dialog. Existing files/source media are preserved. Video-target area export makes a standalone MP4 with its source sound/edits, excluding separate audio/text tracks. For the prior complete project-mix range behavior, explicitly enable **All tracks**, then select a range on the ruler: it includes all overlapping audio/text/title and can span video clips. Main Export video still exports the full mix.

**Import opens an existing file.** It cannot save a new video by typing a new name. **Save project** stores editing decisions; **Export video (MP4)** creates the playable/shareable video. The saved project path appears in the status bar. Current projects use schema v5; legacy projects migrate, with absent mute flags defaulting to false. Selecting English translates app-owned controls, hints and messages; filenames and authored Sinhala text are preserved. Sinhala mode still retains English technical terms and some system dialogs.

Project duration covers all video and audio. If music runs past the final video, the remainder is black. Trim the music to the video duration to avoid this. Audio-only projects export an MP4 with a black background (and optional title).

720p/1080p landscape and 720×1280 portrait; 24/30/60 FPS; H.264/AAC; software encoding. Preview and export use the same composition implementation at different resolutions. No application watermark. Fades are to/from black, not overlapping crossfades.

## Implemented

Sequential video clips; overlapping imported audio with timeline start/trim/volume/fade; audio-only MP4; reorder; duplicate/delete; undo/redo; global Unicode title; rendered preview; export progress/cancel; atomic versioned project saves with relative media paths and v1 migration; two-minute recovery snapshots; partial Sinhala/English UI; dark/light themes. Automated render and UI logic tests have run; audible playback and full interactive visual QA remain to be checked.

## Still required before v1

True multitrack video compositing and interactive playback, subtitles, transforms and filters, transitions, persistent proxy management, missing-media relinking, project ZIP packaging, recent projects, complete translations, layout persistence, settings migration, and further disk-space estimation. FFprobe is used if installed; the current development fallback reads FFmpeg metadata. An offline distribution must bundle a verified FFprobe build.

There is no installer yet. Windows 10/11 clean-machine compatibility, performance on the owner's laptop, audible playback, Sinhala font appearance and preview/export parity need actual testing. The currently downloaded FFmpeg binary and Qt packages require redistribution/license review and notices before packaging. Do not distribute this development folder as an installer.

## Tests

Latest executed validation (2026-12-08): **60 tests passed in 159.364 seconds** through scripts/release_check.py, and dependency check passed. This covers the current image/animation, soundtrack import, enlarged-preview, editing, render and recovery regressions. See PROJECT_HANDOVER.md for evidence and limits. Clean Windows 10/11 and installer validation remain pending.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

See `docs/STATUS.md` for actual validation results. Unit tests do not establish playback, export or installer compatibility.
