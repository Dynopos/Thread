# Auto Post Threads (AI + Cloud)

Sistem ini post ke akaun Threads tuan sendiri secara automatik, 3 kali sehari, 24/7.
AI tulis ayat soft-sell dan affiliate yang berbeza setiap kali. Sistem ini jalan di
cloud (GitHub Actions), jadi telefon dan komputer tuan boleh ditutup.

## Cara ia berfungsi

1. Ikut jadual, GitHub jalankan `autopost.py`.
2. Skrip pilih jenis post dan produk seterusnya (bergilir), kemudian minta AI tulis ayat.
   AI juga baca post terkini supaya tak ulang ayat yang sama.
3. Skrip post ke Threads melalui **API rasmi Meta**. Link affiliate diletak dalam komen
   (reply) pada post sendiri.
4. Sejarah post disimpan dalam `history.json`.

## Kos anggaran

| Perkara | Kos |
|---|---|
| GitHub Actions | Percuma (repo private ada 2,000 minit sebulan; sistem ini guna lebih kurang 100) |
| AI (Claude) | Lebih kurang RM10–25 sebulan untuk 3 post sehari |
| Threads API | Percuma |

---

## Langkah setup (sekali sahaja)

### 1. Kunci API AI

1. Daftar di https://console.anthropic.com dan tambah kredit (contoh USD 5).
2. Pergi **API Keys** dan klik **Create Key**. Salin kunci itu.

### 2. Token Threads

1. Pergi https://developers.facebook.com, klik **Create App**, kemudian pilih use case **Access the Threads API**.
2. Dalam tetapan use case, aktifkan permission berikut:
   - `threads_basic`
   - `threads_content_publish`
   - `threads_manage_replies` (untuk letak link dalam komen)
3. Di bahagian **Roles** atau **Threads Testers**, tambah username Threads tuan.
4. Dalam app Threads di telefon, pergi **Settings → Account → Website permissions → Invites**
   dan terima jemputan itu.
5. Jana token akses (guna **User Token Generator** dalam tetapan Threads API, atau
   Graph API Explorer dengan pilihan `threads.net`). Token ini cuma tahan 1 jam.
6. Tukar kepada token 60 hari. Buka pautan ini dalam browser, selepas ganti dua nilai
   di dalamnya (App Secret ada di **App settings → Basic**):

   ```
   https://graph.threads.net/access_token?grant_type=th_exchange_token&client_secret=APP_SECRET&access_token=TOKEN_1_JAM
   ```

   Salin nilai `access_token` dalam jawapan. **Jangan kongsi pautan atau token ini dengan sesiapa.**

> Paparan dashboard Meta selalu berubah. Kalau nama menu berbeza, cari "Threads API" dalam dashboard app.

### 3. Masukkan rahsia dalam GitHub

Dalam repo ini, pergi **Settings → Secrets and variables → Actions → New repository secret**.
Tambah dua secret ini:

| Nama | Nilai |
|---|---|
| `ANTHROPIC_API_KEY` | Kunci dari langkah 1 |
| `THREADS_ACCESS_TOKEN` | Token 60 hari dari langkah 2 |

**Pilihan, tapi disyorkan:** secret `GH_PAT` membolehkan token Threads diperbaharui secara
automatik. Untuk buat:

1. Di GitHub, pergi **Settings → Developer settings → Fine-grained tokens → Generate new token**.
2. Pilih repo ini sahaja, dan beri permission **Secrets: Read and write**.
3. Simpan token itu sebagai secret `GH_PAT`.

Tanpa `GH_PAT`, tuan perlu ulang langkah 2 sebelum token tamat 60 hari.

### 4. Ubah tetapan

Buka `config.yml` dan tukar contoh kepada niche, produk dan link affiliate tuan.
Medan `pengalaman_sebenar` penting: AI hanya akan bercerita tentang pengalaman yang
tuan tulis di situ, dan tidak akan mereka testimoni palsu.

### 5. Uji dulu

1. Pergi tab **Actions → Auto Post Threads → Run workflow**.
2. Biarkan "Uji sahaja" bertanda, kemudian klik **Run**.
3. Buka log run tersebut untuk lihat ayat yang AI tulis. Tiada apa yang dipost.
4. Bila puas hati, run sekali lagi tanpa tanda "Uji sahaja" untuk post betul-betul.

Selepas itu sistem jalan sendiri ikut jadual.

---

## Tukar waktu post

Edit `.github/workflows/autopost.yml`. Waktu ditulis dalam UTC, iaitu waktu Malaysia tolak 8 jam.

| Waktu Malaysia | Tulis sebagai |
|---|---|
| 9:07 pagi | `"7 1 * * *"` |
| 12:37 tengah hari | `"37 4 * * *"` |
| 8:07 malam | `"7 12 * * *"` |

GitHub kadang-kadang lewat 5–30 minit pada waktu sibuk. Itu perkara biasa.

## Peraturan penting

- Sistem ini guna API rasmi Meta dan hanya post ke akaun sendiri. Ia **tidak** buat
  auto-like, auto-follow atau komen di post orang lain, kerana itu melanggar peraturan
  Meta dan boleh menyebabkan akaun diban.
- Jangan post terlalu kerap. 3–5 post sehari sudah cukup.
- Semak post dari semasa ke semasa. Tuan tetap bertanggungjawab atas apa yang dipost.
