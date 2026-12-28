#!/usr/bin/env python3
"""Sisipkan jeda "coba jawab dulu" (hitung mundur + tik halus) sebelum tiap "Jawabannya".
Pakai: python3 add_pauses.py vo.wav al.json <detik> vo2.wav al2.json pauses.json
Lalu:  python3 render.py <data>.json vo2.wav al2.json out.mp4 --pauses pauses.json"""
import sys, json, wave, numpy as np
wav, al, sec, owav, oal, opz = sys.argv[1:7]; sec = int(sec)
w = wave.open(wav); sr = w.getframerate(); assert w.getnchannels() == 1 and w.getsampwidth() == 2
a = np.frombuffer(w.readframes(w.getnframes()), np.int16)
W = json.load(open(al))
def quiet(t):  # titik paling hening di sekitar awal kata
    n = int(sr * .08); lo = max(0, int((t - .8) * sr)); hi = int((t + .1) * sr)
    return min(range(lo, hi, int(sr * .02)), key=lambda i: np.abs(a[i:i+n].astype(np.float32)).mean()) + n // 2
cuts = [quiet(t) for t, _, x in W if x.startswith("Jawabannya")]
tt = np.arange(int(sr * .05)) / sr
tick = (np.sin(2 * np.pi * 1200 * tt) * np.exp(-tt * 90) * 2500).astype(np.int16)
gap = np.zeros(sr * sec, np.int16)
for k in range(sec): gap[k * sr:k * sr + len(tick)] = tick
out, prev, P = [], 0, []
for i, c in enumerate(cuts):
    out += [a[prev:c], gap]; prev = c; P.append(round(c / sr + i * sec, 2))
out.append(a[prev:])
o = wave.open(owav, "w"); o.setnchannels(1); o.setsampwidth(2); o.setframerate(sr); o.writeframes(np.concatenate(out).tobytes())
for x in W:
    k = sum(c / sr <= x[0] for c in cuts)
    if x[2].startswith("Jawabannya"): k = sum(y[2].startswith("Jawabannya") and y[0] <= x[0] for y in W[:W.index(x)+1])
    x[0] = round(x[0] + k * sec, 2)
json.dump(W, open(oal, "w")); json.dump({"seconds": sec, "starts": P}, open(opz, "w"))
print(len(cuts), "jeda")
