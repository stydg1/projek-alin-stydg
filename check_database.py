from database import get_all_documents, DB_PATH

documents = get_all_documents()

print("===== DATABASE INFORMATION =====")

print("Database:", DB_PATH)

print("Total dokumen:", len(documents))

for doc in documents:

    print("\n-----------------------------")

    print("ID:", doc["id"])
    print("Nama:", doc["filename"])
    print("Ukuran:", doc["file_size"], "bytes")
    print("Halaman:", doc["page_count"])
    print("Karakter:", doc["char_count"])
    print("Upload:", doc["uploaded_at"])

    print("Cuplikan teks:")
    print(doc["extracted_text"][:150])