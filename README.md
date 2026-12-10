# 🎓 Sistem Verifikasi Ijazah Akademik Berbasis Blockchain

## 1. Deskripsi Proyek

Sistem Verifikasi Ijazah Akademik Berbasis Blockchain merupakan aplikasi yang dikembangkan untuk membantu proses penerbitan, pengelolaan, dan verifikasi keaslian ijazah akademik dengan memanfaatkan teknologi blockchain.

Aplikasi ini menggunakan Ethereum Smart Contract untuk menyimpan data ijazah sehingga informasi yang telah tercatat dapat diperiksa kembali melalui jaringan blockchain.

Tujuan utama pengembangan sistem ini adalah mengurangi risiko pemalsuan ijazah, meningkatkan transparansi data akademik, serta mempermudah proses verifikasi keaslian ijazah.

## 2. Tujuan Sistem

- Menerapkan teknologi blockchain dalam pengelolaan data ijazah akademik.
- Menyimpan informasi ijazah melalui Smart Contract.
- Mempermudah proses pemeriksaan keaslian ijazah.
- Menyediakan informasi kepemilikan ijazah berbasis NFT.
- Menampilkan informasi transaksi blockchain sebagai bukti aktivitas sistem.

## 3. Teknologi yang Digunakan

| Teknologi | Kegunaan |
|---|---|
| Python | Bahasa pemrograman utama |
| uv | Manajemen dependensi dan environment Python |
| Streamlit | Framework antarmuka aplikasi |
| Solidity | Bahasa pemrograman Smart Contract |
| Web3.py | Penghubung Python dengan blockchain |
| Hardhat | Menjalankan jaringan blockchain lokal |
| Ethereum | Jaringan blockchain yang digunakan |
| MetaMask | Menghubungkan wallet pengguna |
| OpenZeppelin ERC-721 | Implementasi standar NFT |
| ReportLab | Membuat dokumen ijazah PDF |
| QR Code | Membuat kode untuk menuju halaman verifikasi |

## 4. Alur Kerja Sistem

Secara umum, sistem memiliki alur kerja sebagai berikut:

1. **Menjalankan Blockchain:** Hardhat digunakan untuk menjalankan jaringan blockchain lokal sebagai tempat Smart Contract beroperasi.
2. **Menghubungkan Aplikasi:** Aplikasi Streamlit terhubung ke jaringan blockchain melalui Web3.py menggunakan RPC URL, ABI, dan alamat kontrak.
3. **Menghubungkan Wallet:** Pengguna dapat menghubungkan MetaMask untuk melihat alamat wallet dan memeriksa kesesuaian jaringan.
4. **Penerbitan Ijazah:** Admin memasukkan data lulusan melalui halaman Issue Certificate.
5. **Penyimpanan Data:** Data ijazah dikirim ke Smart Contract dan dicatat melalui transaksi blockchain. Proses penerbitan juga menghasilkan token NFT.
6. **Verifikasi Ijazah:** Pengguna memasukkan nomor ijazah untuk memeriksa keberadaan dan status keaslian data pada Smart Contract.
7. **Pengelolaan Ijazah:** Admin dapat melihat detail ijazah, mencabut ijazah yang tidak berlaku, serta mencetak dokumen ijazah dalam format PDF.

## 5. Penjelasan Setiap Halaman

### A. Dashboard

Dashboard merupakan halaman utama yang memberikan gambaran umum mengenai sistem.

Fungsi:

- Menampilkan ringkasan informasi ijazah.
- Menampilkan informasi koneksi blockchain.
- Menampilkan alamat Smart Contract.
- Memberikan akses menuju halaman pengelolaan dan verifikasi ijazah.

### B. Certificate List

Halaman ini digunakan untuk melihat daftar ijazah yang telah diterbitkan.

Fungsi:

- Menampilkan data ijazah yang tercatat pada blockchain.
- Memudahkan admin melihat informasi ijazah.
- Menjadi akses awal untuk memeriksa data lulusan.

### C. Issue Certificate

Halaman ini digunakan oleh admin untuk menerbitkan ijazah baru.

Data yang dimasukkan meliputi:

