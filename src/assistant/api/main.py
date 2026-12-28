from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from assistant.api.errors import ApiError, api_error_handler
from assistant.config import Settings
from assistant.infrastructure.container import build_container

from . import routes


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()
    container = build_container(settings)
    app.state.container = container
    try:
        yield
    finally:
        container.conn.close()


app = FastAPI(lifespan=lifespan)

app.mount(
    "/static",
    StaticFiles(directory="src/assistant/web/static"),
    name="static",
)

templates = Jinja2Templates(directory="src/assistant/web/templates")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {})


app.include_router(routes.router, prefix='/api')
app.add_exception_handler(ApiError, api_error_handler)