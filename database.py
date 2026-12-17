import sqlite3
from pathlib import Path


# ==========================================
# 1. LOKASI DATABASE
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
DB_PATH = INSTANCE_DIR / "documents.db"


# ==========================================
# 2. KONEKSI DATABASE
# ==========================================

def get_connection():
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# ==========================================
# 3. MEMBUAT TABEL
# ==========================================

def init_db():
    connection = get_connection()

    # Tabel utama dokumen (struktur lama dipertahankan)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            stored_filename TEXT NOT NULL UNIQUE,
            file_path TEXT NOT NULL,
            file_size INTEGER DEFAULT 0,
            page_count INTEGER DEFAULT 0,
            char_count INTEGER DEFAULT 0,
            extracted_text TEXT NOT NULL,
            uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Tabel baru: teks setiap halaman PDF
    connection.execute("""
        CREATE TABLE IF NOT EXISTS document_pages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            page_number INTEGER NOT NULL,
            page_text TEXT NOT NULL,
            FOREIGN KEY (document_id)
                REFERENCES documents(id)
                ON DELETE CASCADE,
            UNIQUE(document_id, page_number)
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_document_pages_document_id
        ON document_pages(document_id)
    """)

    connection.commit()
    connection.close()


# ==========================================
# 4. MENAMBAHKAN DOKUMEN
# ==========================================

def add_document(
    filename,
    stored_filename,
    file_path,
    file_size,
    page_count,
    char_count,
    extracted_text
):
    connection = get_connection()

    cursor = connection.execute("""
        INSERT INTO documents (
            filename,
            stored_filename,
            file_path,
            file_size,
            page_count,
            char_count,
            extracted_text
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        filename,
        stored_filename,
        str(file_path),
        file_size,
        page_count,
        char_count,
        extracted_text
    ))

    document_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return document_id


# ==========================================
# 5. MENYIMPAN TEKS PER HALAMAN
# ==========================================

def save_document_pages(document_id, pages):
    connection = get_connection()

    connection.executemany("""
        INSERT OR REPLACE INTO document_pages (
            document_id,
            page_number,
            page_text
        )
        VALUES (?, ?, ?)
    """, [
        (
            document_id,
            page["page"],
            page["text"]
        )
        for page in pages
    ])

    connection.commit()
    connection.close()


def get_page_count(document_id):
    connection = get_connection()

    row = connection.execute("""
        SELECT COUNT(*) AS total
        FROM document_pages
        WHERE document_id = ?
    """, (document_id,)).fetchone()

    connection.close()

    return row["total"] if row else 0


# ==========================================
# 6. MEMERIKSA DOKUMEN
# ==========================================

def document_exists(stored_filename):
    connection = get_connection()

    result = connection.execute("""
        SELECT id
        FROM documents
        WHERE stored_filename = ?
    """, (stored_filename,)).fetchone()

    connection.close()

    return result is not None


# ==========================================
# 7. MENGAMBIL SELURUH DOKUMEN
# ==========================================

def get_all_documents():
    connection = get_connection()

    rows = connection.execute("""
        SELECT *
        FROM documents
        ORDER BY uploaded_at DESC, id DESC
    """).fetchall()

    connection.close()

    return [dict(row) for row in rows]


# ==========================================
# 8. MENGAMBIL SELURUH HALAMAN
# ==========================================

def get_all_pages():
    connection = get_connection()

    rows = connection.execute("""
        SELECT
            dp.id AS page_id,
            dp.document_id,
            dp.page_number,
            dp.page_text,
            d.filename
        FROM document_pages dp
        JOIN documents d
            ON d.id = dp.document_id
        WHERE TRIM(dp.page_text) <> ''
        ORDER BY d.id, dp.page_number
    """).fetchall()

    connection.close()

    return [dict(row) for row in rows]


# ==========================================
# 9. MENGHAPUS DOKUMEN
# ==========================================

def delete_document(document_id):
    connection = get_connection()

    row = connection.execute("""
        SELECT *
        FROM documents
        WHERE id = ?
    """, (document_id,)).fetchone()

    if row is None:
        connection.close()
        return None

    document = dict(row)

    # Halaman terkait ikut terhapus melalui ON DELETE CASCADE
    connection.execute("""
        DELETE FROM documents
        WHERE id = ?
    """, (document_id,))

    connection.commit()
    connection.close()

    return document