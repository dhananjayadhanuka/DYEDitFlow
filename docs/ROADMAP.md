# Product direction retained from the owner's brief

The original external Downloads/AGENTS.md was missing on 2026-11-14. Its contents were previously supplied in chat; this document preserves the product direction, not a claim that these features are complete.

## Product

TND Edit (formerly DYEDitFlow): an offline, account-free, watermark-free Windows 10/11 x64 desktop video editor. Sinhala/English UI and titles/subtitles, dark/light themes. Versioned non-destructive .dyeproj projects. Windows installers eventually work without Python or development tools. No automatic update checks or paid purchases without authorization.

## Requirements still being pursued

- Multi-track video/image/audio/text timeline; synchronized compositing and sound; split, trim, move, duplicate, delete, zoom and undo/redo; waveforms and track management.
- Metadata inspection via FFprobe; broad codec-dependent video, image and audio import; drag/drop and multiselect.
- Crop, rotation, flip, scale/position, speed, basic color adjustments/blur/grayscale; fades, dissolve, slide and wipe transitions; editable titles and manual Sinhala/English subtitles.
- Fast source monitoring, 360p/480p/720p preview, proxy management for heavy footage, original sources for final export, preview/export semantics checked against each other. Qt playback alone does not prove a multitrack renderer.
- MP4 H.264/AAC, 720p/1080p, 24/30/60 FPS, landscape/Shorts/custom presets; progress, elapsed/estimated time, cancellation, errors and disk-space checks. Editing can be disabled during export.
- Atomic saves, autosave/crash recovery, backups, missing-media relink, portable ZIP packages, recent projects, user-controlled project/export paths, migration and layout persistence. Preserve source media and prevent ZIP path traversal.
- Offline setup executable, desktop shortcut, uninstall/manual updates and data preservation, dependency/font/codec redistribution compliance and clean Windows 10/11 tests before release claims.

## Hardware and engineering choices

Owner: i7-6500U (2 cores/4 threads), 8 GB RAM, HD Graphics 520 and Radeon R7 M340, SATA SSD. Aim for usable basic 720p and optimized 1080p, with modest preview/cache usage. Heavy effects/4K/1080p60 smooth playback is not promised. Installer size 300–500 MB is aspirational. Benchmark real target use cases before making performance claims.

Keep Python/PySide6 for UI and orchestration and FFmpeg for native media processing while measuring limitations. Native C++/Rust components are an option for demonstrated bottlenecks, not a reason to rewrite working behavior without evidence. Priority is a functional, reliable editor.

## Delivery practice

Owner authorized implementation and later tested commits/pushes to origin/main. Work autonomously; communicate concise Sinhala updates; do not repeatedly ask to continue each milestone. Never claim a gate passed solely because code exists. Source and docs belong in Git; personal media/projects/cache/environments/secrets do not.

AI captions, background removal, animation/music generation, cloud collaboration, mobile apps and professional 4K multicamera work remain outside initial v1.
