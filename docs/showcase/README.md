# Showcase: stories from building horizon-arm

Things that happened while designing a chess-playing robot arm in code: bugs and
how they were caught, numbers that surprised us, ideas that failed. Each story is
told twice: first what happened and why it's interesting, then the mechanism, the
numbers and a link to the evidence. Every claim points at a real file, commit or
measurement in this repo.

| Story | In one line |
|---|---|
| [The film that finished early](film-that-finished-early.md) | A crashed render was reported as a success, and the launcher happily cut half a film. Twice, in two different tools. |
| [The font that moved the CAD](font-that-moved-the-cad.md) | Moving to Windows silently swapped a font and changed the size of the letters cut into the parts. |
| [It wasn't the GPU getting tired](it-wasnt-the-gpu.md) | The final render slowed from 1.4 to 2.9 s a frame. The logs say the lights did it, not the heat. |
| [The forearm that doesn't turn](the-forearm-that-doesnt-turn.md) | One belt makes the forearm keep its angle, and halves what the shoulder motor has to swing. |
| [The tidy-up that leaves the knights facing the wrong way](the-reset-and-the-knights.md) | The arm can put all 32 pieces back by itself, but every piece it moves comes home turned. |
| [Ghosts that looked like smoke](ghosts-that-looked-like-smoke.md) | 3D ghost copies blurred into a smudge; the fix was drawing the collision outlines instead. |
| [The drawings were already in the model](the-drawings-were-already-there.md) | Nobody drew the film's manufacturing drawings: the CAD projects its own edges, hidden lines and all. |
| [The sentence nobody saw](the-sentence-nobody-saw.md) | The film's opening line was scheduled 0.28 s after its own exit, and the keyboard clicked 0.4 s ahead of the letters. |
| [The magnet that never switched on](the-magnet-that-never-switched-on.md) | "The magnet finds it, every time," said the shot, while the magnet stayed off. Now the crown jumps to it (on film only). |
| [One picture, three soundtracks](one-picture-three-scores.md) | A bell rang six times in 24 s. Two new scores later, the 3.4-hour picture hadn't been touched: same MD5. |

Data behind the stories is in [`data/`](data/). The films' own pages:
[`video/README.md`](../../video/README.md) and the second-film
[pitches](../../video/pitches.md).
