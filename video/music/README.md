# Music slot

Drop the soundtrack here (`.mp3`, `.wav`, `.flac`, `.ogg`, `.m4a` or `.aac`).
`make.py` uses the first audio file it finds in this folder (alphabetical), or
the one given with `--music FILE`. Files here are not committed.

The track is laid from the film's first frame, cut at 60 s and faded out over
the last two seconds. To re-cut with new music without re-rendering anything:

```sh
uv run video/make.py edit --quality final     # or preview
```

The cuts fall at 4.5, 9, 15, 19, 23, 26.5, 37, 40.5, 44, 50.6 and 55 s. The
storyboard's shot durations (`video/storyboard.py`) can be nudged onto the beat.
