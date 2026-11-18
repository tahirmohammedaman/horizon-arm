# The drawings were already in the model

**The hook.** The CAD film ("anatomy", still a preview) needed manufacturing
drawings: the sheets an engineer would send to a workshop, with front, top and
side views, dashed hidden edges, dimensions and a title block. Nobody drew them.
The CAD already knows every edge of every part, so the film asks it to project
them, and the drawing that plots itself on screen is the part's real geometry.
On the king's sheet the crown's notches show in the top view, and the edges hidden
behind the body show dashed, because they are really there.

![The crowned king's drawing sheet, as the film plots it](../images/anatomy-king-sheet.jpg)

## How it works

- `video/export_scene.py`, `drawings()`: for each body named in the storyboard's
  `DRAWINGS`, build123d's `project_to_viewport()` (OpenCascade's hidden-line
  removal, `HLRBRep_Algo`) runs four times: top, front, right side, isometric. It
  returns visible and hidden edges in the view plane; each is sampled into a 2D
  polyline and written to `scene.json`. A test projection of link 1's shell took
  a few milliseconds.
- The title block is measured from the same body: its bounding box, PETG mass
  (`budget.printed_mass`, the same estimate the budget script prints), the smallest
  print bed it fits (`export.bed_footprint`), and its face and edge counts.
- `video/titles_cad.py`, `style_sheet`: an A3 detail drawing. The views sit in
  third-angle order (top above front, right side to the right) at the largest
  standard scale that fits (the king comes out 2:1, link 1's shell 1:2). A pen
  traces the visible lines in order, the hidden ones follow dashed, then the overall
  dimensions land.
- Chain centre lines are drawn only where a view really is symmetric: the export
  mirrors each view's line points about its centre and checks that 97% of them land
  on (or next to) another point. A part whose top view is symmetric both ways and as
  wide as it is deep is treated as turned, and its width gets a Ø.

The same edges also make the film's opening: every part's B-rep edges become thin
glowing tubes in Blender, and a rising "build plane" cuts the solid parts off above
a height, so the machine looks printed out of its own wireframe.

![The opening: the quoted lines of config.py over the glowing B-rep wireframe](../images/anatomy-code.jpg)

## The bug: 399 edges

The first export reported **399** B-rep edges for the whole scene. It
de-duplicated edges (two faces share each one) by Python's `hash()` of the
OpenCascade edge handle, and that collapsed most of them. Switching to
build123d's own `Shape.edges()`, which de-duplicates with OpenCascade's shape
map, gives **5,495**. Link 1's upper shell alone has 66 edges; the pod chassis 230.
The low number was caught because the HUD counts the edges on screen as the
machine "regenerates", and 399 was obviously too few for a machine with a
lettered logo. Why `hash()` collided so often was not chased further.

Evidence: `edge_lines()` in `video/export_scene.py`; the count is the
`{edges}` fact in `video/build/anatomy/scene/scene.json` after
`uv run video/make.py --film anatomy export`.
