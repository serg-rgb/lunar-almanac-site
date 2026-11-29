"""Build the eight editions as static HTML. Run with Python 3.9+."""
import calendar
import json
import os
import shutil
from bisect import bisect_right
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'dist'
ORIGIN = os.environ.get('SITE_ORIGIN', 'https://lunarplantingcalendar.com').rstrip('/')
LANGS = ('en', 'de', 'es', 'fr', 'it', 'pt-br', 'ru', 'ja')
YEARS = (2026, 2027)
CROPS = ('tomato', 'garlic', 'potato', 'carrot', 'apple')
NAMES = dict(zip(LANGS, ('English', 'Deutsch', 'Español', 'Français', 'Italiano', 'Português (Brasil)', 'Русский', '日本語')))
APP = 'https://apps.apple.com/app/id6830957447'
AS = '/assets/'
SOURCES = {
    'tomato': ('University of Minnesota Extension', 'https://extension.umn.edu/vegetables/growing-tomatoes'),
    'garlic': ('University of Minnesota Extension', 'https://extension.umn.edu/vegetables/growing-garlic'),
    'potato': ('University of Minnesota Extension', 'https://extension.umn.edu/vegetables/growing-potatoes'),
    'carrot': ('University of Minnesota Extension', 'https://extension.umn.edu/vegetables/growing-carrots-and-parsnips'),
    'apple': ('Royal Horticultural Society', 'https://www.rhs.org.uk/fruit/apples/grow-your-own'),
    'lore': ('The Old Farmer’s Almanac', 'https://www.almanac.com/planting-by-the-moon'),
    'roots': ('Farmers’ Almanac', 'https://www.farmersalmanac.com/why-garden-by-the-moon'),
    'study': ('Mayoral et al. · Agronomy, 2020', 'https://doi.org/10.3390/agronomy10070955'),
    'roman': ('The Roman Farmer and the Moon', 'https://penelope.uchicago.edu/Thayer/E/Journals/TAPA/49/Roman_Farmer_and_Moon%2A.html'),
    'flowers': ('The Old Farmer’s Almanac · Phenology', 'https://www.almanac.com/phenology-garden-planting-natures-signs'),
    'feast': ('Российский этнографический музей', 'https://ethnomuseum.ru/collections/ethnocalendar/august/preobrazhenie-vtoroj-yablochnyj-spas/'),
    'astro': ('Astronomy Engine · Don Cross', 'https://github.com/cosinekitty/astronomy'),
}
EVENTS = [(datetime.fromisoformat(t.replace('Z', '+00:00')), k) for t, k in json.loads((ROOT/'content/phases.json').read_text())]
TIMES = [t for t, _ in EVENTS]
SYMBOLS = ('●', '◐', '○', '◑')
SITEMAP = []


def read(lang):
    return {k: escape(v, quote=True) for k, v in (s.split('=', 1) for s in (ROOT/f'content/{lang}.txt').read_text().splitlines() if s)}


def tag(lang):
    return 'pt-BR' if lang == 'pt-br' else lang


def link(url, label, cls=''):
    attr = f' class="{cls}"' if cls else ''
    return f'<a{attr} href="{url}">{label}</a>'


# Nominative month names cannot be declined. Russian dates need the genitive.
RU_MONTHS = ('января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря')
PUBLISHED = (2026, 11, 18)


def format_date(lang, c, year, month, day, with_year=True):
    name = c['months'].split('|')[month - 1]
    if lang == 'ja':
        return f'{year}年{month}月{day}日' if with_year else f'{month}月{day}日'
    if lang == 'ru':
        text = f'{day} {RU_MONTHS[month - 1]}'
    elif lang == 'de':
        text = f'{day}. {name}'
    elif lang in ('es', 'pt-br'):
        text = f'{day} de {name.lower()}'
    elif lang in ('fr', 'it'):
        text = f'{day} {name.lower()}'
    else:
        text = f'{day} {name}'
    return f'{text} {year}' if with_year else text


