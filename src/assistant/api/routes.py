from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import PlainTextResponse

from assistant.infrastructure.container import Container
from assistant.domain.models.article import Symbol, SymbolForm, Equation
from . import mappers
from .schemas import (
    ArticleOut,
    EquationIn,
    EquationOut,
    EquationPatch,
    SymbolIn,
    SymbolOut,
    SymbolPatch,
    ValidateSummaryOut,
    ImportResultOut,
    SymbolsListOut,
    OkEnvelope,
    SymbolFormIn
)
from .errors import ApiError

router = APIRouter()


def get_container(request: Request) -> Container:
    c = getattr(request.app.state, "container", None)
    if c is None:
        raise ApiError(500, "CONTAINER_NOT_INITIALIZED", "container not initialized")
    return c


# ───────────────────────── article ─────────────────────────

@router.get("/article", response_model=OkEnvelope[ArticleOut])
def get_article(c: Container = Depends(get_container)):
    art = c.article_service.get_article()
    issues = c.article_service.validate_current()
    return OkEnvelope[ArticleOut](
        data=mappers.article_to_out(art),
        issues=mappers.issues_to_out(issues),
    )


@router.get("/tex", response_class=PlainTextResponse)
def get_tex(
    c: Container = Depends(get_container),
):
    return PlainTextResponse(
        c.article_service.get_tex()
    )


@router.get("/validate", response_model=OkEnvelope[ValidateSummaryOut])
def validate_now(c: Container = Depends(get_container)):
    issues = c.article_service.validate_current()
    errors = sum(1 for i in issues if i.severity == "error")
    warnings = sum(1 for i in issues if i.severity == "warning")
    return OkEnvelope[ValidateSummaryOut](
        data=ValidateSummaryOut(errors=errors, warnings=warnings),
        issues=mappers.issues_to_out(issues),
    )


@router.post("/import", response_model=OkEnvelope[ImportResultOut])
async def import_tex(request: Request, c: Container = Depends(get_container)):
    tex = (await request.body()).decode("utf-8")
    if not tex.strip():
        raise ApiError(400, "EMPTY_TEX", "Пустой TeX")

    try:
        res = c.article_service.import_tex(tex)
    except ValueError as e:
        raise ApiError(422, "PARSE_ERROR", str(e))

    return OkEnvelope[ImportResultOut](
        data=ImportResultOut(
            saved=res.saved,
            article=mappers.article_to_out(res.article),
        ),
        issues=mappers.issues_to_out(res.issues),
    )


# ───────────────────────── symbols ─────────────────────────

@router.get("/symbols", response_model=OkEnvelope[SymbolsListOut])
def list_symbols(c: Container = Depends(get_container)):
    art = c.article_service.get_article()
    return OkEnvelope[SymbolsListOut](
        data=SymbolsListOut(symbols={
            k: mappers.sym_to_out(v) for k, v in art.symbols.items()
        }),
    )


@router.post("/symbols", response_model=OkEnvelope[SymbolOut])
async def add_symbol(payload: SymbolIn, c: Container = Depends(get_container)):
    art = c.article_service.get_article()
    if payload.key in art.symbols:
        raise ApiError(409, "SYMBOL_EXISTS", f"Символ {payload.key} уже существует")

    sym = Symbol(
        key=payload.key,
        tags=list(payload.tags),
        meaning=payload.meaning,
        used_in=list(payload.used_in),
    )
    sym.forms.append(SymbolForm(latex=payload.latex, is_canonical=True))
    art.symbols[payload.key] = sym

    issues = c.article_service.validator.validate(art)
    saved = not any(i.severity == "error" for i in issues)
    if saved:
        c.article_service.repo.save(art)

    return OkEnvelope[SymbolOut](
        data=mappers.sym_to_out(sym),
        issues=mappers.issues_to_out(issues),
    )


@router.patch("/symbols/{key}", response_model=OkEnvelope[SymbolOut])
async def patch_symbol(
    key: str, payload: SymbolPatch, c: Container = Depends(get_container)
):
    art = c.article_service.get_article()
    sym = art.symbols.get(key)
    if sym is None:
        raise ApiError(404, "SYMBOL_NOT_FOUND", f"Символ {key} не найден")

    data = payload.model_dump(exclude_unset=True)
    if "latex" in data:
        canon = next((f for f in sym.forms if f.is_canonical), None)
        if canon is None:
            sym.forms.append(SymbolForm(latex=data["latex"], is_canonical=True))
        else:
            canon.latex = data["latex"]
    for f in ("meaning", "tags", "used_in"):
        if f in data:
            setattr(sym, f, data[f])

    issues = c.article_service.validator.validate(art)
    saved = not any(i.severity == "error" for i in issues)
    if saved:
        c.article_service.repo.save(art)

    return OkEnvelope[SymbolOut](
        data=mappers.sym_to_out(sym),
        issues=mappers.issues_to_out(issues),
    )


