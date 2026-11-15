# TND Edit working instructions

Product renamed by the owner to TND Edit on 2026-11-15. Keep the existing GitHub remote, dyeditflow package, .dyeproj format and legacy recovery directory stable unless a migration is explicitly implemented and tested.

Owner's original brief was supplied in chat and previously stored at `C:\Users\Dhanuka_Dhnanjaya\Downloads\AGENTS.md`. That external file was missing on 2026-11-14. The supplied chat brief remains authoritative; see docs/ROADMAP.md for the retained product direction.

The owner's chat request on 2026-11-11 was interpreted as authorization to start implementation. Development has begun. No v1.0, installer, or compatibility claim is authorized without actual test evidence.

Communicate in beginner-friendly Sinhala with English technical names. Work autonomously within the user's requested scope. Preserve original media, use argument arrays for subprocesses, and never overwrite output files silently. Keep source/media/cache out of version control.

User preference (2026-11-14): the application UI starts in English every launch; the user can switch to Sinhala manually. This is separate from communicating with the owner in Sinhala.

Current implementation is an initial sequential video editor prototype. Shared FFmpeg-rendered preview/export, PySide6 GUI, versioned JSON projects. Read README.md and docs/STATUS.md for actual scope and validation. Full multitrack feasibility remains unproven. Do not present rendered-preview playback as real-time multitrack editing.

Development commands:

```powershell
.\.venv\Scripts\python.exe -m dyeditflow
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Do not distribute or build an installer before dependency licensing and clean-machine checks are completed.

The user authorized committing and pushing tested project changes on 2026-11-12 to `https://github.com/dhananjayadhanuka/DYEDitFlow.git` (origin/main). Verify the actual remote before pushing. Keep personal media, editable projects, generated samples/cache, environments and secrets out of commits. Never force-push or overwrite unrelated work. This standing authorization does not authorize messages to other people or public releases.
