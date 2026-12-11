"""Exercise the magazine under a project subpath using headless Chromium."""
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urljoin
from shutil import which
from playwright.sync_api import sync_playwright

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with TemporaryDirectory() as directory, sync_playwright() as pw:
    docs = Path(__file__).resolve().parent / 'docs'
    (Path(directory)/'car-monthly-jp').symlink_to(docs)
    server = ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=directory))
    Thread(target=server.serve_forever,daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}/car-monthly-jp/'
    browser = pw.chromium.launch(executable_path=which('chromium'))
    for width in (320,390,768):
        page = browser.new_page(viewport={'width':width,'height':844})
        page.goto(base)
        page.get_by_role('link',name='過去号',exact=True).click()
        page.locator('main a').first.click()
        page.locator('article a').first.click()
        assert '/story-' in page.url
        page.get_by_role('link',name='テーマ別',exact=True).click()
        page.locator('section article a').last.click()
        assert '/story-' in page.url
        page.get_by_role('link',name='最新号',exact=True).click()
        records = [json.loads(path.read_text()) for path in sorted((docs.parent/'catalog').glob('*.json'))]
        for car in records:
            page.get_by_role('link', name='車種図鑑', exact=True).first.click()
            page.locator(f'a[href="brand-{car["brand_id"]}.html"]').click()
            page.locator(f'a[href="car-{car["id"]:03}.html"]').click()
            assert page.locator('h1').inner_text() == car['name']
            assert page.locator('dl').get_by_text(car['size'],exact=True).count() == 1
            assert page.get_by_role('link', name='公式の車両紹介・写真を見る',exact=True).count() == 1
            page.get_by_role('link',name=car['brand']+'の車種一覧に戻る').click()
            page.get_by_role('link',name='メーカー一覧に戻る').click()
            page.goto(base)
        page.get_by_role('link',name='車種図鑑',exact=True).click()
        page.get_by_label('メーカー・車名で検索').fill('たいかん')
        assert page.locator('#lookup li:visible').count() == 1
        page.locator('#lookup li:visible a').click()
        assert page.url.endswith('/car-035.html')
        for file in docs.glob('*.html'):
            assert page.goto(urljoin(base,file.name)).ok
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            href = page.locator('head link[rel="apple-touch-icon"]').get_attribute('href')
            assert href == 'car-touch-v1.png'
            assert page.request.get(urljoin(page.url, href)).ok
            assert page.locator('head link[rel="icon"]').get_attribute('href').startswith('data:image/svg+xml,')
            assert page.evaluate('''async () => {
                const image = new Image();
                image.src = document.querySelector('link[rel="apple-touch-icon"]').href;
                await image.decode();
                return image.naturalWidth === 180 && image.naturalHeight === 180;
            }''')
            for img in page.locator('img').all():
                img.scroll_into_view_if_needed()
                img.evaluate('(i)=>i.decode()')
                assert img.evaluate('(i)=>i.naturalWidth===+i.getAttribute("width") && i.naturalHeight===+i.getAttribute("height")')
            for href in page.locator('a').evaluate_all('(links)=>links.map(a=>a.href)'):
                if href.startswith('http://127.0.0.1'):
                    assert href.startswith(base) and page.request.get(href).ok
        page.close()
    browser.close()
    server.shutdown()
print('Mobile layout, issue/theme navigation, image dimensions and project paths passed.')
