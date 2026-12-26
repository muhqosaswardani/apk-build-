# KONTEKS PROYEK: Navigasi Mi Band 10 (baca dulu)
Pemilik: Qosas. Pemakaian pribadi. Hanya punya HP (Android 16), tanpa komputer. Sudah punya akun GitHub.
Jawab dalam Bahasa Indonesia, ringkas, hasil siap pakai.

## Produk
APK Android + quick app Vela (.rpk) di Mi Band 10, layar 212x520.
- Rute diatur di aplikasi sendiri (peta OSM) DAN bisa ikut Google Maps; aplikasi sendiri dikerjakan dulu.
- Kendaraan: motor, sepeda, jalan kaki, mobil.
- Tampilan bisa diganti: peta berjalan + panah besar <-> panah + jarak saja.
- Wajib v1: getar sebelum belok, kecepatan + jam, jarak & perkiraan tiba, hitung ulang rute otomatis.
- Mi Fitness harus TETAP jalan. Jika jalur itu gagal: cari alternatif dulu, jangan langsung menurunkan fitur.

## Teknis (yang sudah diketahui, cek ulang)
- Basis: https://github.com/muliaabdi/navil (MIT, pertahankan lisensi). Untuk Band 9 (192x490), Bluetooth SPP + authKey; README minta Mi Fitness dihentikan.
- Contekan Band 10: https://github.com/HuEnming/mi-band-nav (folder band-app-10; peta Amap; belum dites di Band 10 asli). Cek lisensinya sebelum menyalin.
- Referensi lain: https://github.com/VectorNguyen/miband-navigation (Band 9), https://github.com/batareya16/MiWearBridge (modul LSPosed, kemungkinan butuh root).
- G Navigation disebut pemilik bisa jalan bersama Mi Fitness. Caranya BELUM diketahui.
- Build: GitHub Actions. Lingkungan chat Claude tidak bisa mengunduh library Android dari server Google.
- Upload dari HP: unggah source.zip + satu file workflow yang mengekstrak lalu build (agar folder tidak diunggah satu-satu). Repo dibuat private.
- Simpan kunci tanda tangan APK sebagai GitHub Secret agar update bisa menimpa versi lama.

## Keamanan
authKey dan folder Download/wearablelog TIDAK boleh ditempel ke chat atau di-commit. Aplikasi membacanya lokal di HP.


## TAHAP 1: riset-koneksi
Tujuan: buktikan HP bisa mengirim data ke Mi Band 10 saat Mi Fitness aktif.
1. Riset cara G Navigation dan proyek referensi: jalur resmi interconnect (lewat Mi Fitness; biasanya perlu nama paket & tanda tangan sama serta izin Xiaomi), cara pasang .rpk tanpa komputer, dan kebutuhan authKey.
2. Jelaskan pilihan beserta risikonya, minta pemilik memilih. Jangan pakai cara yang butuh root tanpa persetujuan.
3. Buat APK uji + rpk "halo" dan workflow GitHub Actions.
Lulus jika: teks dari HP tampil di band, Mi Fitness tetap tersambung.
Jika gagal: tulis penyebabnya, cari alternatif, diskusikan.

## TAHAP 2: panah-rute
Syarat: Tahap 1 lulus.
1. Cari tujuan (Nominatim) dan rute. Kandidat: Valhalla publik FOSSGIS (punya mode motor, mobil, sepeda, jalan kaki). Patuhi batas pemakaian server publik OSM.
2. GPS realtime, tetap jalan saat layar HP mati (foreground service, izin Android 16).
3. Band: panah besar, jarak belok, kecepatan, jam, sisa jarak, perkiraan tiba.
4. Getar sebelum belok (default 50 m dan 25 m), tombol simulasi.
Lulus jika: simulasi dan satu uji jalan menampilkan arah serta getar dengan benar.

## TAHAP 3: peta-berjalan
Syarat: Tahap 2 lulus.
1. Peta gelap OSM mengikuti arah jalan, garis rute, posisi; render di HP, kirim ke band (212x520). Sertakan atribusi OpenStreetMap dan cache tile.
2. Tombol ganti mode peta <-> panah saja.
3. Ukur jeda update dan boros baterai; turunkan frame rate/resolusi bila perlu.
Lulus jika: peta bergerak cukup lancar saat uji jalan.

