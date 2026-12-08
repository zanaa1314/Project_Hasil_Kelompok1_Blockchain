# Panduan Deploy Streamlit Community Cloud

Panduan ini khusus untuk project **Sistem Verifikasi Ijazah Akademik**. Bagian paling penting: **`.env` hanya dipakai saat menjalankan aplikasi di komputer sendiri. Di Streamlit Community Cloud, `.env` tidak dipakai sama sekali — gunakan menu Secrets.**

## Ringkasan: `.env` vs Secrets

| Tempat aplikasi berjalan | Cara mengisi konfigurasi | File yang dipakai | Ikut di-commit? |
|---|---|---|---|
| Komputer lokal | File `.env` di root project | `.env` | Tidak (gitignored) |
| Streamlit Community Cloud | Menu **Settings > Secrets** di dashboard Streamlit | Tidak ada file `.env` | Tidak (disimpan di Streamlit) |

Urutan prioritas yang dibaca `app.py`:

1. Streamlit Secrets
2. Environment variable
3. File `.env`

Jadi kalau aplikasi sudah online, isi Secrets. Kalau dijalankan lokal, cukup `.env`.

---

## 1. Mengisi `.env` untuk lokal

### 1.1 Buat file `.env`

Di PowerShell, dari folder project:

```powershell
Copy-Item .env.example .env
notepad .env
```

Atau buka folder project di VS Code, lalu copy `.env.example` menjadi `.env`.

File `.env` sudah masuk `.gitignore`, jadi tidak akan ikut ter-commit.

### 1.2 Format penulisan `.env`

Gunakan format `KEY=nilai`, satu baris satu variabel:

```env
SEPOLIA_RPC_URL=https://eth-sepolia.g.alchemy.com/v2/API_KEY_ANDA
```

Aturan praktis:

- Jangan memberi spasi di sekitar tanda `=`.
- Tanda kutip tidak wajib. Kalau memakai kutip, keduanya harus sama: `"..."` atau `'...'`.
- Komentar diawali `#`.
- Jangan menulis `export` (walaupun loader mendukungnya).
- Jangan menaruh private key asli di file yang akan di-commit.

### 1.3 Isi minimal untuk Sepolia

Cukup isi RPC Sepolia:

```env
SEPOLIA_RPC_URL=https://eth-sepolia.g.alchemy.com/v2/API_KEY_ANDA
```