- Nama lulusan.
- Nomor Induk Mahasiswa (NIM).
- Program studi.
- Nomor ijazah.
- Tahun kelulusan.
- Alamat wallet pemilik ijazah.

Setelah data divalidasi, sistem mengirim transaksi ke Smart Contract untuk menyimpan data dan membuat token NFT.

### D. Certificate Detail

Halaman ini digunakan untuk melihat informasi lengkap suatu ijazah berdasarkan nomor ijazah.

Informasi yang ditampilkan meliputi:

- Nama lulusan.
- NIM.
- Program studi.
- Nomor ijazah.
- Tahun kelulusan.
- Status ijazah.
- Informasi token dan pemilik NFT.

### E. Verify Certificate

Halaman ini digunakan untuk memeriksa keaslian ijazah.

Fungsi:

- Memasukkan nomor ijazah yang ingin diperiksa.
- Memeriksa keberadaan data pada Smart Contract.
- Memeriksa apakah ijazah masih berlaku atau sudah dicabut.
- Menampilkan hasil verifikasi berupa status valid atau tidak valid.
- Menghasilkan QR Code yang mengarah ke halaman verifikasi.

QR Code mengarah ke tautan `?verify=NOMOR_IJAZAH`. Saat tautan dibuka, aplikasi langsung menampilkan halaman Verify Certificate dan menjalankan verifikasi secara otomatis.

### F. Wallet & Transaction

Halaman ini berkaitan dengan koneksi wallet dan informasi transaksi blockchain.

Fungsi:

- Menghubungkan MetaMask dengan aplikasi.
- Menampilkan alamat wallet.
- Memeriksa kesesuaian jaringan blockchain.
- Menampilkan informasi transaksi yang dilakukan melalui aplikasi.

Catatan: transaksi tulis (penerbitan dan pencabutan) ditandatangani oleh wallet admin melalui MetaMask di browser menggunakan `eth_sendTransaction`. `ADMIN_PRIVATE_KEY` di server hanya menjadi fallback untuk pengembangan lokal ketika wallet belum terhubung.

### G. Cabut Ijazah

Halaman ini digunakan admin untuk mencabut status berlaku suatu ijazah.

Fungsi:

- Memasukkan nomor ijazah.
- Memasukkan alasan pencabutan.
- Mengirim transaksi pencabutan ke Smart Contract.
- Menampilkan hasil transaksi pencabutan.

Ijazah yang telah dicabut akan memiliki status tidak valid ketika dilakukan pemeriksaan.

### H. Informasi NFT

Halaman ini digunakan untuk melihat informasi token NFT yang berkaitan dengan ijazah.

Fungsi:

- Mencari token berdasarkan nomor ijazah.
- Menampilkan Token ID.
- Menampilkan alamat wallet pemilik NFT.

### I. Cetak Ijazah

Halaman ini digunakan untuk menghasilkan dokumen ijazah dalam format PDF.

Fungsi:

- Mencari data ijazah berdasarkan nomor ijazah.
- Memeriksa status ijazah.
- Mengambil informasi lulusan dari Smart Contract.
- Menghasilkan dokumen PDF yang dapat diunduh.

### J. Riwayat Verifikasi

Halaman ini digunakan untuk menampilkan aktivitas verifikasi yang dilakukan selama sesi aplikasi berjalan.

Informasi yang ditampilkan meliputi:

- Waktu verifikasi.
- Nomor ijazah.
- Hasil verifikasi.
- Nomor blok saat pemeriksaan.

Catatan: riwayat verifikasi pada implementasi saat ini disimpan menggunakan session state Streamlit, sehingga belum menjadi penyimpanan permanen di blockchain.

## 6. Struktur Smart Contract

Smart Contract menggunakan Solidity dan standar ERC-721 dari OpenZeppelin.

Beberapa fungsi utama yang digunakan:

