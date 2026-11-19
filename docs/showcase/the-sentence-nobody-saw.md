# The sentence nobody saw

**The hook.** The CAD film opens with the source code typing itself, and the storyboard
ends that shot with a claim: *"Every dimension is a line of Python."* Three preview
editions went by, and the sentence never once appeared on screen. The keyboard sounds
were also running ahead of the letters, so the clicks came before the text they typed.
The next shot had its own problem. The machine "printed itself" so fast that most of it
appeared in about two seconds of an eight-bar build-up.

**What was going on.**

- *The claim.* The code title typed six lines of `cad/config.py` at 46 keys a second,
  starting 0.4 s in. The last key landed at 5.45 s, and the claim was set to rise
  0.2 s after the typing finished: 5.78 s into the film. But the shot, and the title
  with it, ended at 5.5 s. So the sentence was scheduled 0.28 s after its own exit,
  and was never drawn. Nothing failed: a title that starts after its end is just
  empty.
- *The clicks.* The score typed one key per character starting when the title
  started (0.2 s). The picture typed from the title's start plus 0.4 s. Every click
  was 0.4 s early, which is about 12 frames and easy to hear.
- *The build.* The build plane is a light channel, eased in and out (smoothstep)
  from −0.03 m to 0.86 m over 4.9 s. The machine's top, the lamp, is at 0.732 m.
  The plane spent the end of its climb in empty air, and it crossed the dense part
  of the machine (0 to 0.5 m) at the steepest point of the curve. Meanwhile the
  score's printer steps climbed at a constant pace up to the reveal.

**The fix** (tag `anatomy-preview-4`):

- the delay and typing speed live once, on the code title in the storyboard
  (`delay=0.4, cps=46`). `titles_cad.style_code` types with them, and
  `sound_films.typing()` puts each key on the frame its character appears (a space
  is a heavier key, each line ends with a return)
- the code shot is 7.5 s. After the last line the caret blinks on a new line, the
  claim rises and two plucks land under it, then a short swell and a low thump into
  the cut
- light cues can be `"linear"` (`blender/scene.py`). The build plane rises at a
  constant speed over four bars (8 s at 120 bpm), from the first beat to one beat
  before the reveal, and stops at 0.745 m, just over the lamp. The REGENERATING
  progress bar climbs in step with it

**Evidence.** In the cut preview, the first keystroke onset is at 0.632 s and the first
character appears on frame 19 (0.633 s). Everything after the intro moved by exactly
120 frames (4.0 s, two bars). The game events in the export log went from frames
2588…3684 to 2708…3804. A frame rendered fresh from the new scene matched the
reused old frame 3320 with a mean pixel difference of 0.0. So only the intro's 465
frames needed rendering, not the whole 4167-frame film.

**Postscript.** Once the sentence finally showed, it went. Preview 5 (tag
`anatomy-preview-5`) drops the claim and its two plucks: the typed code says it
on its own. The editor now numbers the lines 37 to 42, one after another, and the
caret stays blinking at the end of the last line. The last line has no return key,
so the sound matches. Only the titles and the soundtrack changed, so the re-cut
needed no 3D rendering.

Preview 6 (tag `anatomy-preview-6`) puts the caret back on a new line, numbered 43,
and the last line gets its return key back. The editor panel is one line taller, so the
new line sits inside it (preview 4's caret on a new line reached just past the panel's bottom edge).
