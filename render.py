#!/usr/bin/env python3
"""Video Bawang renderer (16:9, tema terang).
Pakai: python3 render.py videos/<slug>.json <vo.wav> <words.json> <out.mp4> [--stills]
words.json = [[start,end,word],...] dari transcribe.py (faster-whisper).
Setiap state = 1 gambar PNG; pergantian state mengikuti kata kunci di narasi."""
import json, sys, os, re, subprocess
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FD = "/usr/share/fonts"
def F(name, s):
    p = {"pb": f"{FD}/truetype/google-fonts/Poppins-Bold.ttf",
         "ps": f"{FD}/truetype/google-fonts/Poppins-Medium.ttf",
         "ir": f"{FD}/opentype/inter/Inter-Regular.otf",
         "im": f"{FD}/opentype/inter/Inter-Medium.otf",
         "ib": f"{FD}/opentype/inter/Inter-Bold.otf"}[name]
    return ImageFont.truetype(p, s)

def FA(s): return ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts/NotoNaskhArabic-SemiBold.ttf"), s)
def is_ar(t): return any("\u0600" <= c <= "\u06ff" for c in t)

BG, INK, SUB = (246, 248, 252), (22, 33, 56), (92, 104, 128)
PRI, PRI2 = (37, 99, 235), (14, 165, 233)
OK, OKBG = (16, 150, 96), (226, 247, 236)
WARN, WARNBG = (180, 110, 0), (255, 244, 214)
TIP, TIPBG = (109, 40, 217), (240, 233, 255)
CARD, LINE = (255, 255, 255), (226, 231, 240)

def wrap(d, text, font, maxw):
    out = []
    for para in text.split("\n"):
        line = ""
        for w in para.split():
            t = (line + " " + w).strip()
            if d.textlength(t, font=font) <= maxw: line = t
            else: out.append(line); line = w
        out.append(line)
    return out

def para(d, xy, text, font, fill, maxw, gap=1.32):
    x, y = xy
    for ln in wrap(d, text, font, maxw):
        d.text((x, y), ln, font=font, fill=fill); y += int(font.size * gap)
    return y

