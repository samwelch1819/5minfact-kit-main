"""5minfact kit: the code that draws a 5minfact Short. Plain Python, OpenCV and ffmpeg: no AI model and no image files.

    kit.draw     shapes with one outline round each body, drawn at 2x and scaled down
    kit.rig      the character (the subject of every story) and Kyun, the question-mark mascot
    kit.motion   easing and the camera
    kit.stage    lettering, 5min signs, bursts, crash zooms, captions, speed lines, the scene wipe
    kit.sound    synthesized sound effects
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, 'assets')
W, H, FPS = 1080, 1920, 30                     # every Short: vertical 1080x1920 at 30 fps
