"""Model directory shared by monthly articles and manufacturer indexes."""
import json
import re
from collections import defaultdict
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urlsplit


def load_catalog(root, stories):
    records = []
    ids = set()
    for path in sorted((root / 'catalog').glob('*.json')):
        car = json.loads(path.read_text())
        number = car['id']
        assert isinstance(number, int) and number > 0 and number not in ids
        assert path.stem == f'{number:03}'
        ids.add(number)
        assert re.fullmatch('[a-z0-9-]+', car['brand_id'])
        assert all(car[k].strip() for k in ('brand', 'brand_en', 'name', 'name_ja', 'version', 'intro', 'power', 'engine', 'size', 'price'))
        date.fromisoformat(car['checked'])
        assert car['sources'] and all(urlsplit(url).scheme == 'https' and title for title, url in car['sources'])
        for p in car['photos']:
            assert all(p[k] for k in ('alt','credit','terms','license','edit','source','width','height','view'))
            assert all(urlsplit(p[k]).scheme == 'https' for k in ('terms','source'))
            assert re.fullmatch(r'[a-z0-9-]+\.webp',p['file']) and (root/'assets'/p['file']).is_file()
        records.append(car)
    for story in stories.values():
        assert set(story.get('cars', [])) <= ids, '記事の cars に未登録IDがあります'
    return records


def render(records, stories, page, link):
    brands = defaultdict(list)
    for car in records:
        brands[car['brand_id']].append(car)
    brandnav = link('cars.html','車種図鑑')
    directory = []
    search_rows = []
    for brand_id, cars in sorted(brands.items(), key=lambda pair: pair[1][0]['brand']):
        brand = cars[0]['brand']
        brandfile = 'brand-'+brand_id+'.html'
        directory.append(f'<a class="maker" href="{brandfile}"><span>{escape(brand)}</span><small>{len(cars)} 車種　›</small></a>')
        model_links = []
        for c in cars:
            num=c['id']
            filename=f'car-{num:03}.html'
            name=c['name']
            model_links.append(f'<a class="maker" href="{filename}"><span>{escape(name)}<small>{escape(c["name_ja"])}</small></span><small>#{num:02}　›</small></a>')
            key=escape(' '.join(c[k] for k in ('brand','brand_en','name','name_ja')))
            search_rows.append(f'<li data-key="{key}" hidden>{link(filename,brand+" "+c["name_ja"])}</li>')
            crumb=f'<div class="trail">{brandnav}　›　{link(brandfile,brand)}</div>'
            body=crumb+f'<small>{escape(c["brand_en"])}　／　図鑑 #{num:02}</small><h1>{escape(name)}</h1><p>{escape(c["name_ja"])}　｜　{escape(c["version"])}</p>'
            photos=c['photos']
            def figure(p,first):
                loading='eager' if first else 'lazy'
                return f'<figure><img loading="{loading}" decoding="async" src="assets/{p["file"]}" width="{p["width"]}" height="{p["height"]}" alt="{escape(p["view"]+"｜"+p["alt"])}"><figcaption>{escape(p["view"]+"　"+p["alt"])}</figcaption></figure>'
            if photos:
                body+=figure(photos[0],True)
            body+='<p class="copy">'+escape(c['intro'])+'</p><h2>基本情報</h2><dl class="spec">'
            for label,field in [('対象仕様','version'),('全長 × 全幅 × 全高','size'),('総排気量','engine'),('パワートレイン','power'),('新車価格','price')]:
                body+=f'<dt>{label}</dt><dd>{escape(c[field])}</dd>'
            body+='</dl><h2>フォトギャラリー</h2>'
            if photos:
                body+=f'<p>表紙を含む{len(photos)}枚。撮影車の仕様は各キャプションに記載しています。</p>'
                body+='<div class="gallery">'+''.join(figure(p,False) for p in photos[1:])+'</div>'
            if not photos:
                body+='<p>掲載条件と対象仕様を確認できた実車写真は未収録です。外観と内装は、下の公式の車両紹介でご覧ください。</p>'
            elif not any(p['view']=='内装' for p in photos):
                body+='<p>内装の転載条件を確認できた写真は未収録です。室内は下の公式ページでご覧ください。</p>'
            elif not any(p['view']=='外観' for p in photos):
                body+='<p>外観は下の公式ページでご覧ください。</p>'
            body+='<p>'+link(c['gallery'],'公式の車両紹介・写真を見る')+'</p>'
            if photos:
                body+='<details><summary>写真の出典・撮影者・利用条件</summary><ol>'
                for p in photos:
                    body+='<li>'+link(p['source'],p.get('title', p['alt']))+' ／ '+escape(p['credit'])+' ／ '+link(p['terms'],p['license'])+' ／ '+escape(p['edit'])+'</li>'
                body+='</ol></details>'
            related=[a for a in stories.values() if num in a.get('cars',[])]
            if related:
                body+='<h2>月刊誌の関連記事</h2>'+''.join('<p>'+link('story-'+a['id']+'.html',a['title'])+'</p>' for a in related)
            body+='<h2>仕様・価格の出典</h2><p>確認日 '+escape(c['checked'])+'</p>'+''.join('<p>'+link(u,t)+'</p>' for t,u in c['sources'])
            page(filename,name,body+'<hr>'+link(brandfile,brand+'の車種一覧に戻る'))
        page(brandfile,brand,f'<div class="trail">{brandnav}　›　メーカー</div><small>{escape(cars[0]["brand_en"])}</small><h1>{escape(brand)}</h1><div class="maker-list">'+''.join(model_links)+'</div><hr>'+link('cars.html','メーカー一覧に戻る'))
    search='<div id="lookup" hidden><label for="query">メーカー・車名で検索</label><input id="query" type="search" placeholder="例：タイカン、Rolls-Royce"><p aria-live="polite" id="matches"></p><ul>'+''.join(search_rows)+'</ul></div><script defer src="catalog-search.js"></script>'
    page('cars.html','車種図鑑',f'<small>MODEL DIRECTORY</small><h1>車種図鑑</h1><p>{len(brands)}メーカー・{len(records)}車種</p>'+search+'<h2>メーカーを選ぶ</h2><div class="maker-list">'+''.join(directory)+'</div>')
