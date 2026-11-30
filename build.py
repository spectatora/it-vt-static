#!/usr/bin/env python3
"""Build the site using only Python's standard library."""
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, quote_plus
import json, math, posixpath, re, shutil

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'dist'
DOMAIN = 'https://it-vt.eu'
FORM = 'https://forms.office.com/e/yETBRcEt54'
PAGES = json.loads((ROOT/'content/pages.json').read_text(encoding='utf-8'))
ARTICLES = json.loads((ROOT/'content/pages_articles.json').read_text(encoding='utf-8'))
PAGES_BY_ID = {p['id']: p for p in PAGES}
ARTICLES.sort(key=lambda a: (a['date'],a['id']), reverse=True)

class Text(HTMLParser):
    def __init__(self): super().__init__(); self.parts=[]
    def handle_data(self, data): self.parts.append(data)
def plain(value):
    p=Text(); p.feed(value or ''); return re.sub(r'\s+', ' ', ' '.join(p.parts)).strip()
def e(s): return escape(str(s), quote=True)
def article_path(a):
    # Zend's original route URL-encodes spaces as plus signs inside the title.
    return f"/page-view/{a['id']}/{quote(quote_plus(a['title'], safe='', encoding='utf-8'), safe='')}/category/{a['pageId']}/".replace('%25','%')
def clean_content(value):
    value = value or ''
    value = re.sub(r'https?://r\.it-vt\.eu/', '/legacy-assets/', value, flags=re.I)
    # Same-site links should also work when the site is hosted in a subdirectory.
    value = re.sub(r'''(?i)(href\s*=\s*["'])https?://(?:www\.)?it-vt\.eu(?=/)''', r'\1', value)
    value = value.replace('http://maps.google.com/', 'https://maps.google.com/')
    return value

def relative_urls(content, directory):
    """Resolve site-root URLs relative to each output page, preserving SEO URLs."""
    def relative(url):
        if not url.startswith('/') or url.startswith('//'):
            return url
        path, separator, suffix = url[1:].partition('?')
        if not separator:
            path, separator, suffix = path.partition('#')
        result = posixpath.relpath(path or '.', directory or '.')
        if not path or path.endswith('/'):
            result = result.rstrip('/') + '/'
        return result + separator + suffix

    content = re.sub(
        r'''(?i)(\b(?:href|src)\s*=\s*["'])([^"']+)''',
        lambda match: match.group(1) + relative(match.group(2)), content,
    )
    return re.sub(
        r'''(?i)(url\(\s*["']?)(/[^)"']+)''',
        lambda match: match.group(1) + relative(match.group(2)), content,
    )

def layout(title, body, path='/', description='', active='', noindex=False):
    canon=DOMAIN+path
    desc=description or 'Национален пролетен турнир по информационни технологии – Велико Търново. Информация, програма, критерии и архив.'
    nav=[('Турнир','/page/23/','tournament'),('Програма','/page/24/','program'),('Критерии','/page/26/','criteria'),('Архив','/archive/','archive'),('Контакти','/page/27/','contact')]
    links=''.join(f'<a href="{url}"'+(' aria-current="page"' if active==key else '')+f'>{label}</a>' for label,url,key in nav)
    return f'''<!doctype html>
<html lang="bg"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(title)} | IT ВЕЛИКО ТЪРНОВО</title><meta name="description" content="{e(desc[:155])}"><link rel="canonical" href="{e(canon)}"><meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc[:155])}"><meta property="og:url" content="{e(canon)}"><meta name="theme-color" content="#102b2b"><link rel="icon" href="/assets/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="/assets/style.css">{ '<meta name="robots" content="noindex,follow">' if noindex else ''}</head>
<body><a class="skip" href="#content">Към съдържанието</a><header class="site-header"><div class="wrap nav"><a class="brand" href="/" aria-label="IT Велико Търново – начало"><span class="brand-icon">it<span>.</span></span><span class="brand-name">ВЕЛИКО<br>ТЪРНОВО</span></a><button class="menu-toggle" aria-expanded="false" aria-controls="navigation" type="button">Меню <span aria-hidden="true">☰</span></button><nav id="navigation" class="nav-links" aria-label="Основна навигация">{links}<a class="nav-cta" href="{FORM}">Регистрация <span aria-hidden="true">↗</span></a></nav></div></header>
<main id="content">{body}</main><footer class="footer"><div class="wrap footer-top"><a class="brand brand-light" href="/"><span class="brand-icon">it<span>.</span></span><span class="brand-name">ВЕЛИКО<br>ТЪРНОВО</span></a><p>Място за идеи, технологии<br>и следващото поколение.</p><div class="footer-links"><a href="/page/23/">Турнир</a><a href="/page/24/">Програма</a><a href="/page/28/">Ред на представяне</a><a href="/scores/">Класация</a><a href="/page/26/">Критерии</a><a href="/projects/registered/">Регистрирани проекти</a><a href="/archive/">Архив</a><a href="/page/27/">Контакти</a></div></div><div class="wrap footer-bottom"><span>Национален пролетен турнир по информационни технологии</span><span>Велико Търново · от 2011 г.</span></div></footer><script src="/assets/site.js" defer></script></body></html>'''

