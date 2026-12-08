def chunk_text(
    text :str,
    chunk_size: int = 1000,
    overlap : int = 200
) -> list[str]:
    if not text :
        return []
    if chunk_size <=0:
        raise ValueError("chunk size must br greater than 0")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlab size must >=0 and smaller than chunk size")

    chunks = []

    step = chunk_size - overlap
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start : end]
        chunks.append(chunk)

        start += step

    return chunks 
