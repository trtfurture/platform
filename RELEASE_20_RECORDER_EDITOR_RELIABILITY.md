# Release 20 — Recorder & Editor Reliability

- Fixed recording-to-editor metadata handoff using elapsed recording time and captured screen dimensions.
- Added WebM duration fallback for browser metadata that reports `Infinity`.
- Added freeform pointer crop.
- Compact Creator Studio spacing and removed the verbose editor note block.
- Native MP4 recording remains preferred when supported; WebM fallback remains supported for local MP4 conversion.

No database or user media is included.
