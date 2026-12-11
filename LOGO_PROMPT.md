# Prompt Logo PNG XeonLive (untuk ChatGPT)

File ini berisi pilihan prompt siap pakai untuk membuat logo **XeonLive** (aplikasi berbagi file jaringan lokal LAN dengan tema **Blue Light** `#00529C` & `#0F6FE0`) di ChatGPT.

---

## Opsi 1: App Icon Monogram "XL" Modern (Direkomendasikan)

Cocok untuk ikon jendela desktop PySide6, shortcut Windows, dan favicon web.

```text
Create a clean, modern, minimalist app icon logo for a local network file-sharing application named "XeonLive".

Design requirements:
- Shape: Rounded square app icon container (iOS/macOS/modern Windows style) centered on a pure transparent background.
- Symbol: A bold, geometric monogram "XL" subtly integrated with a clean upward/bidirectional file transfer or local Wi-Fi signal curve. Keep the geometry sharp, balanced, and easily recognizable even at 32x32 px favicon size.
- Color palette: Clean corporate light-blue theme inspired by modern Indonesian banking apps: primary deep ocean blue (#00529C), bright sky blue accent (#0F6FE0), and crisp pure white (#FFFFFF) for the symbol.
- Style: Flat vector-like graphic design, crisp edges, subtle clean depth only (no heavy 3D, no neon glow, no purple gradients, no glassmorphism, no clutter, no extra text outside the monogram).
- Output: High-resolution 1024x1024 PNG with transparent background, centered with generous padding.
```

---

## Opsi 2: Ikon Simbol Transfer & Jaringan Lokal (Tanpa Huruf)

Cocok jika kamu ingin ikon simbolik murni tanpa inisial huruf.

```text
Design a minimalist, flat vector-style app icon logo for a LAN local file sharing and media server app called "XeonLive".

Design requirements:
- Symbol: A clean geometric folder or media node combined with subtle local network signal arcs and a sleek two-way transfer arrow, representing fast local file sharing between PC and smartphone.
- Container: Smooth rounded square icon in deep corporate blue (#00529C) with a subtle diagonal light-blue highlight (#0F6FE0), and the main symbol in crisp white (#FFFFFF).
- Style: Clean, trustworthy utility app aesthetic. Flat modern vector design, strong contrast, readable at small sizes (16px to 512px).
- Strictly avoid: Neon colors, purple/pink gradients, glowing orbs, 3D plastic rendering, photorealism, busy backgrounds, or tiny unreadable details.
- Output: 1024x1024 PNG on a transparent background, centered cleanly.
```

---

## Opsi 3: Logo Horizontal (Ikon + Teks "XeonLive")

Cocok untuk banner README, halaman splash, atau header dokumentasi.

```text
Create a clean horizontal brand logo for a local LAN file-sharing software named "XeonLive".

Design requirements:
- Left side: A minimalist rounded-square icon in corporate blue (#00529C) with a bright blue accent (#0F6FE0) featuring a clean white geometric "XL" monogram merged with a subtle local signal/transfer motif.
- Right side: The wordmark "XeonLive" in a modern, clean geometric sans-serif typeface (bold for "Xeon" in deep navy #0F1F33, medium weight for "Live" in bright blue #0F6FE0).
- Style: Flat vector branding, crisp typography, balanced spacing, professional software utility look.
- Strictly avoid: Neon glows, purple-cyan AI gradients, 3D mockups, shadows, or decorative sparkles.
- Output: High-resolution wide PNG with a transparent background.
```

---

## Tips Tambahan Saat Generate di ChatGPT

- Jika latar belakang hasil generate masih putih solid (belum transparan), tambahkan instruksi lanjutan di ChatGPT:
  > *"Please re-generate this exact logo with a true transparent background (alpha channel PNG) and keep the icon centered with clean edges."*
- Setelah logo PNG jadi, simpan di `xeonlive/static/img/logo.png` (dan bila perlu konversi ke `.ico` untuk ikon jendela Windows). Jika sudah punya file PNG-nya, tinggal bilang nanti bisa langsung dipasang sebagai ikon aplikasi PySide6 dan favicon web XeonLive.
