"""Optional integration check: install Playwright and Chromium before running."""
from statistics import mean
from playwright.sync_api import sync_playwright
from build import ROOT, load

def verify(page, width):
    page.set_viewport_size({'width': width, 'height': 900})
    page.goto((ROOT / 'index.html').as_uri())
    for metric in ('', 'Gross Bookings', 'Adjusted EBITDA'):
        for year in ('', '2024', '2025', '2026', '2026Q3'):
            page.select_option('#metric', metric)
            page.select_option('#year', year)
            rows = [r for r in load() if (not metric or metric == r['metric'])
                    and r['quarter'].startswith(year)]
            hits = sum(r['result'] == 'Inside' for r in rows)
            assert page.locator('#stats b').all_text_contents()[:2] == [
                f'{round(100*hits/len(rows), 1):g}%', f"{mean(r['width'] for r in rows):.2f}%"]
            from scoring import profile
            record = profile(rows)
            assert page.locator('#grade').inner_text().startswith(f"{record['score']:.1f}")
            assert page.locator('#classify').inner_text() == record['label']
            assert page.locator('.period').count() == 8
            assert page.locator('#trend tr').count() == 3
            assert page.locator('#ledger td:nth-child(4)').all_text_contents() == [
                f"{r['width']:.2f}%" for r in reversed(rows)]
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert page.locator('#stats > div').evaluate_all(
                'cards => cards.every(c => c.scrollWidth <= c.clientWidth)')
    assert 'latest report' in page.inner_text('main').lower()
    assert 'Excluded from scores' in page.inner_text('main') or 'EXCLUDED FROM SCORES' in page.inner_text('main')
    page.get_by_text('Methodology', exact=True).click()
    assert '2.83%' in page.locator('dialog[open]').inner_text()
    page.keyboard.press('Escape')
    with page.expect_download() as download:
        page.click('#export')
    assert len(download.value.path().read_text().splitlines()) == len(rows)+1
    page.locator('.period').first.click()
    assert page.locator('#detail h2').inner_text() == 'Q4 2024'
    print(width, 'passed')

if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        for width in (1440, 1101, 768, 390, 320):
            verify(page, width)
        assert not errors, errors
        browser.close()
