"""Plain-Python smoke checks for the pokhara_town Harley V-twin synth (T17)."""
import os
import sys
import unittest

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bounce", "clips", "pokhara_town"))
import make_audio  # noqa: E402


class TestHarleyAudio(unittest.TestCase):
    def test_shape_finite_nonsilent_clean_tail(self):
        y = make_audio.harley_pass(dur=1.2, gain=0.4)
        self.assertEqual(y.shape, (2, int(1.2 * make_audio.SR)))
        self.assertTrue(np.all(np.isfinite(y)))
        self.assertGreater(float(np.abs(y).max()), 0.05)
        self.assertLessEqual(float(np.abs(y).max()), 0.4 * 1.02)
        tail = y[:, -int(0.02 * make_audio.SR):]
        self.assertLess(float(np.abs(tail).max()), 0.02 * float(np.abs(y).max()))

    def test_deterministic(self):
        a = make_audio.harley_pass(dur=0.8, seed=3)
        b = make_audio.harley_pass(dur=0.8, seed=3)
        self.assertTrue(np.array_equal(a, b))
        c = make_audio.harley_pass(dur=0.8, seed=4)
        self.assertFalse(np.array_equal(a, c))

    def test_pan_doppler_tail_and_alias(self):
        y = make_audio.harley_pass(dur=1.6, f0=19.0, pan_from=-0.8, pan_to=0.8, peak=0.45)
        q = y.shape[1] // 10
        # approaching energy leans left, receding energy leans right
        early = np.sqrt(np.mean(y[:, :q] ** 2, axis=1))
        late = np.sqrt(np.mean(y[:, -q:] ** 2, axis=1))
        self.assertGreater(early[0], early[1] * 1.5)
        self.assertGreater(late[1], late[0] * 1.5)
        self.assertIs(make_audio.bullet_pass, make_audio.harley_pass)
        d = make_audio.harley_pass(dur=1.2, distant=True)
        self.assertEqual(d.shape, (2, int(1.2 * make_audio.SR)))
        self.assertTrue(np.all(np.isfinite(d)))


if __name__ == "__main__":
    unittest.main()
