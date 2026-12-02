"""Corta documentos en fragmentos citables.

Cada fragmento es una sección (bajo su encabezado) dividida en párrafos. Los párrafos se envían
como bloques de texto separados para que Claude cite el párrafo exacto, no la sección entera.
"""
import re
from dataclasses import dataclass, field
from pathlib import Path

EXTENSIONS = {".md", ".markdown", ".txt"}
MAX_CHARS = 1500  # tamaño máximo de un fragmento; las secciones largas se parten
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


@dataclass
class Chunk:
    source: str       # ruta del archivo + ancla de la sección, p. ej. "docs/guia.md#instalacion"
    title: str        # "Guía › Instalación"
    blocks: list[str] = field(default_factory=list)  # párrafos

    @property
    def text(self):
        return "\n\n".join(self.blocks)


def _slug(text):
    return re.sub(r"[^\w]+", "-", text.lower()).strip("-")


def _paragraphs(lines):
    """Agrupa líneas en párrafos; un bloque de código cuenta como un solo párrafo."""
    out, buf, in_code = [], [], False
    for line in lines:
        if line.lstrip().startswith("```"):
            in_code = not in_code
        if not line.strip() and not in_code:
            if buf:
                out.append("\n".join(buf).strip())
                buf = []
            continue
        buf.append(line)
    if buf:
        out.append("\n".join(buf).strip())
    return [p for p in out if p]


def split_text(text, source, doc_title):
    """Divide un documento en fragmentos por encabezado y tamaño."""
    sections, heading, lines = [], None, []
    for line in text.splitlines():
        m = HEADING.match(line)
        if m:
            sections.append((heading, lines))
            heading, lines = m.group(2), []
        else:
            lines.append(line)
    sections.append((heading, lines))

    chunks = []
    for heading, lines in sections:
        paras = _paragraphs(lines)
        if not paras:
            continue
        title = f"{doc_title} › {heading}" if heading and heading != doc_title else doc_title
        anchor = f"#{_slug(heading)}" if heading else ""
        current = Chunk(f"{source}{anchor}", title)
        for p in paras:
            if current.blocks and len(current.text) + len(p) > MAX_CHARS:
                chunks.append(current)
                current = Chunk(f"{source}{anchor}", title)
            current.blocks.append(p[:MAX_CHARS])
        chunks.append(current)
    return chunks


def load_folder(folder):
    """Lee todos los .md/.txt de una carpeta (recursivo) y los convierte en fragmentos."""
    folder = Path(folder)
    chunks = []
    for path in sorted(folder.rglob("*")):
        if path.suffix.lower() not in EXTENSIONS or not path.is_file():
            continue
        text = path.read_text("utf-8", errors="replace")
        first = next((HEADING.match(l) for l in text.splitlines() if HEADING.match(l)), None)
        doc_title = first.group(2) if first else path.stem
        chunks += split_text(text, path.relative_to(folder).as_posix(), doc_title)
    return chunks