| Fungsi | Kegunaan |
|---|---|
| `tambahIjazah()` | Menerbitkan ijazah baru |
| `cekKeaslianData()` | Memeriksa keaslian data ijazah |
| `lihatDataIjazah()` | Mengambil informasi ijazah |
| `statusIjazah()` | Memeriksa status ijazah |
| `cabutIjazah()` | Mencabut status berlaku ijazah |
| `verifikasiIjazah()` | Melakukan verifikasi dan menghasilkan event |
| `getTokenId()` | Mengambil Token ID ijazah |
| `getOwner()` | Mengambil alamat pemilik NFT |
| `cetakIjazah()` | Memeriksa kesiapan ijazah untuk dicetak |

## 7. Cara Menjalankan Aplikasi

**Persyaratan**

Pastikan perangkat telah memiliki:

- Python.
- uv.
- Node.js dan npm.
- MetaMask.
- Hardhat.

**Langkah 1 — Clone Repository**

```bash
git clone https://github.com/zanaa1314/Project_Hasil_Kelompok1_Blockchain.git
cd Project_Hasil_Kelompok1_Blockchain
```

**Langkah 2 — Install Dependensi Python dengan uv**

```bash
uv sync
```

Perintah ini membuat/memperbarui `.venv` dan memasang dependensi sesuai `pyproject.toml` dan `uv.lock`. Jika perintah `uv` belum dikenali, buka terminal baru atau gunakan `py -m uv sync`.

Alternatif tanpa uv: `pip install -r requirements.txt`.

**Langkah 3 — Install Dependensi Hardhat**

```bash
npm install
```

**Langkah 4 — Siapkan Konfigurasi Environment**

Salin `.env.example` menjadi `.env`, kemudian isi:

- `RPC_URL` untuk jaringan yang dipakai, atau `SEPOLIA_RPC_URL` jika memakai Sepolia.
- `ADMIN_PRIVATE_KEY` dengan private key akun admin/deployer kontrak. Nama `DEPLOYER_PRIVATE_KEY` juga diterima sebagai fallback.

Alternatif untuk pengujian lokal: salin `.streamlit/secrets.toml.example` menjadi `.streamlit/secrets.toml`.

Urutan prioritas konfigurasi: Streamlit secrets, lalu environment variable, lalu file `.env`.

Konfigurasi opsional:

- `EVENT_FROM_BLOCK` untuk membatasi pencarian event mulai block tertentu.
- `APP_BASE_URL` untuk alamat dasar QR Code.
- `CONTRACT_ADDRESS` untuk override alamat kontrak dari `deployment.json`.
- `ETHERSCAN_API_KEY` untuk verifikasi kontrak di Sepolia Etherscan.
- `LOG_RPC_URL` untuk RPC khusus pembacaan event `eth_getLogs`.

Aplikasi memilih RPC secara otomatis berdasarkan `chainId` pada `deployment.json`. Jika RPC terhubung ke chain yang berbeda, aplikasi akan menampilkan error dan berhenti.

Catatan keamanan: jangan commit file `.env` atau `.streamlit/secrets.toml` yang berisi private key asli. Keduanya sudah masuk `.gitignore`.

**Langkah 5 — Jalankan Hardhat Local Node (untuk pengembangan lokal)**

```bash
npx hardhat node
```

Hardhat akan menjalankan jaringan blockchain lokal dengan alamat RPC:

```text
http://127.0.0.1:8545
```

Jaringan lokal menggunakan Chain ID `31337`.

**Langkah 6 — Deploy Smart Contract**

Untuk jaringan lokal:

```bash
npx hardhat run scripts/deploy.js --network localhost
```

Untuk Sepolia:

```bash
npx hardhat run scripts/deploy.js --network sepolia
```

Script deployment akan memperbarui `deployment.json` dengan alamat kontrak, nama network, chain ID, block deployment, dan alamat admin yang sebenarnya.

Verifikasi kontrak di Sepolia Etherscan (disarankan):

1. Isi `ETHERSCAN_API_KEY` pada `.env`.
2. Jalankan:

```bash
npx hardhat run scripts/verify.js --network sepolia
```

atau gunakan shortcut `npm run verify:sepolia`.

**Langkah 7 — Jalankan Streamlit**

Buka terminal baru, kemudian jalankan:

```bash
uv run streamlit run app.py
```

Aplikasi dapat diakses melalui browser pada alamat lokal yang ditampilkan oleh Streamlit.

