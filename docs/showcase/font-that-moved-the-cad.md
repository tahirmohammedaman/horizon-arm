# The font that moved the CAD

**The hook.** The project moved from a Linux laptop to a Windows one. Nothing was
changed in the design, yet the word HORIZON cut into the parts came out a
different size. Not because anyone edited a dimension: the CAD library asked for
a font that Windows doesn't have, quietly took a different one, and carried on.

## What was going on

The labels on the board, link 1 and the spine are made with build123d's
`Text(...)`, asking for "Liberation Sans". On Fedora that font is installed. On
Windows it isn't, and `Text` does not fail: it falls back to another font
(Arial) without a warning. The outlines differ, so the geometry differs: at the
same 9 mm font size, HORIZON is **6.37 mm tall in Liberation Sans and 6.67 mm in
Arial**. In a printed part, that's a different engraving.

The fix: ship the font with the CAD. `LiberationSans-Regular.ttf` (2.1.5, SIL OFL)
is in `cad/fonts/` and is passed by file path, so every machine cuts the same
letters: `Text(..., font=C.LABEL_FONT, font_path=C.LABEL_FONT_PATH)`.

The same rule now covers the films: every typeface they use (Unbounded, Manrope,
JetBrains Mono, Playfair Display, Geist, Geist Mono, Instrument Serif) is bundled
in `video/fonts/` with its SIL OFL licence.

## Evidence

- Commit `c9d518e` ("Bundle the CAD label font so the labels match on every OS"),
  with the measured heights in its message.
- The gotcha is recorded in [`docs/setup.md`](../setup.md) ("build123d gotchas").