def published_label(lang, c):
    year, month, day = PUBLISHED
    return format_date(lang, c, year, month, day)


def published(lang, c, cls=''):
    attr = f' class="{cls}"' if cls else ''
    return f'<time datetime="2026-11-18"{attr}>{published_label(lang, c)}</time>'


def in_section(route, path):
    if route == '2027/':
        return path.startswith(('2026/', '2027/'))
    return path.startswith(route)


def current_attr(on, value='page'):
    return f' aria-current="{value}"' if on else ''


def paragraphs(lines):
    return ''.join(f'<p>{line}</p>' for line in lines.split('|'))


def sources(c, *keys):
    return '<aside class="sources"><h2>'+c['sources']+'</h2>'+ ' · '.join(link(SOURCES[k][1], SOURCES[k][0]) for k in keys)+'</aside>'


def date_label(lang, month_name, year):
    return f'{year}年{month_name}' if lang == 'ja' else f'{month_name} {year}'


def month_list(lang, c, y):
    return '<div class="months">'+''.join(link(f'/{lang}/{y}/{m:02}/', f'<small>{m:02}</small>{name}<i>↗</i>') for m, name in enumerate(c['months'].split('|'), 1))+'</div>'


def crop_list(lang, c):
    return '<div class="crop-list">'+''.join(link(f'/{lang}/crops/{slug}/', c[slug].split('|')[0]+' <i>↗</i>') for slug in CROPS)+'</div>'


def feature(kicker, title, intro=''):
    return f'<div class="lead"><span class="kicker">{kicker}</span><h1>{title}</h1>'+ (f'<p>{intro}</p>' if intro else '')+'</div>'


def write_page(lang, c, path, title, desc, body):
    base = f'/{lang}/'
    route = base+path
    nav = list(zip(('2027/', 'crops/', 'traditions/', 'news/', 'archive/'), c['nav'].split('|')))
    switches = ''.join(f'<a href="/{l}/{path}"{current_attr(l == lang, "true")}>{NAMES[l]}</a>' for l in LANGS)
    alts = ''.join(f'<link rel="alternate" hreflang="{tag(l)}" href="{ORIGIN}/{l}/{path}">' for l in LANGS)
    default = '/en/'+path if path else '/'
    graph = {'@context':'https://schema.org','@type':'WebPage','name':title,'description':desc,'inLanguage':tag(lang),'url':ORIGIN+route}
    if path == 'news/2027-edition/':
        graph.update({'@type':'Article','headline':title,'datePublished':'2026-11-18','author':{'@type':'Organization','name':'Aurelia Labs LLC'}})
    navlinks = ''.join(f'<a href="{base+r}"{current_attr(in_section(r, path))}>{n}</a>' for r, n in nav)
    logo = f'<img src="{AS}mark.svg" width="33" height="33" alt=""> {c["brand"]}'
    crumb = '' if not path else '<div class="crumb">'+link(base,c['brand'])+' <span> / </span> '+title+'</div>'
    play, pause = c['moonMotion'].split('|')
    badge = link(APP,f'<img src="{AS}app-store-{lang}.svg" width="144" height="48" alt="Moonplan · App Store">','lunar-ad__badge')
    html=f'''<!doctype html><html lang="{tag(lang)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · {c['brand']}</title><meta name="description" content="{desc}"><link rel="canonical" href="{ORIGIN}{route}">{alts}<link rel="alternate" hreflang="x-default" href="{ORIGIN}{default}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{ORIGIN}{route}"><meta property="og:type" content="website"><meta property="og:image" content="{ORIGIN}/assets/night-garden.webp"><meta name="twitter:card" content="summary_large_image"><meta name="apple-itunes-app" content="app-id=6830957447">
<link rel="icon" href="/assets/mark.svg"><link rel="stylesheet" href="/assets/site.css"><link rel="stylesheet" href="/assets/moonplan/banner.css"><script type="module" src="/assets/moonplan/banner.js"></script><script type="application/ld+json">{json.dumps(graph,ensure_ascii=False)}</script></head><body><header><div class="bar">{link(base,logo,'brand')}<nav>{navlinks}</nav><details class="langs"><summary aria-label="{c['language']}">◎ {lang.upper()} ⌄</summary><div>{switches}</div></details></div><nav class="compact">{navlinks}</nav></header><main class="wrap">{crumb}{body}
<aside class="lunar-ad" aria-label="Moonplan"><div class="lunar-ad__text"><a class="lunar-ad__brand" href="{APP}"><img src="/assets/moonplan/app-icon.webp" width="36" height="36" loading="lazy" alt="">Moonplan</a><h2>{c['cta']}</h2><p>{c['ctaBody']}</p>
<div class="lunar-ad__links">{badge}<a class="lunar-ad__qr" href="{APP}"><img src="/assets/moonplan/app-qr.svg" width="70" height="70" loading="lazy" alt="Moonplan · QR · App Store"></a></div></div>
<div class="lunar-ad__sky" aria-hidden="true"><img src="/assets/180-800.webp" width="800" height="800" loading="lazy" alt=""><canvas></canvas></div>
<button type="button" class="lunar-ad__toggle" data-play="{play}" data-pause="{pause}" aria-label="{pause}" hidden>Ⅱ</button></aside></main>
<footer><div>{link(base,logo,'brand')}<small>© Aurelia Labs LLC · <a href="mailto:admin@aurelialabs.io">admin@aurelialabs.io</a></small></div><div class="footnav">{navlinks}</div></footer></body></html>'''
    target = OUT/route.strip('/')/'index.html'
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(html)
    SITEMAP.append(route)


