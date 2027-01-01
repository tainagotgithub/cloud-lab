#!/usr/bin/env python3
"""Gera o site interativo do cloud-lab em site/ a partir dos .md.

Uso: python3 tools/build_site.py
Depois abra site/index.html no navegador.
"""

import html
import re
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site"

# O GABARITO.md fica de fora de propósito: é material do mentor.
PAGES = [
    ("index", ROOT / "README.md", "Início", ""),
    ("fase-0", ROOT / "exercicios/00-preparacao.md", "Fase 0 — Preparação", ""),
    ("fase-1", ROOT / "exercicios/01-containers.md", "Fase 1 — Containers", ""),
    ("fase-2", ROOT / "exercicios/02-observabilidade.md", "Fase 2 — Observabilidade", ""),
    ("fase-3", ROOT / "exercicios/03-orquestracao.md", "Fase 3 — Orquestração", ""),
    ("fase-4", ROOT / "exercicios/04-quebra-e-conserta.md", "Fase 4 — Quebra e conserta", ""),
    ("fase-5", ROOT / "exercicios/05-ci.md", "Fase 5 — CI", ""),
    ("fase-6", ROOT / "exercicios/06-aws.md", "Fase 6 — AWS", ""),
    ("fase-7", ROOT / "exercicios/07-azure.md", "Fase 7 — Azure", ""),
]

EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\U0001F1E6-\U0001F1FF]+"
)


def strip_emoji(s: str) -> str:
    return EMOJI_RE.sub("", s)

CSS = """
:root {
  --bg: #0f1420; --panel: #161d2e; --panel2: #1b2438; --text: #e6ebf5;
  --muted: #93a0b8; --accent: #6ee7b7; --accent2: #7dd3fc; --code: #0b0f1a;
  --border: #2a3550; --warn: #fbbf24;
}
* { box-sizing: border-box; }
body {
  margin: 0; display: flex; min-height: 100vh; background: var(--bg);
  color: var(--text); font: 16px/1.65 -apple-system, "SF Pro", sans-serif;
}
nav {
  width: 250px; flex-shrink: 0; padding: 1.2rem 1rem; background: var(--panel);
  border-right: 1px solid var(--border); position: sticky; top: 0;
  height: 100vh; overflow-y: auto;
}
nav h1 { font-size: 1.05rem; margin: 0 0 .4rem; }
nav .sub { color: var(--muted); font-size: .75rem; margin-bottom: 1rem; }
nav a {
  display: flex; align-items: center; gap: .5rem; padding: .45rem .6rem;
  margin: .15rem 0; border-radius: .5rem; color: var(--muted);
  text-decoration: none; font-size: .88rem;
}
nav a:hover { background: var(--panel2); color: var(--text); }
nav a.active { background: var(--panel2); color: var(--accent); }
nav a .done { margin-left: auto; font-size: .7rem; color: var(--accent); opacity: 0; }
nav a .done.show { opacity: 1; }
#progress { margin: 1rem 0 .5rem; font-size: .8rem; color: var(--muted); }
#progress .bar { height: 6px; background: var(--panel2); border-radius: 3px; overflow: hidden; margin-top: .3rem; }
#progress .bar > div { height: 100%; background: var(--accent); width: 0; transition: width .4s; }
main { flex: 1; padding: 2.5rem 3rem 6rem; max-width: 900px; }
h1 { font-size: 1.9rem; } h2 { margin-top: 2.2rem; border-bottom: 1px solid var(--border); padding-bottom: .35rem; }
h3 { margin-top: 1.6rem; }
a { color: var(--accent2); }
code { background: var(--code); padding: .15em .4em; border-radius: 4px; font-size: .85em; font-family: "SF Mono", Menlo, monospace; }
pre { position: relative; background: var(--code); border: 1px solid var(--border); border-radius: .6rem; padding: 1rem; overflow-x: auto; }
pre code { background: none; padding: 0; font-size: .85rem; }
pre .copy {
  position: absolute; top: .4rem; right: .4rem; border: 1px solid var(--border);
  background: var(--panel); color: var(--muted); font-size: .7rem; padding: .25rem .55rem;
  border-radius: .4rem; cursor: pointer; opacity: 0; transition: opacity .2s;
}
pre:hover .copy { opacity: 1; }
pre .copy:hover { color: var(--accent); border-color: var(--accent); }
blockquote {
  margin: 1rem 0; padding: .7rem 1rem; border-left: 3px solid var(--warn);
  background: rgba(251,191,36,.07); border-radius: 0 .5rem .5rem 0; color: var(--text);
}
blockquote p { margin: .3rem 0; }
table { border-collapse: collapse; width: 100%; margin: 1rem 0; font-size: .9rem; }
th, td { border: 1px solid var(--border); padding: .45rem .7rem; text-align: left; }
th { background: var(--panel2); }
tr:nth-child(even) td { background: rgba(255,255,255,.02); }
details {
  background: var(--panel); border: 1px solid var(--border);
  border-radius: .6rem; padding: .7rem 1rem; margin: .6rem 0;
}
summary { cursor: pointer; font-weight: 600; color: var(--accent2); }
details[open] summary { margin-bottom: .6rem; }
/* checklists interativas ("Pronto quando") */
ul.checklist { list-style: none; padding: 0; }
ul.checklist li {
  display: flex; align-items: flex-start; gap: .6rem; padding: .5rem .7rem;
  margin: .3rem 0; background: var(--panel); border: 1px solid var(--border);
  border-radius: .5rem; cursor: pointer; transition: border-color .2s;
}
ul.checklist li:hover { border-color: var(--accent); }
ul.checklist li input { margin-top: .35rem; accent-color: var(--accent); }
ul.checklist li.checked { opacity: .55; }
ul.checklist li.checked .lbl { text-decoration: line-through; }
/* caixa de pergunta interativa */
.question {
  background: var(--panel); border: 1px solid var(--accent2);
  border-left-width: 4px; border-radius: .6rem; padding: .8rem 1rem; margin: .8rem 0;
}
.question .q-tag { font-size: .7rem; font-weight: 700; letter-spacing: .08em; color: var(--accent2); }
/* caixa de "concluir fase" */
.phase-done { margin: 3rem 0 0; }
.phase-done button {
  background: none; border: 1px solid var(--border); color: var(--muted);
  padding: .7rem 1.2rem; border-radius: .6rem; font-size: .95rem; cursor: pointer;
}
.phase-done button.done { border-color: var(--accent); color: var(--accent); }
footer-nav { display: flex; justify-content: space-between; margin-top: 3rem; }
.navlink { color: var(--muted); text-decoration: none; font-size: .9rem; }
.navlink:hover { color: var(--accent); }
"""

