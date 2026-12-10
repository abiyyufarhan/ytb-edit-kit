---
name: motion-brand-reels
description: >-
  Generate 1080x1920 vertical kinetic-typography Reels (.mp4) with continuous
  micro-motion, word-synced GSAP animations, automatic Python edge-tts Indonesian
  voiceover, and contextual dark-gold (#0A0A0A / #f7da89 / #FFFFFF / #FEFEEA)
  visual assets. Use when the user asks to create a vertical Reels/Shorts video
  in this exact style from a script, topic, or Canva link.
---

# Motion Brand Reels (1080x1920 -> MP4)

Pipeline lengkap untuk menghasilkan video vertikal `9:16` (`1080×1920`, `30 fps`, `.mp4`) dari naskah atau tautan dokumen (mis. Canva), lengkap dengan **VO otomatis Python (`edge-tts`)**, **aset kontekstual**, dan **gerak kontinu tanpa jeda statis**.

> **Catatan Brand:** Skill ini memakai identitas visual khusus Reels (`#0A0A0A`, `#f7da89`, `#FFFFFF`, `#FEFEEA`, `Montserrat`). Jangan mencampurnya dengan warna/font lain tanpa persetujuan pengguna.

---

## Token Brand Wajib

- **Font:** `Montserrat` ExtraBold (`800`) untuk heading; SemiBold (`600`, default *italic* untuk eyebrow) untuk subhead & body. Muat dari Google Fonts dengan fallback `system-ui, sans-serif`.
- **Warna (`:root` CSS variables, dilarang hardcode di tempat lain):**
  - `--bg-primary`: `#0a0a0a` (gelap netral)
  - `--bg-accented`: `#121009` (gelap beraksen)
  - `--heading-color`: `#ffffff`
  - `--body-color`: `#fefeea`
  - `--accent`: `#f7da89` (dipakai untuk *glow*, *corner thorns*, cincin orbit, *ember dots*, sorotan aset — **bukan** warna teks heading)
- **Kontras WCAG:** Selalu jalankan `verifySceneContrasts()` di HTML (rasio minimum `4.5:1` untuk subhead/body dan `3.0:1` untuk heading).

---

## Bahasa Gerak & Aturan Anti-Statis

Setiap scene harus memiliki **gerakan kontinu dari detik pertama hingga transisi** (tidak boleh ada *dead hold*):

1. **Kamera mikro (*micro-zoom*):** `.scene-cam` bergerak halus (`scale 1.0 ↔ 1.045–1.06`) sepanjang durasi scene.
2. **`typewriter_superscript`:** Eyebrow/body muncul per karakter (`~0.028 dtk/kar`), skala `0.6 → 1`, turun dari `-0.35em → 0`, dibungkus per kata (`white-space: nowrap`) agar tidak terpotong di tengah kata.
3. **`heading_blur_reveal` (sinkron kata VO):** Heading 2–3 baris (`line-height: 0.88`, `letter-spacing: -0.03em`, gaya kolase ukuran & indentasi), `opacity 0→1` + `blur(20px)→0`. **Waktu muncul tiap baris mengikuti timestamp frasa di `word_timings.json`**, plus *drift* vertikal halus (`y: -16px`) sepanjang scene. Layer teks selalu **di atas** objek (`z-index` teks > objek).
4. **`hero_zoom_rise` + *continuous float*:** Objek naik dari bawah (`scale 0.45→1`, `0.8s`, `cubic-bezier(0.16, 1, 0.3, 1)`), lalu langsung melayang dan mengayun lembut (`y`, `rotation`, `scale`) sampai akhir scene.
5. **`corner_thorn`:** Bintang 4-titik cekung (SVG, warna `--thorn-color`) masuk di sudut kanan-atas/kiri-bawah lalu berputar & bernapas kontinu.
6. **`glow_text_dark` (scene punchline gelap):** Dua *glow blob* `--accent` berorbit berlawanan arah + partikel *ember* melayang naik + *slow zoom-in* teks hingga keluar (*fade* baris 2, *blur+fade* baris 1).
7. **Transisi variatif:** Gunakan kombinasi `push_left` (`0.35s`), `circle_wipe` radial dari tengah (`0.25s`, mis. menuju punchline kedua), dan `hard_cut` (`0.03–0.05s`).
8. **`floating_icons_depth` (scene penutup sebelum end card):** Ikon mengambang 2 kedalaman (midground tajam + foreground besar & `blur(8–10px)`) yang memantul dan berotasi pada kecepatan berbeda.
9. **`endcard_avatar`:** Avatar bulat dengan *conic-gradient ring* yang berputar kontinu + *breathing scale* + caption *typewriter*.

---

## Langkah Eksekusi (Script -> MP4)

### 1. Susun Naskah per Scene (`videos/<slug>/scenes.json`)
Pecah naskah menjadi 6–7 scene pendek (`1,5–6 dtk` per scene):
- Heading maksimal 3 baris, ±12 karakter per baris.
- Eyebrow 1 kalimat pendek.
- Pilih pola bergantian antara **Eyebrow + Heading + Objek** (gelap netral) dan **Punchline Gelap** (gelap beraksen), ditutup **End Card**.

Format `videos/<slug>/scenes.json`:
```json
{
  "voice": "id-ID-ArdiNeural",
  "rate": "+8%",
  "scenes": [
    { "id": "scene1", "vo_text": "...", "trans_type": "push_left", "trans_dur": 0.35 },
    { "id": "scene2", "vo_text": "...", "trans_type": "push_left", "trans_dur": 0.35 },
    { "id": "scene3", "vo_text": "...", "trans_type": "push_left", "trans_dur": 0.35 },
    { "id": "scene4", "vo_text": "...", "trans_type": "circle_wipe", "trans_dur": 0.25 },
    { "id": "scene5", "vo_text": "...", "trans_type": "hard_cut", "trans_dur": 0.05 },
    { "id": "scene6", "vo_text": "...", "trans_type": "hard_cut", "trans_dur": 0.03 },
    { "id": "scene7", "vo_text": "...", "trans_type": "end", "trans_dur": 0.0 }
  ]
}
```

### 2. Generate Voiceover & Word Timings
Jalankan skrip [generate_vo.py](./scripts/generate_vo.py) dengan Python 3.13 (`BypassSandbox: true` karena `edge-tts` mengakses API Microsoft TTS):
```powershell
& "C:\Users\abiyy\AppData\Local\Programs\Python\Python313\python.exe" ".agents\skills\motion-brand-reels\scripts\generate_vo.py" --project-dir "videos\<slug>"
```
Output di `videos/<slug>/audio/`:
- `scene1.wav ... sceneN.wav`
- `vo_full.wav` (gabungan audio VO tersinkron)
- `scene_timing.json` (`scene_start`, `vo_start`, `vo_end`, `scene_end`)
- `word_timings.json` (timestamp absolut setiap kata untuk memicu baris heading)

### 3. Siapkan Aset Visual Kontekstual (`videos/<slug>/assets/`)
- Buat ilustrasi vektor SVG 3D-shaded transparan (atau PNG transparan jika `image-generator` tersedia) sesuai konteks tiap scene menggunakan palet `#0A0A0A`, `#f7da89`, `#FFFFFF`, `#FEFEEA`.
- Jangan menyalin aset dari video referensi pihak ketiga.

### 4. Bangun Komposisi HTML (`videos/<slug>/index.html`)
- Salin struktur dari [template_1080x1920.html](./templates/template_1080x1920.html).
- Isi `CONFIG.TIMING` dari `audio/scene_timing.json` dan `lineTimes` tiap scene dari `audio/word_timings.json`.
- Pastikan elemen `window.__READY`, `window.__DURATION`, dan `window.seekTo(t)` tersedia agar renderer bisa mengontrol setiap frame secara deterministik.
- Validasi sintaks JS (`node -e ...`) sebelum render.

### 5. Render ke `.mp4` (`1080×1920`, `30 fps`)
Jalankan [render_mp4.py](./scripts/render_mp4.py) (`BypassSandbox: true` agar browser memuat Google Fonts & GSAP CDN):
```powershell
& "C:\Users\abiyy\AppData\Local\Programs\Python\Python313\python.exe" ".agents\skills\motion-brand-reels\scripts\render_mp4.py" --project-dir "videos\<slug>" --output "videos\<slug>\<slug>_1080x1920.mp4"
```

### 6. Verifikasi Hasil Render
Sebelum diserahkan ke pengguna:
1. Cek metadata dengan `ffprobe` (pastikan `1080x1920`, `30 fps`, ada stream video `h264` dan audio `aac`).
2. Ekstrak *contact sheet* dengan `ffmpeg` (`fps=0.5` atau `fps=1`) dan periksa visual setiap scene: pastikan tidak ada kata terpotong di tengah, tidak ada elemen hilang, kontras bersih, dan gerak antar-frame terlihat jelas.
