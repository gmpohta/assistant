from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from assistant.domain.dto.article_dto import ValidationIssue

class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"


class Fixability(str, Enum):
    NONE = "none"          # только человек/диалог
    SAFE = "safe"          # fix_safe() применяет автоматически
    SUGGEST = "suggest"    # fix_safe() предлагает, человек подтверждает


@dataclass(frozen=True)
class Rule:
    code: str
    severity: Severity
    fixability: Fixability
    title: str                       # короткое человеческое имя
    description: str                 # что именно нарушено
    ui_action: str | None = None     # id действия в ISSUE_ACTIONS (app.js)
    # какие поля ValidationIssue обязаны быть заполнены
    requires_block: bool = False
    requires_eq: bool = False
    requires_symbol: bool = False

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "severity": self.severity.value,
            "fixability": self.fixability.value,
            "title": self.title,
            "description": self.description,
            "ui_action": self.ui_action,
        }


# ============================================================
# Единый реестр. Порядок = порядок проверки.
# ============================================================

RULES: dict[str, Rule] = {}


def _register(rule: Rule) -> Rule:
    if rule.code in RULES:
        raise RuntimeError(f"Дублирующийся код правила: {rule.code}")
    RULES[rule.code] = rule
    return rule


R_E_SYMBOL_UNKNOWN = _register(Rule(
    code="E_SYMBOL_UNKNOWN",
    severity=Severity.ERROR,
    fixability=Fixability.SAFE,       # все случаи чинятся удалением ссылки/поля
    title="Ссылка на несуществующий символ",
    description="Где-то (block.symbol_keys, block.refs_sym, eq.symbols, "
                "latex_body) указан symbol_key, "
                "которого нет в symbols.",
    ui_action="create-symbol",
    # обязательные поля зависят от where — проверяем в issue()
    requires_block=False, requires_eq=False, requires_symbol=False,
))


R_E_EQUATION_UNKNOWN = _register(Rule(
    code="E_EQUATION_UNKNOWN",
    severity=Severity.ERROR,
    fixability=Fixability.SAFE,
    title="Ссылка на несуществующее уравнение",
    description="Где-то (block.eq_ids, block.refs_eq, eq.derived_from, latex_body) "
                "указан eq_id, которого нет в equations.",
    ui_action="parse-equation",
    requires_block=False, requires_eq=False, requires_symbol=False,
))

R_E_EQ_WRONG_BLOCK = _register(Rule(
    code="E_EQ_WRONG_BLOCK",
    severity=Severity.ERROR,
    fixability=Fixability.NONE,
    title="Уравнение принадлежит другому блоку",
    description="eq.block_id != block.block_id, при этом eq_id указан в block.eq_ids.",
    ui_action="move-eq",
    requires_block=True, requires_eq=True,
))

R_E_EQ_NOT_LINKED = _register(Rule(
    code="E_EQ_NOT_LINKED",
    severity=Severity.WARNING,
    fixability=Fixability.SAFE,
    title="Уравнение не привязано к своему блоку",
    description="eq.block_id указывает на блок, но eq_id отсутствует в block.eq_ids.",
    ui_action="fix-safe",
    requires_block=True, requires_eq=True,
))


R_E_REF_SYM_MISSING = _register(Rule(
    code="E_REF_SYM_MISSING",
    severity=Severity.ERROR,
    fixability=Fixability.SAFE,
    title="Ссылка на несуществующий символ",
    description="block.refs_sym указывает на symbol_key, которого нет в symbols.",
    ui_action="fix-safe",
    requires_block=True, requires_symbol=True,
))


R_W_LATEX_COLLISION = _register(Rule(
    code="W_LATEX_COLLISION",
    severity=Severity.WARNING,
    fixability=Fixability.NONE,
    title="Одинаковый LaTeX у разных символов",
    description="Два и более symbol имеют идентичный latex (с точностью до пробелов).",
    ui_action="open-symbols",
))


R_E_EQ_UNPARSED = _register(Rule(
    code="E_EQ_UNPARSED",
    severity=Severity.ERROR,
    fixability=Fixability.NONE,
    title="\\label без записи в equations",
    description="В latex_body есть \\label{eq:...}, но соответствующего equation нет.",
    ui_action="parse-equation",
    requires_block=True, requires_eq=True,
))

R_E_OP_UNKNOWN = _register(Rule(
    code="E_OP_UNKNOWN",
    severity=Severity.ERROR,
    fixability=Fixability.NONE,
    title="Неизвестная операция патча",
    description="op не входит в реестр операций ArticlePatch.",
    ui_action=None,
))

R_E_OP_TARGET_MISSING = _register(Rule(
    code="E_OP_TARGET_MISSING",
    severity=Severity.ERROR,
    fixability=Fixability.NONE,
    title="Цель операции не найдена",
    description="delete_*/link_*/upsert_equation ссылается на несуществующий "
                "block/eq/symbol либо на отсутствующее обязательное поле.",
    ui_action="open-article",
))

R_E_OP_DUPLICATE_ID = _register(Rule(
    code="E_OP_DUPLICATE_ID",
    severity=Severity.ERROR,
    fixability=Fixability.NONE,
    title="Дубликат операции в патче",
    description="Две upsert_* операции с одним id в одном патче.",
    ui_action=None,
))

R_W_OP_NOOP = _register(Rule(
    code="W_OP_NOOP",
    severity=Severity.WARNING,
    fixability=Fixability.SAFE,
    title="Операция ничего не меняет",
    description="Повторный линк/удаление отсутствующей связи.",
    ui_action="fix-safe",
))


# ============================================================
# Хелперы для валидатора
# ============================================================

def issue(rule: Rule, message: str, **kwargs) -> ValidationIssue:
    """Создаёт ValidationIssue, подставляя severity/fixable из реестра.
    Проверяет обязательные поля."""
    from assistant.domain.ports import ValidationIssue

    if rule.requires_block and not kwargs.get("block_id"):
        raise ValueError(f"{rule.code}: требуется block_id")
    if rule.requires_eq and not kwargs.get("eq_id"):
        raise ValueError(f"{rule.code}: требуется eq_id")
    if rule.requires_symbol and not kwargs.get("symbol_key"):
        raise ValueError(f"{rule.code}: требуется symbol_key")

    return ValidationIssue(
        code=rule.code,
        severity=rule.severity.value,
        message=message,
        fixable=(rule.fixability == Fixability.SAFE),
        **kwargs,
    )