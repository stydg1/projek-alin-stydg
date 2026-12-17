from database import get_all_pages

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# ==========================================
# 1. MEMBANGUN SEARCH INDEX PER HALAMAN
# ==========================================

def build_search_index():
    print("\n===== MEMBANGUN SEARCH INDEX PER HALAMAN =====")

    pages = get_all_pages()

    searchable_pages = [
        page for page in pages
        if page["page_text"].strip()
    ]

    if not searchable_pages:
        print("Belum ada halaman yang dapat dicari.")
        return None, [], None

    page_texts = [
        page["page_text"]
        for page in searchable_pages
    ]

    vectorizer = TfidfVectorizer()

    try:
        page_vectors = vectorizer.fit_transform(page_texts)
    except ValueError:
        print("Tidak ditemukan kosakata yang dapat diindeks.")
        return None, [], None

    print("Total halaman terindeks:", len(searchable_pages))
    print("Dimensi matriks TF-IDF:", page_vectors.shape)

    return vectorizer, searchable_pages, page_vectors


# ==========================================
# 2. MEMBUAT CUPLIKAN TEKS
# ==========================================

def create_snippet(text, query, max_length=350):
    clean_text = " ".join(text.split())

    if len(clean_text) <= max_length:
        return clean_text

    query_words = [
        word.lower()
        for word in query.split()
        if len(word) > 1
    ]

    lower_text = clean_text.lower()
    positions = [
        lower_text.find(word)
        for word in query_words
        if lower_text.find(word) >= 0
    ]

    if positions:
        start = max(0, min(positions) - 100)
    else:
        start = 0

    end = start + max_length
    snippet = clean_text[start:end]

    if start > 0:
        snippet = "..." + snippet

    if end < len(clean_text):
        snippet += "..."

    return snippet


# ==========================================
# 3. FUNGSI PENCARIAN PER HALAMAN
# ==========================================

def search_documents(
    query,
    vectorizer,
    pages,
    page_vectors,
    limit=10
):
    if vectorizer is None or page_vectors is None:
        return []

    query_vector = vectorizer.transform([query])

    if query_vector.nnz == 0:
        return []

    similarity_scores = cosine_similarity(
        query_vector,
        page_vectors
    )[0]

    results = []

    for page, score in zip(pages, similarity_scores):
        score = float(score)

        if score <= 0:
            continue

        results.append({
            "document_id": page["document_id"],
            "filename": page["filename"],
            "page_number": page["page_number"],
            "snippet": create_snippet(
                page["page_text"],
                query
            ),
            "score": score
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:limit]