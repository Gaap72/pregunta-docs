# job-radar

[![CI](https://github.com/Gaap72/job-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/Gaap72/job-radar/actions/workflows/ci.yml)

Escanea varias plataformas freelance y devuelve las **micro-tareas de programación** con mejor relación entre pago, competencia y encaje técnico. Python puro (solo biblioteca estándar), con pruebas y CI.

*Scans several freelance platforms and ranks small programming gigs by pay, competition and technical fit. Pure Python standard library, tested, with CI.*

## Qué hace

| Fuente | Cómo se lee |
|---|---|
| Freelancer.com | API pública (`/projects/active`) con 20+ búsquedas de nicho |
| Workana | JSON incrustado en el listado HTML |
| PeoplePerHour, Guru | Tarjetas HTML (solo precio fijo) |
| Reddit (r/forhire y similares) | Feed Atom multi-subreddit en una sola petición |
| Cualquier RSS/Atom | `--rss URL` |

Cada oportunidad recibe una **puntuación**:

- **Señal técnica:** palabras clave ponderadas en inglés y español (*scraping*, *bug fix*, *automatizar*…). Sin señal, se descarta aunque pague bien.
- **Presupuesto:** solo entre USD 25 y 600; bonifica a partir de USD 50 y 100.
- **Competencia:** penaliza cada 25 propuestas y premia proyectos con 10 o menos.
- **Exclusiones:** empleos de tiempo completo, proyectos largos, MVP/SaaS, etc.

Además detecta el idioma (`es`/`en`) para responder en el idioma del cliente.

## Uso

```bash
python -m job_radar                                  # todas las fuentes, top 15
python -m job_radar --sources freelancer guru --top 5
python -m job_radar --seen seen.txt --out leads.json --csv leads.csv --md leads.md
```

```
#1 [10] $345 | propuestas: 88 | peopleperhour
   Web Scraping & Lead Generation
   https://www.peopleperhour.com/freelance-jobs/...
```

También se puede lanzar desde GitHub: **Actions → Scan → Run workflow**. Deja `leads.md`, `.csv` y `.json` como artefacto, y la tabla en el resumen del job.

## Diseño

```
job_radar/
  http.py      # GET con reintentos y backoff exponencial; respeta Retry-After (429)
  scoring.py   # puntuación, filtros y ranking (sin red: fácil de probar)
  sources.py   # una fuente = fetch_* (descarga) + parse_* (análisis puro)
  cli.py       # argumentos, escaneo tolerante a fallos y exportación JSON/CSV/Markdown
tests/         # pytest con HTML/JSON de ejemplo: no toca la red
```

- **Descarga y análisis separados:** cada `parse_*` recibe texto y devuelve oportunidades, así las pruebas no dependen de internet.
- **Tolerante a fallos:** si una fuente responde 403/429 o cambia su HTML, se avisa por `stderr` y el escaneo sigue con las demás.
- **Uso responsable:** una petición por página, reintentos con espera y nada de evadir protecciones anti-bots. Los sitios que las usan se revisan a mano.

## Desarrollo

```bash
pip install -e ".[dev]"
pytest -q
```

## Licencia

MIT © Genaro Aurelio Antonio Pacheco
