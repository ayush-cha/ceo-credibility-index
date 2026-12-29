"""Optional integration check: install Playwright and Chromium before running."""
from statistics import mean
from playwright.sync_api import sync_playwright
from build import ROOT, load

def verify_navigation(page):
    assert [a.strip() for a in page.locator('#site nav a').all_text_contents()] == [
        'Company research', 'Leaderboard', 'Language lab']
    assert page.locator('#site nav [aria-current]').count() == 1


def verify(page, width):
    page.set_viewport_size({'width': width, 'height': 900})
    page.goto((ROOT / 'uber.html').as_uri())
    verify_navigation(page)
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
            expected_score = "—" if record['score'] is None else f"{record['score']:.1f}"
            assert page.locator('#grade').inner_text().startswith(expected_score)
            assert page.locator('#parts b').count()==4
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

def verify_peers(page,width):
    page.set_viewport_size({'width':width,'height':900})
    page.goto((ROOT/'compare.html').as_uri()+'#UBER-LYFT')
    verify_navigation(page)
    assert page.input_value('#first')=='UBER'
    assert page.input_value('#second')=='LYFT'
    if width <= 800:
        page.locator('#board .more').first.click()
        assert page.locator('#metrics dl dd').count() > 0
        page.click('#metrics button')
    assert page.locator('#board tr').count()==2
    assert page.locator('.trendline').count()==17
    page.locator('.trend summary').first.click()
    assert page.locator('.trendline').first.is_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    for group,count in [('Total revenue',28),('Product revenue',1),('Gross bookings',2)]:
        page.select_option('#group',label=group)
        assert page.locator('#board tr').count()==count
        assert page.locator('article').count()==min(2,count)
        assert page.locator('#cards table a').count()==min(2,count)*8
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        if count==1:
            assert page.locator('#other').is_hidden()
            assert page.locator('#board td').first.inner_text()=='—'
        else:
            for key in ['delivery','hits','mae','bias','score']:
                page.select_option('#sort',key)
                assert page.locator('#board td').first.inner_text()=='1'
            page.locator('#board [data-id]').last.click()
            assert page.input_value('#first')!=page.input_value('#second')
            if count>2:
                page.select_option('#first','MU')
                assert page.locator('article .score').first.inner_text().startswith('63.4')
                assert page.locator('article .parts b').first.inner_text()=='100.0'
                assert '4 above range' in page.locator('article').first.inner_text()
                assert 'Large beats in 4' in page.locator('article').first.inner_text()
                page.select_option('#first','NVDA')
                page.select_option('#second','AMD')
                assert page.url.endswith('#NVDA-AMD~score')
                page.reload()
                assert page.input_value('#second')=='AMD'
                page.select_option('#sector',label='Semiconductors')
                assert page.locator('#board tr').count()==9
                page.reload()
                assert page.input_value('#sector')=='Semiconductors'
                assert page.locator('article h3').all_text_contents()==['NVIDIA','AMD']
                assert 'Colette Kress' in page.locator('.handoff').first.inner_text()
                page.select_option('#first','NXPI')
                assert '3 of 4' in page.locator('.lead').first.inner_text()
                page.locator('.lead summary').first.click()
                assert page.locator('.lead').first.locator('a').count()==2
                page.select_option('#sector',label='Commerce & cloud')
                assert page.locator('#board tr').count()==1
                assert page.locator('#other').is_hidden()
    with page.expect_download() as download:
        page.click('#csv')
    assert len(download.value.path().read_text().splitlines())==9

def verify_language(page, width):
    page.set_viewport_size({'width':width,'height':900})
    page.goto((ROOT/'language.html').as_uri())
    verify_navigation(page)
    assert page.locator('#targets article').count()==4
    page.select_option('#filter','Met')
    assert '16 Nov 2026' in page.inner_text('#targets')
    assert page.locator('#targets article').count()==1
    assert page.locator('.bar').count()==2
    assert 'Q2 transcript unavailable' in page.inner_text('#change')
    assert page.locator('#source a').get_attribute('href').endswith('.pdf#page=3')
    page.click('#META')
    assert 'Muse' in page.inner_text('#targets')
    assert page.locator('#targets article').count()==1
    assert page.locator('.bar').count()==3
    assert page.locator('#evidence tr').count()==39
    page.check('#diff')
    assert 0 < page.locator('#evidence tr').count() < 39
    page.select_option('#mode','predictions')
    page.select_option('#call','2026Q1')
    assert 'Training call' in page.inner_text('#source')
    page.click('#MSFT')
    assert '17 of 22' in page.inner_text('#accuracy')
    assert 'Needs evidence' in page.inner_text('#targets')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')


def verify_research(page, width):
    page.set_viewport_size({'width':width, 'height':975})
    page.goto((ROOT/'index.html').as_uri())
    verify_navigation(page)
    assert page.locator('#list button').count() == 31
    assert page.locator('#stats strong').first.inner_text() == '88.7'
    assert page.locator('#graph circle').count() == 11
    assert page.locator('#graph circle').last.evaluate(
        "e => e.getBoundingClientRect().right <= innerWidth")
    assert page.locator('#ledger a').count() == 22
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.fill('#search','no such issuer')
    assert 'No matches' in page.inner_text('#list')
    page.fill('#search','m')
    page.press('#search','ArrowDown')
    page.press('#search','Enter')
    assert 'Meta Platforms' in page.inner_text('#company')
    assert page.locator('#graph circle').count()==20
    page.fill('#search','LYF')
    page.press('#search','Enter')
    assert 'Lyft' in page.inner_text('#company')
    page.fill('#search','uber')
    page.press('#search','Enter')
    page.select_option('#range','4')
    assert page.locator('#ledger tr').count() == 4
    if width > 800:
        page.fill('#search','Micron')
        page.locator('#list button').click()
    else:
        page.fill('#search','micr')
        page.locator('#opt-MU').click()
    assert page.locator('#stats strong').first.inner_text() == '63.4'
    with page.expect_download() as download:
        page.click('#download')
    assert download.value.suggested_filename == 'MU-guidance.csv'


if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        for width in (1440, 1101, 768, 430, 390, 320):
            verify_research(page, width)
            verify(page, width)
            verify_peers(page, width)
            verify_language(page, width)
        assert not errors, errors
        browser.close()