Cara mendapatkan RPC dibahas langkah demi langkah di [bagian 2](#2-cara-mendapatkan-api-key): daftar Alchemy atau Infura, buat aplikasi network **Ethereum Sepolia**, lalu copy **HTTPS RPC URL**.

Alternatif RPC publik (tanpa API key, kuota terbatas):

```env
SEPOLIA_RPC_URL=https://ethereum-sepolia-rpc.publicnode.com
```

Penting: jangan mengisi `RPC_URL` dan `SEPOLIA_RPC_URL` sekaligus untuk Sepolia. Aplikasi membaca `RPC_URL` lebih dulu, jadi `RPC_URL` akan menang.

### 1.4 Kalau memakai Hardhat lokal

Untuk pengembangan lokal dengan `npx hardhat node`:

```env
RPC_URL=http://127.0.0.1:8545
```

Pastikan `deployment.json` juga berisi hasil deploy lokal (chain `31337`). Jangan mencampur RPC lokal dengan `deployment.json` Sepolia.

### 1.5 Private key admin (opsional)

Bagian ini **tidak wajib** kalau transaksi tulis akan ditandatangani MetaMask.

Untuk deploy kontrak lewat Hardhat, `hardhat.config.js` memakai:

```env
DEPLOYER_PRIVATE_KEY=0xPRIVATE_KEY_AKUN_DEPLOYER
```

Untuk fallback transaksi tulis di server lokal, aplikasi memakai:

```env
ADMIN_PRIVATE_KEY=0xPRIVATE_KEY_AKUN_ADMIN
```

Aturan:

- `ADMIN_PRIVATE_KEY` dibaca lebih dulu, lalu `DEPLOYER_PRIVATE_KEY`.
- Isi hanya dengan akun admin/deployer kontrak.
- Jangan pernah mengirim private key ke server Streamlit Cloud.
- Kalau hanya memakai MetaMask, biarkan kosong.

### 1.6 Etherscan (untuk verifikasi kontrak)

```env
ETHERSCAN_API_KEY=API_KEY_ETHERSCAN
```

Dipakai hanya saat menjalankan:

```powershell
npx hardhat run scripts/verify.js --network sepolia
```

Cara membuat key ini ada di [bagian 2.4](#24-api-key-etherscan).

### 1.7 Variabel opsional

```env
# URL aplikasi untuk QR Code
APP_BASE_URL=http://localhost:8501

# Mulai pencarian event dari block deployment Sepolia
EVENT_FROM_BLOCK=12293449

# Override alamat kontrak dari deployment.json
CONTRACT_ADDRESS=0x234B5838d52Cbb92EA1720777b193f9f0DDdE70A
```

`APP_BASE_URL` tidak boleh diakhiri garis miring. Aplikasi akan menghapusnya otomatis.

### 1.8 Contoh `.env` lengkap untuk lokal + MetaMask

```env
# RPC Sepolia
SEPOLIA_RPC_URL=https://eth-sepolia.g.alchemy.com/v2/API_KEY_ANDA

# QR Code lokal
APP_BASE_URL=http://localhost:8501

# Event mulai dari block deployment
EVENT_FROM_BLOCK=12293449

# Opsional untuk deploy/verifikasi
# DEPLOYER_PRIVATE_KEY=0x...
# ETHERSCAN_API_KEY=...

# Tidak perlu kalau memakai MetaMask
# ADMIN_PRIVATE_KEY=0x...
```

### 1.9 Uji lokal

```powershell
uv run streamlit run app.py
```

Yang harus terlihat:

- Sidebar menampilkan **Chain ID 11155111** dan network **Sepolia**.
- Dashboard bisa membaca kontrak.
- Tombol **Hubungkan MetaMask** muncul.
- Kalau wallet admin terhubung, menu Issue Certificate dan Cabut Ijazah aktif.

---

## 2. Cara mendapatkan API key

Project ini hanya membutuhkan **dua** API key. Keduanya gratis dan bukan private key wallet.

| Variabel | Didapat dari | Dipakai untuk | Wajib? |
|---|---|---|---|
| `SEPOLIA_RPC_URL` | Alchemy atau Infura | Menghubungkan aplikasi ke jaringan Sepolia | Wajib |
| `ETHERSCAN_API_KEY` | Etherscan | Verifikasi source code kontrak | Opsional |

Private key (`DEPLOYER_PRIVATE_KEY` / `ADMIN_PRIVATE_KEY`) **bukan** API key. Itu dibuat oleh wallet (MetaMask), bukan didaftarkan di website.

### 2.1 API key RPC dari Alchemy

1. Buka [https://www.alchemy.com/](https://www.alchemy.com/) lalu klik **Sign up** (bisa pakai email atau akun Google).
2. Setelah login, buka **Dashboard** → **Apps** → **Create new app**.
3. Isi:
   - **Name**: `ijazah-sepolia` (bebas)
   - **Chain**: **Ethereum**
   - **Network**: **Ethereum Sepolia**
4. Klik **Create app**.
5. Pada kartu aplikasi, klik **API Key** atau **View details**, lalu copy **HTTPS** URL.

Bentuk URL-nya seperti ini (bagian `xxxxx` adalah API key Anda):

```env
SEPOLIA_RPC_URL=https://eth-sepolia.g.alchemy.com/v2/xxxxx
```

Tempel utuh sebagai nilai `SEPOLIA_RPC_URL`. Jangan hanya menyalin bagian `xxxxx`.

Kalau tombol copy tidak ada, klik **Endpoints** lalu pilih **HTTPS** pada daftar endpoint.

Catatan penting untuk Alchemy Free tier: paket gratis membatasi `eth_getLogs` maksimal **10 blok** per permintaan, sehingga halaman daftar ijazah bisa lambat atau memakai RPC cadangan. Aplikasi sudah otomatis beralih ke RPC publik saat hal ini terjadi, tetapi hasil paling stabil didapat dengan **Infura** (bagian 2.2) atau dengan mengisi `LOG_RPC_URL`.

### 2.2 API key RPC dari Infura (alternatif)

1. Buka [https://www.infura.io/](https://www.infura.io/) lalu **Sign up**.
2. Buka **Dashboard** → **API Keys** → **Create new API key**.
3. Beri nama, lalu copy key yang muncul.
4. Aktifkan network **Sepolia** kalau diminta memilih network.

URL-nya memakai format:

```env
SEPOLIA_RPC_URL=https://sepolia.infura.io/v3/xxxxx
```

Pilih salah satu saja: Alchemy **atau** Infura. Tidak perlu keduanya.

### 2.3 Kalau tidak mau mendaftar (RPC publik)

Ada endpoint publik tanpa API key, cocok untuk uji coba singkat:

```env
SEPOLIA_RPC_URL=https://ethereum-sepolia-rpc.publicnode.com
```

Keterbatasan: lebih lambat, kuota dan reliabilitas tidak dijamin, kadang menolak permintaan berat. Untuk demo di depan kelas atau deploy Streamlit Cloud, tetap gunakan Alchemy/Infura.

### 2.4 API key Etherscan

Etherscan sekarang memakai **API V2**, jadi satu key bisa dipakai untuk banyak jaringan termasuk Sepolia.

1. Buka [https://etherscan.io/register](https://etherscan.io/register) lalu buat akun (verifikasi email).
2. Login, lalu buka [https://etherscan.io/myapikey](https://etherscan.io/myapikey).
3. Klik **Add** / **Create a new API key**.
4. Beri nama, misalnya `hardhat-ijazah`.
5. Copy key yang muncul (bentuknya campuran huruf dan angka, sekitar 34 karakter).

Simpan di `.env`:

```env
ETHERSCAN_API_KEY=API_KEY_ETHERSCAN
```

Catatan:

- Key ini hanya untuk verifikasi dan membaca data kontrak. Tidak bisa memindahkan dana.
- Kalau muncul pesan `Invalid API Key` atau `deprecated V1 endpoint`, pastikan key dibuat di akun Etherscan (bukan Etherscan Sepolia lama) dan `hardhat.config.js` sudah memakai API V2.
- Verifikasi kontrak bersifat opsional. Aplikasi tetap berjalan tanpa key ini.

### 2.5 API key apa yang TIDAK perlu

- **Streamlit Community Cloud**: tidak ada API key. Anda hanya login dengan GitHub.
- **GitHub**: tidak perlu personal access token kalau memakai `git push` biasa atau halaman web.
- **MetaMask**: tidak ada API key. Wallet cukup dihubungkan lewat tombol **Hubungkan MetaMask**.

### 2.6 Key mana ditaruh di mana

| Variabel | `.env` (lokal) | Secrets Streamlit Cloud |
|---|---|---|
| `SEPOLIA_RPC_URL` | Ya | Ya (wajib) |
| `ETHERSCAN_API_KEY` | Ya, kalau mau verifikasi kontrak | Tidak perlu |
| `DEPLOYER_PRIVATE_KEY` | Ya, hanya untuk deploy kontrak | **Jangan** |
| `ADMIN_PRIVATE_KEY` | Opsional, fallback lokal | **Jangan** |

Kalau sebuah key sudah dimasukkan ke Secrets Cloud, tidak perlu lagi menaruhnya di `.env` untuk aplikasi online. `.env` hanya dibaca saat aplikasi berjalan di komputer sendiri.

### 2.7 Keamanan

- API key RPC dan Etherscan **tidak bisa** dipakai mencuri dana wallet. Tetap jangan dipublikasikan, karena kuota Anda bisa dipakai orang lain.
- Private key (`0x` diikuti 64 karakter) **tidak boleh** ditempel di chat, screenshot, README, atau Secrets Cloud. Siapa pun yang memilikinya bisa menguras wallet.
- Kalau sebuah API key tidak sengaja ter-commit ke GitHub, hapus key tersebut di dashboard penyedia lalu buat yang baru. Menghapus file saja tidak cukup karena riwayat Git masih menyimpannya.

---

## 3. Deploy ke Streamlit Community Cloud

### 3.1 Push project ke GitHub

Streamlit Cloud mengambil kode dari GitHub, bukan dari komputer lokal.

```powershell
git add .
git commit -m "Siapkan deploy Streamlit Community Cloud"
git push origin main
```

Pastikan yang ikut ter-commit:

- `app.py`
- `requirements.txt`
- `runtime.txt`
- `deployment.json`
- `contracts/contract.json`
- `contracts/SistemVerifikasiIjazah.sol`
- `hardhat.config.js`
- `scripts/`
- `test/`

Pastikan yang **tidak** ikut ter-commit:

- `.env`
- `.streamlit/secrets.toml`
- `node_modules/`
- `artifacts/`
- `cache/`

Cek cepat:

```powershell
git ls-files | Select-String "\.env$|secrets\.toml$"
```

Kalau tidak ada output, berarti aman.

### 3.2 Buat aplikasi di Streamlit Cloud

1. Buka [https://share.streamlit.io](https://share.streamlit.io).
2. Login dengan akun GitHub.
3. Klik **Create app**.
4. Pilih repository project ini.
5. Branch: `main`.
6. Main file path: `app.py`.
7. Buka **Advanced settings** kalau perlu mengatur Python version. Project ini memakai `runtime.txt` dengan `python-3.12`.
8. Buka bagian **Secrets**.

### 3.3 Isi Secrets (bukan `.env`)

Di menu Secrets, tempel format TOML berikut:

```toml
SEPOLIA_RPC_URL = "https://eth-sepolia.g.alchemy.com/v2/API_KEY_ANDA"
APP_BASE_URL = "https://nama-aplikasi.streamlit.app"
```

Opsional:

```toml
# CONTRACT_ADDRESS = "0x234B5838d52Cbb92EA1720777b193f9f0DDdE70A"
# EVENT_FROM_BLOCK = 12293449
```

Yang **jangan** diisi di Cloud:

```toml
# Jangan isi ini di Streamlit Community Cloud
# ADMIN_PRIVATE_KEY = "..."
# DEPLOYER_PRIVATE_KEY = "..."
```

Transaksi tulis di Cloud ditandatangani MetaMask di browser, bukan private key server.

Catatan format TOML:

- String wajib memakai tanda kutip: `"..."`.
- Tidak memakai `KEY=nilai` seperti `.env`; TOML memakai `KEY = "nilai"`.
- Jangan menyalin isi `.env` mentah-mentah ke Secrets.

### 3.4 Deploy

1. Klik **Deploy**.
2. Tunggu instalasi `requirements.txt` selesai.
3. Buka URL aplikasi yang diberikan.
4. Kalau ada error, buka **Manage app > Logs**.

### 3.5 Uji setelah online

1. Buka aplikasi dari browser lain.
2. Pastikan Dashboard dan Certificate List bisa membaca kontrak Sepolia.
3. Klik **Hubungkan MetaMask**.
4. Gunakan wallet admin: `0x915C31ff84361d00e0419f65a28563BEca636a7c`.
5. Pastikan MetaMask berada di jaringan **Sepolia**.
6. Uji terbitkan ijazah.
7. Setujui transaksi di MetaMask.
8. Periksa transaction hash di [Sepolia Etherscan](https://sepolia.etherscan.io/).

Kalau QR Code masih mengarah ke `localhost`, berarti `APP_BASE_URL` di Secrets belum diisi atau belum disimpan.

---

## 4. Verifikasi kontrak di Sepolia Etherscan

Kontrak saat ini:

- Address: `0x234B5838d52Cbb92EA1720777b193f9f0DDdE70A`
- Chain ID: `11155111`
- Deployment block: `12293449`
- Admin: `0x915C31ff84361d00e0419f65a28563BEca636a7c`

Langkah verifikasi:

1. Isi `.env`:

```env
ETHERSCAN_API_KEY=API_KEY_ETHERSCAN
```

2. Jalankan:

```powershell
npx hardhat run scripts/verify.js --network sepolia
```

atau:

```powershell
npm run verify:sepolia
```

3. Buka halaman kontrak di Sepolia Etherscan dan cek tab **Contract**.

Kalau belum punya API key, buat di [https://etherscan.io/myapikey](https://etherscan.io/myapikey).

Catatan: setelah muncul `Successfully submitted source code ... Waiting for verification result`, Hardhat menunggu antrean Etherscan. Biasanya 30 detik sampai beberapa menit, kadang lebih lama saat antrean padat. Selama source code sudah ter-submit, kontrak tetap akan terverifikasi walau terminal terlihat menggantung. Cek hasilnya di halaman **Contract** (harus ada centang hijau *Contract Source Code Verified*).

---

## 5. Troubleshooting

| Pesan / masalah | Penyebab umum | Solusi |
|---|---|---|
| `RPC URL belum diatur` di aplikasi online | Streamlit Cloud **tidak membaca `.env`** | Isi `SEPOLIA_RPC_URL` di **Settings > Secrets**, simpan, lalu Reboot app |
| `RPC URL belum diatur` di lokal | `.env` tidak ada, salah nama file, atau nilainya kosong | Pastikan file bernama `.env` (bukan `.env.txt`) di folder yang sama dengan `app.py` |
| `Jaringan tidak cocok` | RPC bukan Sepolia, atau `deployment.json` bukan Sepolia | Samakan RPC dan `deployment.json` |
| `File ABI tidak ditemukan` | `contracts/contract.json` tidak ada | Commit file tersebut, atau jalankan `npx hardhat compile` lalu `npm run export-abi` |
| `Gagal membaca event penerbitan: 400 ... block range` | Alchemy Free tier membatasi `eth_getLogs` maksimal 10 blok | Aplikasi otomatis memakai RPC cadangan. Untuk hasil stabil, pakai Infura atau isi `LOG_RPC_URL` |
| Tulisan kecil "Transaksi tulis ditandatangani wallet admin melalui MetaMask" di sidebar | Normal di Cloud, artinya tidak ada private key di server | Tidak perlu tindakan; hubungkan wallet admin lewat MetaMask |
| MetaMask tidak ditemukan | Extension tidak aktif / browser tidak mendukung | Buka di Chrome/Brave/Firefox dengan MetaMask aktif |
| Transaksi ditolak | Wallet bukan admin, jaringan salah, atau user menolak | Ganti ke wallet admin dan jaringan Sepolia |
| QR Code mengarah ke localhost | `APP_BASE_URL` belum diisi | Isi dengan URL aplikasi Streamlit Cloud |
| `uv` tidak dikenali | PATH terminal belum diperbarui | Pakai `py -m uv ...` atau buka terminal baru |
| Deploy Streamlit gagal | Path `app.py`, `requirements.txt`, atau Python version salah | Cek log deploy dan pastikan entry point `app.py` |
| Halaman kosong setelah deploy | Secrets belum disimpan | Buka Settings > Secrets, simpan, lalu reboot app |

### 5.1 Sudah isi `.env`, tapi tetap `RPC URL belum diatur`

Penyebab paling sering: **aplikasi yang dibuka adalah versi online**, sedangkan `.env` hanya dibaca saat aplikasi berjalan di komputer sendiri.

Cek cepat:

| Yang dibuka | Membaca `.env`? | Yang harus diisi |
|---|---|---|
| `localhost:8501` (`uv run streamlit run app.py`) | Ya | `.env` |
| `*.streamlit.app` | **Tidak** | Secrets di dashboard Streamlit |

Langkah memperbaiki di Streamlit Cloud:

1. Buka [https://share.streamlit.io](https://share.streamlit.io).
2. Pilih aplikasi → **Manage app** (pojok kanan bawah).
3. Buka **Settings** → **Secrets**.
4. Tempel (format TOML, wajib pakai tanda kutip):

```toml
SEPOLIA_RPC_URL = "https://eth-sepolia.g.alchemy.com/v2/API_KEY_ANDA"
APP_BASE_URL = "https://nama-aplikasi.streamlit.app"
```

5. Klik **Save**.
6. Klik **Reboot app** (menu kanan atas). Tanpa reboot, nilai lama masih dipakai.
7. Buka ulang aplikasi. Sidebar akan menampilkan **Config: Streamlit secrets**.

Kalau masih gagal, buka expander **Bantuan konfigurasi RPC** pada halaman error. Di situ terlihat:

- apakah file `.env` terdeteksi,
- nama key yang ada di Secrets (tanpa menampilkan nilainya),
- `chainId` yang dibaca dari `deployment.json`.

Penyebab lain yang perlu dicek:

- Secrets disimpan sebagai section, misalnya `[sepolia]` lalu `RPC_URL = "..."`. Aplikasi hanya membaca key di level paling atas.
- Nilai masih placeholder `API_KEY_ANDA`, bukan key asli.
- `.env` disimpan Notepad sebagai `.env.txt`.
- `RPC_URL` diisi kosong (`RPC_URL=`) tetapi `SEPOLIA_RPC_URL` tidak diisi.
- Aplikasi dijalankan dari folder lain, sehingga `.env` tidak ditemukan.

---

## 6. Checklist sebelum deploy

- [ ] `.env` hanya ada di lokal dan tidak ikut ter-commit.
- [ ] `SEPOLIA_RPC_URL` valid dan mengarah ke Sepolia.
- [ ] `deployment.json` berisi alamat kontrak Sepolia.
- [ ] `contracts/contract.json` ada dan ter-commit.
- [ ] `requirements.txt` dan `runtime.txt` ter-commit.
- [ ] `APP_BASE_URL` di Secrets berisi URL Streamlit Cloud.
- [ ] `ADMIN_PRIVATE_KEY` tidak diisi di Secrets Cloud.
- [ ] Wallet admin tersedia di MetaMask dan berada di jaringan Sepolia.
- [ ] Kontrak sudah diverifikasi di Etherscan (opsional tetapi disarankan).

---

## 7. Perintah ringkas

```powershell
# Lokal
uv sync
uv run streamlit run app.py

# Deploy kontrak ke Sepolia
npx hardhat run scripts/deploy.js --network sepolia

# Verifikasi Etherscan
npx hardhat run scripts/verify.js --network sepolia

# Perbarui ABI fallback setelah kontrak berubah
npm run compile
npm run export-abi

# Push ke GitHub
git add .
git commit -m "Update project"
git push origin main
```
