horizon-arm launch film: render pack
====================================

Everything needed to render the final film with Blender alone: the exported
CAD scene and motion, the finished titles, and the Blender scripts. Made by
`uv run video/make.py pack` in the horizon-arm repo; re-make it after any
design or storyboard change.

1. Install Blender 5.x (made with 5.3): https://www.blender.org/download/
2. The soundtrack is video/music/horizon-arm-score.wav (a generated score with
   the sound effects). To use your own track instead, delete that file and put
   yours in video/music/ (mp3, wav, flac, ogg, m4a).
3. Run:
     Windows:  double-click render.bat
     Linux:    ./render.sh
   Frames go to video/build/frames/final/, then horizon-arm.mp4 appears here.

Stopping and re-running resumes where it left off, then re-cuts the film. To
change only the music, swap the file in video/music/ and run it again (the
frames are kept, so only the cut is redone).

GPU: EEVEE renders on the graphics card Blender runs on.
  Windows: Settings > System > Display > Graphics: add blender.exe and set it to
  "High performance" (or choose the NVIDIA GPU in the NVIDIA Control Panel).
  Linux: render.sh selects the NVIDIA GPU itself when nvidia-smi is present.

To look around the scene, open video/build/horizon-arm.blend (written when the
render starts). Camera cuts are timeline markers; one camera per shot.
