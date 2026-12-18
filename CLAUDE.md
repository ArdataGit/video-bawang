# Video Bawang — aturan & alur

Video YouTube 16:9 pembahasan soal per instansi untuk utbk.or.id, casis.or.id, ujikom.id.

## Aturan konten
- Maksimal 10 soal per video, pembahasan mendalam: langkah, jebakan, trik. Kunci jawaban disebar rata A–E.
- CTA selalu ke web utama (utbk.or.id / casis.or.id / ujikom.id), bukan link paket.
- Fakta jadwal/aturan wajib dicek ulang lewat web search sebelum menulis.
- Tampilan terang, fresh, elegan (bukan gelap / gaya PPT).
- VO: Gemini TTS (AI Studio, gemini-2.5-flash-preview-tts), satu file utuh. Sapaan "Anda", santai-kalem.
- Di naskah, singkatan dieja: CAT = "Ce A Te", PPh = "Pe Pe Ha", UKP = "U Ka Pe", domain = "ujikom titik id", angka ditulis huruf.
- Kirim caption SEO dua versi (panjang + pendek: judul ≤100 karakter).

## Alur
1. Tulis `videos/<slug>.json` (lihat contoh soal-ukp-bppk-2027-tingkat-a.json) dan `videos/<slug>_studio.txt` (baris 1 = instruksi gaya, baris 3 dst = narasi). Kirim naskah inline (code block) ke Ardi.
   Struktur slide ditulis di JSON lewat `sections` (contoh: soal-tes-masuk-sma-terpadu-krida-nusantara-2027.json): list {cue, type: title|list|flow|questions|cta}; section pertama tanpa cue. Header brand & CTA ikut `cta_domain` dan `cta_slide`. JSON lama tanpa `sections` tetap jalan (jalur legacy UKP).
2. Setiap soal dinarasikan dengan pola: "Soal <ke-n> ..." → "Jawabannya ..." → "Jebakan..." → "Triknya ..." (cue lain: isi `trick_cue` di soal). Pembuka: "Halo", "Pertama", "Kedua", "Ketiga", "Untuk Tingkat A", "Sekarang kita masuk"; penutup: "Itu tadi", "Kalau Anda ingin latihan". Sesuaikan render.py bila struktur beda.
3. Audio masuk → `python3 transcribe.py` (cwd berisi vo.wav → words.json, faster-whisper base, ±2 menit)
   → `python3 align.py videos/<slug>_studio.txt words.json al.json`
   → `python3 render.py videos/<slug>.json vo.wav al.json out.mp4 --stills` (cek build/frames)
   → render penuh tanpa `--stills` (±3 menit untuk 15 menit video).
4. Cek sinkron: bandingkan awal tiap state (build/list.txt) dengan words.json.
5. Commit naskah/data/perbaikan mesin. Jangan commit build/, audio, .env.

Kebutuhan: `pip install --break-system-packages faster-whisper pillow numpy`, ffmpeg, font Poppins + Inter.