JS = """
const page = document.body.dataset.page;
const store = {
  get: (k, d) => JSON.parse(localStorage.getItem('cloudlab:' + k) ?? JSON.stringify(d)),
  set: (k, v) => localStorage.setItem('cloudlab:' + k, JSON.stringify(v)),
};

// 1. botão de copiar em todos os blocos de código
document.querySelectorAll('pre').forEach(pre => {
  const b = document.createElement('button');
  b.className = 'copy'; b.textContent = 'copiar';
  b.onclick = async () => {
    await navigator.clipboard.writeText(pre.innerText.replace(/copiar\\s*$/, ''));
    b.textContent = 'copiado ✓'; setTimeout(() => b.textContent = 'copiar', 1500);
  };
  pre.appendChild(b);
});

// 2. transforma listas depois de títulos "Pronto quando" em checklists persistentes
const state = store.get('checks:' + page, {});
document.querySelectorAll('h2, h3').forEach(h => {
  if (!/Pronto quando|conseguir/i.test(h.textContent)) return;
  let ul = h.nextElementSibling;
  if (!ul || ul.tagName !== 'UL') return;
  ul.classList.add('checklist');
  ul.querySelectorAll('li').forEach((li, i) => {
    const key = h.id + ':' + i;
    const box = document.createElement('input');
    box.type = 'checkbox'; box.checked = !!state[key];
    const lbl = document.createElement('span');
    lbl.className = 'lbl'; lbl.innerHTML = li.innerHTML;
    li.innerHTML = ''; li.appendChild(box); li.appendChild(lbl);
    if (box.checked) li.classList.add('checked');
    li.onclick = e => {
      if (e.target === box) return;
      box.checked = !box.checked; box.dispatchEvent(new Event('change'));
    };
    box.onchange = () => {
      state[key] = box.checked; store.set('checks:' + page, state);
      li.classList.toggle('checked', box.checked);
    };
  });
});

// 3. bloco "concluir fase" + progresso na sidebar
const donePages = store.get('done', {});
const markDone = document.getElementById('phase-done');
if (markDone) {
  const render = () => markDone.innerHTML =
    `<button class="${donePages[page] ? 'done' : ''}">${donePages[page] ? '✓ Fase concluída' : 'Marcar fase como concluída'}</button>`;
  render();
  markDone.onclick = () => { donePages[page] = !donePages[page]; store.set('done', donePages); render(); paintNav(); };
}
function paintNav() {
  let done = 0, total = 0;
  document.querySelectorAll('nav a[data-page]').forEach(a => {
    if (!/^fase-/.test(a.dataset.page)) return;
    total++;
    const dot = a.querySelector('.done');
    if (donePages[a.dataset.page]) { done++; dot.classList.add('show'); }
    else dot.classList.remove('show');
  });
  const pct = total ? Math.round(100 * done / total) : 0;
  const bar = document.getElementById('progress-fill');
  if (bar) { bar.style.width = pct + '%'; bar.parentElement.previousSibling.textContent = done + '/' + total + ' fases concluídas'; }
}
paintNav();
"""


