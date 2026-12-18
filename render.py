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
    d.rounded_rectangle((60, 44, 60 + 54, 98), 14, fill=PRI)
    d.text((87, 71), meta.get("logo_letter", meta["cta_domain"][0].upper()), font=F("pb", 32), fill="white", anchor="mm")
    d.text((128, 50), meta["cta_domain"], font=F("pb", 34), fill=INK)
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

def list_slide(meta, head, items, prog, num=None, flow=False, notes=None):
    im, d = base(meta, meta["chip"], prog)
    x, y = 120, 170
    if num:
        d.text((x, y), num, font=F("pb", 30), fill=PRI2); y += 50
    d.text((x, y), head, font=F("pb", 60), fill=INK); y += 120
    if flow:
        n = len(items); bw = min(360, (W - 240 - (n - 1) * 64) // n); gap = (W - 240 - n * bw) // (n - 1)
        for i, t in enumerate(items):
            bx = 120 + i * (bw + gap)
            col = OK if i == n - 1 else PRI
            d.rounded_rectangle((bx, y, bx + bw, y + 150), 26, fill=CARD, outline=col, width=4)
            ff = F("pb", 34); ln = wrap(d, t, ff, bw - 40)
            ty = y + 75 - len(ln) * 22
            for l in ln:
                d.text((bx + bw // 2, ty + 22), l, font=ff, fill=col, anchor="mm"); ty += 44
            if i < n - 1:
                ax = bx + bw + 14; d.polygon([(ax, y + 60), (ax + gap - 28, y + 75), (ax, y + 90)], fill=PRI2)
        y += 210
        items = notes if notes is not None else meta.get("_flow_notes", [])
    for t in items:
        d.ellipse((x, y + 14, x + 22, y + 36), fill=PRI)
        y = para(d, (x + 48, y), t, F("im", 38), INK, 1600) + 26
    return im

def q_slide(meta, i, q, stage, prog):
    """stage: 0 soal, 1 jawaban+langkah, 2 +jebakan, 3 +trik"""
    im, d = base(meta, f"Soal {i+1}/{meta['nq']}  •  {q['materi']}", prog)
    L, T, R = 80, 140, 1160
    d.rounded_rectangle((L, T, R, H - 50), 30, fill=CARD, outline=LINE, width=2)
    d.text((L + 44, T + 36), f"SOAL {i+1}", font=F("pb", 28), fill=PRI)
    y = para(d, (L + 44, T + 84), q["q"], F("ps", 33), INK, R - L - 88, 1.36) + 20
    fo = F("im", 29); ans = "ABCDE".index(q["answer"])
    for k, o in enumerate(q["options"]):
        lines = wrap(d, o, fo, R - L - 190)
        hgt = max(64, 22 + len(lines) * 38)
        good = stage >= 1 and k == ans
        d.rounded_rectangle((L + 44, y, R - 44, y + hgt), 18,
                            fill=OKBG if good else (248, 250, 253), outline=OK if good else LINE, width=3 if good else 2)
        d.ellipse((L + 62, y + hgt // 2 - 22, L + 106, y + hgt // 2 + 22), fill=OK if good else PRI)
        d.text((L + 84, y + hgt // 2), "ABCDE"[k], font=F("pb", 24), fill="white", anchor="mm")
        ty = y + hgt // 2 - len(lines) * 19
        for l in lines:
            d.text((L + 128, ty), l, font=F("ib", 29) if good else fo, fill=OK if good else INK); ty += 38
        y += hgt + 12
    # panel kanan
    X0, X1 = R + 30, W - 80
    if stage == 0:
        d.rounded_rectangle((X0, T, X1, 470), 30, fill=PRI)
        d.text(((X0 + X1) // 2, 250), "Coba jawab dulu", font=F("pb", 46), fill="white", anchor="mm")
        d.text(((X0 + X1) // 2, 320), "Pembahasan sebentar lagi", font=F("im", 30), fill=(220, 232, 255), anchor="mm")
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
    d.rounded_rectangle((120, 220, W - 120, 860), 40, fill=PRI)
    c = meta.get("cta_slide", {"title": "Latihan Soal UKP Lengkap", "sub": "Pembahasan detail + simulasi CAT seperti ujian asli", "foot": "Siapkan diri sebelum periode UKP 2027 dibuka"})
    d.text((W // 2, 360), c["title"], font=F("pb", 70), fill="white", anchor="mm")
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

def main():
    cfg, wav, wj, out = sys.argv[1:5]; stills = "--stills" in sys.argv
    meta = json.load(open(cfg)); words = json.load(open(wj))
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
                               capture_output=True, text=True).stdout)
    qs = meta["questions"]; meta["nq"] = len(qs); meta["chip"] = meta.get("chip", "UKP BPPK 2027 • Tingkat A")
    inf = meta.get("info", {}); ords = ["pertama", "kedua", "ketiga", "keempat", "kelima", "keenam", "ketujuh", "kedelapan", "kesembilan", "kesepuluh"]
    S = []  # (start, maker)
    t = 0.0
    if "sections" in meta:
        build_generic(meta, words, S)
    else:
        build_legacy(meta, words, S, qs, inf, ords)
    finish(meta, S, dur, wav, out, stills)

def add_questions(meta, words, S, t):
    ords = ["pertama", "kedua", "ketiga", "keempat", "kelima", "keenam", "ketujuh", "kedelapan", "kesembilan", "kesepuluh"]
    for i, q in enumerate(meta["questions"]):
        t = find(words, f"Soal {ords[i]}", t); S.append((t, lambda p, i=i, q=q: q_slide(meta, i, q, 0, p)))
        t = find(words, "Jawabannya", t); S.append((t, lambda p, i=i, q=q: q_slide(meta, i, q, 1, p)))
        t = find(words, "Jebakan", t); S.append((t, lambda p, i=i, q=q: q_slide(meta, i, q, 2, p)))
        t = find(words, q.get("trick_cue", "Trik"), t); S.append((t, lambda p, i=i, q=q: q_slide(meta, i, q, 3, p)))
    return t

def build_generic(meta, words, S):
    """sections: [{cue, type: title|list|flow|questions|cta, ...}]; section pertama tanpa cue (mulai 0)."""
    t = 0.0
    for k, sec in enumerate(meta["sections"]):
        ty = sec["type"]
        if ty == "questions":
            t = add_questions(meta, words, S, t); continue
        if k: t = find(words, sec["cue"], t)
        if ty == "title":
            mk = lambda p, s=sec: title_slide(meta, s["big"], s.get("small", ""), p, s.get("tag"))
        elif ty == "list":
            mk = lambda p, s=sec: list_slide(meta, s["head"], s["items"], p, s.get("num"))
        elif ty == "flow":
            mk = lambda p, s=sec: list_slide(meta, s["head"], s["flow_items"], p, s.get("num"), flow=True, notes=s.get("notes", []))
        elif ty == "cta":
            mk = lambda p: cta_slide(meta, p)
        else:
            raise SystemExit(f"type section tidak dikenal: {ty}")
        S.append((t, mk))

def build_legacy(meta, words, S, qs, inf, ords):
    t = 0.0
    S.append((0.0, lambda p: title_slide(meta, meta["hook_big"], meta["hook_small"], p, "MULAI 1 JANUARI 2027")))
    t = find(words, "Halo", 0); S.append((t, lambda p: title_slide(meta, meta["title"], "Kenapa wajib • Jadwal & cara daftar • Kisi-kisi • 10 soal + pembahasan", p, "UJI KOMPETENSI PERPAJAKAN")))
    t = find(words, "Pertama", t); meta["_flow_notes"] = inf["kenapa_wajib"][:2] + inf["kenapa_wajib"][3:]
    S.append((t, lambda p: list_slide(meta, "Kenapa UKP Wajib?", ["Lulus UKP", "SKK dari BPPK", "SKT Kemenkeu", "Boleh jadi kuasa WP"], p, "01", flow=True)))
    t = find(words, "Kedua", t); S.append((t, lambda p: list_slide(meta, "Jadwal & Cara Daftar", inf["jadwal_daftar"], p, "02")))
    t = find(words, "Ketiga", t); S.append((t, lambda p: list_slide(meta, "Format Ujian", inf["format"], p, "03")))
    t = find(words, "Untuk Tingkat A", t); S.append((t, lambda p: list_slide(meta, "Kisi-kisi Tingkat A", [f"{n+1}. {m}" for n, m in enumerate(inf["kisi_kisi_A"])], p, "03")))
    t = find(words, "Sekarang kita masuk", t); S.append((t, lambda p: title_slide(meta, "Saatnya Latihan!", "10 soal UKP Tingkat A. Jawab dulu sebelum pembahasan muncul.", p, "SESI SOAL")))
    for i, q in enumerate(qs):
        t = find(words, f"Soal {ords[i]}", t); S.append((t, lambda p, i=i, q=q: q_slide(meta, i, q, 0, p)))
        t = find(words, "Jawabannya", t); S.append((t, lambda p, i=i, q=q: q_slide(meta, i, q, 1, p)))
        t = find(words, "Jebakan", t); S.append((t, lambda p, i=i, q=q: q_slide(meta, i, q, 2, p)))
        cue = q.get("trick_cue", "Trik")
        t = find(words, cue, t); S.append((t, lambda p, i=i, q=q: q_slide(meta, i, q, 3, p)))
    t = find(words, "Itu tadi", t); S.append((t, lambda p: list_slide(meta, "Strategi Waktu", meta["strategi"], p)))
    t = find(words, "Kalau Anda ingin latihan", t); S.append((t, lambda p: cta_slide(meta, p)))

def finish(meta, S, dur, wav, out, stills):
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
