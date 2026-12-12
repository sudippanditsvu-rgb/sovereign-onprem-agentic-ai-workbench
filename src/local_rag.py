import re


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 80) -> list[str]:
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if chunk_size <= 0:
        return [cleaned]

    safe_overlap = max(0, min(overlap, chunk_size - 1))
    step = max(1, chunk_size - safe_overlap)

    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = start + chunk_size
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(cleaned):
            break
        start += step
    return chunks


def _tokenize(text: str) -> set[str]:
    return {tok for tok in re.findall(r"[a-z0-9_]+", text.lower()) if len(tok) > 2}


def retrieve_relevant_chunks(
    document_text: str,
    query: str,
    top_k: int = 2,
    chunk_size: int = 500,
    overlap: int = 80,
) -> list[dict]:
    chunks = chunk_text(document_text, chunk_size=chunk_size, overlap=overlap)
    query_tokens = _tokenize(query)
    if not chunks:
        return []

    scored: list[tuple[int, int, str]] = []
    for idx, chunk in enumerate(chunks):
        chunk_tokens = _tokenize(chunk)
        score = len(query_tokens.intersection(chunk_tokens))
        scored.append((score, idx, chunk))

    # Highest keyword match score first; tie-breaker is earlier chunk index
    scored.sort(key=lambda item: (-item[0], item[1]))

    selected = scored[: max(1, top_k)]
    return [
        {
            "chunk_index": idx,
            "score": score,
            "text": text,
        }
        for score, idx, text in selected
    ]


if __name__ == "__main__":
    sample_doc = (
        "Boiler safety SOP: Check pressure gauge before startup. "
        "If steam pressure exceeds threshold, trigger relief valve immediately. "
        "Daily shift log records turbine vibration, bearing temperature, and coolant flow. "
        "Maintenance approval note requires supervisor sign-off after hydro test."
    )
    hits = retrieve_relevant_chunks(sample_doc, "What should happen if pressure exceeds threshold?", top_k=2)
    for h in hits:
        print(h)