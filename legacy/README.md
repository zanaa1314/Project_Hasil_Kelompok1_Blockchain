# Legacy / Demo Terpisah

Folder ini menyimpan kode demonstrasi yang **tidak dipakai** oleh aplikasi
utama (`app.py` + `contracts/SistemVerifikasiIjazah.sol`). Kode dipindahkan ke
sini agar struktur repository tetap rapi tanpa menghapus materi demonstrasi.

| File | Keterangan |
|---|---|
| `main.py`, `block.py`, `blockchain.py` | Demo rantai blok SHA-256 sederhana, terpisah dari Ethereum. |
| `pow.py`, `pos.py` | Demo konsep consensus (Proof of Work / Proof of Stake), tidak dipakai. |
| `blockchain_baru.py`, `config.py` | Wrapper Web3 lama; aplikasi utama membaca `deployment.json` langsung. |
| `pseudocode` | Catatan pseudocode pengembangan. |

Menjalankan demo dari root repository:

```bash
python legacy/main.py
```

Jangan menghubungkan file di folder ini ke aplikasi Ethereum utama.
