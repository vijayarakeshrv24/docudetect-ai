
def create_chunks(pages, chunk_size=1000, overlap=200):
    chunks = []

    if overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size")

    for page in pages:
        text = page["text"]
        page_number = page["page_number"]

        start = 0
        chunk_index = 1

        while start < len(text):
            end = start + chunk_size

            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append({
                    "chunk_id": len(chunks) + 1,
                    "chunk_index": chunk_index,
                    "page_number": page_number,
                    "text": chunk_text
                })

            start += chunk_size - overlap
            chunk_index += 1

    return chunks