def phase_panel(c):
    cards = []
    for k,(name, note) in enumerate(zip(c['phases'].split('|'),c['phaseStory'].split('|'))):
        cards.append(f'<details class="phase"><summary><img src="/assets/{k*90:03}-800.webp" alt="" width="92" height="92" loading="lazy"><span>{name}</span><i>+</i></summary><p>{note}</p></details>')
    return f'<section class="panel"><div><span class="kicker">01 — 04</span><h2>{c["phaseTitle"]}</h2><p>{c["phaseNote"]}</p></div><div class="phases">{"".join(cards)}</div></section>'


def guide_block(lang, c):
    return f'<section class="guides"><img src="/assets/harvest.webp" alt="{c["harvestAlt"]}" width="800" height="538" loading="lazy"><div><h2>{c["crops"]}</h2><p>{c["cropIntro"]}</p>{crop_list(lang,c)}</div></section>'


def monthly(lang,c,y,m):
    name = date_label(lang,c['months'].split('|')[m-1],y)
    title = c['calendar']+' · '+name
    growth = c['growth'].split('|')
    labels = c['phases'].split('|')
    first, days = calendar.monthrange(y,m)
    marks = [(t+timedelta(seconds=30),k) for t,k in EVENTS]
    trans = [(t,k) for t,k in marks if (t.year,t.month)==(y,m)]
    counts = [0,0]
    ranges = [[],[]]
    cells = '<b></b>'*first
    for day in range(1,days+1):
        noon = datetime(y,m,day,12,tzinfo=timezone.utc)
        state = EVENTS[bisect_right(TIMES,noon)-1][1]//2
        counts[state]+=1
        spans = ranges[state]
        if spans and spans[-1][-1] == day-1:
            spans[-1][1]=day
        else:
            spans.append([day,day])
        cells += f'<div class="day tone{state}" data-day="{day}" aria-label="{day} · {growth[state]}"><span>{day}</span><small aria-hidden="true">{"◐" if state==0 else "◑"}</small></div>'
    weekdays=''.join(f'<strong>{x}</strong>' for x in c['days'].split('|'))
    rows=''.join(f'<tr><td><time datetime="{t.date().isoformat()}">{format_date(lang, c, t.year, t.month, t.day, False)}</time></td><td>{SYMBOLS[k]} {labels[k]}</td><td>{t:%H:%M}</td></tr>' for t,k in trans)
    th=''.join(f'<th scope="col">{label}</th>' for label in c['table'].split('|'))
    chart=''.join(f'<div class="meter"><span>{s}</span><meter min="0" max="{days}" value="{n}">{n}/{days}</meter><b>{n}</b></div>' for s,n in zip(growth,counts))
    links = [link(f'/{lang}/{y}/',str(y))]
    for index in (y*12+m-2, y*12+m):
        ny, nm=divmod(index,12)
        if ny in YEARS:
            links.append(link(f'/{lang}/{ny}/{nm+1:02}/',date_label(lang,c['months'].split('|')[nm],ny)))
    range_text=lambda i:', '.join(str(a) if a==b else f'{a}–{b}' for a,b in ranges[i])
    windows=''
    for i,slugs in enumerate((('tomato',),('garlic','carrot','potato'))):
        crops=', '.join(link(f'/{lang}/crops/{s}/',c[s].split('|')[0]) for s in slugs)
        windows+=f'<tr><th scope="row">{growth[i]}</th><td>{range_text(i)}</td><td>{crops}</td></tr>'
    grid = f'<div class="grid" data-year="{y}" data-month="{m}" data-today="{c["today"]}">{weekdays}{cells}</div>'
    mark_today = '<script>(function(){var grid=document.querySelector(".grid[data-year]");if(!grid)return;var now=new Date();if(now.getFullYear()!==+grid.dataset.year||now.getMonth()+1!==+grid.dataset.month)return;var cell=grid.querySelector(\'.day[data-day="\'+now.getDate()+\'"]\');if(!cell)return;cell.classList.add("is-today");cell.setAttribute("aria-current","date");var label=cell.getAttribute("aria-label")||"";cell.setAttribute("aria-label",label+" · "+grid.dataset.today);})();</script>'
    body = feature(c['calendar'],name,c['monthIntro']) + f'<div class="localnav">{" · ".join(links)}</div><div class="spread"><section>{grid}</section><section><h2>{c["phaseTitle"]}</h2><table><thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table></section></div><section><h2>{c["stages"].split("|")[2]}</h2><table><thead><tr><th>{c["table"].split("|")[1]}</th><th>{c["table"].split("|")[0]}</th><th>{c["nav"].split("|")[1]}</th></tr></thead><tbody>{windows}</tbody></table><p>{c["climate"]}</p></section><section><h2>{c["chart"]}</h2><p>{c["chartNote"]}</p>{chart}</section>'+sources(c,'astro','lore')+mark_today
    write_page(lang,c,f'{y}/{m:02}/',title,name+' · '+c['monthIntro'],body)


