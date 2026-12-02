"""Servidor MCP: expone la búsqueda en tus documentos como herramienta para Claude Code,
Claude Desktop o cualquier cliente MCP.

    python -m pregunta_docs mcp --index indice.json
"""
from mcp.server import MCPServer

from .index import Index


def create_server(index: Index) -> MCPServer:
    app = MCPServer("pregunta-docs", instructions="Busca en los documentos locales indexados del usuario.")

    @app.tool()
    def search_docs(query: str, k: int = 5) -> str:
        """Busca en los documentos indexados y devuelve los fragmentos más relevantes con su fuente.

        Args:
            query: Qué buscar, en palabras clave o como pregunta.
            k: Cuántos fragmentos devolver (1 a 20).
        """
        hits = index.search(query, max(1, min(k, 20)))
        if not hits:
            return "Sin resultados."
        return "\n\n---\n\n".join(f"[{c.title}] ({c.source})\n{c.text}" for _, c in hits)

    @app.tool()
    def list_sources() -> str:
        """Lista los documentos indexados y cuántos fragmentos tiene cada uno."""
        counts = {}
        for c in index.chunks:
            doc = c.source.split("#")[0]
            counts[doc] = counts.get(doc, 0) + 1
        return "\n".join(f"{d}: {n} fragmentos" for d, n in sorted(counts.items()))

    return app
