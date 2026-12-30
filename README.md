# 5minfact kit

Code and data for drawing 5minfact Shorts in one house style: vertical 1080x1920, 30 fps.

Every frame is drawn by plain Python with OpenCV and joined with ffmpeg. No AI model runs when a video is rendered, and no image files are used. Sound effects are synthesized too.

## What works today

| Part | State |
|---|---|
| The character (the subject of every story) and Kyun, the mascot | Works: poses, blends between poses, extreme reactions |
| Shapes, lettering, 5min signs, captions, crash zooms, speed lines, scene wipes | Works |
| Sound effects | 15 synthesized effects. The shot files name 18 more that are not made yet |
| Style test, 12 seconds | Works: `examples/style_test.py` |
| Shot files for the 30 Shorts | Draft data: narration, estimated times, what is on screen |
| Renderer that turns a shot file into a video | **Not built yet** |
| Scenes and props beyond the style test | Not built yet |
| The real logo inside the scenes | Not yet. Signs still use a drawn "5MIN" mark |

## Setup

Python 3 and ffmpeg on the PATH (`ffmpeg -version` should print a version). The code was written and run on Python 3.13; older versions are untested.

```
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Last run with Python 3.13, numpy 2.5, opencv 5.0, pillow 13.0, scipy 1.18, pyyaml 6.0 and ffmpeg 6.1.

## Try it

```
python examples/style_test.py --sheet    # 16 check frames in out/style_test/, a few seconds
python examples/style_test.py            # out/5minfact_style_test.mp4: 12.3 s, with sound
python tools/check_shots.py              # checks the 30 shot files and lists the sounds still to make
```

## Layout

```
assets/      5min logo (SVG and a 1024 px PNG), caption font
kit/         draw.py    shapes with one outline round each body, drawn at 2x and scaled down
             rig.py     the character and Kyun
             motion.py  easing and the camera
             stage.py   lettering, signs, bursts, crash zooms, captions, speed lines, the wipe
             sound.py   synthesized sound effects
examples/    style_test.py   a hand-written 12 second Short that shows the style
shots/       one YAML file per Short, 01 to 30
tools/       check_shots.py
legacy/      the hand-written scripts behind the two finished videos (see legacy/README.md)
out/         renders. Ignored by git
```

## House style

- **Subject.** One permanent character plays the person it happens to in every Short: the man in the lift, the cook with the onion, the driver at the toll. He never narrates and his lips never follow the voice. His reactions go to the extreme on the hook and on the payoff.
- **Kyun.** The question-mark mascot appears only in a short sting when the narration asks its big question, and on the end card, where it flips to an exclamation mark.
- **Orange.** In every Short the one thing the viewer should follow is bright orange (`#FF8A1F`).
- **5min marks.** The logo goes on everything that is ours to invent: shop signs, vehicles, products, station boards. It stays off real institutions, uniforms and historical scenes.
- **Words and maps.** A map of India is always an official Survey of India outline, never a freehand border. Banknotes, number plates and phone screens stay made-up and never copy the real thing.
- **Line.** One warm dark outline (`#3B2219`) round every figure, flat colour, captions in Inter Black with a dark stroke.

## The character

A pose is a plain dict of numbers, so any two poses can be blended and every in-between can be drawn.

```python
from kit.rig import pose, blend, everyman, kyun

p0 = pose('happy', 'a_down')
p1 = pose('terror', 'a_splay')            # presets by name, later ones win
p1 = pose('terror', 'a_splay', tilt=8)    # single numbers can be overridden
everyman(im, x, y, s, blend(p0, p1, t))   # feet at (x, y), s = size, t from 0 to 1
```

- **Faces:** `neutral`, `happy`, `smug`, `shock`, `think`, `sniff`, `ouch`, `joy`, and the extremes `terror`, `bawl`, `gobsmack`.
- **Arms:** `a_down`, `a_wave`, `a_up`, `a_chin`, `a_point`, `a_ouch`, `a_talk`, `a_splay`. Kyun's arms: `k_down`, `k_wave`, `k_up`, `k_chin`, `k_point`.

A pose the kit does not have yet (scratching, pumping, sneezing) is a new preset in `kit/rig.py`: a few numbers, written once and reused.

## Shot files

A shot file is data, not code. There is one per Short and one entry per narration line.

```yaml
short: 2
name: Pyaaz ke aansu
lane: B
status: draft
estimate:
  seconds: 38
  words: 122
look:
  subject: he is the cook at the chopping board. ...
  colour_code: the gas is bright orange from the moment it forms until the tears wash it away.
  marks: the 5MIN KITCHEN sign and his apron.
shots:
- n: 3
  start: 8
  end: 13
  line: Lekin chaaku chalte hi cells phat-te hain, aur andar band do enzyme azaad ho jate hain.
  on_screen: 'Zoom into the cut: cells burst like water balloons under the blade, ... (pops)'
  sfx: [pops]
```

| Field | Meaning |
|---|---|
| `start`, `end` | Seconds. Estimates at 3.2 words a second until the narration is recorded |
| `line` | The narration for this shot |
| `on_screen` | What is drawn, in words: the place, what the character does and how he reacts, the orange element |
| `caption`, `label` | Lettering on screen, when the shot has any |
| `sting` | The word Kyun's sting shows |
| `sfx` | Sound effects, taken from the brackets in `on_screen` |
| `end_card` | True on the last shot |

The files were generated from the planning doc on 30 December 2026. They are the brief for each shot. Before a renderer can draw them, each shot also needs the scene, the pose and the props as names the kit knows. Those fields get added when the renderer is built.

## How a Short will be made

1. Record the narration.
2. Run Whisper on the recording to get word timings.
3. Put the recorded lines and their real times into the shot file.
4. Render: picture from the shot file, effects on their frames, music under the voice.
5. Optional: finish in an editor such as DaVinci Resolve.

Steps 3 and 4 need the renderer. Until it exists, a Short is a hand-written script like `examples/style_test.py`.

## Not in this repo

Voice recordings and rendered videos. `.gitignore` keeps audio and video files out.

## Font

Captions use Inter Black, copyright The Inter Project Authors, under the SIL Open Font License 1.1. The licence text is in `assets/fonts/Inter-LICENSE.txt`.