def render_md(text: str) -> str:
    md = markdown.Markdown(
        extensions=["fenced_code", "tables", "attr_list", "sane_lists", "md_in_html"],
    )
    return md.convert(text)


def postprocess(fragment: str) -> str:
    fragment = strip_emoji(fragment)
    # cercar perguntas: parágrafo/li começando com "Pergunta" fica destacado? — simples:
    # estiliza <strong>Perguntas:</strong> e **Pergunta:** viram cards
    frag = re.sub(
        r"<p><strong>(Perguntas?[:\s][^<]*)</strong></p>",
        r'<div class="question"><span class="q-tag">PERGUNTA</span><p>\1</p></div>',
        fragment,
    )
    # títulos com ✅ (Pronto quando) ganham id p/ checklist
    return frag


def page_html(slug: str, title: str, icon: str, body: str, prev_link: str, next_link: str) -> str:
    nav = [f'<h1>cloud-lab</h1><div class="sub">lab de cloud, do docker ao deploy</div>']
    nav.append('<div id="progress"><span>0/8 fases concluídas</span><div class="bar"><div id="progress-fill"></div></div></div>')
    for s, _, t, i in PAGES:
        active = ' class="active"' if s == slug else ""
        nav.append(f'<a href="{s}.html" data-page="{s}"{active}>{(i + " ") if i else ""}{t}<span class="done">✓</span></a>')
    nav_html = "\n".join(nav)

    done_block = ''
    if slug.startswith("fase-"):
        done_block = '<div class="phase-done" id="phase-done"></div>'

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} — cloud-lab</title>
<style>{CSS}</style>
</head>
<body data-page="{slug}">
<nav>{nav_html}</nav>
<main>
{body}
{done_block}
<footer-nav>
  <span>{prev_link}</span><span>{next_link}</span>
</footer-nav>
</main>
<script>{JS}</script>
</body>
</html>"""


def main():
    OUT.mkdir(exist_ok=True)
    for idx, (slug, path, title, icon) in enumerate(PAGES):
        if not path.exists():
            print(f"!! {path} não existe, pulando")
            continue
        body = postprocess(render_md(path.read_text(encoding="utf-8")))
        prev_link = (f'<a class="navlink" href="{PAGES[idx-1][0]}.html">← {PAGES[idx-1][2]}</a>'
                     if idx > 0 else "")
        next_link = (f'<a class="navlink" href="{PAGES[idx+1][0]}.html">{PAGES[idx+1][2]} →</a>'
                     if idx < len(PAGES) - 1 else "")
        (OUT / f"{slug}.html").write_text(
            page_html(slug, title, icon, body, prev_link, next_link), encoding="utf-8"
        )
        print(f"  site/{slug}.html")
    print("Pronto — abra site/index.html")


if __name__ == "__main__":
    main()