def edition(lang,c):
    base=f'/{lang}/'
    hero = f'''<section class="hero"><picture><source media="(max-width:650px)" srcset="/assets/night-garden-small.webp"><img src="/assets/night-garden.webp" width="1344" height="752" fetchpriority="high" alt="{c['heroAlt']}"></picture><div class="hero-copy"><span class="kicker">{c['edition']} <b>✳</b> 2027</span><h1>{c['title']}</h1><p>{c['intro']}</p>{link(base+'2027/',c['open']+' <i>↗</i>','button')} {link(base+'crops/',c['browse']+' ↓','sub')}</div></section>'''
    home = hero + phase_panel(c) + guide_block(lang,c) + f'<section class="brief"><div><span class="kicker">{c["news"]}</span><h2>{c["story"]}</h2><p>{c["newsBody"].split("|")[0]}</p>{link(base+"news/2027-edition/",c["read"]+" →")}</div><div><span class="kicker">2026 / 2027</span><h2>{c["archive"]}</h2><p>{c["archiveNote"]}</p>{link(base+"archive/",c["nav"].split("|")[4]+" →")}</div></section>'
    write_page(lang,c,'',c['title'],c['intro'],home)
    write_page(lang,c,'crops/',c['crops'],c['cropIntro'],feature(c['edition'],c['crops'],c['cropIntro'])+crop_list(lang,c))
    for slug in CROPS:
        short,title,*parts = c[slug].split('|')
        body = feature(c['crops'],title)+''.join(f'<section><h2>{h}</h2><p>{p}</p></section>' for h,p in zip(c['stages'].split('|'),parts))
        body +=f'<section><h2>{c["calendar"]} · 2027</h2><p>{c["climate"]}</p>{month_list(lang,c,2027)}</section>'
        extra={'apple':'feast','potato':'flowers','carrot':'roots'}.get(slug,'lore')
        write_page(lang,c,f'crops/{slug}/',title,parts[0],body+sources(c,slug,extra))
    write_page(lang,c,'traditions/',c['trad'],c['tradBody'].split('|')[0],feature(c['edition'],c['trad'])+f'<div class="prose">{paragraphs(c["tradBody"])}</div>'+phase_panel(c)+sources(c,'lore','roots','roman','flowers','study'))
    note = c['newsBody'].split('|')
    story = (
        f'<div class="stories"><article class="story">{published(lang, c)}'
        f'<h2><a href="{base}news/2027-edition/">{c["story"]}</a></h2>'
        f'<p>{note[0]}</p><p>{note[1]}</p>'
        f'<span class="more">{c["read"]} <i aria-hidden="true">→</i></span></article></div>'
    )
    write_page(lang, c, 'news/', c['news'], note[0], feature(c['edition'], c['news']) + story)
    article = (
        f'<article class="edition">{feature(c["news"], c["story"])}{published(lang, c, "dateline")}'
        f'<div class="prose">{paragraphs(c["newsBody"])}</div>'
        f'{link(base + "2027/", c["open"] + " <i>→</i>", "button")}</article>'
    )
    write_page(lang, c, 'news/2027-edition/', c['story'], note[0], article)
    archive=feature(c['edition'],c['archive'],c['archiveNote'])
    for y in reversed(YEARS):
        archive+=f'<h2>{link(base+str(y)+"/",str(y))}</h2>'+month_list(lang,c,y)
        year_title=f'{c["calendar"]} · {y}'
        write_page(lang,c,f'{y}/',year_title,year_title+'. '+c['archiveNote'],feature(c['edition'],year_title,c['archiveNote'])+month_list(lang,c,y)+guide_block(lang,c))
        for m in range(1,13):
            monthly(lang,c,y,m)
    write_page(lang,c,'archive/',c['archive'],c['archiveNote'],archive)


