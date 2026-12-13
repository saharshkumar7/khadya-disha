"""Synthesises a 20-second looping kitchen/street noise file for the speech test. No recordings are used."""
import math
import pathlib
import random
import struct
import wave

RATE, SECS = 16000, 20
N = RATE * SECS
rng = random.Random(3)
buf = [0.0] * N
brown = pink = 0.0
for i in range(N):
    t = i / RATE
    w = rng.uniform(-1, 1)
    brown = 0.985 * brown + 0.05 * w                                   # traffic rumble
    pink = 0.75 * pink + 0.25 * w                                      # exhaust fan
    hum = 0.05 * math.sin(2 * math.pi * 100 * t) + 0.03 * math.sin(2 * math.pi * 200 * t)
    hiss = 0.35 * w * max(0.0, math.sin(2 * math.pi * t / 10)) ** 6    # pressure cooker, every 10 s
    buf[i] = 0.9 * brown + 0.35 * pink + hum + hiss
for _ in range(26):                                                    # utensils
    start, f, amp = rng.randrange(N - RATE), rng.uniform(1400, 3800), rng.uniform(0.15, 0.4)
    for k in range(RATE // 4):
        d = math.exp(-k / (RATE * 0.04))
        buf[start + k] += amp * d * (math.sin(2 * math.pi * f * k / RATE) + 0.6 * math.sin(2 * math.pi * f * 2.76 * k / RATE))
peak = max(map(abs, buf))
out = pathlib.Path(__file__).resolve().parents[1] / "static" / "kitchen_noise.wav"
with wave.open(str(out), "wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(RATE)
    f.writeframes(b"".join(struct.pack("<h", int(v / peak * 29000)) for v in buf))
print(out.name, out.stat().st_size // 1024, "KB")
