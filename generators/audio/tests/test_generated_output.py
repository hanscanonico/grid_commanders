"""Contract tests for what the generator actually emits.

Everything here renders sounds and asserts properties of the resulting
samples — the sprite_generator discipline applied to audio: determinism,
the game's Sfx.NAMES contract, loudness bands, click-free edges, and
pairwise spectral distinctness (the silhouette-IoU gate with a Fourier
transform: no two effects may share a tonal fingerprint) — plus the one
CLI rule that is decided before anything renders, which names a run covers.

Run with `make audio-test` from the repository root.
"""

from __future__ import annotations

import unittest
from pathlib import Path

import audio_generator
from audiogen import ambience, measure, music, sfx
from audiogen.dsp import seconds

# The game's autoload/sfx.gd Sfx.NAMES, verbatim.
CONTRACT = (
    "select",
    "move",
    "shot",
    "explosion",
    "capture",
    "fanfare",
    "flak",
    "rocket",
    "torpedo",
    "text_blip",
    "window_open",
    "cut_whoosh",
    "emote_pop",
    "power_sting",
)

# Per-name duration budgets (seconds): a UI blip must stay a blip and a
# combat sound must not outstay the animation it voices.
BUDGET = {
    "select": (0.03, 0.15),
    "move": (0.06, 0.25),
    "shot": (0.05, 0.25),
    "explosion": (0.25, 0.9),
    "capture": (0.15, 0.5),
    "fanfare": (0.25, 0.7),
    "flak": (0.15, 0.6),
    "rocket": (0.2, 0.7),
    "torpedo": (0.25, 0.9),
    "text_blip": (0.02, 0.035),
    "window_open": (0.1, 0.18),
    "cut_whoosh": (0.3, 0.45),
    "emote_pop": (0.12, 0.2),
    "power_sting": (2.0, 3.0),
}


class Contract(unittest.TestCase):
    def test_roster_is_the_games_sfx_names(self):
        self.assertEqual(tuple(sfx.SFX), CONTRACT)

    def test_durations_fit_their_budgets(self):
        for name in CONTRACT:
            lo, hi = BUDGET[name]
            t = seconds(len(sfx.render(name)))
            with self.subTest(sound=name):
                self.assertTrue(lo <= t <= hi, f"{t:.2f}s outside [{lo}, {hi}]")


class Determinism(unittest.TestCase):
    def test_every_render_is_byte_stable(self):
        for name in CONTRACT:
            with self.subTest(sound=name):
                a, b = sfx.render(name), sfx.render(name)
                self.assertTrue((a == b).all())


class Mix(unittest.TestCase):
    """Loudness is authored per category and held here, never re-argued."""

    def test_peaks_sit_at_their_authored_level(self):
        for name in CONTRACT:
            _b, _c, peak_db = sfx.SFX[name]
            with self.subTest(sound=name):
                self.assertAlmostEqual(
                    measure.peak_db(sfx.render(name)), peak_db, delta=0.2
                )

    def test_ui_sits_under_combat(self):
        # The quietest combat peak stays above the loudest UI peak: a menu
        # never barks louder than a battle.
        ui = [
            measure.peak_db(sfx.render(n)) for n in CONTRACT if sfx.SFX[n][1] == sfx.UI
        ]
        combat = [
            measure.peak_db(sfx.render(n))
            for n in CONTRACT
            if sfx.SFX[n][1] == sfx.COMBAT
        ]
        self.assertGreater(min(combat), max(ui))

    def test_no_clicks_no_dc(self):
        for name in CONTRACT:
            x = sfx.render(name)
            with self.subTest(sound=name):
                self.assertLess(measure.edge_peak(x), 0.05)
                self.assertLess(measure.dc_offset(x), 0.005)


class Distinctness(unittest.TestCase):
    """No two effects may wear the same tonal fingerprint."""

    THRESHOLD = 0.08

    def test_every_pair_separates(self):
        rendered = {name: sfx.render(name) for name in CONTRACT}
        for i, a in enumerate(CONTRACT):
            for b in CONTRACT[i + 1 :]:
                with self.subTest(pair=(a, b)):
                    self.assertGreater(
                        measure.spectral_distance(rendered[a], rendered[b]),
                        self.THRESHOLD,
                    )


class Selection(unittest.TestCase):
    """What a `--only` run covers, decided before anything is rendered."""

    def test_no_only_covers_both_rosters(self):
        self.assertEqual(
            audio_generator.plan(None, None),
            (list(sfx.SFX), list(music.MUSIC), list(ambience.AMBIENCE)),
        )

    def test_only_narrows_to_the_named_sounds_and_tracks(self):
        self.assertEqual(
            audio_generator.plan(["parade", "shot", "rain"], None),
            (["shot"], ["parade"], ["rain"]),
        )

    def test_an_unknown_name_is_refused_with_the_known_ones(self):
        with self.assertRaises(ValueError) as caught:
            audio_generator.plan(["parade", "trumpet"], None)
        self.assertIn("trumpet", str(caught.exception))
        self.assertIn("parade", str(caught.exception))

    def test_a_narrowed_run_refuses_to_install(self):
        with self.assertRaises(ValueError):
            audio_generator.plan(["shot"], Path("/tmp/some-checkout"))


if __name__ == "__main__":
    unittest.main()
