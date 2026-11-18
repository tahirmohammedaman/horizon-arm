# Music slot

Drop the soundtrack here (`.mp3`, `.wav`, `.flac`, `.ogg`, `.m4a` or `.aac`).
`make.py` uses the first audio file it finds in this folder (alphabetical), or
the one given with `--music FILE`. Files here are not committed.

With no track here, the film gets the score `video/sound.py` synthesises from
the timeline (`video/build/sound/horizon-arm-score.wav`), which also brings the
sound effects. A track of your own replaces both.

The track is laid from the film's first frame, cut at the film's end (69.5 s) and faded out over
the last two seconds. To re-cut with new music without re-rendering anything:

```sh
uv run video/make.py edit --quality final     # or preview
```

The cuts fall at 4.5, 9, 15, 19, 23, 26.5, 37, 41, 45.6, 52, 55, 60 and 64.5 s;
CHECKMATE hits at 58.5 s. The
storyboard's shot durations (`video/storyboard.py`) can be nudged onto the beat.
