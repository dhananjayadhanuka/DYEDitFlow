# Dependency inventory and remaining distribution work

Observed 2026-11-15. This records evidence and open tasks, not completed legal/distribution clearance.

| Component | Installed version | Observed licensing |
|---|---|---|
| PySide6, Essentials, Addons, shiboken6 | 6.10.1 | Wheel metadata: LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only. Exact distributed modules/third-party runtime components still need a bundle-specific audit. |
| imageio-ffmpeg Python wrapper | 0.6.0 | Wheel metadata: BSD-2-Clause. This does **not** describe the included FFmpeg binary's license. |
| FFmpeg executable | 7.1 essentials (Gyan build) | Executable -L reports GPL version 3 or later; build configuration enables gpl and version3. |
| Fonts | System fonts referenced by name | No font files are copied/bundled by this project. Appearance can vary on another machine. |

FFmpeg binary SHA-256: `2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3`.

The actual version/build/license output and package metadata are captured by `scripts/release_check.py` into a local JSON report. No dependencies were installed or changed in this audit.

## Primary sources checked

- [FFmpeg licensing and legal checklist](https://www.ffmpeg.org/legal.html): explains optional GPL components and matching distributed binaries to source.
- [FFmpeg source license](https://github.com/FFmpeg/FFmpeg/blob/master/LICENSE.md): license depends on enabled components/external libraries.
- [Qt for Python 6.10 licensing](https://doc.qt.io/qtforpython-6.10/index.html): LGPLv3/GPLv3/commercial alternatives.
- [Qt LGPL/GPL obligations](https://www.qt.io/development/open-source-lgpl-obligations): notices, corresponding source and modification/relink considerations.
- [Qt for Python third-party licenses](https://doc.qt.io/qtforpython-6/licenses.html): additional code can have separate licenses.

## Required before distribution

- Audit the **actual proposed bundle**, including PySide/Qt Multimedia and its FFmpeg DLLs, plugins, Python runtime and all transitive shared libraries. Installed wheel metadata alone is insufficient.
- Collect exact license/copyright/third-party notices and provide the applicable license texts with the product.
- Establish and prepare compliant corresponding-source delivery for the **exact** FFmpeg build and other applicable components, including relevant dependency sources/build information. A generic latest-source link is not proof that sources match the shipped binary.
- Verify the chosen packaging approach satisfies applicable Qt replacement/relink and reverse-engineering-for-debugging permissions; prefer inspectable one-directory DLLs rather than assuming a sealed executable is compliant.
- Audit the chosen FFprobe build together with FFmpeg; it is not currently bundled.
- Keep Microsoft/system font files out of the release unless redistribution rights are separately established. No paid license/certificate purchase or public repository change has been made.

No conclusion is made here that every component forces the application itself under a particular license. That depends on the components, usage and distribution arrangement. This unfinished checklist is a release gate, not a claim that the binary is forbidden to use locally.
