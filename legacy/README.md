# Legacy scripts

The hand-written scripts behind the videos made before the kit existed. They are kept as the source for props and scenes that the kit will take over: the lift cabin, the ropes, the governor and the safety brake, the onion, its cells and its enzymes.

## 2D, drawn with OpenCV (these run from here)

| File | What it is |
|---|---|
| `onion2d.py` | The 2D onion Short, and the drawing toolkit the lift script imports |
| `onion_sound.py` | Effects and a light music bed for the onion Short. `--voice voice.wav` puts a narration on top |
| `lift2d.py` | The 2D lift Short. Its shot lengths are the ones the first lift narration was synced to |

```
python legacy/onion2d.py --sheet     # check sheets in legacy/out/
python legacy/onion2d.py             # silent video in legacy/out/
python legacy/lift2d.py --sheet      # check sheets in legacy/out_lift/
python legacy/lift2d.py              # silent video in legacy/out_lift/
python legacy/onion_sound.py         # effects and music in legacy/audio/
```

Both use the older office-worker figure, not the character in `kit/rig.py`.

## 3D lift, rendered with Blender (reference only)

`lift3d/` holds the first version of the lift Short: Blender scenes (`kit.py`, `s_*.py`), the compositor (`compose.py`), the sound mix (`sound_bed.py`) and the narration clean-up (`voice2.py`). These need Blender and the narration recording, expect to be run from one folder, and `compose.py` has paths from the machine they were written on. They were not re-run from this repo.

## Not here

The narration recordings and the finished videos.
