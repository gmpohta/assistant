# Scientific Assistant (skeleton)

Layered architecture:

- `domain/` — entities, enums, ports (Protocols). No external deps.
- `application/` — services orchestrating domain ports.
- `infrastructure/` — sqlite repositories, file repo, latex parser, stub assistant, container.
- `api/` — FastAPI routes and DI.
- `web/` — templates and static assets.

Dependency inversion: `domain` and `application` never import `infrastructure` or `fastapi`.

## Run

```
pip install -e .
uvicorn assistant.api.main:app --reload
```
