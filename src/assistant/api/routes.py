from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Body
from fastapi.responses import PlainTextResponse

from assistant.infrastructure.container import Container
from assistant.domain.dto.article_dto import ArticlePatch
from assistant.api.errors import ApiError
from assistant.api import mappers, schemas


router = APIRouter()


def get_container(request: Request) -> Container:
    c = getattr(request.app.state, "container", None)
    if c is None:
        raise ApiError(500, "CONTAINER_NOT_INITIALIZED", "container not initialized")
    return c


def get_service(c: Container = Depends(get_container)):
    return c.article_service

def get_renderer(c: Container = Depends(get_container)):
    return c.renderer

def get_parser(c: Container = Depends(get_container)):
    return c.parser

def get_diff_service(c: Container = Depends(get_container)):
    return c.article_diff_service

@router.get("/article/latex", response_class=PlainTextResponse)
def get_article_latex(
    renderer=Depends(get_renderer),
    service=Depends(get_service)
):
    return renderer.render_article(service.get())


@router.post("/article/latex", response_model=schemas.PatchResultOut)
def put_article_latex(
    text: str = Body(..., media_type="text/plain"),
    service=Depends(get_service),
    parser=Depends(get_parser),
    diff_service=Depends(get_diff_service)
):
    current = service.get()
    parsed = parser.parse_article(text)
    ops = diff_service.diff_article(current, parsed)
    if not ops:
        return mappers.patch_result_out(
            type("R", (), {"applied": True, "issues": [], "article": current})()
        )
    result = service.apply_patch(ArticlePatch(ops=ops, comment="editor save"))
    return mappers.patch_result_out(result)

# ============================================================
# Чтение
# ============================================================

@router.get("/article", response_model=schemas.ArticleOut)
def get_article(service=Depends(get_service)):
    art = service.get()
    return mappers.article_out(art)


@router.get("/article/validate", response_model=list[schemas.IssueOut])
def validate_article(service=Depends(get_service)):
    issues = service.validate_current()
    return [mappers.issue_out(i) for i in issues]


# ============================================================
# Патч (общий)
# ============================================================

@router.post("/article/patch", response_model=schemas.PatchResultOut)
def apply_patch(body: schemas.PatchIn, service=Depends(get_service)):
    patch = ArticlePatch(ops=body.ops, comment=body.comment)
    result = service.apply_patch(patch)
    return mappers.patch_result_out(result)


@router.post("/article/patch/dry-run", response_model=schemas.PatchResultOut)
def dry_run_patch(body: schemas.PatchIn, service=Depends(get_service)):
    patch = ArticlePatch(ops=body.ops, comment=body.comment)
    result = service.apply_patch(patch, dry_run=True)
    return mappers.patch_result_out(result)


# ============================================================
# Символы
# ============================================================

@router.post("/symbols", response_model=schemas.PatchResultOut)
def upsert_symbol(body: schemas.SymbolIn, service=Depends(get_service)):
    result = service.upsert_symbol(body.model_dump())
    return mappers.patch_result_out(result)


@router.delete("/symbols/{key}", response_model=schemas.PatchResultOut)
def delete_symbol(key: str, service=Depends(get_service)):
    patch = ArticlePatch(ops=[{"op": "delete_symbol", "key": key}])
    result = service.apply_patch(patch)
    return mappers.patch_result_out(result)


# ============================================================
# Уравнения
# ============================================================

@router.post("/equations", response_model=schemas.PatchResultOut)
def upsert_equation(body: schemas.EquationIn, service=Depends(get_service)):
    result = service.upsert_equation(body.model_dump())
    return mappers.patch_result_out(result)


@router.delete("/equations/{eq_id}", response_model=schemas.PatchResultOut)
def delete_equation(eq_id: str, service=Depends(get_service)):
    patch = ArticlePatch(ops=[{"op": "delete_equation", "eq_id": eq_id}])
    result = service.apply_patch(patch)
    return mappers.patch_result_out(result)


# ============================================================
# Блоки
# ============================================================

@router.post("/blocks", response_model=schemas.PatchResultOut)
def upsert_block(body: schemas.BlockIn, service=Depends(get_service)):
    result = service.upsert_block(body.model_dump())
    return mappers.patch_result_out(result)


@router.delete("/blocks/{block_id}", response_model=schemas.PatchResultOut)
def delete_block(block_id: str, service=Depends(get_service)):
    patch = ArticlePatch(ops=[{"op": "delete_block", "block_id": block_id}])
    result = service.apply_patch(patch)
    return mappers.patch_result_out(result)


# ============================================================
# Привязки
# ============================================================

@router.post("/blocks/{block_id}/equations/{eq_id}", response_model=schemas.PatchResultOut)
def link_eq(block_id: str, eq_id: str, service=Depends(get_service)):
    result = service.link_eq(block_id, eq_id)
    return mappers.patch_result_out(result)


@router.delete("/blocks/{block_id}/equations/{eq_id}", response_model=schemas.PatchResultOut)
def unlink_eq(block_id: str, eq_id: str, service=Depends(get_service)):
    patch = ArticlePatch(ops=[{
        "op": "unlink_eq_from_block", "block_id": block_id, "eq_id": eq_id,
    }])
    result = service.apply_patch(patch)
    return mappers.patch_result_out(result)


@router.post("/blocks/{block_id}/symbols/{symbol_key}", response_model=schemas.PatchResultOut)
def link_symbol(block_id: str, symbol_key: str, service=Depends(get_service)):
    result = service.link_symbol(block_id, symbol_key)
    return mappers.patch_result_out(result)


@router.delete("/blocks/{block_id}/symbols/{symbol_key}", response_model=schemas.PatchResultOut)
def unlink_symbol(block_id: str, symbol_key: str, service=Depends(get_service)):
    patch = ArticlePatch(ops=[{
        "op": "unlink_symbol_from_block",
        "block_id": block_id, "symbol_key": symbol_key,
    }])
    result = service.apply_patch(patch)
    return mappers.patch_result_out(result)


# ============================================================
# Мета
# ============================================================

@router.put("/article/title", response_model=schemas.PatchResultOut)
def set_title(body: schemas.TitleIn, service=Depends(get_service)):
    patch = ArticlePatch(ops=[{"op": "set_title", "title": body.title}])
    result = service.apply_patch(patch)
    return mappers.patch_result_out(result)


@router.put("/article/preamble", response_model=schemas.PatchResultOut)
def set_preamble(body: schemas.PreambleIn, service=Depends(get_service)):
    patch = ArticlePatch(ops=[{"op": "set_preamble", "preamble": body.preamble}])
    result = service.apply_patch(patch)
    return mappers.patch_result_out(result)