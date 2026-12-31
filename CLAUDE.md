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
2. Setiap soal dinarasikan dengan pola: "Soal <ke-n> ..." → "Jawabannya ..." → "Jebakan..." → "Triknya ..." (cue lain: isi `trick_cue` di soal). Slide pembuka/penutup diatur dari data, tanpa ubah render.py: `brand` {domain, letter}, `chip`, `sections` (sebelum soal) dan `sections_after` (sesudah soal), masing-masing {cue, kind: title|list|flow|cta, ...}, serta `cta_slide` {head, sub, foot}. Contoh lengkap: soal-akademik-bintara-polri-2027.json. Data tanpa `sections` memakai alur UKP lama. Soal figural: isi `pattern` (daftar simbol, mis. ["↑●","↘○","?"]) untuk menggambar deret pola. Soal Bahasa Arab: isi `arab` (kalimat berharakat, tampil di kotak sendiri); opsi berhuruf Arab otomatis memakai font Arab. Di naskah VO tulis transliterasi Latin supaya align.py tetap cocok. Jangan pakai kata cue (mis. "pertama", "kedua", "jebakan", "trik", "itu tadi") di narasi sebelum tempatnya.
3. Audio masuk → `python3 transcribe.py` (cwd berisi vo.wav → words.json, faster-whisper base, ±2 menit)
   → `python3 align.py videos/<slug>_studio.txt words.json al.json`
   → `python3 render.py videos/<slug>.json vo.wav al.json out.mp4 --stills` (cek build/frames)
   → render penuh tanpa `--stills` (±3 menit untuk 15 menit video).
   Sebelum align: bandingkan words.json dengan naskah (difflib). AI Studio kadang membaca satu paragraf dua kali; potong pengulangannya di jeda hening dan geser waktu words.json.
   Catatan: header WAV AI Studio bisa salah bitrate, jadi `ffmpeg -ss` pada vo.wav meleset. Untuk cek potongan, decode penuh dulu lalu iris array-nya.
4. Cek sinkron: bandingkan awal tiap state (build/list.txt) dengan words.json.
5. Commit naskah/data/perbaikan mesin. Jangan commit build/, audio, .env.

Kebutuhan: `pip install --break-system-packages faster-whisper pillow numpy`, ffmpeg, font Poppins + Inter.
