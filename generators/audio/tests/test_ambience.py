"""Contract tests for the 3D board's ambience: the roster the game asks for,
renders that repeat, and loops whose end leads into their start.

Run with `make audio-test` from the repository root.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import numpy as np

from audiogen import ambience, measure, sfx
from audiogen.dsp import seconds

GAME_ROOT = Path(__file__).resolve().parents[3]
CONTRACT = GAME_ROOT / "scenes/board3d/cinematic/board_ambience.gd"

RENDERED = {name: ambience.render(name) for name in ambience.AMBIENCE}
LOOPS = [name for name in ambience.AMBIENCE if name not in ambience.ONE_SHOTS]


class Ambience(unittest.TestCase):
    def test_roster_is_the_games(self):
        line = re.search(
            r"const NAMES[^\[]*\[[^\]]*\] = \[([^\]]*)\]", CONTRACT.read_text()
        )
        names = re.findall(r'&"(\w+)"', line.group(1))
        self.assertEqual(sorted(names), sorted(ambience.AMBIENCE))

    def test_every_render_is_byte_stable(self):
        for name in ambience.AMBIENCE:
            with self.subTest(sound=name):
                self.assertTrue((ambience.render(name) == RENDERED[name]).all())

    def test_a_loop_is_one_loop_long(self):
        for name in LOOPS:
            with self.subTest(sound=name):
                self.assertAlmostEqual(
                    seconds(len(RENDERED[name])), ambience.LOOP_SECONDS, places=3
                )

    def test_the_seam_steps_no_further_than_the_loop_does(self):
        for name in LOOPS:
            x = RENDERED[name]
            with self.subTest(sound=name):
                self.assertLessEqual(abs(x[0] - x[-1]), np.max(np.abs(np.diff(x))))

    def test_it_sits_under_the_effects(self):
        shot = measure.rms_db(sfx.render("shot"))
        for name in LOOPS:
            with self.subTest(sound=name):
                self.assertLess(measure.rms_db(RENDERED[name]), shot)


if __name__ == "__main__":
    unittest.main()
