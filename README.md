# Cassava Growth Lab — paket pembaruan

## Menjalankan di VS Code
1. Ekstrak ZIP ke folder project.
2. Buka folder tersebut di VS Code.
3. Buat dan aktifkan virtual environment (Windows PowerShell):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python -m streamlit run appv7.py
   ```
4. Jika file CSV iklim bawaan tidak tersedia, unggah CSV/XLSX harian melalui panel **Data iklim** di sidebar.

## File
- `appv7.py`: antarmuka Streamlit dengan desain dashboard lama dipertahankan.
- `model.py`: mesin simulasi Python; ditambahkan mekanisme gugur daun `sen_daun` sesuai persamaan pada `appkalib.R`.
- `appkalib.R`: skrip R terbaru sebagai rujukan model, kalibrasi, dan validasi.
- `appawal.R`: skrip R lama untuk pembanding (jika tersedia).

## Penting tentang kalibrasi dan validasi
Pembaruan Python pada paket ini mem-port mekanisme simulasi gugur daun yang ditambahkan pada `appkalib.R`. Prosedur optimasi kalibrasi dan panel validasi R **belum diklaim telah dipindahkan ke dashboard Python**. Untuk menjalankan kalibrasi/validasi yang sah diperlukan file observasi produktivitas per musim/tahun, pemisahan tahun kalibrasi dan validasi, serta parameter hasil optimasi yang dapat direproduksi. Jangan menyebut simulasi ini sudah tervalidasi sebelum evaluasi independen dilakukan.

## File data iklim dan gambar
ZIP sumber yang tersedia di percakapan tidak dapat diekstrak pada sesi ini. Karena itu CSV iklim dan gambar background asli tidak disertakan di paket ini. Dashboard tetap bisa dibuka, lalu data iklim dapat diunggah dari sidebar. Untuk memulihkan background khusus, letakkan `background_tapanuli_hd.jpg` dan `background_banyumas_hd.jpg` di folder yang sama dengan `appv7.py`. Tanpa gambar tersebut, dashboard memakai background gradient bawaan.

## GitHub dan Streamlit Community Cloud
Unggah/replace file project ke repository GitHub yang sama, pastikan `appv7.py`, `model.py`, `requirements.txt`, dan file data yang diperlukan berada di root. Di Streamlit Community Cloud, set **Main file path** ke `appv7.py`. Commit baru biasanya memicu redeploy otomatis.
