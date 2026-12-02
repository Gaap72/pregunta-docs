# pregunta-docs

[![CI](https://github.com/Gaap72/pregunta-docs/actions/workflows/ci.yml/badge.svg)](https://github.com/Gaap72/pregunta-docs/actions/workflows/ci.yml)

Pregúntale a tus documentos y recibe respuestas **con citas al párrafo exacto**. Es un RAG pequeño y completo: indexa tus `.md`/`.txt`, recupera los fragmentos relevantes y le pide la respuesta a **Claude** con la [API de Mensajes](https://platform.claude.com/docs/en/build-with-claude/search-results). Incluye un **servidor MCP** para usar la misma búsqueda desde Claude Code o Claude Desktop.

*Ask your documents and get answers cited to the exact paragraph: a small, complete RAG on the Claude API, plus an MCP server.*

```
$ python -m pregunta_docs search "voz whisper modelo" -k 3
 4.97  JotaPe: asistente de IA local › Voz  (jotape.md#voz)
 4.50  JotaPe: asistente de IA local › Sin internet  (jotape.md#sin-internet)
 4.20  JotaPe: asistente de IA local › Instalación  (jotape.md#instalación)
```

`ask` envía esos fragmentos a Claude e imprime la respuesta con marcas `[1]`, `[2]`, más una lista de **Fuentes** con el título, la sección y el texto citado.

## Cómo funciona

```
documentos ──► fragmentos ──► índice BM25 ──► top-k ──► Claude (search_result + citas) ──► respuesta [1][2]
  .md/.txt     por sección,     Python puro     por                                   │
               párrafo a        (sin servicios   pregunta                              └─► servidor MCP: search_docs
               párrafo          externos)
```

1. **Fragmentación** (`chunking.py`): corta cada documento por encabezados y luego por tamaño. Cada párrafo, o bloque de código entero, es un bloque citable.
2. **Recuperación** (`index.py`): BM25 implementado a mano, sin acentos ni mayúsculas y con raíces por prefijo, así que *instalar* encuentra *Instalación*. No necesita embeddings ni base de datos vectorial.
3. **Respuesta** (`answer.py`): manda los fragmentos como bloques [`search_result`](https://platform.claude.com/docs/en/build-with-claude/search-results) con citas activadas, en **una sola llamada** a `claude-opus-5-5`. Claude cita el bloque exacto y el programa lo convierte en referencias numeradas. Si no hay fragmentos relevantes, no llama a la API. El *fallback* del servidor cubre los rechazos por seguridad.
4. **MCP** (`mcp_server.py`): las herramientas `search_docs` y `list_sources` sobre el mismo índice, para cualquier cliente MCP.

## Uso

```bash
pip install -e .
python -m pregunta_docs index ejemplos/docs          # 43 fragmentos de 2 documentos -> indice.json
python -m pregunta_docs search "instalar voz"        # solo búsqueda, sin API
export ANTHROPIC_API_KEY=...                          # para preguntar a Claude
python -m pregunta_docs ask "¿Cómo se instala JotaPe?" --effort medium
```

### Como servidor MCP en Claude Code

```bash
claude mcp add pregunta-docs -- python -m pregunta_docs --index /ruta/indice.json mcp
```

## Pruebas

```bash
pip install -e ".[dev]"
pytest -q
```

Son 11 pruebas y ninguna usa la red: fragmentación, ranking, el formato exacto de la petición (`search_result` con citas, modelo y fallback), la numeración de citas a partir de una respuesta simulada, el manejo de rechazos y las herramientas MCP llamadas en proceso.

`ejemplos/docs/` contiene los README de mis proyectos [JotaPe](https://github.com/Gaap72/jotape-asistente) y [job-radar](https://github.com/Gaap72/job-radar) como datos de prueba.

## Licencia

MIT © Genaro Aurelio Antonio Pacheco
