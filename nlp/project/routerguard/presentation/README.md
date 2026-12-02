# RouterGuard — Excalidraw professor presentation

Open `RouterGuard_Professor.excalidraw` at https://excalidraw.com using menu → Open.
Frames are numbered 00–20, left-to-right then top-to-bottom.
The entire board and each file in `slides/` are natively editable.
Use `RouterGuard_Professor.pdf` for an offline presentation fallback.

Start with `Presenter_Notes.md`: it has a 7-minute route, a longer route,
frame-by-frame explanations, viva answers, caveats and source locations.
`facts.json` preserves the selected raw metric records; `manifest.json` indexes frames.
`previews/` contains vector SVG/PDF copies rendered from the same geometry.

This deck includes the sign, proportional and layer-budget full runs.
It does not use smoke figures as scientific results or claim that pruning preserved quality.
It does not modify experiment code or overwrite existing reports/submission files.

Rebuild from the repository root:
`python3 tools/build_excalidraw_presentation.py`
(Pillow required; rsvg-convert and pdfunite optional for PDF output.)
