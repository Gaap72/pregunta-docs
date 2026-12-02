"""Pruebas sin red: fragmentación, búsqueda, armado de la petición, citas y servidor MCP."""
import asyncio
from types import SimpleNamespace as NS

from pregunta_docs.answer import ask, build_content, format_answer
from pregunta_docs.chunking import MAX_CHARS, Chunk, load_folder, split_text
from pregunta_docs.index import Index, tokenize
from pregunta_docs.mcp_server import create_server

DOC = """# Guía

Introducción breve.

## Instalación

Ejecuta `pip install foo`.

```bash
foo --init

foo --run
```

## Uso

Escribe una pregunta y presiona Enter.
"""


# --- fragmentación ---

def test_split_by_heading_keeps_code_block_together():
    chunks = split_text(DOC, "guia.md", "Guía")
    assert [c.title for c in chunks] == ["Guía", "Guía › Instalación", "Guía › Uso"]
    assert chunks[1].source == "guia.md#instalación"
    assert len(chunks[1].blocks) == 2 and "foo --run" in chunks[1].blocks[1]


def test_long_section_is_split():
    text = "# T\n\n" + "\n\n".join("palabra " * 60 for _ in range(10))
    chunks = split_text(text, "t.md", "T")
    assert len(chunks) > 1 and all(len(c.text) <= MAX_CHARS * 2 for c in chunks)


def test_load_folder_reads_md_and_txt_only(tmp_path):
    (tmp_path / "a.md").write_text(DOC, "utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "b.txt").write_text("Notas sueltas.", "utf-8")
    (tmp_path / "c.py").write_text("print(1)", "utf-8")
    sources = {c.source.split("#")[0] for c in load_folder(tmp_path)}
    assert sources == {"a.md", "sub/b.txt"}


# --- búsqueda ---

def test_tokenize_ignores_accents_case_and_inflection():
    assert tokenize("Instalación") == tokenize("instalar") == ["instal"]
    assert tokenize("de la y the") == []


def test_search_ranks_relevant_section_first(tmp_path):
    index = Index(split_text(DOC, "guia.md", "Guía"))
    assert index.search("¿cómo instalo?")[0][1].title == "Guía › Instalación"
    assert index.search("pizza") == []
    path = tmp_path / "i.json"
    index.save(path)
    assert Index.load(path).search("pregunta")[0][1].title == "Guía › Uso"


# --- petición y citas ---

def hits():
    return [(1.0, Chunk("guia.md#uso", "Guía › Uso", ["Escribe una pregunta.", "Presiona Enter."]))]


def test_build_content_uses_search_results_with_citations():
    content = build_content("¿Cómo pregunto?", hits())
    sr, q = content
    assert sr["type"] == "search_result" and sr["citations"] == {"enabled": True}
    assert sr["source"] == "guia.md#uso" and [b["text"] for b in sr["content"]] == ["Escribe una pregunta.", "Presiona Enter."]
    assert q == {"type": "text", "text": "¿Cómo pregunto?"}


def cite(source, text):
    return NS(type="search_result_location", source=source, title="Guía › Uso", cited_text=text)


def test_format_answer_numbers_sources_once():
    response = NS(stop_reason="end_turn", content=[
        NS(type="thinking", thinking=""),
        NS(type="text", text="Escribe tu pregunta", citations=[cite("guia.md#uso", "Escribe una pregunta.")]),
        NS(type="text", text=" y presiona Enter", citations=[cite("guia.md#uso", "Presiona Enter.")]),
        NS(type="text", text=". Otra vez", citations=[cite("guia.md#uso", "Escribe una pregunta.")]),
        NS(type="text", text=".", citations=None),
    ])
    a = format_answer(response)
    assert a.text == "Escribe tu pregunta[1] y presiona Enter[2]. Otra vez[1]."
    assert [s[0] for s in a.sources] == [1, 2]


def test_format_answer_handles_refusal():
    assert format_answer(NS(stop_reason="refusal", content=[])).refused


class FakeClient:
    def __init__(self):
        self.calls = []
        self.beta = NS(messages=NS(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        return NS(stop_reason="end_turn", content=[NS(type="text", text="ok", citations=None)])


def test_ask_sends_one_request_with_model_and_fallbacks():
    client = FakeClient()
    assert ask(client, "¿?", hits()).text == "ok"
    (kw,) = client.calls
    assert kw["model"] == "claude-opus-5-5" and kw["fallbacks"] == "default"
    assert kw["output_config"] == {"effort": "medium"}
    assert kw["messages"][0]["content"][0]["type"] == "search_result"


def test_ask_without_hits_skips_the_api():
    client = FakeClient()
    assert "No encontré" in ask(client, "¿?", []).text and client.calls == []


# --- servidor MCP ---

def test_mcp_server_exposes_search_tools():
    app = create_server(Index(split_text(DOC, "guia.md", "Guía")))

    async def run():
        names = [t.name for t in await app.list_tools()]
        found = await app.call_tool("search_docs", {"query": "instalar", "k": 1})
        empty = await app.call_tool("search_docs", {"query": "pizza"})
        listed = await app.call_tool("list_sources", {})
        return names, found.content[0].text, empty.content[0].text, listed.content[0].text

    names, found, empty, listed = asyncio.run(run())
    assert names == ["search_docs", "list_sources"]
    assert "Guía › Instalación" in found and "pip install foo" in found
    assert empty == "Sin resultados."
    assert listed == "guia.md: 3 fragmentos"
