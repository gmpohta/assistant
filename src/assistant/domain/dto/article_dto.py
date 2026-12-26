from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ValidationIssue:
    code: str
    severity: str
    message: str
    block_id: Optional[str] = None
    eq_id: Optional[str] = None
    symbol_key: Optional[str] = None
    fixable: bool = False
    payload: dict = field(default_factory=dict)
