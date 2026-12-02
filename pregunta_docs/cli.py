"""pregunta-docs: pregúntale a tus documentos y recibe respuestas con citas.

    python -m pregunta_docs index ejemplos/docs           # crea indice.json
    python -m pregunta_docs search "instalar voz"         # solo búsqueda local, sin API
    python -m pregunta_docs ask "¿Cómo se instala JotaPe?"
    python -m pregunta_docs mcp                           # servidor MCP por stdio
"""
import argparse
import sys
from pathlib import Path

from .chunking import load_folder
from .index import Index


def main(argv=None):
    p = argparse.ArgumentParser(prog="pregunta_docs", description=__doc__.splitlines()[0])
    p.add_argument("--index", type=Path, default=Path("indice.json"), help="archivo del índice")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("index", help="indexar una carpeta de .md/.txt")
    s.add_argument("folder", type=Path)
    s = sub.add_parser("search", help="buscar sin llamar a la API")
    s.add_argument("query")
    s.add_argument("-k", type=int, default=5)
    s = sub.add_parser("ask", help="preguntar a Claude con citas")
    s.add_argument("question")
    s.add_argument("-k", type=int, default=5)
    s.add_argument("--effort", default="medium", choices=["low", "medium", "high", "xhigh", "max"])
    sub.add_parser("mcp", help="servidor MCP por stdio")
    a = p.parse_args(argv)

    if a.cmd == "index":
        chunks = load_folder(a.folder)
        Index(chunks).save(a.index)
        docs = len({c.source.split('#')[0] for c in chunks})
        print(f"{len(chunks)} fragmentos de {docs} documentos -> {a.index}")
        return 0

    if not a.index.exists():
        print(f"No existe {a.index}. Primero: python -m pregunta_docs index <carpeta>", file=sys.stderr)
        return 1
    index = Index.load(a.index)

    if a.cmd == "search":
        for score, c in index.search(a.query, a.k):
            print(f"{score:5.2f}  {c.title}  ({c.source})")
        return 0

    if a.cmd == "mcp":
        from .mcp_server import create_server
        create_server(index).run()
        return 0

    import anthropic
    from .answer import ask

    try:
        answer = ask(anthropic.Anthropic(), a.question, index.search(a.question, a.k), effort=a.effort)
    except anthropic.AuthenticationError:
        print("Falta una clave válida: define ANTHROPIC_API_KEY.", file=sys.stderr)
        return 1
    except anthropic.RateLimitError:
        print("Límite de peticiones alcanzado; intenta en un minuto.", file=sys.stderr)
        return 1
    except anthropic.APIStatusError as e:
        print(f"Error de la API ({e.status_code}): {e.message}", file=sys.stderr)
        return 1
    except anthropic.APIConnectionError:
        print("Sin conexión con la API.", file=sys.stderr)
        return 1
    print(answer.text)
    if answer.sources:
        print("\nFuentes:")
        for n, source, title, cited in answer.sources:
            snippet = " ".join(cited.split())[:140]
            print(f"  [{n}] {title} ({source})\n      «{snippet}…»")
    return 0
