## Petunjuk Menjalankan Aplikasi

### Langkah 1. Mengunduh Repository

Jalankan perintah berikut melalui terminal:

```bash
git clone <repository-url>
```

Masuk ke direktori proyek:

```bash
cd intelligent-document-search
```

### Langkah 2. Membuat Virtual Environment

```bash
python -m venv .venv
```

### Langkah 3. Mengaktifkan Virtual Environment

Untuk Windows Command Prompt:

```cmd
.venv\Scripts\activate
```

Untuk Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Langkah 4. Menginstal Dependensi

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Langkah 5. Menjalankan Aplikasi

```bash
python app.py
```

Aplikasi akan menginisialisasi basis data SQLite, menyinkronkan dokumen PDF yang telah tersedia, dan membangun indeks pencarian.

### Langkah 6. Membuka Aplikasi

Buka browser dan akses alamat berikut:

```text
http://127.0.0.1:5000
```

Aplikasi DocuSearch siap digunakan.

---

## Panduan Penggunaan

### 1. Membuka Halaman Utama

Akses aplikasi melalui browser menggunakan alamat lokal yang telah disediakan.

### 2. Mengunggah Dokumen PDF

- Buka bagian **Upload Documents**.
- Klik **Choose Files**.
- Pilih satu atau beberapa dokumen PDF.
- Klik **Upload PDF**.

### 3. Melakukan Pencarian Informasi

- Masukkan kata kunci, konsep, atau topik pada kolom pencarian.
- Klik tombol **Search**.
- Periksa hasil pencarian yang ditampilkan.
- Perhatikan nama dokumen, nomor halaman, nilai kemiripan, dan cuplikan teks yang relevan.

### 4. Mengelola Dokumen

Buka bagian **Document Management** untuk melihat daftar dokumen yang telah diunggah beserta metadata masing-masing dokumen.

Klik tombol **Delete** untuk menghapus dokumen beserta data halaman yang berkaitan dengannya.

---