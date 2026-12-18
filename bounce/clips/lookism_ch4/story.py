import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import plan_story  # noqa: E402

FPS, SEGMENTS, frames_of, _base_build = plan_story.load(os.path.dirname(os.path.abspath(__file__)))


def build(i=None):
    """Build segment i and keep Daniel's original body visibly chubby."""
    S = _base_build(i)
    for a in S.actors:
        if a.name == "daniel":
            a.girth_keys = [(0.0, 0.75, 0.0)]
    return S