def base(meta, label=None, prog=0.0):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # aksen lembut
    for r, c in ((520, (228, 238, 255)), (360, (236, 244, 255))):
        d.ellipse((W - r - 60, -r // 2, W + r - 60, r + r // 2), fill=c)
    d.ellipse((-260, H - 300, 300, H + 260), fill=(232, 246, 252))
    # header
    br = meta.get("brand", {"domain": "ujikom.id", "letter": "U"})
    d.rounded_rectangle((60, 44, 60 + 54, 98), 14, fill=PRI)
    d.text((87, 71), br["letter"], font=F("pb", 32), fill="white", anchor="mm")
    d.text((128, 50), br["domain"], font=F("pb", 34), fill=INK)
    if label:
        f = F("ps", 24); tw = d.textlength(label, font=f)
        d.rounded_rectangle((W - 80 - tw - 40, 50, W - 80, 96), 23, fill=CARD, outline=LINE, width=2)
        d.text((W - 80 - tw - 20, 73), label, font=f, fill=PRI, anchor="lm")
    # progres
    d.rectangle((0, H - 10, W, H), fill=LINE)
    d.rectangle((0, H - 10, int(W * prog), H), fill=PRI)
    return im, d

def title_slide(meta, big, small, prog, tag=None):
    im, d = base(meta, meta["chip"], prog)
    y = 300
    if tag:
        f = F("ps", 28); tw = d.textlength(tag, font=f)
        d.rounded_rectangle((120, y, 120 + tw + 44, y + 54), 27, fill=PRI)
        d.text((142, y + 27), tag, font=f, fill="white", anchor="lm"); y += 90
    y = para(d, (120, y), big, F("pb", 74), INK, 1500, 1.22)
    para(d, (120, y + 24), small, F("im", 36), SUB, 1450)
    return im

def list_slide(meta, head, items, prog, num=None, flow=False):
    im, d = base(meta, meta["chip"], prog)
    x, y = 120, 170
    if num:
        d.text((x, y), num, font=F("pb", 30), fill=PRI2); y += 50
    d.text((x, y), head, font=F("pb", 60), fill=INK); y += 120
    if flow:
        n = len(items); bw = min(360, (W - 240 - (n - 1) * 56) // n); gap = (W - 240 - n * bw) // (n - 1)
        for i, t in enumerate(items):
            bx = 120 + i * (bw + gap)
            col = OK if i == n - 1 else PRI
            d.rounded_rectangle((bx, y, bx + bw, y + 150), 26, fill=CARD, outline=col, width=4)
            ff = F("pb", 34 if bw >= 330 else 29); ln = wrap(d, t, ff, bw - 36)
            ty = y + 75 - len(ln) * 22
            for l in ln:
                d.text((bx + bw // 2, ty + 22), l, font=ff, fill=col, anchor="mm"); ty += 44
            if i < n - 1:
                ax = bx + bw + 14; d.polygon([(ax, y + 60), (ax + gap - 28, y + 75), (ax, y + 90)], fill=PRI2)
        y += 210
        items = meta.get("_flow_notes", [])
    for t in items:
        d.ellipse((x, y + 14, x + 22, y + 36), fill=PRI)
        y = para(d, (x + 48, y), t, F("im", 38), INK, 1600) + 26
    return im

def q_slide(meta, i, q, stage, prog, count=None):
    """stage: 0 soal, 1 jawaban+langkah, 2 +jebakan, 3 +trik"""
    im, d = base(meta, f"Soal {i+1}/{meta['nq']}  •  {q['materi']}", prog)
    L, T, R = 80, 140, 1160
    d.rounded_rectangle((L, T, R, H - 50), 30, fill=CARD, outline=LINE, width=2)
    d.text((L + 44, T + 36), f"SOAL {i+1}", font=F("pb", 28), fill=PRI)
    y = para(d, (L + 44, T + 84), q["q"], F("ps", 33), INK, R - L - 88, 1.36) + 20
    if q.get("pattern"):  # deret gambar (figural): daftar simbol, digambar besar dalam kotak
        n = len(q["pattern"]); bw = (R - L - 88 - (n - 1) * 14) // n
        for k, s in enumerate(q["pattern"]):
            bx = L + 44 + k * (bw + 14)
            d.rounded_rectangle((bx, y, bx + bw, y + 130), 18, fill=(238, 244, 255), outline=PRI, width=3)
            d.text((bx + bw // 2, y + 65), s, font=F("ib", 58), fill=PRI if s == "?" else INK, anchor="mm")
        y += 154
    if q.get("arab"):  # kalimat Arab: kotak sendiri, huruf besar, kanan ke kiri
        fs_ = 58
        while d.textlength(q["arab"], font=FA(fs_), direction="rtl") > R - L - 140: fs_ -= 2
        d.rounded_rectangle((L + 44, y, R - 44, y + 124), 18, fill=(238, 244, 255), outline=PRI, width=3)
        d.text(((L + R) // 2, y + 62), q["arab"], font=FA(fs_), fill=INK, anchor="mm", direction="rtl", language="ar")
        y += 146
    fz = 42 if q.get("pattern") else 29; fo = F("im", fz); ans = "ABCDE".index(q["answer"])
    for k, o in enumerate(q["options"]):
        lines = wrap(d, o, F("ib", fz) if k == ans else fo, R - L - 190)
        hgt = max(64, 22 + len(lines) * 38)
        good = stage >= 1 and k == ans
        d.rounded_rectangle((L + 44, y, R - 44, y + hgt), 18,
                            fill=OKBG if good else (248, 250, 253), outline=OK if good else LINE, width=3 if good else 2)
        d.ellipse((L + 62, y + hgt // 2 - 22, L + 106, y + hgt // 2 + 22), fill=OK if good else PRI)
        d.text((L + 84, y + hgt // 2), "ABCDE"[k], font=F("pb", 24), fill="white", anchor="mm")
        ty = y + hgt // 2 - len(lines) * 19 - (8 if fz > 29 else 0)
        if is_ar(o):
            d.text((L + 128, y + hgt // 2), o, font=FA(38), fill=OK if good else INK, anchor="lm", direction="rtl", language="ar"); lines = []
        for l in lines:
            d.text((L + 128, ty), l, font=F("ib", fz) if good else fo, fill=OK if good else INK); ty += 38
        y += hgt + 12
    # panel kanan
    X0, X1 = R + 30, W - 80
    if stage == 0:
        d.rounded_rectangle((X0, T, X1, 470), 30, fill=PRI)
        d.text(((X0 + X1) // 2, 250), "Coba jawab dulu", font=F("pb", 46), fill="white", anchor="mm")
        if count:
            d.text(((X0 + X1) // 2, 398), str(count), font=F("pb", 120), fill="white", anchor="mm")
        d.text(((X0 + X1) // 2, 320 if not count else 310), "Pembahasan sebentar lagi", font=F("im", 30), fill=(220, 232, 255), anchor="mm")
        d.text(((X0 + X1) // 2, 400), "⏱", font=F("ib", 40), fill="white", anchor="mm") if False else None
        return im
    d.rounded_rectangle((X0, T, X1, T + 96), 24, fill=OK)
    d.text((X0 + 34, T + 48), f"Jawaban: {q['answer']}", font=F("pb", 40), fill="white", anchor="lm")
    y = T + 122; fs = F("im", 26); mw = X1 - X0 - 70
    for n, s in enumerate(q["steps"]):
        d.ellipse((X0 + 6, y + 2, X0 + 40, y + 36), fill=PRI)
        d.text((X0 + 23, y + 19), str(n + 1), font=F("pb", 20), fill="white", anchor="mm")
        y = para(d, (X0 + 56, y), s, fs, INK, mw, 1.3) + 12
    def box(y, title, text, col, bg):
        ft = F("im", 25); lines = wrap(d, text, ft, X1 - X0 - 60)
        hh = 64 + len(lines) * 33
        d.rounded_rectangle((X0, y, X1, y + hh), 22, fill=bg, outline=col, width=3)
        d.text((X0 + 28, y + 16), title, font=F("pb", 26), fill=col)
        ty = y + 54
        for l in lines: d.text((X0 + 28, ty), l, font=ft, fill=INK); ty += 33
        return y + hh + 16
    y += 8
    if stage >= 2: y = box(y, "⚠ Jebakan" if False else "Awas Jebakan!", q["trap"], WARN, WARNBG)
    if stage >= 3: box(y, "Trik Cepat", q["trick"], TIP, TIPBG)
    return im

def cta_slide(meta, prog):
    im, d = base(meta, meta["chip"], prog)
    c = meta.get("cta_slide", {"head": "Latihan Soal UKP Lengkap", "sub": "Pembahasan detail + simulasi CAT seperti ujian asli",
                               "foot": "Siapkan diri sebelum periode UKP 2027 dibuka"})
    d.rounded_rectangle((120, 220, W - 120, 860), 40, fill=PRI)
    d.text((W // 2, 360), c["head"], font=F("pb", 70), fill="white", anchor="mm")
    d.text((W // 2, 450), c["sub"], font=F("im", 38), fill=(220, 232, 255), anchor="mm")
    d.rounded_rectangle((W // 2 - 330, 560, W // 2 + 330, 690), 65, fill="white")
    d.text((W // 2, 625), meta["cta_domain"], font=F("pb", 64), fill=PRI, anchor="mm")
    d.text((W // 2, 780), c["foot"], font=F("im", 34), fill="white", anchor="mm")
    return im

# ---------- cue ----------
def norm(s): return re.sub(r"[^a-z0-9]", "", s.lower())

def find(words, phrase, after):
    toks = [norm(t) for t in phrase.split()]
    for k in range(len(words) - len(toks) + 1):
        if words[k][0] < after: continue
        if all(norm(words[k + j][2]).startswith(toks[j]) for j in range(len(toks))):
            return words[k][0]
    raise SystemExit(f"cue tidak ketemu: '{phrase}' setelah {after:.1f}s")

def legacy_sections(meta):
    inf = meta["info"]
    return [
        {"kind": "title", "big": meta["hook_big"], "small": meta["hook_small"], "tag": "MULAI 1 JANUARI 2027"},
        {"cue": "Halo", "kind": "title", "big": meta["title"], "small": "Kenapa wajib • Jadwal & cara daftar • Kisi-kisi • 10 soal + pembahasan", "tag": "UJI KOMPETENSI PERPAJAKAN"},
        {"cue": "Pertama", "kind": "flow", "head": "Kenapa UKP Wajib?", "num": "01", "items": ["Lulus UKP", "SKK dari BPPK", "SKT Kemenkeu", "Boleh jadi kuasa WP"],
         "notes": inf["kenapa_wajib"][:2] + inf["kenapa_wajib"][3:]},
        {"cue": "Kedua", "kind": "list", "head": "Jadwal & Cara Daftar", "num": "02", "items": inf["jadwal_daftar"]},
        {"cue": "Ketiga", "kind": "list", "head": "Format Ujian", "num": "03", "items": inf["format"]},
        {"cue": "Untuk Tingkat A", "kind": "list", "head": "Kisi-kisi Tingkat A", "num": "03", "items": [f"{n+1}. {m}" for n, m in enumerate(inf["kisi_kisi_A"])]},
        {"cue": "Sekarang kita masuk", "kind": "title", "big": "Saatnya Latihan!", "small": "10 soal UKP Tingkat A. Jawab dulu sebelum pembahasan muncul.", "tag": "SESI SOAL"},
    ]

def main():
    cfg, wav, wj, out = sys.argv[1:5]; stills = "--stills" in sys.argv
    meta = json.load(open(cfg)); words = json.load(open(wj))
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
                               capture_output=True, text=True).stdout)
    qs = meta["questions"]; meta["nq"] = len(qs); meta["chip"] = meta.get("chip", "UKP BPPK 2027 • Tingkat A")
    ords = ["pertama", "kedua", "ketiga", "keempat", "kelima", "keenam", "ketujuh", "kedelapan", "kesembilan", "kesepuluh"]
    ords += ["kesebelas", "kedua belas", "ketiga belas", "keempat belas", "kelima belas", "keenam belas", "ketujuh belas", "kedelapan belas", "kesembilan belas", "kedua puluh"]
    ords += [f"kedua puluh {s}" for s in "satu dua tiga empat lima enam tujuh delapan sembilan".split()] + ["ketiga puluh"] + [f"ketiga puluh {s}" for s in "satu dua tiga empat lima".split()]
    secs = meta.get("sections") or legacy_sections(meta)
    after = meta.get("sections_after") or [{"cue": "Itu tadi", "kind": "list", "head": "Strategi Waktu", "items": meta.get("strategi", [])},
                                           {"cue": "Kalau Anda ingin latihan", "kind": "cta"}]
    S = []  # (start, maker)
    pz = json.load(open(sys.argv[sys.argv.index("--pauses") + 1])) if "--pauses" in sys.argv else None
    t = 0.0
    def add(sec, t):
        k = sec["kind"]
        if k == "title": mk = lambda p, s=sec: title_slide(meta, s["big"], s.get("small", ""), p, s.get("tag"))
        elif k == "cta": mk = lambda p: cta_slide(meta, p)
        else:
            def mk(p, s=sec):
                meta["_flow_notes"] = s.get("notes", [])
                return list_slide(meta, s["head"], s["items"], p, s.get("num"), flow=(k == "flow"))
        S.append((t, mk))
    for n, sec in enumerate(secs):
        t = 0.0 if n == 0 and not sec.get("cue") else find(words, sec["cue"], t)
        add(sec, t)
    for i, q in enumerate(qs):
        t = find(words, f"Soal {ords[i]}", t); S.append((t, lambda p, i=i, q=q: q_slide(meta, i, q, 0, p)))
        if pz:
            p0 = pz["starts"][i]
            for k in range(pz["seconds"]):
                S.append((p0 + k, lambda p, i=i, q=q, c=pz["seconds"] - k: q_slide(meta, i, q, 0, p, c)))
        t = find(words, "Jawabannya", t); S.append((t, lambda p, i=i, q=q: q_slide(meta, i, q, 1, p)))
        t = find(words, "Jebakan", t); S.append((t, lambda p, i=i, q=q: q_slide(meta, i, q, 2, p)))
        cue = q.get("trick_cue", "Trik")
        t = find(words, cue, t); S.append((t, lambda p, i=i, q=q: q_slide(meta, i, q, 3, p)))
    for sec in after:
        t = find(words, sec["cue"], t); add(sec, t)
    os.makedirs("build/frames", exist_ok=True)
    lst = []
    for k, (st, mk) in enumerate(S):
        st = max(0.0, st - 0.15) if k else 0.0
        en = (max(0.0, S[k + 1][0] - 0.15)) if k + 1 < len(S) else dur
        fn = f"build/frames/{k:03d}.png"; mk(st / dur).save(fn)
        lst.append((fn, en - st))
    print(f"{len(S)} state")
    if stills: return
    with open("build/list.txt", "w") as f:
        for fn, d in lst: f.write(f"file '{os.path.abspath(fn)}'\nduration {d:.3f}\n")
        f.write(f"file '{os.path.abspath(lst[-1][0])}'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "build/list.txt", "-i", wav,
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-tune", "stillimage",
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=out:st=%.2f:d=1.5" % (dur - 1.6),
                    "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], check=True)

if __name__ == "__main__":
    main()