def save(path, content):
    p=OUT/path; p.mkdir(parents=True,exist_ok=True)
    (p/'index.html').write_text(relative_urls(content, path),encoding='utf-8')

def header(label,title,summary=''):
    return f'<section class="inner-hero"><div class="wrap"><div class="eyebrow"><span class="dot"></span>{e(label)}</div><h1>{e(title)}</h1>{f"<p>{e(summary)}</p>" if summary else ""}</div></section>'

def cards(items):
    out=[]
    for a in items:
        intro=plain(a.get('intro',''))
        if len(intro)>210: intro=intro[:207].rsplit(' ',1)[0]+'…'
        out.append(f'''<article class="news-card"><div class="news-meta"><span>{e(a['date'][:10])}</span><span>↗</span></div><h3><a href="{article_path(a)}">{e(a['title'])}</a></h3><p>{e(intro)}</p><a class="text-link" href="{article_path(a)}">Прочети повече <span>↗</span></a></article>''')
    return ''.join(out)

def home():
    judges=[('ttodorov.jpg','Приложно програмиране, WEB програмиране, Защита на информацията','доц. д-р Тодор Тодоров'),('varbanov.jpg','Алгоритми, Design Patterns и Теория на кодирането','доц. д-р Златко Върбанов'),('https://www.uni-vt.bg/getstaffphoto.aspx?uid=1408','Катедра „Компютърни системи и технологии“','гл. ас. д-р Георги Светлинов Шипковенски'),('https://www.uni-vt.bg/getstaffphoto.aspx?uid=1265','Катедра „Информационни технологии“','гл. ас. д-р Мая Радославова Христова'),('https://www.uni-vt.bg/getstaffphoto.aspx?uid=2434','Катедра „Информационни технологии“','ас. Валентин Боянов Тонков')]
    judgehtml=''.join(f'<article class="judge"><img src="{e(img if img.startswith("https:") else "/legacy-assets/default/skins/newdesign/images/"+img)}" alt="" loading="lazy"><div><h3>{e(name)}</h3><p>{e(role)}</p><span>ВТУ · ФМИ</span></div></article>' for img,role,name in judges)
    logos=[('https://experta.bg/','expertaLogo.png','Experta'),('https://celtis.net/','celtisLogo.png','Celtis'),('https://fmi.vtukm.com/priem2015/','negativ.png','ФМИ'),('https://eveliko.com/','eVeliko-logo.png','eVeliko')]
    logohtml=''.join(f'<a href="{e(link)}"><img src="/legacy-assets/default/skins/newdesign/images/{e(img)}" alt="{e(name)}" loading="lazy"></a>' for link,img,name in logos)
    return f'''<section class="hero"><div class="wrap hero-grid"><div class="hero-copy"><div class="eyebrow light"><span class="dot"></span> НАЦИОНАЛЕН ПРОЛЕТЕН ТУРНИР</div><h1>Идеите имат<br><em>бъдеще.</em></h1><p class="hero-lead">Национален пролетен турнир по информационни технологии<br>Велико Търново</p><p class="hero-sub">Място за млади хора, които създават, представят и споделят своите технологични проекти.</p><div class="hero-actions"><a class="button button-lime" href="/page/23/">За турнира <span>↗</span></a><a class="button button-ghost" href="/page/26/">Разгледай критериите <span>→</span></a></div></div><div class="hero-art" aria-hidden="true"><div class="art-orbit orbit-one"></div><div class="art-orbit orbit-two"></div><div class="art-window"><div class="window-top"><i></i><i></i><i></i><span>YOUR IDEA / IT-VT</span></div><div class="window-body"><span class="art-index">01 / СЪЗДАВАЙ</span><div class="art-brackets">&lt;<b>/</b>&gt;</div><div class="art-line long"></div><div class="art-line"></div><div class="art-line short"></div><span class="art-cursor">_</span></div></div><div class="art-sticker">IDEAS<br>IN MOTION <span>↗</span></div><div class="art-number">01 — 01</div></div></div><div class="wrap hero-bottom"><span>УЧИМ СЕ, КАТО СЪЗДАВАМЕ</span><span>СКРОЛНИ НАДОЛУ ↓</span></div></section>
<section class="intro-section"><div class="wrap intro-grid"><div><div class="eyebrow"><span class="dot"></span> ЗА ТУРНИРА</div><h2>Добра идея?<br><em>Покажи я.</em></h2></div><div class="intro-copy"><p class="large">Технологиите започват с любопитство. А големите проекти — с възможност да ги споделиш.</p><p>Великотърновският университет организира състезание по информационни технологии, което дава шанс на ученици от цялата страна да покажат на какво са способни и да получат оценка на своите знания.</p><a class="text-link" href="/page/23/">Повече за турнира <span>↗</span></a></div></div></section>
<section class="details-section"><div class="wrap"><div class="section-head"><div><div class="eyebrow"><span class="dot"></span> КАКВО ДА ОЧАКВАШ</div><h2>Идея. Проект.<br><em>Представяне.</em></h2></div><p>Сподели това, което си създал, научи нещо ново и срещни хора със сходни интереси.</p></div><div class="feature-grid"><article><span>01 /</span><h3>Представи<br>своя проект</h3><p>Готови проекти в категориите „Интернет приложения“ и „Приложни програми“.</p><a href="/page/28/">Ред на представяне ↗</a></article><article><span>02 /</span><h3>Получи<br>обратна връзка</h3><p>Оценка и съвети от университетски преподаватели и представители на бизнеса.</p><a href="/page/26/">Виж критериите ↗</a></article><article><span>03 /</span><h3>Запознай се<br>с общността</h3><p>Нови контакти, дискусии, облачни технологии и идеи за следващия проект.</p><a href="/page/27/">Свържи се с нас ↗</a></article></div></div></section>
<section class="news-section"><div class="wrap"><div class="section-head"><div><div class="eyebrow"><span class="dot"></span> ПОСЛЕДНО ПУБЛИКУВАНО</div><h2>Новини и <em>информация.</em></h2></div><a class="outline-link" href="/page/23/">Всички публикации ↗</a></div><div class="news-grid">{cards([a for a in ARTICLES if a['pageId']==23][:3])}</div></div></section>
<section class="callout"><div class="wrap callout-inner"><div><div class="eyebrow light"><span class="dot"></span> ВАШИТЕ ПРОЕКТИ ИМАТ ЗНАЧЕНИЕ</div><h2>Следващата идея<br>може да е <em>твоята.</em></h2><p>Записването за участие става след попълване на онлайн формуляр.</p></div><a class="button button-lime" href="{FORM}">Нова регистрация <span>↗</span></a></div></section>
<section class="judges-section"><div class="wrap"><div class="section-head"><div><div class="eyebrow"><span class="dot"></span> ХОРАТА ЗАД ТУРНИРА</div><h2>Нашата <em>комисия.</em></h2></div><p>Проектите се оценяват от университетски преподаватели и представители на местния бизнес.</p></div><div class="judge-grid">{judgehtml}</div></div></section>
<section class="partners-section"><div class="wrap"><div class="eyebrow"><span class="dot"></span> ЗАЕДНО С</div><div class="partners-line"><h2>Нашите<br><em>партньори.</em></h2><div class="partner-logos">{logohtml}</div></div><div class="partner-foot"><a href="https://www.bgerp.com">Система за управление на бизнеса ↗</a><span>Свободен, уеб-базиран софтуер за управление и автоматизация на процеси.</span></div></div></section>'''

