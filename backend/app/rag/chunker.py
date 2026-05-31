MAX_CHUNK_CHARS = 2000


def chunk_text(text: str) -> list[str]:
    """Split text on paragraph boundaries, respecting ~2000 char chunks."""
    stripped = text.strip()
    if not stripped:
        return []

    paragraphs = [paragraph.strip() for paragraph in stripped.split("\n\n") if paragraph.strip()]
    chunks: list[str] = []
    current = ""

    for paragraph in paragraphs:
        for piece in _split_oversized_paragraph(paragraph):
            if not current:
                if len(piece) <= MAX_CHUNK_CHARS:
                    current = piece
                else:
                    chunks.extend(_hard_split(piece))
                continue

            candidate = f"{current}\n\n{piece}"
            if len(candidate) <= MAX_CHUNK_CHARS:
                current = candidate
            else:
                chunks.append(current)
                if len(piece) <= MAX_CHUNK_CHARS:
                    current = piece
                else:
                    chunks.extend(_hard_split(piece))
                    current = ""

    if current:
        chunks.append(current)

    return chunks


def _split_oversized_paragraph(paragraph: str) -> list[str]:
    if len(paragraph) <= MAX_CHUNK_CHARS:
        return [paragraph]

    sentences = [sentence.strip() for sentence in paragraph.split(". ") if sentence.strip()]
    if len(sentences) <= 1:
        return _hard_split(paragraph)

    pieces: list[str] = []
    current = ""
    for sentence in sentences:
        normalized = sentence if sentence.endswith(".") else f"{sentence}."
        candidate = f"{current} {normalized}".strip()
        if len(candidate) <= MAX_CHUNK_CHARS:
            current = candidate
        else:
            if current:
                pieces.append(current)
            if len(normalized) <= MAX_CHUNK_CHARS:
                current = normalized
            else:
                pieces.extend(_hard_split(normalized))
                current = ""
    if current:
        pieces.append(current)
    return pieces


def _hard_split(text: str) -> list[str]:
    return [text[index : index + MAX_CHUNK_CHARS] for index in range(0, len(text), MAX_CHUNK_CHARS)]
