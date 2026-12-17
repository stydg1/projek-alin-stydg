from datetime import datetime, timezone, timedelta

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from werkzeug.utils import secure_filename

from pathlib import Path
import uuid

from document_processor import (
    DOCUMENTS_DIR,
    extract_pdf
)

from database import (
    init_db,
    add_document,
    document_exists,
    get_all_documents,
    get_page_count,
    save_document_pages,
    delete_document
)

from search_engine import (
    build_search_index,
    search_documents
)


# ==========================================
# 1. KONFIGURASI FLASK
# ==========================================

app = Flask(__name__)
app.secret_key = "intelligent-document-search-key"
app.config["MAX_CONTENT_LENGTH"] = 30 * 1024 * 1024

ALLOWED_EXTENSIONS = {"pdf"}


# ==========================================
# 2. KONVERSI WAKTU UTC KE WIB
# ==========================================

@app.template_filter("wib")
def convert_to_wib(value):
    if not value:
        return "-"

    try:
        parsed_time = datetime.fromisoformat(value)

        # CURRENT_TIMESTAMP SQLite umumnya tidak menyertakan zona waktu.
        # Jika naive, perlakukan sebagai UTC.
        if parsed_time.tzinfo is None:
            parsed_time = parsed_time.replace(tzinfo=timezone.utc)
        else:
            parsed_time = parsed_time.astimezone(timezone.utc)

        wib_timezone = timezone(timedelta(hours=7))
        wib_time = parsed_time.astimezone(wib_timezone)

        return wib_time.strftime("%Y-%m-%d %H:%M:%S")

    except (ValueError, TypeError):
        return value


# ==========================================
# 3. MEMBANGUN SEARCH INDEX
# ==========================================

vectorizer = None
pages = []
page_vectors = None


def refresh_search_index():
    global vectorizer
    global pages
    global page_vectors

    (
        vectorizer,
        pages,
        page_vectors
    ) = build_search_index()


# ==========================================
# 4. SINKRONISASI PDF LAMA
# ==========================================

def sync_existing_documents():
    print("\n===== SINKRONISASI DOKUMEN =====")

    DOCUMENTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    for pdf_file in DOCUMENTS_DIR.glob("*.pdf"):
        if document_exists(pdf_file.name):
            continue

        print("Mendaftarkan:", pdf_file.name)

        result = extract_pdf(pdf_file)

        if result is None:
            continue

        document_id = add_document(
            filename=pdf_file.name,
            stored_filename=pdf_file.name,
            file_path=pdf_file.resolve(),
            file_size=pdf_file.stat().st_size,
            page_count=result["total_pages"],
            char_count=len(result["full_text"]),
            extracted_text=result["full_text"]
        )

        save_document_pages(
            document_id,
            result["pages"]
        )

        print("Berhasil dimasukkan ke database.")


# ==========================================
# 5. MIGRASI DOKUMEN LAMA KE LEVEL HALAMAN
# ==========================================

def migrate_existing_pages():
    print("\n===== MIGRASI TEKS HALAMAN DOKUMEN LAMA =====")

    for document in get_all_documents():
        document_id = document["id"]

        if get_page_count(document_id) > 0:
            continue

        file_path = Path(document["file_path"])

        if not file_path.exists():
            print(
                "File tidak ditemukan untuk migrasi:",
                document["filename"]
            )
            continue

        result = extract_pdf(file_path)

        if result is None:
            continue

        save_document_pages(
            document_id,
            result["pages"]
        )

        print(
            f"Migrasi berhasil: {document['filename']} "
            f"({result['total_pages']} halaman)"
        )


# ==========================================
# 6. INISIALISASI DATABASE DAN INDEX
# ==========================================

init_db()
sync_existing_documents()
migrate_existing_pages()
refresh_search_index()


# ==========================================
# 7. MEMERIKSA EKSTENSI FILE
# ==========================================

def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# ==========================================
# 8. HALAMAN UTAMA
# ==========================================

@app.route("/")
def home():
    documents_list = get_all_documents()

    return render_template(
        "index.html",
        results=None,
        query="",
        documents=documents_list
    )


# ==========================================
# 9. FITUR PENCARIAN
# ==========================================

@app.route("/search", methods=["POST"])
def search():
    query = request.form.get("query", "").strip()

    if not query:
        flash("Masukkan kata kunci pencarian.")
        return redirect(url_for("home"))

    results = search_documents(
        query,
        vectorizer,
        pages,
        page_vectors
    )

    documents_list = get_all_documents()

    return render_template(
        "index.html",
        results=results,
        query=query,
        documents=documents_list
    )


# ==========================================
# 10. FITUR UPLOAD PDF
# ==========================================

@app.route("/upload", methods=["POST"])
def upload():
    uploaded_files = request.files.getlist("files")
    uploaded_count = 0

    DOCUMENTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    for file in uploaded_files:
        if not file or not file.filename:
            continue

        if not allowed_file(file.filename):
            flash("Hanya file PDF yang diperbolehkan.")
            continue

        original_filename = secure_filename(file.filename)

        if not original_filename:
            flash("Nama file tidak valid.")
            continue

        stored_filename = (
            f"{uuid.uuid4().hex[:8]}_{original_filename}"
        )

        file_path = DOCUMENTS_DIR / stored_filename

        try:
            file.save(file_path)

            result = extract_pdf(file_path)

            if result is None or not result["full_text"].strip():
                file_path.unlink(missing_ok=True)
                flash(
                    f"{original_filename} gagal dibaca "
                    "atau tidak memiliki teks yang dapat diekstrak."
                )
                continue

            document_id = add_document(
                filename=original_filename,
                stored_filename=stored_filename,
                file_path=file_path.resolve(),
                file_size=file_path.stat().st_size,
                page_count=result["total_pages"],
                char_count=len(result["full_text"]),
                extracted_text=result["full_text"]
            )

            # Menyimpan teks setiap halaman ke SQLite
            save_document_pages(
                document_id,
                result["pages"]
            )

            uploaded_count += 1

        except Exception as error:
            if file_path.exists():
                file_path.unlink(missing_ok=True)

            print("Upload error:", error)
            flash(f"Gagal mengunggah {original_filename}.")

    if uploaded_count > 0:
        refresh_search_index()

        flash(
            f"{uploaded_count} PDF berhasil diunggah, "
            "teks per halaman disimpan, dan indeks pencarian diperbarui."
        )

    return redirect(url_for("home"))


# ==========================================
# 11. FITUR HAPUS DOKUMEN
# ==========================================

@app.route(
    "/delete/<int:document_id>",
    methods=["POST"]
)
def delete(document_id):
    document = delete_document(document_id)

    if document is None:
        flash("Dokumen tidak ditemukan.")
        return redirect(url_for("home"))

    file_path = Path(document["file_path"])

    try:
        file_path.unlink(missing_ok=True)
        flash(
            f"Dokumen {document['filename']} berhasil dihapus."
        )

    except OSError as error:
        print("File deletion error:", error)
        flash(
            "Data database terhapus, tetapi file fisik gagal dihapus."
        )

    refresh_search_index()

    return redirect(url_for("home"))


# ==========================================
# 12. MENJALANKAN SERVER
# ==========================================

if __name__ == "__main__":
    app.run(debug=True)