Transaksi tulis (penerbitan/pencabutan) akan meminta tanda tangan wallet admin melalui MetaMask. `ADMIN_PRIVATE_KEY` di server hanya menjadi fallback untuk pengembangan lokal ketika wallet belum terhubung.

**Langkah 8 — Jalankan Test Smart Contract (opsional)**

```bash
npx hardhat test test/SistemVerifikasiIjazah.js
```

## 8. Deploy Online ke Streamlit Community Cloud

Aplikasi membaca konfigurasi dari Streamlit secrets, environment variable, lalu `.env`. Di Streamlit Community Cloud, gunakan menu Secrets.

**Langkah 1 — Siapkan repository GitHub**

Pastikan file rahasia tidak ikut ter-commit:

- `.env`
- `.streamlit/secrets.toml`
- `node_modules/`
- `artifacts/`
- `cache/`

File yang perlu ada di repository antara lain `app.py`, `requirements.txt`, `runtime.txt`, `deployment.json`, `contracts/SistemVerifikasiIjazah.sol`, `contracts/contract.json`, `hardhat.config.js`, `scripts/`, dan `test/`.

`contracts/contract.json` adalah salinan ABI yang di-commit karena folder `artifacts/` di-gitignore. Aplikasi otomatis memakai file ini sebagai fallback saat berjalan di Streamlit Community Cloud.

Kemudian jalankan:

```bash
git add .
git commit -m "Siapkan deploy Streamlit Community Cloud"
git push origin main
```

**Langkah 2 — Buat aplikasi Streamlit**

1. Buka <https://share.streamlit.io> dan login dengan GitHub.
2. Pilih **Create app**.
3. Pilih repository, branch `main`, dan entry point `app.py`.
4. Buka pengaturan Secrets, lalu isi:

```toml
SEPOLIA_RPC_URL = "https://eth-sepolia.g.alchemy.com/v2/API_KEY_ANDA"
APP_BASE_URL = "https://nama-aplikasi.streamlit.app"
```

`APP_BASE_URL` dipakai agar QR Code mengarah ke aplikasi online, bukan localhost.

Jangan mengisi `ADMIN_PRIVATE_KEY` pada Secrets Streamlit Community Cloud. Transaksi tulis ditandatangani oleh wallet admin melalui MetaMask di browser.

Panduan lengkap deploy, termasuk cara membuat API key Alchemy/Infura dan Etherscan, ada di `DEPLOY_STREAMLIT.md`.

5. Klik **Deploy** dan tunggu proses instalasi selesai.

**Langkah 3 — Uji aplikasi online**

1. Buka URL aplikasi dari browser lain.
2. Pastikan halaman Dashboard, Certificate List, dan Verify Certificate dapat membaca kontrak Sepolia.
3. Hubungkan MetaMask menggunakan wallet admin pada jaringan Sepolia.
4. Uji penerbitan dan pencabutan ijazah. MetaMask akan meminta tanda tangan transaksi.
5. Periksa transaction hash pada Sepolia Etherscan.

Catatan: `runtime.txt` menentukan versi Python yang dipakai Streamlit Community Cloud. Jika platform mengabaikannya, sesuaikan versi Python pada pengaturan aplikasi.

## 9. Konfigurasi MetaMask

Untuk pengembangan lokal, gunakan konfigurasi Hardhat berikut:

| Pengaturan | Nilai |
|---|---|
| Network Name | Hardhat Local |
| RPC URL | `http://127.0.0.1:8545` |
| Chain ID | `31337` |
| Currency Symbol | ETH |

Untuk aplikasi online, gunakan jaringan Sepolia:

| Pengaturan | Nilai |
|---|---|
| Network Name | Sepolia |
| RPC URL | RPC Sepolia dari penyedia |
| Chain ID | `11155111` |
| Currency Symbol | ETH |
| Block Explorer | `https://sepolia.etherscan.io` |

Gunakan akun pengujian Hardhat untuk kebutuhan pengembangan lokal. Jangan menggunakan akun atau private key utama untuk pengujian.

Jaringan MetaMask harus sama dengan `chainId` pada `deployment.json`. Aplikasi akan meminta MetaMask berpindah jaringan jika belum sesuai.

