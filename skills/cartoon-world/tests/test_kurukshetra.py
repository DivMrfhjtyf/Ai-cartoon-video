"""Timing and joint maths of the Kurukshetra scene. Run: ../../.venv/bin/python -m unittest tests/test_kurukshetra.py"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from cine.kuru import common, horse, shots


class KurukshetraTest(unittest.TestCase):
    def test_six_shots_cover_30_seconds_at_40_fps(self):
        self.assertEqual(len(shots.SHOTS), 6)
        self.assertEqual(shots.TOTAL * shots.FPS, 1200)
        for (_, end, _), (start, _, _) in zip(shots.SHOTS, shots.SHOTS[1:]):
            self.assertEqual(end, start)

    def test_chariot_drives_from_the_line_to_the_middle(self):
        self.assertEqual(shots.path(0), -20)
        self.assertEqual(shots.path(30), 0)
        xs = [shots.path(i / 10) for i in range(301)]
        self.assertEqual(xs, sorted(xs))

    def test_limb_segments_keep_their_length(self):
        mid, end = common.two_bone((0, 0, 1), (.2, 0, .1), .5, .5, (1, 0, 0))
        self.assertAlmostEqual((mid - common.V((0, 0, 1))).length, .5, 5)
        self.assertAlmostEqual((end - mid).length, .5, 5)
        self.assertGreater(mid.x, .1)          # the knee bends toward the pole

    def test_trot_uses_diagonal_pairs(self):
        phase = {leg[0]: leg[-1] for leg in horse.LEGS}
        self.assertEqual(phase["FL"], phase["HR"])
        self.assertEqual(phase["FR"], phase["HL"])


if __name__ == "__main__":
    unittest.main()
