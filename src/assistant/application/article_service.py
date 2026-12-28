from __future__ import annotations
from dataclasses import dataclass, asdict
from copy import deepcopy
from typing import Any

from assistant.domain.ports import (
    ArticleRepository,
    ArticleValidator
)

from assistant.domain.models.article import Article, Symbol, SymbolForm, Equation, Block
from assistant.domain.dto.article_dto import ValidationIssue, ArticlePatch, PatchResult
from assistant.domain.validation.validation_rules import (
    issue, R_E_OP_UNKNOWN, R_E_OP_TARGET_MISSING,
    R_E_OP_DUPLICATE_ID, R_W_OP_NOOP,
)


class ArticleService:
    def __init__(self, repo: ArticleRepository, validator: ArticleValidator):
        self._repo = repo
        self._validator = validator

    # ---------- чтение ----------

    def get(self) -> Article:
        return self._repo.load()

    # ---------- валидация текущего состояния ----------

    def validate_current(self) -> list[ValidationIssue]:
        return self._validator.validate(self._repo.load())

    # ---------- применение патча ----------

    def apply_patch(self, patch: ArticlePatch, *, dry_run: bool = False) -> PatchResult:
        """Применяет патч к текущей статье.

        Шаги:
          1. load текущей статьи
          2. apply_patch (операционные проверки)
          3. validator.validate(article') (семантические проверки)
          4. если есть ERROR — не сохраняем, возвращаем issues
          5. если только WARNING — сохраняем (если не dry_run)
        """
        current = self._repo.load()

        next_article, op_issues = self.apply_ops_patch(current, patch.ops)
        sem_issues = self._validator.validate(next_article)

        all_issues = list(op_issues) + list(sem_issues)
        has_errors = any(i.severity == "error" for i in all_issues)

        if has_errors:
            return PatchResult(
                article=next_article,
                issues=all_issues,
                applied=False,
            )

        if not dry_run:
            self._repo.save(next_article)

        return PatchResult(
            article=next_article,
            issues=all_issues,
            applied=not dry_run,
        )

    # ---------- удобные обёртки под типовые действия редактора ----------

    def upsert_symbol(self, symbol: dict, *, dry_run: bool = False) -> PatchResult:
        return self.apply_patch(ArticlePatch(ops=[{
            "op": "upsert_symbol", "symbol": symbol,
        }]), dry_run=dry_run)

    def upsert_equation(self, equation: dict, *, dry_run: bool = False) -> PatchResult:
        return self.apply_patch(ArticlePatch(ops=[{
            "op": "upsert_equation", "equation": equation,
        }]), dry_run=dry_run)

    def upsert_block(self, block: dict, *, dry_run: bool = False) -> PatchResult:
        return self.apply_patch(ArticlePatch(ops=[{
            "op": "upsert_block", "block": block,
        }]), dry_run=dry_run)

    def link_eq(self, block_id: str, eq_id: str, *, dry_run: bool = False) -> PatchResult:
        return self.apply_patch(ArticlePatch(ops=[{
            "op": "link_eq_to_block", "block_id": block_id, "eq_id": eq_id,
        }]), dry_run=dry_run)

    def link_symbol(self, block_id: str, symbol_key: str, *, dry_run: bool = False) -> PatchResult:
        return self.apply_patch(ArticlePatch(ops=[{
            "op": "link_symbol_to_block", "block_id": block_id, "symbol_key": symbol_key,
        }]), dry_run=dry_run)

    # ---------- для ИИ: атомарный «создать символ + уравнение + блок» ----------

    def apply_ai_patch(self, patch: ArticlePatch) -> PatchResult:
        """То же, что apply_patch, но семантика ошибок строже:
        ИИ-патч с ERROR отбрасывается целиком (applied=False),
        WARNING возвращается как подсказка ИИ для следующей итерации.
        """
        return self.apply_patch(patch, dry_run=False)

    def apply_ops_patch(self, article: Article, ops: list[dict[str, Any]]) -> tuple[Article, list[ValidationIssue]]:
        """Применяет операции к копии статьи. Возвращает (article', issues).

        Ошибки операционного уровня (неизвестный op, отсутствует цель) не
        прерывают применение — они копятся в issues, а операция пропускается.
        Это позволяет ИИ получить сразу все ошибки патча.
        """
        out = deepcopy(article)
        issues: list[ValidationIssue] = []
        seen_ids: dict[str, str] = {}  # (kind, id) -> op

        for raw in ops:
            op = raw.get("op")
            handler = self._HANDLERS.get(op)
            if handler is None:
                issues.append(issue(
                    R_E_OP_UNKNOWN,
                    f"Неизвестная операция патча: {op!r}",
                    payload={"op": op},
                ))
                continue

            # дубликаты upsert в одном патче
            key = handler["id_of"](raw)

            if key is not None:
                sig = f"{op}:{key}"
                if sig in seen_ids:
                    issues.append(issue(
                        R_E_OP_DUPLICATE_ID,
                        f"Операция {op} для {key} встречается в патче повторно",
                        payload={"op": op, "id": key, "first_index": seen_ids[sig]},
                    ))
                    continue
                seen_ids[sig] = op

            issues.extend(handler["fn"](out, raw))

        return out, issues


    # ---------- handlers ----------
    @staticmethod
    def _apply_upsert_symbol(art: Article, raw: dict) -> list[ValidationIssue]:
        data = raw.get("symbol") or {}
        key = data.get("key")
        if not key:
            return [issue(R_E_OP_TARGET_MISSING,
                        "upsert_symbol без symbol.key",
                        payload={"op": "upsert_symbol"})]

        forms = [SymbolForm(
            latex=f.get("latex", ""),
            is_canonical=bool(f.get("is_canonical", False)),
            note=f.get("note", ""),
        ) for f in data.get("forms", [])]

        sym = Symbol(
            key=key,
            forms=forms,
            tags=list(data.get("tags", [])),
            meaning=data.get("meaning", ""),
        )

        existed = key in art.symbols
        art.symbols[key] = sym
        if existed:
            # форма могла измениться — used_in в модели производное, чистить нечего
            pass
        return []

    @staticmethod
    def _apply_delete_symbol(art: Article, raw: dict) -> list[ValidationIssue]:
        key = raw.get("key")
        if not key:
            return [issue(R_E_OP_TARGET_MISSING, "delete_symbol без key",
                        payload={"op": "delete_symbol"})]
        if key not in art.symbols:
            return [issue(R_E_OP_TARGET_MISSING,
                        f"delete_symbol: символ {key} не найден",
                        symbol_key=key,
                        payload={"op": "delete_symbol", "key": key})]
        del art.symbols[key]
        # каскад в домене: убираем символ из equations.symbols и block.symbol_keys
        for eq in art.equations.values():
            if key in eq.symbols:
                eq.symbols.remove(key)
        for b in art.blocks.values():
            if key in b.symbol_keys:
                b.symbol_keys.remove(key)
        return []

    @staticmethod
    def _apply_upsert_equation(art: Article, raw: dict) -> list[ValidationIssue]:
        data = raw.get("equation") or {}
        eq_id = data.get("eq_id")
        if not eq_id:
            return [issue(R_E_OP_TARGET_MISSING,
                        "upsert_equation без equation.eq_id",
                        payload={"op": "upsert_equation"})]
        block_id = data.get("block_id", "")
        if block_id not in art.blocks:
            return [issue(R_E_OP_TARGET_MISSING,
                        f"upsert_equation: блок {block_id} не найден",
                        eq_id=eq_id, block_id=block_id,
                        payload={"op": "upsert_equation"})]

        eq = Equation(
            eq_id=eq_id,
            latex=data.get("latex", ""),
            block_id=block_id,
            symbols=list(data.get("symbols", [])),
            derived_from=list(data.get("derived_from", [])),
            tags=list(data.get("tags", [])),
            note=data.get("note", ""),
        )

        existed = eq_id in art.equations
        old_block = art.equations[eq_id].block_id if existed else None
        art.equations[eq_id] = eq

        # синхронизация владения: eq_id в block.eq_ids
        if existed and old_block != block_id and old_block in art.blocks:
            if eq_id in art.blocks[old_block].eq_ids:
                art.blocks[old_block].eq_ids.remove(eq_id)
        target = art.blocks[block_id]
        if eq_id not in target.eq_ids:
            target.eq_ids.append(eq_id)

        return []

    @staticmethod
    def _apply_delete_equation(art: Article, raw: dict) -> list[ValidationIssue]:
        eq_id = raw.get("eq_id")
        if not eq_id:
            return [issue(R_E_OP_TARGET_MISSING, "delete_equation без eq_id",
                        payload={"op": "delete_equation"})]
        eq = art.equations.get(eq_id)
        if eq is None:
            return [issue(R_E_OP_TARGET_MISSING,
                        f"delete_equation: уравнение {eq_id} не найдено",
                        eq_id=eq_id,
                        payload={"op": "delete_equation"})]

        b = art.blocks.get(eq.block_id)
        if b and eq_id in b.eq_ids:
            b.eq_ids.remove(eq_id)
        del art.equations[eq_id]

        # каскад: убираем eq_id из derived_from других уравнений
        for other in art.equations.values():
            if eq_id in other.derived_from:
                other.derived_from.remove(eq_id)
        return []

    @staticmethod
    def _apply_upsert_block(art: Article, raw: dict) -> list[ValidationIssue]:
        data = raw.get("block") or {}
        block_id = data.get("block_id")
        if not block_id:
            return [issue(R_E_OP_TARGET_MISSING,
                        "upsert_block без block.block_id",
                        payload={"op": "upsert_block"})]

        b = Block(
            block_id=block_id,
            order=int(data.get("order", 0)),
            title=data.get("title", ""),
            summary=data.get("summary", ""),
            latex_body=data.get("latex_body", ""),
            eq_ids=list(data.get("eq_ids", [])),
            symbol_keys=list(data.get("symbol_keys", [])),
        )
        art.blocks[block_id] = b

        # синхронизация обратной стороны: equations.block_id
        for eq_id in b.eq_ids:
            eq = art.equations.get(eq_id)
            if eq and eq.block_id != block_id:
                # переносим уравнение в этот блок (и убираем из старого)
                old = art.blocks.get(eq.block_id)
                if old and eq_id in old.eq_ids:
                    old.eq_ids.remove(eq_id)
                eq.block_id = block_id

        # уравнения, которые были в блоке, но не перечислены — отвязываем
        for eq in art.equations.values():
            if eq.block_id == block_id and eq.eq_id not in b.eq_ids:
                eq.block_id = ""  # станет ошибкой в валидаторе — это честно
        return []

    @staticmethod
    def _apply_delete_block(art: Article, raw: dict) -> list[ValidationIssue]:
        block_id = raw.get("block_id")
        if not block_id:
            return [issue(R_E_OP_TARGET_MISSING, "delete_block без block_id",
                        payload={"op": "delete_block"})]
        if block_id not in art.blocks:
            return [issue(R_E_OP_TARGET_MISSING,
                        f"delete_block: блок {block_id} не найден",
                        block_id=block_id,
                        payload={"op": "delete_block"})]
        del art.blocks[block_id]
        # каскад: уравнения блока удаляются
        to_drop = [eq_id for eq_id, eq in art.equations.items() if eq.block_id == block_id]
        for eq_id in to_drop:
            art.equations.pop(eq_id, None)
        for eq in art.equations.values():
            eq.derived_from = [d for d in eq.derived_from if d not in to_drop]
        return []

    @staticmethod
    def _apply_link_eq(art: Article, raw: dict) -> list[ValidationIssue]:
        block_id = raw.get("block_id"); eq_id = raw.get("eq_id")
        b = art.blocks.get(block_id); eq = art.equations.get(eq_id)
        if not b or not eq:
            return [issue(R_E_OP_TARGET_MISSING,
                        f"link_eq_to_block: block={block_id!r} eq={eq_id!r}",
                        block_id=block_id or None, eq_id=eq_id or None,
                        payload={"op": "link_eq_to_block"})]
        if eq.block_id != block_id:
            old = art.blocks.get(eq.block_id)
            if old and eq_id in old.eq_ids:
                old.eq_ids.remove(eq_id)
            eq.block_id = block_id
        if eq_id not in b.eq_ids:
            b.eq_ids.append(eq_id)
        return []

    @staticmethod
    def _apply_unlink_eq(art: Article, raw: dict) -> list[ValidationIssue]:
        block_id = raw.get("block_id"); eq_id = raw.get("eq_id")
        b = art.blocks.get(block_id); eq = art.equations.get(eq_id)
        if not b or not eq:
            return [issue(R_E_OP_TARGET_MISSING,
                        f"unlink_eq_from_block: block={block_id!r} eq={eq_id!r}",
                        block_id=block_id or None, eq_id=eq_id or None,
                        payload={"op": "unlink_eq_from_block"})]
        if eq_id in b.eq_ids:
            b.eq_ids.remove(eq_id)
        if eq.block_id == block_id:
            eq.block_id = ""
        return []

    @staticmethod
    def _apply_link_sym(art: Article, raw: dict) -> list[ValidationIssue]:
        block_id = raw.get("block_id"); key = raw.get("symbol_key")
        b = art.blocks.get(block_id)
        if not b or key not in art.symbols:
            return [issue(R_E_OP_TARGET_MISSING,
                        f"link_symbol_to_block: block={block_id!r} symbol={key!r}",
                        block_id=block_id or None, symbol_key=key or None,
                        payload={"op": "link_symbol_to_block"})]
        if key not in b.symbol_keys:
            b.symbol_keys.append(key)
        return []

    @staticmethod
    def _apply_unlink_sym(art: Article, raw: dict) -> list[ValidationIssue]:
        block_id = raw.get("block_id"); key = raw.get("symbol_key")
        b = art.blocks.get(block_id)
        if not b:
            return [issue(R_E_OP_TARGET_MISSING,
                        f"unlink_symbol_from_block: block={block_id!r}",
                        block_id=block_id or None, symbol_key=key or None,
                        payload={"op": "unlink_symbol_from_block"})]
        if key in b.symbol_keys:
            b.symbol_keys.remove(key)
        return []

    @staticmethod
    def _apply_set_title(art: Article, raw: dict) -> list[ValidationIssue]:
        art.title = raw.get("title", "")
        return []

    @staticmethod
    def _apply_set_preamble(art: Article, raw: dict) -> list[ValidationIssue]:
        art.preamble = raw.get("preamble", "")
        return []


    _HANDLERS: dict[str, dict] = {
        "upsert_symbol":           {"fn": _apply_upsert_symbol,       "id_of": lambda r: (r.get("symbol") or {}).get("key")},
        "delete_symbol":           {"fn": _apply_delete_symbol,       "id_of": lambda r: r.get("key")},
        "upsert_equation":         {"fn": _apply_upsert_equation,     "id_of": lambda r: (r.get("equation") or {}).get("eq_id")},
        "delete_equation":         {"fn": _apply_delete_equation,     "id_of": lambda r: r.get("eq_id")},
        "upsert_block":            {"fn": _apply_upsert_block,        "id_of": lambda r: (r.get("block") or {}).get("block_id")},
        "delete_block":            {"fn": _apply_delete_block,        "id_of": lambda r: r.get("block_id")},
        "link_eq_to_block":        {"fn": _apply_link_eq,             "id_of": lambda r: None},
        "unlink_eq_from_block":    {"fn": _apply_unlink_eq,           "id_of": lambda r: None},
        "link_symbol_to_block":    {"fn": _apply_link_sym,            "id_of": lambda r: None},
        "unlink_symbol_from_block":{"fn": _apply_unlink_sym,          "id_of": lambda r: None},
        "set_title":               {"fn": _apply_set_title,           "id_of": lambda r: None},
        "set_preamble":            {"fn": _apply_set_preamble,        "id_of": lambda r: None},
    }