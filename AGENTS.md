# DYEDitFlow working instructions

Owner's original brief: `C:\Users\Dhanuka_Dhnanjaya\Downloads\AGENTS.md`.
Read that brief before substantial work; it contains full product requirements.

The owner's chat request on 2026-11-11 was interpreted as authorization to start implementation. Development has begun. No v1.0, installer, or compatibility claim is authorized without actual test evidence.

Communicate in beginner-friendly Sinhala with English technical names. Work autonomously within the user's requested scope. Preserve original media, use argument arrays for subprocesses, and never overwrite output files silently. Keep source/media/cache out of version control.

Current implementation is an initial sequential video editor prototype. Shared FFmpeg-rendered preview/export, PySide6 GUI, versioned JSON projects. Read README.md and docs/STATUS.md for actual scope and validation. Full multitrack feasibility remains unproven. Do not present rendered-preview playback as real-time multitrack editing.

Development commands:

```powershell
.\.venv\Scripts\python.exe -m dyeditflow
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Do not distribute or build an installer before dependency licensing and clean-machine checks are completed. No private GitHub repository, credentials or push authorization have been established.
