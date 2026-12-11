"""Generate flat, portable HTML pages from monthly editorial data."""
import atlas
import json
import re
import shutil
import sys
from datetime import date
from html import escape as e
from pathlib import Path

root = Path(__file__).resolve().parent
out = root / 'docs'
issues = {}
stories = {}
themes = {}
for path in sorted((root / 'issues').glob('*.json'), reverse=True):
    issue = json.loads(path.read_text())
    assert re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', path.stem)
    cutoff = date.fromisoformat(issue['cutoff'])
    assert issue['articles'] and issue['title'] and issue['period']
    issues[path.stem] = issue
    for a in issue['articles']:
        slug = a['id']
        assert re.fullmatch(r'[a-z0-9-]+', slug) and slug not in stories
        assert date.fromisoformat(a['date']) <= cutoff
        assert all(a[k].strip() for k in ('title','model','body','theme','status','price'))
        assert a['sources'] and all(label and url.startswith('https://') for label,url in a['sources'])
        for p in a['photos']:
            assert re.fullmatch(r'[a-z0-9-]+\.webp',p['file']) and (root/'assets'/p['file']).is_file()
            assert min(p['width'],p['height']) > 0 and p['alt'] and p['credit']
            assert all(p[k].startswith('https://') for k in ('source','terms'))
        stories[slug] = a
        themes.setdefault(a['theme'], []).append(a)
cars = atlas.load_catalog(root, stories)
assert issues
print(f'{len(issues)} issue(s), {len(stories)} articles validated')
if '--check' in sys.argv:
    sys.exit()
out.mkdir(exist_ok=True)
shutil.copytree(root/'assets',out/'assets',dirs_exist_ok=True)
shutil.copy(root/'style.css',out)
shutil.copy(root/'catalog-search.js',out)
for icon in ('car-touch-v1.png', 'favicon.ico'):
    shutil.copy(root/'assets'/icon, out/icon)
(out/'.nojekyll').touch()

def link(url,label):
    return f'<a href="{e(url)}">{e(label)}</a>'

def page(file,title,body):
    (out/file).write_text(f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} ｜ 車のかたち</title><link rel="stylesheet" href="style.css"><link rel="apple-touch-icon" sizes="180x180" href="car-touch-v1.png"><link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%27%20viewBox%3D%270%200%2064%2064%27%3E%3Crect%20width%3D%2764%27%20height%3D%2764%27%20rx%3D%2712%27%20fill%3D%27%23182420%27%2F%3E%3Cpath%20d%3D%27M9%2038l2-5%205-2%207-9%205-2%2011-1%206%203%206%208%204%204v6l-3%202H12l-3-3Z%27%20fill%3D%27%23faf8f2%27%2F%3E%3Cpath%20d%3D%27m20%2030%207-7%208-1v8zm17-8%206%202%205%206H37z%27%20fill%3D%27%23182420%27%2F%3E%3Cpath%20d%3D%27M12%2048h40M50%2035h4%27%20stroke%3D%27%23bd503c%27%20stroke-width%3D%272%27%20stroke-linecap%3D%27round%27%2F%3E%3Ccircle%20cx%3D%2719%27%20cy%3D%2741%27%20r%3D%274.5%27%20fill%3D%27%23182420%27%20stroke%3D%27%23faf8f2%27%20stroke-width%3D%271.5%27%2F%3E%3Ccircle%20cx%3D%2746%27%20cy%3D%2741%27%20r%3D%274.5%27%20fill%3D%27%23182420%27%20stroke%3D%27%23faf8f2%27%20stroke-width%3D%271.5%27%2F%3E%3C%2Fsvg%3E"></head><body><header><div class="mast">月刊 <b>車のかたち</b></div><nav aria-label="主要メニュー">{link("index.html","最新号")}{link("archive.html","過去号")}{link("themes.html","テーマ別")}{link("cars.html","車種図鑑")}</nav></header><main>{body}</main><footer>月刊 車のかたち</footer></body></html>''')

def photo(p,hero=False):
    loading='eager' if hero else 'lazy'
    return f'<figure><img loading="{loading}" decoding="async" src="assets/{e(p["file"])}" width="{p["width"]}" height="{p["height"]}" alt="{e(p["alt"])}"><figcaption>{e(p["alt"])}　写真：{link(p["source"],p["credit"])}（{link(p["terms"],"利用条件")}）</figcaption></figure>'

def card(a):
    return f'<article><small>{e(a["model"])}　／　{e(a["theme"])}</small><h2>{link("story-"+a["id"]+".html",a["title"])}</h2><p>{e(a["status"])}</p></article>'

for month, issue in issues.items():
    heading=f'<small>MONTHLY MOTOR JOURNAL</small><h1>{e(issue["title"])}</h1><p>取材対象期間　{e(issue["period"])}<br>情報基準日　{e(issue["cutoff"])}</p>'
    lead,*rest=issue['articles']
    cover=photo(lead['photos'][0],True) if lead['photos'] else ''
    content=heading+cover+card(lead)+''.join(card(a) for a in rest)
    page('issue-'+month+'.html',issue['title'],content)
    if month==next(iter(issues)):
        page('index.html',issue['title'],content)
    for a in issue['articles']:
        images=a['photos']
        body=f'<small>{e(a["model"])}　／　{e(a["theme"])}</small><h1>{e(a["title"])}</h1><p>{e(a["status"])}<br>発表日 {e(a["date"])} ｜ 確認日 {e(issue["cutoff"])}</p>'
        if images:
            body+=photo(images[0],True)
        for paragraph in a['body'].splitlines():
            body+=f'<p class="copy">{e(paragraph)}</p>'
        body+=''.join(photo(p) for p in images[1:])
        body+=f'<aside><b>価格</b><p>{e(a["price"])}</p></aside><h2>公式資料</h2>'
        body+=''.join('<p>'+link(url,label)+'</p>' for label,url in a['sources'])
        for credit,terms in sorted({(p['credit'],p['terms']) for p in images}):
            body+='<p>'+link(terms,credit+'・報道用画像の利用条件')+'</p>'
        for car in cars:
            if car['id'] in a.get('cars', []):
                body += '<p>'+link(f"car-{car['id']:03}.html", car['name_ja']+'の車種図鑑へ')+'</p>'
        page('story-'+a['id']+'.html',a['title'],body+'<hr>'+link('issue-'+month+'.html',issue['title']+'の目次へ'))
page('archive.html','過去号','<h1>過去号</h1>'+''.join('<article>'+link('issue-'+m+'.html',i['title'])+'</article>' for m,i in issues.items()))
page('themes.html','テーマ別','<h1>テーマ別</h1>'+''.join(f'<section><h2>{e(t)}</h2>'+''.join(card(a) for a in group)+'</section>' for t,group in themes.items()))

atlas.render(cars, stories, page, link)