def build():
    if OUT.exists(): shutil.rmtree(OUT)
    shutil.copytree(ROOT/'static',OUT)
    (OUT/'CNAME').write_text('it-vt.eu\n')
    (OUT/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: https://it-vt.eu/sitemap.xml\n')
    sitemap=[]
    def put(path, text, canonical=None, include=True):
        save(path.strip('/'), text)
        if include: sitemap.append(DOMAIN+(canonical or ('/'+path.strip('/')+'/' if path.strip('/') else '/')))
    put('',layout('Начало',home(),'/',active=''),'/')
    put('/page/22/',layout('Начало',home(),'/'),include=False)
    for p in PAGES:
        pid=p['id']
        if pid==22: continue
        relevant=[a for a in ARTICLES if a['pageId']==pid]
        summary={'Информация':'Новини, регламент и всичко важно за турнира.','Критерии':'Изискванията към проектите през годините.','Програма':'Програмата на турнира от наличния архив.','Ред на представяне':'Редът за представяне на проектите от наличния архив.','Контакти':'Свържете се с организаторите.'}.get(p['title'],'')
        label='ТУРНИР / '+p['title'].upper()
        core=header(label,p['title'],summary)
        if p['content']:
            core+=f'<section class="content-section"><div class="wrap article-layout"><div class="article-content legacy">{clean_content(p["content"])}</div><aside class="article-aside"><span>ИТ ВЕЛИКО ТЪРНОВО</span><p>Информация от архива на турнира.</p><a href="/page/23/">Още за турнира ↗</a></aside></div></section>'
        if relevant:
            core+=f'<section class="content-section"><div class="wrap"><div class="news-grid">{cards(relevant[:15])}</div>'
            n=math.ceil(len(relevant)/15)
            if n>1: core+='<nav class="pagination" aria-label="Страници">'+''.join(f'<a href="/page/{pid}/'+(f'page/{i}/' if i>1 else '')+f'"'+(' aria-current="page"' if i==1 else '')+f'>{i}</a>' for i in range(1,n+1))+'</nav>'
            core+='</div></section>'
            for page in range(2,n+1):
                path=f'/page/{pid}/page/{page}/'
                pag=header(label,p['title'],summary)+f'<section class="content-section"><div class="wrap"><div class="news-grid">{cards(relevant[(page-1)*15:page*15])}</div><nav class="pagination" aria-label="Страници">'+''.join(f'<a href="/page/{pid}/'+(f'page/{i}/' if i>1 else '')+f'"'+(' aria-current="page"' if i==page else '')+f'>{i}</a>' for i in range(1,n+1))+'</nav></div></section>'
                put(path,layout(p['title'],pag,path))
        active={23:'tournament',24:'program',26:'criteria',27:'contact'}.get(pid,'')
        page_html = layout(p['title'],core,f'/page/{pid}/',active=active)
        put(f'/page/{pid}/',page_html)
        put(f'/page/{pid}/page/1/',page_html,include=False)
    for a in ARTICLES:
        path=article_path(a)
        intro=plain(a['intro'])
        body=header('АРХИВ / '+a['date'][:10],a['title'])+f'<section class="content-section"><div class="wrap article-layout"><article class="article-content legacy">{clean_content(a["content"])}</article><aside class="article-aside"><span>ПУБЛИКУВАНО НА</span><p>{e(a["date"][:10])}</p><a href="/page/{a["pageId"]}/">← Обратно към публикациите</a></aside></div></section>'
        from urllib.parse import unquote
        save(unquote(path).strip('/'),layout(a['title'],body,path,description=intro))
        sitemap.append(DOMAIN+path)
        # The framework accepted an ID-only route; retain it with a canonical link.
        put(f'/page-view/{a["id"]}/',layout(a['title'],body,path,description=intro),include=False)
    original_home = clean_content((ROOT/'content/homepage-template.html').read_text(encoding='utf-8'))
    archive=header('ВСИЧКО ОТ НАЧАЛОТО','Архив на турнира','Публикациите и критериите от предишните издания на турнира.')+f'<section class="content-section"><div class="wrap"><div class="news-grid">{cards(ARTICLES)}</div><details class="archive-legacy"><summary>Архивна информация за турнира от 2014 г.</summary><div class="article-content legacy">{clean_content(PAGES_BY_ID[22]["content"])}</div></details><details class="archive-legacy"><summary>Оригинално съдържание от предишната начална страница</summary><div class="article-content legacy original-home">{original_home}</div></details></div></section>'
    put('/archive/',layout('Архив',archive,'/archive/',active='archive'))
    for path,title,content in [('/scores/','Класация','Класацията ще бъде публикувана тук след края на състезанието.'),('/projects/registered/','Регистрирани проекти','Информацията за регистрираните проекти не е налична в предоставеното копие на сайта.')]:
        body=header('ТУРНИР',title)+f'<section class="content-section"><div class="wrap"><p class="empty-state">{e(content)}</p><p><a class="text-link" href="/page/28/">Виж реда на представяне ↗</a> &nbsp; <a class="text-link" href="{article_path(next(a for a in ARTICLES if a["id"]==83))}">Класиране 2025 ↗</a></p></div></section>'
        put(path,layout(title,body,path))
    missing=header('ГРЕШКА 404','Страницата не е намерена','Потърсете съдържанието в архива или се върнете към началото.')+'<section class="content-section"><div class="wrap"><a class="button button-dark" href="/">Към началото ↗</a> <a class="text-link" href="/archive/">Архив ↗</a></div></section>'
    (OUT/'404.html').write_text(relative_urls(layout('Страницата не е намерена',missing,'/',noindex=True), ''),encoding='utf-8')
    (OUT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('  <url><loc>'+escape(u)+'</loc></url>\n' for u in sitemap)+'</urlset>\n',encoding='utf-8')
    print(f'Built {len(sitemap)} canonical pages and {len(ARTICLES)} ID aliases in {OUT}')
if __name__=='__main__': build()
