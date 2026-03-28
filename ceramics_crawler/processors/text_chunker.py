from __future__ import annotations


class TextChunker:
    """Splits long text into overlapping chunks suitable for LLM context windows."""

    def __init__(self, max_chars: int = 12_000, overlap_chars: int = 500) -> None:
        self._max_chars = max_chars
        self._overlap = overlap_chars

    def chunk(self, text: str) -> list[str]:
        if len(text) <= self._max_chars:
            return [text]

        chunks: list[str] = []
        start = 0
        while start < len(text):
            end = start + self._max_chars
            chunk = text[start:end]
            # Try to break at a paragraph boundary
            if end < len(text):
                last_para = chunk.rfind("\n\n")
                if last_para > self._max_chars // 2:
                    chunk = chunk[:last_para]
                    end = start + last_para + 2
            chunks.append(chunk.strip())
            start = end - self._overlap
        return [c for c in chunks if c]
