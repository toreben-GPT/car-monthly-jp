"""Generate flat, portable HTML pages from monthly editorial data."""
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
assert issues
print(f'{len(issues)} issue(s), {len(stories)} articles validated')
if '--check' in sys.argv:
    sys.exit()
out.mkdir(exist_ok=True)
shutil.copytree(root/'assets',out/'assets',dirs_exist_ok=True)
shutil.copy(root/'style.css',out)
for icon in ('car-touch-v1.png', 'favicon.ico'):
    shutil.copy(root/'assets'/icon, out/icon)
(out/'.nojekyll').touch()

def link(url,label):
    return f'<a href="{e(url)}">{e(label)}</a>'

def page(file,title,body):
    (out/file).write_text(f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} ｜ 車のかたち</title><link rel="stylesheet" href="style.css"><link rel="apple-touch-icon" sizes="180x180" href="car-touch-v1.png"><link rel="icon" href="favicon.ico" type="image/x-icon"></head><body><header><div class="mast">月刊 <b>車のかたち</b></div><nav aria-label="主要メニュー">{link("index.html","最新号")}{link("archive.html","過去号")}{link("themes.html","テーマ別")}</nav></header><main>{body}</main><footer>月刊 車のかたち</footer></body></html>''')

def photo(p,hero=False):
    loading='eager' if hero else 'lazy'
    return f'<figure><img loading="{loading}" decoding="async" src="assets/{e(p["file"])}" width="{p["width"]}" height="{p["height"]}" alt="{e(p["alt"])}"><figcaption>{e(p["alt"])}　写真：{e(p["credit"])}</figcaption></figure>'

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
        page('story-'+a['id']+'.html',a['title'],body+'<hr>'+link('issue-'+month+'.html',issue['title']+'の目次へ'))
page('archive.html','過去号','<h1>過去号</h1>'+''.join('<article>'+link('issue-'+m+'.html',i['title'])+'</article>' for m,i in issues.items()))
page('themes.html','テーマ別','<h1>テーマ別</h1>'+''.join(f'<section><h2>{e(t)}</h2>'+''.join(card(a) for a in group)+'</section>' for t,group in themes.items()))
