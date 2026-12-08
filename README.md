# ParkirTULT

Aplikasi web simulasi pengelolaan parkir motor mahasiswa TULT.

## Teknologi
- Backend: Python Flask
- Frontend: HTML, CSS, JavaScript
- Penyimpanan: file JSON (tanpa database)

## Fitur
- Dashboard kapasitas parkir
- CRUD Mahasiswa, Kendaraan, AreaParkir, dan DataParkir
- Parkir masuk menggunakan NIM
- Parkir keluar menggunakan NIM
- Riwayat parkir
- REST API

## Menjalankan di Windows (VS Code)

1. Ekstrak ZIP `ParkirTULT.zip`.
2. Buka folder `ParkirTULT` di VS Code.
3. Pastikan Python sudah terpasang. Periksa lewat terminal:
   ```powershell
   python --version
   ```
4. Buat virtual environment:
   ```powershell
   python -m venv venv
   ```
5. Aktifkan virtual environment:
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
   Jika PowerShell memblokir aktivasi, jalankan:
   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\venv\Scripts\Activate.ps1
   ```
6. Install Flask:
   ```powershell
   pip install -r requirements.txt
   ```
7. Jalankan aplikasi:
   ```powershell
   python app.py
   ```
8. Buka browser ke:
   http://127.0.0.1:5000

## Akun/data demo
Data awal sudah disediakan dalam file JSON:
- NIM `103012400001` — Alya Putri
- NIM `103012400002` — Rizky Pratama
- NIM `103012400003` — Nadia Safitri

Setiap mahasiswa demo memiliki satu kendaraan. Data dapat diubah melalui menu Data.

## File JSON
Data disimpan di folder `data/`. Jangan menghapus file JSON saat aplikasi sedang digunakan. Untuk mengembalikan data awal, hentikan aplikasi lalu hapus file JSON yang ingin di-reset; jalankan kembali `python app.py`.

## API utama
- `GET /api/dashboard`
- `GET, POST /api/mahasiswa`
- `PUT, DELETE /api/mahasiswa/<id>`
- `GET, POST /api/kendaraan`
- `PUT, DELETE /api/kendaraan/<id>`
- `GET, POST /api/area_parkir`
- `PUT, DELETE /api/area_parkir/<id>`
- `GET, POST /api/data_parkir`
- `PUT, DELETE /api/data_parkir/<id>`
- `POST /api/parkir/masuk`
- `POST /api/parkir/keluar`
- `GET /api/lookup/mahasiswa?nim=...`
- `GET /api/riwayat`

## Catatan
Aplikasi ini merupakan prototipe pembelajaran. Server Flask debug hanya untuk pengembangan lokal, bukan untuk deployment produksi. Jika dijalankan di beberapa server, file JSON lokal tidak otomatis tersinkronisasi antar-server.
