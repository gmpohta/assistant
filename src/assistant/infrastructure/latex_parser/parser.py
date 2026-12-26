from __future__ import annotations
import re
from dataclasses import dataclass
from assistant.domain.models.article import Article, Block, Equation


MARK_OPEN = re.compile(
    r"^%\s*>>>\s*BLOCK:(?P<bid>[A-Za-z0-9_\-]+|null)"
    r"(?:\s+order=(?P<order>[\d.]+))?"
    r"(?:\s+title=\"(?P<title>[^\"]*)\")?\s*$"
)
MARK_CLOSE = re.compile(r"^%\s*<<<\s*BLOCK:(?P<bid>[A-Za-z0-9_\-]+|null)\s*$")

EQ_ENV = re.compile(
    r"\\begin\{(?P<env>equation\*?|align\*?|gather\*?)\}(?P<body>.*?)\\end\{(?P=env)\}",
    re.DOTALL,
)
LABEL = re.compile(r"\\label\{(?P<lab>eq:[A-Za-z0-9_\-]+)\}")

# «сырые» символы: \vec{X}, \hat{X}, \bar{X}, греческие команды
SYM_CMD = re.compile(
    r"(?P<full>\\(?:vec|hat|bar|tilde|dot|ddot|mathbf|mathcal|mathbb|mathrm)"
    r"\{[A-Za-z][A-Za-z0-9_]*\})"
)
SYM_GREEK = re.compile(
    r"\\(?P<name>alpha|beta|gamma|delta|epsilon|varepsilon|zeta|eta|theta|vartheta|"
    r"iota|kappa|lambda|mu|nu|xi|pi|rho|sigma|tau|upsilon|phi|varphi|chi|psi|omega|"
    r"Gamma|Delta|Theta|Lambda|Xi|Pi|Sigma|Upsilon|Phi|Psi|Omega)\b"
)


@dataclass
class ParsedBlock:
    block_id: str | None
    order: float
    title: str
    body: str


class LatexArticleParser:
    """Парсит .tex с маркерами блоков в Article."""

    def parse(self, tex: str) -> Article:
        art = Article()
        blocks = self._find_blocks(tex)
        for i, pb in enumerate(blocks, start=1):
            bid = pb.block_id or f"B{art.next_block_num}"
            if pb.block_id is None or pb.block_id == "null":
                bid = f"B{art.next_block_num}"
                art.next_block_num += 1
            order = int(pb.order) if float(pb.order).is_integer() else pb.order  # type: ignore
            b = Block(
                block_id=bid,
                order=order if isinstance(order, int) else i,
                title=pb.title,
                latex_body=pb.body.strip("\n"),
            )
            art.blocks[bid] = b

            # уравнения внутри блока
            for m in EQ_ENV.finditer(pb.body):
                env_body = m.group("body")
                lab = LABEL.search(env_body)
                if not lab:
                    continue
                eq_id = lab.group("lab")
                # тело уравнения без \label
                eq_latex = LABEL.sub("", env_body).strip()
                eq = Equation(
                    eq_id=eq_id,
                    latex=eq_latex,
                    block_id=bid,
                    order_idx=len(b.eq_ids),
                )
                art.equations[eq_id] = eq
                b.eq_ids.append(eq_id)

        # если в файле не было ни одного маркера — считаем весь файл одним блоком
        if not blocks and tex.strip():
            art.blocks["B1"] = Block(block_id="B1", order=1, latex_body=tex)
            art.next_block_num = 2
        elif art.next_block_num == 1 and art.blocks:
            art.next_block_num = max(
                [self._num(bid) for bid in art.blocks] + [0]
            ) + 1
        if art.equations:
            art.next_eq_num = max(
                [self._num(eid.split(":")[-1]) for eid in art.equations] + [0]
            ) + 1
        return art

    # ---------- helpers ----------
    @staticmethod
    def _num(s: str) -> int:
        m = re.search(r"(\d+)$", s)
        return int(m.group(1)) if m else 0

    def _find_blocks(self, tex: str) -> list[ParsedBlock]:
        lines = tex.splitlines()
        out: list[ParsedBlock] = []
        cur: ParsedBlock | None = None
        buf: list[str] = []
        for ln in lines:
            mo = MARK_OPEN.match(ln)
            mc = MARK_CLOSE.match(ln)
            if mo:
                if cur is not None:
                    raise ValueError(f"Вложенный маркер блока: {ln!r}")
                cur = ParsedBlock(
                    block_id=mo.group("bid"),
                    order=float(mo.group("order") or 0),
                    title=mo.group("title") or "",
                    body="",
                )
                buf = []
                continue
            if mc:
                if cur is None:
                    raise ValueError(f"Закрывающий маркер без открывающего: {ln!r}")
                cur.body = "\n".join(buf)
                out.append(cur)
                cur = None
                buf = []
                continue
            if cur is not None:
                buf.append(ln)
            else:
                # текст вне блоков — игнорируем (преамбула/комментарии)
                pass
        if cur is not None:
            raise ValueError(f"Блок {cur.block_id} не закрыт")
        return out
