"""Responde preguntas con Claude usando los fragmentos recuperados como resultados de búsqueda.

Los fragmentos viajan como bloques `search_result` con citas activadas: Claude cita el párrafo
exacto de cada documento y aquí se convierten en referencias numeradas [1], [2]…
"""
from dataclasses import dataclass, field

MODEL = "claude-opus-5-5"
SYSTEM = (
    "Respondes preguntas usando solo los resultados de búsqueda que te da el usuario. "
    "Si la respuesta no está en ellos, dilo claramente en lugar de suponer. "
    "Responde en el idioma de la pregunta, de forma breve y directa."
)


@dataclass
class Answer:
    text: str
    sources: list = field(default_factory=list)  # [(n, source, title, cited_text)]
    refused: bool = False


def build_content(question, hits):
    """Bloques del mensaje del usuario: un search_result por fragmento y luego la pregunta."""
    content = [{
        "type": "search_result",
        "source": chunk.source,
        "title": chunk.title,
        "content": [{"type": "text", "text": b} for b in chunk.blocks],
        "citations": {"enabled": True},
    } for _, chunk in hits]
    content.append({"type": "text", "text": question})
    return content


def format_answer(response):
    """Une los bloques de texto de la respuesta y numera cada fuente citada."""
    if response.stop_reason == "refusal":
        return Answer("Claude no pudo responder esta pregunta.", refused=True)
    numbers, sources, parts = {}, [], []
    for block in response.content:
        if block.type != "text":
            continue  # bloques de razonamiento u otros: no forman parte de la respuesta
        parts.append(block.text)
        marks = []
        for c in getattr(block, "citations", None) or []:
            if c.type != "search_result_location":
                continue
            key = (c.source, c.cited_text)
            if key not in numbers:
                numbers[key] = len(numbers) + 1
                sources.append((numbers[key], c.source, c.title, c.cited_text))
            if numbers[key] not in marks:
                marks.append(numbers[key])
        if marks:
            parts.append("".join(f"[{n}]" for n in marks))
    return Answer("".join(parts).strip(), sources)


def ask(client, question, hits, model=MODEL, effort="medium"):
    """Una llamada a la API de Mensajes. Sin fragmentos relevantes no se llama a Claude."""
    if not hits:
        return Answer("No encontré nada sobre eso en los documentos indexados.")
    response = client.beta.messages.create(
        model=model,
        max_tokens=16000,
        system=SYSTEM,
        output_config={"effort": effort},
        # Si un clasificador de seguridad rechaza la petición, la API la reintenta con otro modelo.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": build_content(question, hits)}],
    )
    return format_answer(response)
