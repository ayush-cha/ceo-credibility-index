"""Embed one navigation bar across all offline dashboards."""
from storage import ROOT

PAGES = [('index.html', 'Company research'), ('compare.html', 'Leaderboard'),
         ('language.html', 'Language lab')]


def layout(html, current):
    active = 'index.html' if current == 'uber.html' else current
    links = []
    arrow = '<svg aria-hidden="true" style="display:inline;width:10px" viewBox="0 0 12 12"><path d="M2 10L10 2M3 2H10V9" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>'
    for href, name in PAGES:
        marker = ' aria-current="page"' if active == href else ''
        icon = '' if href == 'index.html' else ' ' + arrow
        links.append(f'<a href="{href}"{marker}>{name}{icon}</a>')
    header = f'''<header id="site"><svg style="width:30px" viewBox="0 0 32 32" aria-hidden="true"><path stroke="#5de0bf" stroke-width="5" d="M4 27V17M14 27V11M24 27V4"/></svg>CEO Credibility Index<nav>{''.join(links)}</nav><small class="push">DATA SNAPSHOT &nbsp; 16 DEC 2026</small></header>'''
    css = '' if current == 'index.html' else (ROOT/'terminal.css').read_text()
    css += (ROOT/'responsive.css').read_text()
    html = html.replace('<script>', '<script>\n' + (ROOT/'tables.js').read_text())
    return html.replace('__THEME__', css).replace('__HEADER__', header)