def build():
    OUT.mkdir(exist_ok=True)
    shutil.copytree(ROOT/'assets',OUT/'assets',dirs_exist_ok=True)
    for lang in LANGS:
        edition(lang,read(lang))
    selector = ''.join(link(f'/{l}/',n) for l,n in NAMES.items())
    alts=''.join(f'<link rel="alternate" hreflang="{tag(l)}" href="{ORIGIN}/{l}/">' for l in LANGS)
    (OUT/'index.html').write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="canonical" href="{ORIGIN}/">{alts}<link rel="alternate" hreflang="x-default" href="{ORIGIN}/"><link rel="stylesheet" href="/assets/site.css"><title>Lunar Planting Calendar · Garden almanac</title><meta name="description" content="An illustrated lunar gardening almanac in eight languages. Explore planting dates, harvest guides and monthly moon phase tables."></head><body><main class="wrap selector"><img src="/assets/mark.svg" width="64" height="64" alt=""><h1>Lunar Planting Calendar</h1><p>An illustrated garden almanac · 2026–2027</p><nav class="months">{selector}</nav></main></body></html>')
    sm=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for route in ['/',*SITEMAP]:
        ET.SubElement(ET.SubElement(sm,'url'),'loc').text=ORIGIN+route
    ET.ElementTree(sm).write(OUT/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    (OUT/'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {ORIGIN}/sitemap.xml\n')
    print(len(SITEMAP)+1,'pages')


if __name__=='__main__':
    build()
