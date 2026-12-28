"""Embed the shared navigation and theme so each generated page still works offline."""
from storage import ROOT

PAGES = [('index.html', 'Company research'), ('uber.html', 'Uber research'), ('compare.html', 'Leaderboard'),
         ('language.html', 'CEO language')]


def layout(html, current):
    links = []
    for href, name in PAGES:
        active = ' aria-current="page"' if current == href else ''
        links.append(f'<a href="{href}"{active}>{name}</a>')
    extra = ("""<button onclick="document.querySelector('dialog').showModal()">Methodology</button>"""
             if current == 'uber.html' else '<small>Research · v3.0.3</small>')
    header = f'''<header><div class="topline">
    <div class="brand"><svg viewBox="0 0 32 32" aria-hidden="true">
    <path stroke="#61e2bf" stroke-width="5" d="M4 27V17M14 27V11M24 27V4"/></svg>CEO Credibility Index</div>
    <nav aria-label="Research">{''.join(links)}</nav>{extra}</div></header>'''
    css = (ROOT/'terminal.css').read_text(encoding='utf8')
    return html.replace('__THEME__', css).replace('__HEADER__', header)
