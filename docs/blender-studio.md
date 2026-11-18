# The Blender studio: a beginner's guide

The studio is a Blender file for looking around the horizon-arm design: every
part, the chess set, a short demo move, saved camera views and an exploded view.
It is built from the CAD in `cad/`, so it always shows the current design.

- **File:** `video/build/studio/horizon-arm-studio.blend`
- **Ready-made renders:** `video/build/studio/renders/`
- **Rebuild it** (after a CAD change, or to get a clean copy back):
  `uv run video/make.py studio` (about a minute)

> **Rebuilding overwrites the file.** To keep your own experiments, use
> **File > Save As** and save a copy somewhere else first, e.g. `~/blender/my-arm.blend`.

To open it: start Blender, then **File > Open** (Ctrl+O) and pick the file. Or from
a terminal: `blender video/build/studio/horizon-arm-studio.blend`.

---

## 0. Getting the file on a new machine (e.g. the Windows G14)

The `.blend` is **not in git**: everything in `video/build/` is generated, so each
machine builds its own copy from the CAD. You need git, `uv` and Blender 5.x
(on the G14: `uv` from winget, Blender 5.3 in `C:\Program Files\Blender Foundation\`,
where `make.py` finds it by itself).

**1. Get the code** (Git Bash or PowerShell, in the folder that holds the repo):

```sh
git clone git@github.com:tahirmohammedaman/horizon-arm.git   # first time only
cd horizon-arm
git fetch
git switch blender-studio        # the branch with the studio (or main, once merged)
git pull                         # later, to get new changes
```

**2. Set up Python** (first time, and after the dependencies change):

```sh
uv sync
```

**3. Export the CAD and build the file** (about a minute):

```sh
uv run video/make.py studio
```

This runs two steps, which you can also run on their own:

| Step | Command | Makes |
|---|---|---|
| Export | `uv run video/studio_export.py` | `video/build/studio/meshes.npz` + `studio.json`: every part as a mesh, the pieces, the demo motion |
| Build + render | Blender runs `video/blender/studio.py -- --render` (make.py finds Blender for you) | `horizon-arm-studio.blend`, and the pictures in `renders/` |

If it says Blender was not found, tell it where Blender is. In PowerShell:
`$env:BLENDER = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"`,
then run the command again. In Git Bash: `BLENDER="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" uv run video/make.py studio`.

**4. Open it in Blender**, any of these:

- In File Explorer, go to `horizon-arm\video\build\studio\` and double-click
  `horizon-arm-studio.blend`.
- Start Blender, **File > Open** (Ctrl+O), and browse to that file.
- PowerShell:
  `& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" video\build\studio\horizon-arm-studio.blend`

**After changing the CAD** (anything in `cad/`): close the file in Blender (Save As
first if you made changes you want), run step 3 again, and reopen it. Blender also
has **File > Revert** to reload the file from disk.

---

## 1. The screen at a glance

When the file opens you are in the **Layout** tab. The screen has five areas:

| Where | Name | What it is for |
|---|---|---|
| Very top | **Top bar** | Menus (File, Edit, Render, Window, Help) and the **workspace tabs** (Layout, Modeling, ..., Scripting) |
| Middle, big | **3D Viewport** | The model. Its own menus (View, Select, Add, Object) sit in its **header**, the strip along its top edge |
| Top right | **Outliner** | A list of everything in the file, in folders (collections) |
| Bottom right | **Properties editor** | Settings of the selected thing. The column of small icons on its left edge switches between tabs |
| Bottom | **Timeline** | The animation: play buttons, the current frame, Start and End |

The 3D Viewport's header, from left to right: the editor-type menu, **Object Mode**,
**View**, **Select**, **Add**, **Object**, then (right side) **Global**, the snapping
and proportional-edit buttons, and at the far right the icons this guide calls:

- **Selectability & Visibility**: an eye with an arrow, with a small ▾ next to it
- **Show Gizmo**: an arrow-pointer icon, with a ▾
- **Show Overlays**: two overlapping circles, with a ▾
- **Toggle X-Ray**: a small square with a see-through look
- **Viewport Shading**: four round buttons (Wireframe, Solid, Material Preview,
  Rendered), with a ▾ after them

> **Shortcuts only work over the area the mouse is in.** Keep the mouse over the
> 3D Viewport when pressing a key meant for it.

---

## 2. What are all those lines?

The thin black lines in the viewport are not part of the robot. Blender draws them
for things that have no surface of their own:

| What you see | What it is |
|---|---|
| **Pyramids** (a rectangle with lines meeting at a point), with a **triangle** on one edge | **Cameras**, the nine saved views. The pyramid shows what the camera sees; the triangle marks the camera's top. The **filled black triangle** belongs to the active camera ("1 Hero"), the one F12 renders through |
| **Large rectangles** with a line sticking out, and a **dashed circle** on a long line | **Area lights** of the studio (window, bounce, top). The rectangle is the light's size, the line its direction. The vertical line down to the floor shows how high it hangs |
| A **cone** of lines from the round lamp above the board down to the board | The **ring light**, a spot light at the arm's overhead camera |
| Small **crosses** (three short axis lines) | **Empties**: invisible handles. Each assembly hangs from one ("2 Shoulder pod (group)", ...); the arm moves by moving these |
| A small **circle / sphere** of lines behind the spine | **CONTROLS**, the object that holds the explode slider |
| The **orange outline** | The **selected** object. In the screenshot it is the "daylight sweep", the curved white floor-and-wall the studio stands on |
| **Red and green lines** on the floor, and the faint grid | The **X axis** (red) and **Y axis** (green) and the floor grid. The origin is the shoulder axis |

None of these lines appear in a render (F12). They only help in the viewport.

### Hiding them

Pick whichever fits:

1. **Everything at once:** click **Show Overlays** (the two overlapping circles,
   3D Viewport header, right side), or press **Shift+Alt+Z**. The viewport now
   shows only the model. Click it again to bring the lines back. This also hides
   the grid, the axes and the selection outline.

2. **Only the cameras, lights and empties, keep the grid:** click the small **▾**
   next to Show Overlays. Under **Objects**, untick **Extras**. (Extras are
   exactly the camera, light and empty drawings.) Untick **Floor** and **Axes X/Y**
   under **Guides** to drop the grid lines as well.

3. **Pick by kind:** click the **▾** next to **Selectability & Visibility** (the
   eye with an arrow). It lists object types (Mesh, Curve, ..., Light, Camera,
   Empty...). Click the **eye** of **Camera**, **Light** and **Empty** to hide them
   in the viewport. Hidden this way they also can't be clicked by accident.
   (Hidden lights stop lighting the **Rendered** viewport mode, so turn Light back
   on if you switch to that mode.)

4. **Hide whole folders:** in the Outliner, click the **eye** next to **Cameras** or
   **Studio (floor & lights)**. Note that hiding "Studio" also hides the floor.

5. **Just stop something being orange:** click on empty space in the viewport, or
   press **Alt+A** (Select > None) to deselect everything.

> The cameras draw large in this copy of the file. The next rebuild
> (`uv run video/make.py studio`) draws them about ten times smaller.

---

## 3. Moving around the 3D view

### With a mouse

| Do this | To |
|---|---|
| **Middle mouse button** (press the wheel) and drag | Orbit around the model |
| **Shift** + middle-drag | Pan (slide sideways) |
| **Scroll wheel** | Zoom |
| **Ctrl** + middle-drag | Zoom smoothly |

### Without a middle button (laptop touchpad)

- **Use the navigation buttons** at the top right of the 3D Viewport:
  - the **coloured axis ball** (X red, Y green, Z blue): drag it to orbit; click a
    coloured circle to look straight along that axis
  - the **magnifying glass**: drag to zoom
  - the **hand**: drag to pan
  - the **camera icon**: look through the active camera (and back)
  - the **grid icon**: switch perspective / orthographic
- **Or turn on emulation:** **Edit > Preferences**, the **Input** section on the
  left, then tick **Emulate 3 Button Mouse** (now **Alt + left-drag** orbits,
  **Shift+Alt + left-drag** pans) and **Emulate Numpad** (now the number keys
  along the top of the keyboard act as the numpad keys this guide mentions).
  Preferences save themselves (or use the ☰ menu at the bottom left of the
  Preferences window > Save Preferences).
- A two-finger swipe on a touchpad orbits; Shift + two-finger swipe pans;
  Ctrl + two-finger swipe (or a pinch) zooms.

### Jumping to a view

Every one of these is also in the 3D Viewport's **View** menu, so you never need
the key:

| Key | Menu entry | Does |
|---|---|---|
| **Home** | View > Frame All | Fit everything in the view |
| **Numpad .** | View > Frame Selected | Zoom to the selected part |
| **Numpad 1 / 3 / 7** | View > Viewpoint > Front / Right / Top | Straight-on views (Ctrl for Back / Left / Bottom) |
| **Numpad 5** | View > Perspective/Orthographic | Toggle perspective |
| **Numpad 0** | View > Cameras > Active Camera | Look through the active camera |
| **` (backtick, left of 1)** | (a pie menu of all the views) | Handy without a numpad |
| **Numpad /** | View > Local View > Toggle Local View | Show **only** the selected parts; press again to come back |

Note: "Front" in Blender looks along +Y, which here is from **behind the spine**.
The human's side is **Back** (Ctrl+Numpad 1), or use the camera "2 Front".

---

## 4. The parts: the Outliner

The **Outliner** (top right) lists the file in folders, one per assembly:

| Folder | What is in it |
|---|---|
| **1 Spine & base** | The aluminium extrusion, Z rail, lead screw, plinth, dock, cable chain |
| **2 Shoulder pod** | The Z carriage, both joint motors, the coaxial drive, the pod shell |
| **3 Upper arm (link 1)** | The upper arm, shoulder hub, joint-1 pulley, elbow belt |
| **4 Forearm (link 2)** | The forearm, the elbow pulley boss, the fiducial marker |
| **5 Magnet nose** | The floating electromagnet nose and its centring skirt |
| **6 Camera & ring light** | The overhead camera and ring light on their boom |
| **7 Board** | The deck plate and the four printed board quadrants |
| **8 Storage** | The capture fans, the side rails, the horizon light bar, the move paddle |
| **9 Chess pieces** | The crowned set in the starting position (plus the spare queen) |
| **Cameras** | The nine saved views |
| **Studio (floor & lights)** | The curved floor and the lights |

Click the **›** arrow in front of a folder to open it and see every part by name.

**The icons on the right of each row:**

- **Eye**: show / hide in the viewport. **Ctrl + click** an eye to show **only**
  that folder; Ctrl + click again to show all.
- **Camera** (sometimes hidden): include in renders or not. If you don't see it,
  click the **filter funnel** at the top of the Outliner and turn on the camera icon
  under **Restriction Toggles**.

**Selecting:** click a part's name in the Outliner, or click the part in the
viewport. Shift + click adds to the selection. The selected part gets an orange
outline. Then:

- **H** (Object > Show/Hide > Hide Selected): hide it
- **Alt+H** (Object > Show/Hide > Show Hidden Objects): show everything again
- **Numpad .** (View > Frame Selected): zoom to it
- **Numpad /** (View > Local View): look at it on its own

**Seeing inside:** press **Alt+Z**, or click **Toggle X-Ray** (the button just left of
the four shading buttons). The housings turn see-through so you can see the motors,
pulleys and belts. Press again to turn it off. X-ray works best in **Solid** shading
(the second of the four round buttons).

**The four shading modes** (the round buttons at the right of the viewport header,
or **Z** for a pie menu):

| Button | Mode | Use it to |
|---|---|---|
| 1st | Wireframe | See every edge |
| 2nd | Solid | Fast, plain grey; best with X-ray |
| 3rd | Material Preview | The colours and materials (the file opens in this one) |
| 4th | Rendered | A live render with the studio lights; slower |

---

## 5. The saved camera views

Open the **Cameras** folder in the Outliner:

| Camera | Shows |
|---|---|
| 1 Hero | The whole machine from the front right, three-quarter view |
| 2 Front (human's seat) | What the human player sees |
| 3 Side | Side elevation: spine, pod, arm reach, board |
| 4 Top (plan) | Straight down, flat (orthographic) |
| 5 Shoulder pod (follows) | Close on the pod; rides up and down with it |
| 6 Nose (follows) | Close on the magnet nose; rides with the arm during the demo |
| 7 Elbow and belts | The elbow and the top of the links |
| 8 Robot's eye | From the overhead camera, looking down at the board |
| 9 From behind | Behind the spine |

**To look through one:**

1. Click the small **green camera icon** to the right of its name in the Outliner.
   That makes it the **active camera** (its icon gets a highlight). Or select the
   camera and use **View > Cameras > Set Active Object as Camera** (Ctrl+Numpad 0).
2. Press **Numpad 0**, or **View > Cameras > Active Camera**, or click the **camera
   icon** among the navigation buttons at the top right of the viewport.
3. To leave the camera view, just orbit (or press Numpad 0 again).

> If you orbit while in a camera view, you leave the camera; the camera itself does
> not move. To **move a camera to your current view**, use
> **View > Align View > Align Active Camera to View** (Ctrl+Alt+Numpad 0).

The active camera is the one **F12** renders through.

---

## 6. The demo move: the timeline

The **Timeline** is the strip at the bottom of the screen.

- **Play / pause:** press **Space** (mouse over the viewport or timeline), or click
  the **▶** button in the middle of the timeline header.
- **Back to the start:** the **⏮** button (or Shift+Left arrow).
- **Scrub:** click and drag in the timeline's ruler of frame numbers.
- **The current frame** is the number in the box (364 when the file opens: the
  knight in the air). **Start 1** and **End 502** set the range; at 30 frames a
  second the demo lasts about 17 seconds.

What happens: the arm lifts off its dock, swings over **e2**, comes down on the
pawn, switches the magnet on (the nose glows), lifts it, carries it to **e4**, sets
it down; then the same for the knight from **g1** to **f3**; then it docks again.
The small **markers** in the timeline ("pick up e2", "set down e4", ...) mark each
moment; if they are hard to see, drag the top edge of the timeline up to make it
taller, and use **View > Frame All** (Home) over the timeline to fit the whole demo.

The motion is calculated with the same inverse kinematics as the CAD scripts
(`cad/kinematics.py`, `cad/animate.py`), so it is how the real arm would move.

---

## 7. The exploded view

1. In the **Outliner**, click **CONTROLS** (near the top of the list, outside the
   folders).
2. Move the mouse over the 3D Viewport and press **N** (or **View > Sidebar**). A
   panel opens on the right edge of the viewport, with tabs down its side.
3. Click the **Item** tab. Under **Properties** there is a slider called
   **explode**.
4. Drag it from **0** to **1**. The pod shell lifts off, the links come apart, and
   the covers and caps fly up. Type a number into it to set it exactly.

The same slider is also in the **Properties editor**: with CONTROLS selected, click
the **orange square** tab (Object properties) and open **Custom Properties** at the
bottom.

It works at any frame, even while the demo plays. Set it back to 0 to reassemble.
Press **N** again to close the sidebar.

---

## 8. Rendering pictures

- **F12** (**Render > Render Image** in the top bar): renders a picture through the
  active camera. It opens in a new window. To keep it: in that window,
  **Image > Save As** (Shift+Alt+S), choose a folder and name, **Save As Image**.
  Close the window when done.
- The renders are 1920 × 1080 with the bright studio of the "Reset" film. Size
  and quality: Properties editor, the **printer** tab (Output properties) >
  **Format** for the size, and the **camera-back** tab (Render properties) >
  **Sampling** for quality.
- **Ctrl+F12** (**Render > Render Animation**) renders all 502 frames of the demo
  as pictures. First set where they go: **printer** tab (Output properties) >
  **Output**, the folder path field. This takes a while; press **Esc** to stop.
- **A live render** in the viewport: the 4th shading button (Rendered), or **Z** >
  Rendered.

**Renders already made** (in `video/build/studio/renders/`, rebuilt with the file):
`1-hero.png`, `2-front.png`, `3-side.png`, `4-top.png`, `5-shoulder-pod.png`,
`6-nose.png`, `7-elbow-and-belts.png`, `8-robots-eye.png`, `9-from-behind.png`,
and `10-exploded.png`.

---

## 9. Measuring and looking up sizes

- Units are **millimetres**.
- Select a part and open the **sidebar** (**N**, or View > Sidebar) > **Item** tab:
  **Location**, **Rotation** and **Dimensions** (its size) of that part.
- The **Measure** tool: the **ruler** icon in the toolbar down the left edge of the
  viewport (if there is no toolbar, View > Toolbar, or press T). Click and drag
  from one point to another; hold **Ctrl** while dragging to snap to corners and
  edges. Drag from the middle of a ruler to add an angle. Press **Delete** with the
  mouse over a ruler to remove it. Switch back to the **Select** tool (top icon of
  the toolbar) when you are done.

The design's real numbers live in `cad/config.py`; changing anything in Blender does
not change the CAD.

---

## 10. The built-in guide

A short version of this guide is inside the file: click the **Scripting** tab at
the top of the window. The **Text Editor** in the middle of that screen shows
**START HERE**. Click **Layout** to come back.

---

## 11. If something goes wrong

| Problem | Fix |
|---|---|
| Lost in space, can't find the model | **Home** (View > Frame All) with the mouse over the viewport |
| Moved or deleted something by accident | **Ctrl+Z** (Edit > Undo); **Ctrl+Shift+Z** to redo |
| A part went missing | **Alt+H** (Object > Show/Hide > Show Hidden Objects), and check the eyes in the Outliner |
| Everything but one part vanished | You are in Local View: **Numpad /** again (View > Local View > Toggle Local View) |
| Pressed a key and the screen changed into something strange | Ctrl+Z, or check the mode dropdown at the top left of the viewport says **Object Mode** |
| The viewport is slow | Use **Solid** shading (2nd round button) instead of Material Preview or Rendered |
| Want the original file back | Close Blender without saving, or run `uv run video/make.py studio` |

**Save** your changes with **File > Save As** to a new file, so a rebuild never
overwrites them.