@router.delete("/symbols/{key}", response_model=OkEnvelope[None])
def delete_symbol(key: str, c: Container = Depends(get_container)):
    art = c.article_service.get_article()
    if key not in art.symbols:
        raise ApiError(404, "SYMBOL_NOT_FOUND", f"Символ {key} не найден")

    del art.symbols[key]
    for b in art.blocks.values():
        if key in b.symbol_keys:
            b.symbol_keys.remove(key)
        if key in b.refs_sym:
            b.refs_sym.remove(key)
    for e in art.equations.values():
        e.symbols = [k for k in e.symbols if k != key]

    issues = c.article_service.validator.validate(art)
    saved = not any(i.severity == "error" for i in issues)
    if saved:
        c.article_service.repo.save(art)

    return OkEnvelope[None](data=None, issues=mappers.issues_to_out(issues))


# ───────────────────────── equations ─────────────────────────

@router.post("/equations", response_model=OkEnvelope[EquationOut])
async def add_equation(payload: EquationIn, c: Container = Depends(get_container)):
    art = c.article_service.get_article()
    if payload.eq_id in art.equations:
        raise ApiError(409, "EQ_EXISTS", f"Уравнение {payload.eq_id} уже существует")
    block = art.blocks.get(payload.block_id)
    if block is None:
        raise ApiError(404, "BLOCK_NOT_FOUND", f"Блок {payload.block_id} не найден")

    eq = Equation(
        eq_id=payload.eq_id,
        latex=payload.latex,
        block_id=payload.block_id,
        symbols=list(payload.symbols),
        derived_from=list(payload.derived_from),
        tags=list(payload.tags),
        note=payload.note,
        order_idx=len(block.eq_ids),
    )
    art.equations[eq.eq_id] = eq
    if eq.eq_id not in block.eq_ids:
        block.eq_ids.append(eq.eq_id)

    issues = c.article_service.validator.validate(art)
    saved = not any(i.severity == "error" for i in issues)
    if saved:
        c.article_service.repo.save(art)

    return OkEnvelope[EquationOut](
        data=mappers.eq_to_out(eq),
        issues=mappers.issues_to_out(issues),
    )


@router.patch("/equations/{eq_id}", response_model=OkEnvelope[EquationOut])
async def patch_equation(
    eq_id: str, payload: EquationPatch, c: Container = Depends(get_container)
):
    art = c.article_service.get_article()
    eq = art.equations.get(eq_id)
    if eq is None:
        raise ApiError(404, "EQ_NOT_FOUND", f"Уравнение {eq_id} не найдено")

    for f, v in payload.model_dump(exclude_unset=True).items():
        setattr(eq, f, v)

    issues = c.article_service.validator.validate(art)
    saved = not any(i.severity == "error" for i in issues)
    if saved:
        c.article_service.repo.save(art)

    return OkEnvelope[EquationOut](
        data=mappers.eq_to_out(eq),
        issues=mappers.issues_to_out(issues),
    )


@router.post("/symbols/{key}/forms", response_model=OkEnvelope[SymbolOut])
async def add_symbol_form(key: str, payload: SymbolFormIn, c=Depends(get_container)):
    art = c.article_service.get_article()
    sym = art.symbols.get(key)
    if sym is None:
        raise ApiError(404, "SYMBOL_NOT_FOUND", f"Символ {key} не найден")
    sym.forms.append(SymbolForm(
        latex=payload.latex,
        is_canonical=payload.is_canonical,
        note=payload.note,
    ))
    issues = c.article_service.validator.validate(art)
    if not any(i.severity == "error" for i in issues):
        c.article_service.repo.save(art)
    return OkEnvelope[SymbolOut](
        data=mappers.sym_to_out(sym),
        issues=mappers.issues_to_out(issues),
    )

@router.delete("/symbols/{key}/forms/{latex:path}", response_model=OkEnvelope[SymbolOut])
def delete_symbol_form(key: str, latex: str, c=Depends(get_container)):
    art = c.article_service.get_article()
    sym = art.symbols.get(key)
    if sym is None:
        raise ApiError(404, "SYMBOL_NOT_FOUND", f"Символ {key} не найден")
    before = len(sym.forms)
    sym.forms = [f for f in sym.forms if f.latex != latex]
    if len(sym.forms) == before:
        raise ApiError(404, "FORM_NOT_FOUND", f"Форма {latex} не найдена")
    issues = c.article_service.validator.validate(art)
    if not any(i.severity == "error" for i in issues):
        c.article_service.repo.save(art)
    return OkEnvelope[SymbolOut](
        data=mappers.sym_to_out(sym),
        issues=mappers.issues_to_out(issues),
    )