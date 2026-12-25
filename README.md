# Rastrokizer

Move a Photoshop group's outside stroke onto its own pixel layer, faithfully, in one history step.

<p align="center"><img src="Comparison.png" alt="Three stacked renders of the words 'billion-dollar company btw' in white with a red outline. Top, the live group stroke. Middle, the broken Create Layers result, with the stroke thickened and clipped at the corners. Bottom, the Rastrokizer result, which matches the live one." width="460"></p>

## Why

*Layer > Layer Style > Create Layers* is meant to turn a layer's live effects into ordinary layers, but on a **group** it gets the outside stroke wrong — and has since at least Photoshop 23.4.1 (2022), still unfixed in Photoshop 2026 (27.9.1). It rebuilds the stroke from the group's finished composite and clips it to the original bounds, so an 8 px stroke comes out about 8 px along straight edges but roughly 16 px into the corners: doubled and squared (the middle panel above). *Merge Group*, *Rasterize Layer Style*, and *Create Layers* on a plain layer are all exact, so Rastrokizer builds the stroke layer from those instead (the bottom panel).

## Install

Download *Rastrokizer.jsx* from the [latest release](https://github.com/VulpesNexus/rastrokizer/releases/latest). There is nothing to install. It was tested in Photoshop 2026 (27.11.2) and 2027 (28.0.1) on Windows.

## Use

Select the group, then *File > Scripts > Browse…* and pick *Rastrokizer.jsx*. The group's stroke moves to a new layer directly below it, named after the group — `Border's Outer Stroke` for a group named `Border` — and carrying the stroke's own blend mode. Everything else about the group is left exactly as it was: blend mode, opacity, fill, knockout, Blend If, and the rest all survive, because only the stroke is removed and nothing is reset. It is one history step, so *Undo* reverts everything. (The script overwrites whatever you last copied with *Copy Layer Style*.)

<p align="center"><img src="Layering%20Demo.png" alt="A Photoshop Layers panel with three groups: a Live group holding a live stroke effect, a Vanilla group with a separate Outer Stroke layer below it, and a Rastrokizer group with its own Outer Stroke layer directly below it."></p>

## What it handles

Measured against Photoshop's live render (premultiplied, 256 px fixtures, 640 px for the 250 px stroke, version 1.0.1 in Photoshop 27.11.2 and 28.0.1); "exact" means that no pixel differs by more than 1/255.

- **Exact:** Pass Through or Normal groups at 100 % opacity and fill over opaque content, or at 0 % fill without knockout; all 27 stroke blend modes; stroke sizes 0.5–250 px; RGB, Grayscale, CMYK, and Lab; 8, 16, and 32 bit; smart objects, rectangles, hard and concave silhouettes, and multiple children.
- **A one-pixel edge band** — at most 68/255 in the tests, right where the content meets the stroke — for the other group modes, group opacity or fill at 75 % or below (except 0 % fill in a Pass Through or Normal group), a stroke below 100 % opacity, and knockout. See [the known limitations](docs/LIMITATIONS.md) for where it comes from. Some modes, Screen and Lighten among them, showed no band with the black test content, and a Dissolve group differs by scattered pixels of noise instead.
- **A faint tint of the stroke color** over the content of Pass Through or Normal groups between 75 % and 100 % opacity or fill: at most 3/255 at 99 % and 35/255 at 80 % in the tests.
- **Not detected:** a group whose *Blend If* hides it over part of the backdrop (the *Underlying Layer* sliders), or whose *Transparency Shapes Layer* is switched off. It keeps these settings but looks different after the conversion; see [the known limitations](docs/LIMITATIONS.md).
- **Refused, with the reason in a dialog:** Inside and Center strokes, gradient and pattern strokes, live text, a style with any other effect, and masked or clipped groups. For an Inside stroke, *Create Layers* is exact on the group itself; for gradient and pattern strokes, try the [Action recipe](docs/AS_AN_ACTION.md).

## Verifying

*verify/verify.jsx* builds each case twice, exports the live render and the converted render, and *verify/grade.py* compares them and checks the group's structure. Run it with *verify/run.ps1* from a PowerShell prompt while one version of Photoshop is open with no documents you care about; it only ever touches documents it creates. It needs Python with NumPy and Pillow on the *PATH*. *verify/run.ps1 -Batch a* covers the group modes, opacity, fill, and knockout, *-Batch b* the content types and the stroke's modes, opacity, and sizes, *-Batch c* the color modes, the depths, and a 250 px stroke, *-Batch after* further editing of a converted document, such as a change of color mode or a new stroke, and *-Batch refuse* (the default) the refusals. The run exits with code 1 if a case fails or the report is incomplete. *verify/test_grade.py* tests the grader itself and does not need Photoshop.

## Documentation

- [Known limitations](docs/LIMITATIONS.md) — every divergence and refusal, where each one comes from, and what to do instead, with the pixel math.
- [How it works](docs/HOW_IT_WORKS.md) — the construction step by step, and why removing the stroke is non-destructive.
- [Recording it as an Action](docs/AS_AN_ACTION.md) — the same construction as a Photoshop Action, which should also handle gradient and pattern strokes.

## License

**GNU General Public License, version 3 or later** (`GPL-3.0-or-later`). The full text is in [LICENSE](LICENSE), and every source file carries an SPDX header.

Rastrokizer is ExtendScript, so it links nothing and vendors no Adobe code; the plain GPL covers it without the SDK exception a compiled plugin needs. It comes with **no warranty**, and the [verification harness](#verifying) and the [known limitations](docs/LIMITATIONS.md) are what is offered instead of a promise.

Copyright © 2026 Vixen420.
