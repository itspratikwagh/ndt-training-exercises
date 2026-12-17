# PAUT: 16 vs 64 elements (aperture vs steering)

A narrated animation, about 100 s long, for Level II UT/PAUT trainees. It shows why a 64-element active aperture does
not steer better than a 16-element one on the same probe at the same pitch. Steering is set by
element size and pitch. Aperture size sets focusing.

Output: `video/PAUT-Aperture-vs-Steering.mp4` (1920x1080, 30 fps, house voice).

| File | What it is |
|---|---|
| `scenes.py` | All eight scenes (one Manim `Scene` class each) plus a CONFIG block at the top |
| `narration.json` | The spoken lines, one entry per line: `id`, `scene`, `text` |
| `build.py` | Records narration, renders every scene, joins them with ffmpeg |
| `preview-frames.png` | One still per scene from the last preview |

Narration clips go to `video/audio/PAUT-Aperture-vs-Steering/<id>.mp3` and are committed.
Manim's working files go to `media/` here and are not committed.

## Setup (once)

Manim needs cairo and pango (`brew install cairo pango pkg-config` on a Mac) and ffmpeg.

```bash
python3 -m venv ~/.venvs/manim
~/.venvs/manim/bin/pip install manim kokoro-onnx soundfile
```

The voice is Kokoro v1.0, voice `af_heart`, the same as the rest of this repo (see `CLAUDE.md`).
`tools/voiceover/kokoro_say.py` downloads its two model files from GitHub on first use.
If that download fails with an SSL error (python.org Python on macOS), fetch them with curl into `~/.cache/kokoro`:

```bash
mkdir -p ~/.cache/kokoro && cd ~/.cache/kokoro
curl -fLO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -fLO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
```

## Build

Run from this folder with the venv's Python:

```bash
~/.venvs/manim/bin/python build.py --frames          # quick 480p preview -> media/preview.mp4, stills -> media/frames/
~/.venvs/manim/bin/python build.py --final           # 1080p30 -> video/PAUT-Aperture-vs-Steering.mp4
~/.venvs/manim/bin/python build.py --only S4Limit    # re-render one scene (add --final for 1080p), then re-join
```

Every build re-records only the narration lines whose text changed.

## Change a caption

The on-screen captions are in `CAPTIONS` at the top of `scenes.py`, one per scene. Edit the text and rebuild.
Captions longer than the frame are shrunk to fit. Keep them to one short sentence.
The summary card's three lines are in `SUMMARY_LINES`, each with a keyword, the rest of the line, and a color.

## Change what is said

Edit `text` in `narration.json` and rebuild. Write it the way it should sound: spell out numbers
("sixty-four"), and avoid symbols the voice would read literally. Keep each `id`, because the scenes look
lines up by id. To add a line, add an entry and call `self.say("<id>")` where it should start in the scene.

## Change timing

Each scene stretches to fit its voice lines, so narration edits never get cut off. The knobs are:

- `HOLD` (default 4.0 s): how long the picture holds still on each key idea after its caption appears.
  When a scene has a closing line (for example `s4_key`), that line is spoken during the hold, and the hold lasts
  at least as long as the line.
- `GAP` (default 0.35 s): the pause after each voice line.
- `SWEEP`: the steering sweep in scenes 4 and 5 as `(angle, fraction of the sweep)` keyframes.
  The sweep lasts at least `MIN_SWEEP` seconds (7 s), or longer if its voice line is longer.
- Individual animations use `run_time=max(<voice line length>, <minimum>)`. Raise the minimum in
  `scenes.py` to slow one step down.

## Change the look or the "physics"

The CONFIG block also holds:
- Colors: `BEAM`, `FAN`, `GHOST`, and so on.
- The probe: `N_PROBE`, `PITCH`, `ELEM_W`.
- The element fan: `FAN_DEG`, the angle where one element's output halves. The beam fades past it.
- `LAM`, which sets beam width and how deep each aperture can focus.

The drawing is schematic, not to scale, but it follows the real rules:
- The beam tilts toward the side that fires last.
- A steered beam is only as strong as one element's output at that angle.
- The 64-element aperture gives a tighter focal spot and can focus deeper than the near field of 16 elements allows.
- A grating lobe appears at sin θg = sin θ − λ/p once the pitch is too coarse.