Transaksi tulis ditandatangani oleh wallet admin melalui MetaMask di browser. Aplikasi hanya membangun calldata dan mengirim permintaan `eth_sendTransaction`; private key wallet pengguna tidak pernah dikirim ke server.

## 10. Catatan Pengembangan

Beberapa hal yang perlu diperhatikan:

- Dependensi Python dikelola dengan uv. Jalankan `uv sync` setelah mengubah `pyproject.toml`, dan gunakan `uv run ...` untuk menjalankan perintah Python.
- `deployment.json` menjadi sumber kebenaran untuk alamat kontrak, network, chain ID, block deployment, dan alamat admin.
- `contracts/contract.json` adalah fallback ABI yang di-commit karena `artifacts/` di-gitignore dan tidak tersedia di Streamlit Community Cloud. Setelah mengubah kontrak, jalankan `npm run compile && npm run export-abi` agar fallback ABI ikut diperbarui.
- Konfigurasi dibaca dari Streamlit secrets, lalu environment variable, lalu `.env`.
- `LOG_RPC_URL` (opsional) dipakai khusus untuk membaca event `eth_getLogs`. Jika RPC utama membatasi rentang blok (misalnya Alchemy Free tier maksimal 10 blok), aplikasi otomatis mencoba RPC publik Sepolia sebagai cadangan. Biarkan kosong jika belum yakin dengan nilainya.
- Pesan error yang tampil di aplikasi tidak menampilkan URL RPC lengkap, sehingga API key tidak bocor ke halaman publik.
- Jaringan Hardhat lokal digunakan untuk kebutuhan pengembangan dan pengujian; Sepolia dapat dipakai dengan mengisi konfigurasi pada `.env` atau Streamlit secrets.
- Data blockchain lokal dapat berubah atau hilang ketika jaringan lokal dibuat ulang.
- Alamat kontrak diperbarui otomatis oleh `scripts/deploy.js` setiap kali deployment dilakukan.
- `ADMIN_PRIVATE_KEY` bersifat opsional. Tanpa kunci tersebut, halaman verifikasi, daftar, detail, NFT, dan cetak tetap dapat dibaca. Penerbitan dan pencabutan tetap dapat dilakukan melalui MetaMask jika wallet admin terhubung.
- Pada Sepolia, pencarian event dari block 0 dapat ditolak oleh penyedia RPC. Isi `EVENT_FROM_BLOCK` atau pastikan `deploymentBlock` tersimpan pada `deployment.json`.
- Hash dokumen PDF dihitung pada sisi aplikasi dan belum disimpan sebagai data permanen di Smart Contract.
- Riwayat verifikasi saat ini masih bersifat sementara selama sesi aplikasi berjalan.
- QR Code menggunakan `APP_BASE_URL` (default `http://localhost:8501`). Untuk aplikasi online, atur ke URL Streamlit Community Cloud.
- Test smart contract dapat dijalankan dengan `npx hardhat test test/SistemVerifikasiIjazah.js`.
- Verifikasi kontrak Sepolia dapat dijalankan dengan `npx hardhat run scripts/verify.js --network sepolia` setelah mengisi `ETHERSCAN_API_KEY`.
- Kode demonstrasi lama (rantai blok SHA-256, consensus, wrapper Web3) disimpan di folder `legacy/` dan tidak dipakai oleh aplikasi utama.

## 11. Penutup

Sistem Verifikasi Ijazah Akademik Berbasis Blockchain dikembangkan sebagai implementasi pemanfaatan teknologi blockchain dalam bidang pendidikan, khususnya untuk meningkatkan transparansi dan mempermudah pemeriksaan keaslian ijazah akademik.

Melalui integrasi Smart Contract, Web3.py, Streamlit, dan NFT, sistem ini diharapkan dapat menjadi salah satu alternatif pengelolaan dan verifikasi dokumen akademik secara digital.

---

- Project: Sistem Verifikasi Ijazah Akademik Berbasis Blockchain
- Framework: Streamlit
- Blockchain: Ethereum (Sepolia / Hardhat Local Network)
- Smart Contract: Solidity - ERC-721
