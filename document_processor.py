import pymupdf

from pathlib import Path


# ==========================================
# 1. MENENTUKAN FOLDER DOKUMEN
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
DOCUMENTS_DIR = BASE_DIR / "documents"


# ==========================================
# 2. FUNGSI EKSTRAKSI SATU FILE PDF
# ==========================================

def extract_pdf(file_path):

    extracted_pages = []

    try:
        # Membuka file PDF
        # pdf_document = fitz.open(file_path); update patch 4
        pdf_document = pymupdf.open(file_path)

        # Membaca setiap halaman
        for page_number, page in enumerate(pdf_document, start=1):

            text = page.get_text("text")

            extracted_pages.append({
                "page": page_number,
                "text": text.strip()
            })

        pdf_document.close()

        # Menggabungkan seluruh teks halaman
        full_text = "\n".join(
            page["text"]
            for page in extracted_pages
            if page["text"]
        )

        return {
            "filename": Path(file_path).name,
            "total_pages": len(extracted_pages),
            "pages": extracted_pages,
            "full_text": full_text
        }

    except Exception as error:
        print(f"Gagal membaca {file_path}: {error}")
        return None


# ==========================================
# 3. FUNGSI MEMBACA SELURUH PDF
# ==========================================

def extract_all_pdfs(folder_path):

    documents = {}

    pdf_files = sorted(folder_path.glob("*.pdf"))

    if not pdf_files:
        print("Tidak ada file PDF di folder documents.")
        return documents

    for pdf_file in pdf_files:

        print(f"\nMembaca: {pdf_file.name}")

        result = extract_pdf(pdf_file)

        if result and result["full_text"]:

            documents[result["filename"]] = result["full_text"]

            print(f"Jumlah halaman: {result['total_pages']}")
            print("Ekstraksi berhasil!")

        elif result:
            print("PDF tidak memiliki teks yang dapat diekstrak.")

    return documents


# ==========================================
# 4. PENGUJIAN PROGRAM
# ==========================================

if __name__ == "__main__":

    print("===== PDF DOCUMENT PROCESSOR =====")

    documents = extract_all_pdfs(DOCUMENTS_DIR)

    print("\n===== HASIL EKSTRAKSI =====")

    for filename, text in documents.items():

        print(f"\nDokumen: {filename}")
        print(f"Jumlah karakter: {len(text)}")

        print("\nCuplikan isi dokumen:")
        print(text[:500])

        print("\n" + "=" * 50)

    print(f"\nTotal PDF berhasil dibaca: {len(documents)}")