"""Índice de búsqueda BM25 en Python puro (sin embeddings ni servicios externos)."""
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

from .chunking import Chunk

STOPWORDS = set("""
a al algo como con cual de del el ella en es esa ese esta este hay la las le lo los mas me mi
no o para pero por que se si sin sobre su sus tu un una uno y ya
an and are as at be by do for from how i in is it of on or that the this to was what when where
which who why with you
""".split())


STEM = 6  # raíz por prefijo: 'instala', 'instalar' e 'instalación' comparten 'instal'


def tokenize(text):
    """Minúsculas, sin acentos, sin palabras vacías y recortado a la raíz."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return [w[:STEM] for w in re.findall(r"\w+", text) if w not in STOPWORDS and len(w) > 1]


class Index:
    def __init__(self, chunks, k1=1.5, b=0.75):
        self.chunks = list(chunks)
        self.k1, self.b = k1, b
        self.docs = [Counter(tokenize(f"{c.title} {c.text}")) for c in self.chunks]
        self.lengths = [sum(d.values()) for d in self.docs]
        self.avgdl = sum(self.lengths) / len(self.lengths) if self.lengths else 0
        df = Counter(t for d in self.docs for t in d)
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query, k=5):
        """Devuelve [(puntuación, fragmento)] ordenados de mayor a menor; omite los que no coinciden."""
        terms = tokenize(query)
        scored = []
        for doc, length, chunk in zip(self.docs, self.lengths, self.chunks):
            s = 0.0
            for t in terms:
                f = doc.get(t, 0)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * length / self.avgdl))
            if s > 0:
                scored.append((s, chunk))
        scored.sort(key=lambda x: x[0], reverse=True)
        return scored[:k]

    def save(self, path):
        data = [{"source": c.source, "title": c.title, "blocks": c.blocks} for c in self.chunks]
        Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")

    @classmethod
    def load(cls, path):
        return cls(Chunk(**c) for c in json.loads(Path(path).read_text("utf-8")))