## TAHAP 4: final
Syarat: Tahap 3 lulus.
1. Hitung ulang rute otomatis bila keluar jalur.
2. Mode Google Maps: baca notifikasi navigasi (arah + jarak) dan tampilkan peta posisi. Garis rute Google tidak tersedia dari notifikasi.
3. Sambung ulang otomatis, pesan error jelas, ikon, APK release.
Lulus jika: dipakai satu perjalanan penuh tanpa putus. Uji pasang/atur sebelum berkendara, jangan mengoperasikan sambil jalan.

## Aturan kerja dan serah hasil
- Satu chat mengerjakan satu tahap (lanjutkan di chat baru bila limit). Lihat STATUS untuk tahu posisi terakhir.
- Jangan mengaku berhasil sebelum pemilik mengetes di perangkat.
- Setiap ada hasil build (atau sebelum chat habis), kirim:
  1. SATU ZIP `navmiband-proyek.zip`: PRD.md ini dengan STATUS terbaru + source/ + hasil/.
  2. File hasil TERPISAH (APK, rpk, workflow) agar bisa langsung dites tanpa ekstrak.
- APK yang dirakit GitHub Actions diunduh pemilik dari GitHub (buat workflow menerbitkannya sebagai Release, bukan artifact ZIP). Claude hanya bisa memasukkannya ke ZIP proyek bila pemilik mengunggahnya.

## STATUS
Posisi: Tahap 1, tes A (pasang rpk) menunggu hasil.
Temuan: (1) interconnect resmi butuh nama paket + tanda tangan sama; menurut MiWearBridge juga butuh otorisasi Xiaomi. (2) Notify for Xiaomi (berbayar) bisa memasang rpk dan punya library interconnect sendiri; hidup bersama Mi Fitness belum dipastikan. (3) AstroBox butuh login akun Mi. (4) Cara G Navigation belum diketahui.
Belum dibuat: APK pengirim teks, workflow GitHub.
Keputusan: tanpa Notify. Tes pakai APK Navil (dirakit via .github/workflows/build.yml) dengan navil.rpk diganti rpk tes (paket com.bandnav.band). Mi Fitness dihentikan sementara hanya untuk tes ini.

## PROGRES (26 Des 2026)
- Repo: https://github.com/muhqosaswardani/apk-build- (public). Semua progres disimpan di sini.
- Sudah: rpk tes (navil.rpk), source band, PRD.
- Belum: .github/workflows/build.yml (salinan ada di ci/build.yml; push ditolak karena token tanpa izin Workflows). Setelah izin ditambah: salin, push, cek Actions, ambil NavTes.apk dari Releases.
- Jangan pernah commit token atau authKey.
- Build sukses (26 Des): NavTes.apk di Releases tes-1, berisi rpk tes. Workflow aktif (on push). Menunggu tes di perangkat.
- Band 10: kunci ada di log Mi Fitness sebagai JSON "encryptKey". Picker ZIP diperbaiki, menunggu tes.

## Aturan rilis (wajib)
- Setiap APK yang diserahkan ke pemilik harus ditandatangani ulang dengan keystore tetap dari file KONTEKS (apksigner sign), agar bisa langsung update tanpa hapus. Jangan buat keystore baru dan jangan commit keystore.
- Nama paket tetap com.bandnav.android.
- Setiap perubahan: perbarui PRD.md (progres) di repo, lalu kirim ulang KONTEKS terbaru.
- Mulai v5 memakai kunci tetap (isinya sama dengan v4).
- v6: MAC diambil otomatis dari perangkat Bluetooth terpasang; tombol disusun ke bawah. Uji verifikasi dengan Mi Fitness aktif.
- v7 (26 Des): transport BLE menggantikan SPP, build tes-6 sukses. APK yang dipasang adalah hasil tanda tangan ulang (kunci tetap di file KONTEKS), bukan yang di Releases. Menunggu tes perangkat dengan Mi Fitness aktif.
- v15 (26 Des): ci/halus.py berisi Tahap 2-4 sudah di repo, build tes-13 sukses, APK ditandatangani ulang (NavTes-v15.apk). Belum dites di perangkat.
- v16 (26 Des): kamera HP halus + heading-up (tes-14, NavTes-v16.apk), belum dites. Belum dikerjakan: animasi halus di band (ubah source rpk 212x520; sumbernya perlu disusun ulang ke repo).
