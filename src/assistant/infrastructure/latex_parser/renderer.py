from __future__ import annotations
from assistant.domain.models.article import Article, Block

class LatexArticleRenderer:
    def render(self, article: Article) -> str:
        out: list[str] = []
        out.append(article.preamble.rstrip())
        out.append("")
        if article.title:
            out.append(f"\\title{{{article.title}}}")
            out.append("\\begin{document}")
            out.append("\\maketitle")
            out.append("")

        blocks = sorted(article.blocks.values(), key=lambda b: (b.order, b.block_id))

        for b in blocks:
            out.append(b.latex_body)

        if article.title:
            out.append("\\end{document}")
        return "\n".join(out) + "\n"