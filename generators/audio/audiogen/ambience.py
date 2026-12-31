"""The board's room tone: loops of weather and water, and one clap of thunder.

A loop here is made periodic rather than spliced: its noise is drawn as a
spectrum and inverted, so the last sample leads into the first by construction,
its slow swells run a whole number of cycles, and an event that overhangs the
end wraps onto the start. Same rule as every other sound: seeded noise only, so
a render is the same bytes every run.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from .dsp import RATE, decay, edge_fade, mix, noise, normalize, samples, sine

LOOP_SECONDS = 20.0


def _rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def _bed(seed: int, low: float, high: float, tilt: float) -> np.ndarray:
    """Periodic noise between two soft corners, falling `tilt` powers of f."""
    n = samples(LOOP_SECONDS)
    f = np.fft.rfftfreq(n, 1.0 / RATE)
    f[0] = 1.0
    shape = f**-tilt / (1.0 + (low / f) ** 4) / (1.0 + (f / high) ** 4)
    shape[0] = 0.0
    phase = _rng(seed).uniform(0.0, 2.0 * np.pi, len(f))
    bed = np.fft.irfft(shape * np.exp(1j * phase), n)
    return bed / np.max(np.abs(bed))


def _swell(seed: int, cycles: tuple[int, ...], floor: float) -> np.ndarray:
    """A slow rise and fall between `floor` and 1, periodic over the loop."""
    x = np.arange(samples(LOOP_SECONDS)) / samples(LOOP_SECONDS)
    phases = _rng(seed).uniform(0.0, 2.0 * np.pi, len(cycles))
    wave = sum(
        np.sin(2.0 * np.pi * c * x + p) for c, p in zip(cycles, phases, strict=True)
    )
    wave = (wave - wave.min()) / (wave.max() - wave.min())
    return floor + (1.0 - floor) * wave


def _lay(bed: np.ndarray, sound: np.ndarray, at: float, gain: float) -> None:
    """Adds `sound` at `at` seconds, wrapping what overhangs the end."""
    where = (samples(at) + np.arange(len(sound))) % len(bed)
    np.add.at(bed, where, sound * gain)


def wind() -> np.ndarray:
    low = _bed(11, 60.0, 420.0, 0.9) * _swell(12, (1, 2, 5), 0.35)
    air = _bed(13, 500.0, 1800.0, 0.8) * _swell(14, (2, 3, 7), 0.1)
    return mix(low, 0.35 * air)


def rain() -> np.ndarray:
    hiss = _bed(21, 900.0, 7500.0, 0.35) * _swell(22, (1, 3), 0.75)
    body = _bed(23, 150.0, 900.0, 0.6)
    drops = np.zeros(samples(LOOP_SECONDS))
    rng = _rng(24)
    for _ in range(900):
        t = float(rng.uniform(0.012, 0.03))
        pitch = float(rng.uniform(1400.0, 4200.0))
        tick = sine(pitch, t) * decay(t, t / 5.0)
        _lay(
            drops,
            tick,
            float(rng.uniform(0.0, LOOP_SECONDS)),
            float(rng.uniform(0.02, 0.16)),
        )
    return mix(0.55 * hiss, 0.3 * body, drops)


def surf() -> np.ndarray:
    """Small waves on a small shore: each one draws up, breaks and hisses out."""
    out = 0.16 * _bed(31, 120.0, 700.0, 0.8)
    rng = _rng(32)
    waves = 5
    for k in range(waves):
        t = 4.6
        x = np.linspace(0.0, 1.0, samples(t))
        rise = np.clip(x / 0.42, 0.0, 1.0) ** 2.4
        fall = np.exp(-np.clip(x - 0.42, 0.0, None) * 6.5)
        wash = np.roll(_bed(33 + k, 300.0, 3200.0, 0.7), k * 7919)[: len(x)]
        at = (k + float(rng.uniform(-0.15, 0.15))) * LOOP_SECONDS / waves
        _lay(
            out,
            edge_fade(wash * rise * fall, 0.05),
            at % LOOP_SECONDS,
            float(rng.uniform(0.6, 1.0)),
        )
    return out


def _chirp(rng: np.random.Generator) -> np.ndarray:
    """One call: a few short notes, each gliding, from one small bird."""
    base = float(rng.uniform(2600.0, 4600.0))
    bend = float(rng.uniform(0.8, 1.3))
    notes = []
    for _ in range(int(rng.integers(2, 6))):
        t = float(rng.uniform(0.05, 0.12))
        x = np.linspace(0.0, 1.0, samples(t))
        pitch = base * (1.0 + (bend - 1.0) * x) + 120.0 * np.sin(
            2.0 * np.pi * 34.0 * x * t
        )
        notes.append(sine(pitch, t) * np.sin(np.pi * x) ** 1.5)
        notes.append(np.zeros(samples(float(rng.uniform(0.03, 0.09)))))
    return np.concatenate(notes)


def birds() -> np.ndarray:
    out = 0.05 * _bed(41, 400.0, 2500.0, 0.6)
    rng = _rng(42)
    for k in range(15):
        at = (k + float(rng.uniform(0.0, 0.9))) * LOOP_SECONDS / 15.0
        near = float(rng.uniform(0.12, 0.8))
        call = _chirp(rng)
        _lay(out, call, at % LOOP_SECONDS, near)
        # The same call off the far trees.
        _lay(out, call, (at + 0.19) % LOOP_SECONDS, near * 0.16)
    return out


def night() -> np.ndarray:
    """Crickets: three of them, each on its own whole-loop pulse."""
    n = samples(LOOP_SECONDS)
    x = np.arange(n) / n
    out = 0.05 * _bed(51, 200.0, 1500.0, 0.7)
    for k, (pitch, pulses, gain) in enumerate(
        ((4180.0, 44, 0.5), (4530.0, 37, 0.32), (3890.0, 29, 0.2))
    ):
        tone = np.sin(2.0 * np.pi * round(pitch * LOOP_SECONDS) * x)
        trill = 0.5 + 0.5 * np.sin(2.0 * np.pi * pulses * 14 * x)
        gate = np.clip(np.sin(2.0 * np.pi * pulses * x + k * 2.1) * 3.0, 0.0, 1.0)
        out += gain * tone * trill * gate * _swell(52 + k, (1, 2), 0.4)
    return out


def thunder() -> np.ndarray:
    """One far clap: a dull crack, then the roll of it off the hills."""
    t = 5.5
    x = np.arange(samples(t)) / RATE
    n = len(x)
    rumble = _bed(61, 28.0, 150.0, 0.8)[:n]
    crack = _bed(62, 120.0, 900.0, 0.8)[:n] * np.exp(-x * 5.0)
    rolls = sum(
        g * np.exp(-(((x - at) / w) ** 2))
        for at, w, g in ((0.35, 0.3, 1.0), (1.3, 0.55, 0.6), (2.5, 0.8, 0.4))
    )
    clap = rumble * (rolls + 0.25 * np.exp(-x * 0.9)) + 0.35 * crack
    clap += 0.02 * noise(t, 63) * np.exp(-x * 9.0)
    return edge_fade(clap, 0.02) * np.clip((t - x) / 1.5, 0.0, 1.0)


# name -> (builder, peak dB). All sit far under the effects; how loud each is
# in play is the game's answer (`BoardAmbience`), by the weather and the lens.
AMBIENCE: dict[str, tuple[Callable[[], np.ndarray], float]] = {
    "wind": (wind, -8.0),
    "rain": (rain, -8.0),
    "surf": (surf, -8.0),
    "birds": (birds, -10.0),
    "night": (night, -14.0),
    "thunder": (thunder, -5.0),
}
ONE_SHOTS = ("thunder",)


def render(name: str) -> np.ndarray:
    builder, peak = AMBIENCE[name]
    return normalize(builder(), peak)
