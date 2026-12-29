#!/usr/bin/env python3
"""Selaraskan teks naskah (_studio.txt) dengan transkrip whisper -> waktu tiap kata naskah.
Pakai: python3 align.py <naskah_studio.txt> <words.json> <out_aligned.json>
Hasil kata-kata NASKAH (ejaan pasti) + waktu, jadi cue di render.py selalu ketemu."""
import json, re, sys, difflib
def norm(s): return re.sub(r"[^a-z0-9]", "", s.lower()).replace("ck", "k")
txt = open(sys.argv[1]).read().split("\n", 2)[2]  # lewati baris instruksi gaya
S = txt.split(); sn = [norm(w) for w in S]
Wd = json.load(open(sys.argv[2])); wn = [norm(w[2]) for w in Wd]
# whisper base sering salah dengar kata cue -> samakan dulu dengan ejaan naskah
ORD = ["", "pertama", "kedua", "ketiga", "keempat", "kelima", "keenam", "ketujuh", "kedelapan", "kesembilan", "kesepuluh"]
ORD += "kesebelas,kedua belas,ketiga belas,keempat belas,kelima belas,keenam belas,ketujuh belas,kedelapan belas,kesembilan belas,kedua puluh".split(",")
ORD += ["kedua puluh " + s for s in "satu dua tiga empat lima enam tujuh delapan sembilan".split()] + ["ketiga puluh"]
ORD += ["ketiga puluh " + s for s in "satu dua tiga empat lima".split()]
for i, n in enumerate(wn):
    nx = wn[i + 1] if i + 1 < len(wn) else ""
    if n == "soal" and nx == "ke" and wn[i + 2:i + 3] and wn[i + 2].isdigit() and int(wn[i + 2]) < len(ORD): wn[i + 1] = ORD[int(wn[i + 2])]; wn[i + 2] = ""
    elif n == "jawa" and nx == "banyak": wn[i] = "jawabannya"
    elif n in ("coba", "cuba") and nx.startswith("kan"): wn[i] = "jebakannya"
    elif re.fullmatch(r"(j[aeou]|c[ou])bak+an+ya", n): wn[i] = "jebakannya"
    elif re.fullmatch(r"te?rik+nya", n): wn[i] = "triknya"
    elif n == "jobanya": wn[i] = "jawabannya"
    elif n.startswith("kedalap") or n.startswith("kedulap"): wn[i] = "kedelapan"
T = [None] * len(S)
sm = difflib.SequenceMatcher(None, sn, wn, autojunk=False)
for a, b, n in sm.get_matching_blocks():
    for k in range(n): T[a + k] = Wd[b + k][0]
known = [i for i, t in enumerate(T) if t is not None]; kset = set(known)
for i in range(len(S)):
    if T[i] is None:
        lo = max([k for k in known if k < i], default=None); hi = min([k for k in known if k > i], default=None)
        if lo is None: T[i] = T[hi]
        elif hi is None: T[i] = T[lo]
        else: T[i] = T[lo] + (T[hi] - T[lo]) * (i - lo) / (hi - lo)
# snap kata yang diinterpolasi ke kata whisper berawalan sama (±3 dtk)
for i in range(len(S)):
    if i in kset or len(sn[i]) < 5: continue
    c = [w for w, n in zip(Wd, wn) if n[:4] == sn[i][:4] and abs(w[0] - T[i]) <= 3]
    if c: T[i] = min(c, key=lambda w: abs(w[0] - T[i]))[0]
json.dump([[round(T[i], 2), 0, S[i]] for i in range(len(S))], open(sys.argv[3], "w"))
print(f"{len(known)}/{len(S)} kata naskah cocok langsung")
