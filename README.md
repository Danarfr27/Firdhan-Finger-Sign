# Hand Wave Detector — README

Script ini mendeteksi "lambaian/gerakan tangan" lewat webcam dan akan membuka sebuah URL di browser ketika lambaian terdeteksi.
Script tersedia di `hand_open_google.py` dan menggunakan MediaPipe + OpenCV.

URL default yang dibuka: https://portofolio-delta-hazel.vercel.app/about.html

## Konten folder

- `hand_open_google.py` — script deteksi tangan / lambaian.
- `requirements_hand.txt` — daftar dependensi (mediapipe, opencv-python).

## Persyaratan

- Python 3.8 — 3.11 direkomendasikan.
- Webcam yang berfungsi dan permission akses kamera.
- Koneksi internet untuk menginstal paket dan membuka URL.

> Catatan: MediaPipe memiliki beberapa persyaratan platform; pada Windows terkadang butuh Python versi tertentu (3.8–3.10) jika pemasangan wheel tidak tersedia untuk versi terbaru.

## Instalasi (Linux / macOS / WSL)

Buka terminal dan jalankan (misal di folder `~/Downloads`):

```bash
cd ~/Downloads
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip setuptools wheel
python3 -m pip install -r requirements_hand.txt
```

## Instalasi (Windows — PowerShell)

Buka PowerShell dan jalankan:

```powershell
cd $env:USERPROFILE\Downloads
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements_hand.txt
```

Jika PowerShell menolak menjalankan script, jalankan satu kali (administrator jika perlu):

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

## Menjalankan script

Contoh menjalankan dengan pengaturan default (Linux/macOS/WSL):

```bash
python3 hand_open_google.py
```

Contoh menjalankan di Windows (PowerShell/CMD):

```powershell
python hand_open_google.py
```

Opsi CLI yang tersedia:

- `--camera` : index kamera (default 0)
- `--frames` : jumlah frame berturut-turut di mana tangan terlihat sebelum mulai cek lambaian (default 6)
- `--debounce` : detik sebelum trigger boleh terjadi lagi (default 4.0)
- `--url` : URL yang akan dibuka saat lambaian terdeteksi
- `--buffer` : banyak posisi x terakhir untuk mengukur gerak (default 12)
- `--threshold` : ambang piksel horizontal untuk dianggap lambaian (default 100)

Contoh menjalankan dengan parameter:

```bash
python3 hand_open_google.py --threshold 80 --buffer 12 --frames 6 --url "https://example.com"
```

## Cara menghentikan

- Klik jendela OpenCV (jendela kamera) lalu tekan `q` atau `Esc`.
- Jika jendela tidak merespon, hentikan dengan `Ctrl+C` di terminal.

Jika Anda menjalankan dari IDE, jalankan dari terminal sistem agar input keyboard di jendela OpenCV diterima.

## Troubleshooting

- ModuleNotFoundError: cv2

  - Pastikan paket `opencv-python` terinstal di environment yang sama dengan interpreter yang Anda gunakan.
  - Verifikasi dengan:
    ```bash
    python -c "import cv2; print(cv2.__version__)"
    python -m pip show opencv-python
    ```

- Error saat menginstal `mediapipe` di Windows

  - Perbarui pip/setuptools/wheel, gunakan Python 3.8–3.10 jika pemasangan gagal.
  - Lihat dokumentasi MediaPipe untuk pilihan wheel yang cocok.

- Jendela OpenCV tidak merespon/kunci

  - Pastikan jendela OpenCV aktif (klik), lalu tekan `q`.
  - Pada WSL tanpa GUI, `cv2.imshow()` tidak akan bekerja — gunakan Windows atau Linux asli, atau jalankan di WSLg.

- Kamera tidak terbuka (cap.isOpened() False)
  - Pastikan kamera tidak dipakai aplikasi lain.
  - Coba index kamera lain: `--camera 1`.
  - Di Linux periksa `/dev/video*` dan izin akses.

## Menyesuaikan sensitivitas

- Jika terlalu sering false positive (terbuka walau tidak melambaikan): naikkan `--threshold` (lebih besar berarti perlu rentang gerak lebih luas), atau kurangi `--buffer`/menaikkan `--frames`.
- Jika tidak sensitif: turunkan `--threshold` atau kurangi `--frames` / perbesar `--buffer`.

## Notes untuk WSL

- Untuk menampilkan jendela GUI di WSL, gunakan WSLg atau jalankan script di Windows atau di mesin Linux.

## Menyesuaikan URL yang dibuka

- Ubah argumen `--url` saat menjalankan, atau edit default `url` di header script.

## Request saya bantu lagi?

Saya bisa membuatkan:

- skrip `.bat` (Windows) dan `.sh` (Linux) untuk otomatis membuat virtualenv dan menginstall dependensi,
- script kecil untuk membuka browser tertentu (mis. Chrome) dengan opsi membuka di tab baru, atau
- versi "headless" yang hanya mengekspor event log (tidak membuka GUI).

Jika Anda ingin, saya bisa membuat file `start_windows.bat` dan `start_linux.sh` sekarang.
