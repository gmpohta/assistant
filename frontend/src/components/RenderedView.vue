<script setup>
/**
 * Предпросмотр статьи: блоки и формулы, отрендеренные KaTeX.
 * Императивный рендер в контейнер, т.к. содержимое — сырой TeX.
 */
import { ref, watch, onMounted } from "vue";
import katex from "katex";
import "katex/dist/katex.min.css";

const props = defineProps({
  article: { type: Object, default: null },
});

const root = ref(null);

function renderMath(el) {
  // Аналог katex auto-render: $$...$$ и $...$
  const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
  const nodes = [];
  let n;
  while ((n = walker.nextNode())) nodes.push(n);

  const delim = [
    { left: "$$", right: "$$", display: true },
    { left: "$", right: "$", display: false },
  ];

  for (const node of nodes) {
    const text = node.nodeValue;
    if (!text || !text.includes("$")) continue;

    const frag = document.createDocumentFragment();
    let pos = 0;
    let matched = false;

    while (pos < text.length) {
      let best = null;
      for (const d of delim) {
        if (text.startsWith(d.left, pos)) {
          best = d;
          break;
        }
      }
      if (!best) {
        frag.appendChild(document.createTextNode(text[pos]));
        pos += 1;
        continue;
      }
      const start = pos + best.left.length;
      const end = text.indexOf(best.right, start);
      if (end === -1) {
        frag.appendChild(document.createTextNode(text[pos]));
        pos += 1;
        continue;
      }
      const expr = text.slice(start, end);
      const span = document.createElement("span");
      try {
        katex.render(expr, span, { displayMode: best.display, throwOnError: false });
      } catch {
        span.textContent = best.left + expr + best.right;
      }
      frag.appendChild(span);
      pos = end + best.right.length;
      matched = true;
    }

    if (matched) node.parentNode.replaceChild(frag, node);
  }
}

function render() {
  const el = root.value;
  if (!el) return;
  el.innerHTML = "";

  if (props.article?.title) {
    const h = document.createElement("h2");
    h.className = "article-title";
    h.textContent = props.article.title;
    el.appendChild(h);
  }

  const blocks = Object.values(props.article?.blocks || {}).sort(
    (a, b) => (a.order ?? 0) - (b.order ?? 0),
  );

  for (const b of blocks) {
    const wrap = document.createElement("div");
    wrap.className = "block";
    wrap.innerHTML = `
      <div class="block-header">${b.block_id} · ${b.title || ""}</div>
      <div class="block-body"></div>`;
    const body = wrap.querySelector(".block-body");
    body.textContent = b.latex_body || "";

    const eqs = (b.eq_ids || [])
      .map((id) => props.article.equations?.[id])
      .filter(Boolean);
    for (const eq of eqs) {
      const eqEl = document.createElement("div");
      eqEl.className = "eq";
      eqEl.textContent = `$$${eq.latex}$$`;
      body.appendChild(eqEl);
    }
    el.appendChild(wrap);
  }
  renderMath(el);
}

watch(() => props.article, render, { deep: true });
onMounted(render);
</script>

<template>
  <div id="rendered-view" ref="root"></div>
</template>
