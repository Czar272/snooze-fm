# snooze-fm 📻
*The radio that makes you not want to hit snooze.*

Radio despertador personal: al apagar la alarma del iPhone, una locutora en inglés te cuenta cómo dormiste, cómo vas con tus metas, tu agenda, el clima y un dato curioso, y te deja con una canción de tu playlist "Wake Up".

- [CONTEXT.md](CONTEXT.md): qué es, decisiones y restricciones
- [ROADMAP.md](ROADMAP.md): fases y tareas
- [IDEAS.md](IDEAS.md): extensiones y alternativas
- [docs/investigacion.md](docs/investigacion.md): costos, voces y riesgos

## Desarrollo
- Dependencias con [uv](https://docs.astral.sh/uv/): `uv sync` (crea `.venv` e instala el paquete `snooze`).
- Antes de un PR: `uv run ruff check .`, `uv run ruff format .` y `uv run pytest -q` (lo mismo corre el CI).
- Cada cambio va en una rama corta con su PR hacia `main`.
- API local: `API_TOKEN=prueba uv run --extra api uvicorn snooze.api:app --reload` (lee los buckets con tus credenciales de `gcloud`).
- App web: `cd app && npm install && npm run dev` (Vite en :5173, con `/api` hacia la API local en :8000). `npm run build` deja `app/dist`, que la API sirve en `/`.
