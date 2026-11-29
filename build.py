"""Build the eight Lunar Almanac editions as static HTML. Python 3.9+."""
import calendar
import hashlib
import json
import math
import os
import shutil
from bisect import bisect_right
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'dist'
ORIGIN = os.environ.get('SITE_ORIGIN', 'https://lunarplantingcalendar.com').rstrip('/')
LANGS = ('en', 'de', 'es', 'fr', 'it', 'pt-br', 'ru', 'ja')
YEARS = (2026, 2027)
NAMES = dict(zip(LANGS, (
    'English', 'Deutsch', 'Español', 'Français', 'Italiano',
    'Português (Brasil)', 'Русский', '日本語',
)))
APP = 'https://apps.apple.com/app/id6830957447'
MOONPLAN = 'https://moonplan.day/'
CATS = ('vegetable', 'herb', 'berry', 'flower', 'fruit', 'houseplant')
CONTENT_DATE = '2026-11-29'
PUBLISHED = (2026, 11, 18)
SITEMAP = []
STATIC = {}
CROPS = []
MONTHS = {}
GUIDES = []
FAQS = []
GLOSSARY = []
TRADITIONS = []

calendar.setfirstweekday(calendar.MONDAY)

SOURCES = {
    'umn-tomato': ('University of Minnesota Extension · tomatoes', 'https://extension.umn.edu/vegetables/growing-tomatoes'),
    'umn-pepper': ('University of Minnesota Extension · peppers', 'https://extension.umn.edu/vegetables/growing-peppers'),
    'umn-eggplant': ('University of Minnesota Extension · eggplant', 'https://extension.umn.edu/vegetables/growing-eggplant'),
    'umn-cucumber': ('University of Minnesota Extension · cucumbers', 'https://extension.umn.edu/vegetables/growing-cucumbers'),
    'umn-bean': ('University of Minnesota Extension · beans', 'https://extension.umn.edu/vegetables/growing-beans'),
    'umn-pea': ('University of Minnesota Extension · peas', 'https://extension.umn.edu/vegetables/growing-peas'),
    'umn-onion': ('University of Minnesota Extension · onions', 'https://extension.umn.edu/vegetables/growing-onions'),
    'umn-garlic': ('University of Minnesota Extension · garlic', 'https://extension.umn.edu/vegetables/growing-garlic'),
    'umn-potato': ('University of Minnesota Extension · potatoes', 'https://extension.umn.edu/vegetables/growing-potatoes'),
    'umn-carrot': ('University of Minnesota Extension · carrots', 'https://extension.umn.edu/vegetables/growing-carrots-and-parsnips'),
    'umn-radish': ('University of Minnesota Extension · radishes', 'https://extension.umn.edu/vegetables/growing-radishes'),
    'umn-lettuce': ('University of Minnesota Extension · lettuce', 'https://extension.umn.edu/vegetables/growing-lettuce-endive-and-radicchio'),
    'umn-spinach': ('University of Minnesota Extension · spinach', 'https://extension.umn.edu/vegetables/growing-spinach-and-swiss-chard'),
    'umn-cabbage': ('University of Minnesota Extension · cabbage', 'https://extension.umn.edu/vegetables/growing-cabbage'),
    'umn-broccoli': ('University of Minnesota Extension · broccoli', 'https://extension.umn.edu/vegetables/growing-broccoli'),
    'umn-seeds': ('University of Minnesota Extension · starting seeds', 'https://extension.umn.edu/planting-and-growing-guides/starting-seeds-indoors'),
    'umn-veg': ('University of Minnesota Extension · vegetables', 'https://extension.umn.edu/yard-and-garden/vegetables'),
    'rhs-apple': ('Royal Horticultural Society · apples', 'https://www.rhs.org.uk/fruit/apples/grow-your-own'),
    'rhs-pear': ('Royal Horticultural Society · pears', 'https://www.rhs.org.uk/fruit/pears/grow-your-own'),
    'rhs-plum': ('Royal Horticultural Society · plums', 'https://www.rhs.org.uk/fruit/plums/grow-your-own'),
    'rhs-strawberry': ('Royal Horticultural Society · strawberries', 'https://www.rhs.org.uk/fruit/strawberries/grow-your-own'),
    'rhs-raspberry': ('Royal Horticultural Society · raspberries', 'https://www.rhs.org.uk/fruit/raspberries/grow-your-own'),
    'rhs-blueberry': ('Royal Horticultural Society · blueberries', 'https://www.rhs.org.uk/fruit/blueberries/grow-your-own'),
    'rhs-basil': ('Royal Horticultural Society · basil', 'https://www.rhs.org.uk/herbs/basil/grow-your-own'),
    'rhs-rosemary': ('Royal Horticultural Society · rosemary', 'https://www.rhs.org.uk/herbs/rosemary/grow-your-own'),
    'rhs-parsley': ('Royal Horticultural Society · parsley', 'https://www.rhs.org.uk/herbs/parsley/grow-your-own'),
    'rhs-dill': ('Royal Horticultural Society · dill', 'https://www.rhs.org.uk/herbs/dill/grow-your-own'),
    'rhs-lavender': ('Royal Horticultural Society · lavender', 'https://www.rhs.org.uk/plants/lavender/growing-guide'),
    'rhs-sunflower': ('Royal Horticultural Society · sunflowers', 'https://www.rhs.org.uk/plants/helianthus/growing-guide'),
    'rhs-courgette': ('Royal Horticultural Society · courgettes', 'https://www.rhs.org.uk/vegetables/courgettes/grow-your-own'),
    'rhs-prune': ('Royal Horticultural Society · pruning trees', 'https://www.rhs.org.uk/plants/types/trees/pruning-guide'),
    'rhs-apple-prune': ('Royal Horticultural Society · pruning apples', 'https://www.rhs.org.uk/fruit/apples/pruning-made-easy'),
    'rhs-house': ('Royal Horticultural Society · houseplants', 'https://www.rhs.org.uk/plants/types/houseplants'),
    'rhs-water': ('Royal Horticultural Society · watering', 'https://www.rhs.org.uk/garden-jobs/watering'),
    'msu-beet': ('Michigan State University Extension · beets', 'https://www.canr.msu.edu/news/growing_beets_in_the_home_garden'),
    'aspca-pothos': ('ASPCA · pothos', 'https://www.aspca.org/pet-care/animal-poison-control/toxic-and-non-toxic-plants/devils-ivy'),
    'aspca-spider': ('ASPCA · spider plant', 'https://www.aspca.org/pet-care/animal-poison-control/toxic-and-non-toxic-plants/spider-plant'),
    'lore': ('The Old Farmer’s Almanac · planting by the Moon', 'https://www.almanac.com/planting-by-the-moon'),
    'roots': ('Farmers’ Almanac · gardening by the Moon', 'https://www.farmersalmanac.com/why-garden-by-the-moon'),
    'study': ('Mayoral, Solbes, Cantó and Pina · Agronomy, 2020', 'https://doi.org/10.3390/agronomy10070955'),
    'illinois': ('Ryan Pankau · Illinois Extension, 2022', 'https://extension.illinois.edu/blogs/garden-scoop/2022-04-16-lunar-influence-gardening'),
    'wsu': ('Washington State University Extension · Yakima County, 2026', 'https://extension.wsu.edu/yakima/2026/08/22/gardening-by-the-moon/'),
    'roman': ('The Roman Farmer and the Moon', 'https://penelope.uchicago.edu/Thayer/E/Journals/TAPA/49/Roman_Farmer_and_Moon%2A.html'),
    'flowers': ('The Old Farmer’s Almanac · phenology', 'https://www.almanac.com/phenology-garden-planting-natures-signs'),
    'feast': ('Российский этнографический музей · Яблочный Спас', 'https://ethnomuseum.ru/collections/ethnocalendar/august/preobrazhenie-vtoroj-yablochnyj-spas/'),
    'astro': ('Astronomy Engine · Don Cross', 'https://github.com/cosinekitty/astronomy'),
}

OG_LOCALE = {
    'en': 'en_US', 'de': 'de_DE', 'es': 'es_ES', 'fr': 'fr_FR',
    'it': 'it_IT', 'pt-br': 'pt_BR', 'ru': 'ru_RU', 'ja': 'ja_JP',
}
RU_MONTHS = ('января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря')
NAV = (
    ('2027/', 'navCal'),
    ('crops/', 'navCrops'),
    ('guides/', 'navGuides'),
    ('traditions/', 'navTrad'),
    ('news/', 'navNews'),
)
NEED = (
    'brand', 'title', 'intro', 'navCal', 'navCrops', 'navGuides', 'navTrad', 'navNews',
    'open', 'browse', 'edition', 'phaseTitle', 'phaseNote', 'phases', 'phaseStory',
    'phaseEight', 'months', 'days', 'calendar', 'monthIntro', 'yearIntro', 'growth',
    'table', 'chart', 'chartNote', 'crops', 'cropIntro', 'archive', 'archiveNote',
    'trad', 'news', 'story', 'newsBody', 'cta', 'ctaBody', 'sources', 'climate',
    'read', 'language', 'today', 'skip', 'guides', 'guidesIntro', 'faq', 'faqIntro',
    'glossary', 'glossaryIntro', 'sowLabel', 'transplantLabel', 'harvestLabel',
    'tipsLabel', 'regionLabel', 'loreLabel', 'illum', 'cycle', 'traditionCol',
    'avoidCol', 'approx', 'waxShort', 'waneShort', 'pause', 'tradSow', 'tradRoot',
    'tradPause', 'avoidWax', 'avoidWane', 'avoidPause', 'north', 'south',
    'tasksTitle', 'tasksNote', 'timely', 'moonNow', 'nextPhase', 'northView', 'cats',
    'footerNote', 'moonplanLink', 'moonplanBody', 'weekStart', 'related',
    'themeToDark', 'themeToLight', 'homeScienceTitle', 'homeScienceBody',
    'homeTradTitle', 'homeTradBody', 'waxBadge', 'waneBadge', 'mixedBadge',
    'thisMonth', 'appAlt', 'localTime', 'partHead', 'phaseHead', 'aboveRow',
    'belowRow', 'pauseRow', 'abovePhase', 'belowPhase', 'pausePhase', 'newsPolicy',
    'howTo', 'built', 'dailyTitle', 'quarters', 'legendWax', 'legendWane', 'legendPause',
)

EVENTS = [
    (datetime.fromisoformat(t.replace('Z', '+00:00')), k)
    for t, k in json.loads((ROOT / 'content/phases.json').read_text())
]
TIMES = [t for t, _ in EVENTS]


def esc(value):
    return escape(str(value), quote=True)


def read(lang):
    data = {}
    for path in (ROOT / f'content/{lang}.txt', ROOT / 'content/ui' / f'{lang}.txt'):
        if not path.exists():
            continue
        for line in path.read_text(encoding='utf-8').splitlines():
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            data[key] = value
    missing = [key for key in NEED if not data.get(key)]
    if missing:
        raise SystemExit(f'{lang}.txt missing {", ".join(missing)}')
    return data


def tag(lang):
    return 'pt-BR' if lang == 'pt-br' else lang


def paras(text):
    return ''.join(f'<p>{esc(part.strip())}</p>' for part in text.split('||') if part.strip())


def bullets(text):
    items = ''.join(f'<li>{esc(part.strip())}</li>' for part in text.split('//') if part.strip())
    return f'<ul class="tips">{items}</ul>'


def load_records(path):
    records, cur = [], None
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('@@'):
            cur = {'head': [part.strip() for part in line[2:].split('|')], 'i18n': {lang: {} for lang in LANGS}}
            records.append(cur)
            continue
        if cur is None or ' ' not in line or '|' not in line:
            raise SystemExit(f'Bad line in {path.name}: {line[:80]}')
        lang, rest = line.split(' ', 1)
        field, text = rest.split('|', 1)
        if lang not in LANGS:
            raise SystemExit(f'Bad language {lang} in {path.name}')
        cur['i18n'][lang][field.strip()] = text.strip()
    return records


def require_fields(records, fields, label):
    for record in records:
        for lang in LANGS:
            missing = [field for field in fields if not record['i18n'][lang].get(field)]
            if missing:
                raise SystemExit(f'{label} {record["head"][0]} {lang} missing {missing}')


def load_content():
    global CROPS, MONTHS, GUIDES, FAQS, GLOSSARY, TRADITIONS
    CROPS = []
    for path in sorted((ROOT / 'content/crops').glob('*.txt')):
        CROPS.extend(load_records(path))
    require_fields(CROPS, ('name', 'title', 'summary', 'sow', 'transplant', 'harvest', 'tips', 'region', 'lore'), 'crop')
    slugs = [crop['head'][0] for crop in CROPS]
    if len(slugs) != len(set(slugs)):
        raise SystemExit('Duplicate crop slug')
    if len(CROPS) < 25:
        raise SystemExit(f'Expected at least 25 crops, found {len(CROPS)}')
    MONTHS = {int(record['head'][0]): record for record in load_records(ROOT / 'content/months.txt')}
    if set(MONTHS) != set(range(1, 13)):
        raise SystemExit('months.txt must define months 1–12')
    require_fields(list(MONTHS.values()), ('north', 'south', 'northCrops', 'southCrops'), 'month')
    GUIDES = load_records(ROOT / 'content/guides.txt')
    require_fields(GUIDES, ('title', 'desc', 's1h', 's1', 's2h', 's2', 's3h', 's3', 's4h', 's4'), 'guide')
    FAQS = load_records(ROOT / 'content/faq.txt')
    require_fields(FAQS, ('q', 'a'), 'faq')
    GLOSSARY = load_records(ROOT / 'content/glossary.txt')
    require_fields(GLOSSARY, ('term', 'def'), 'glossary')
    TRADITIONS = load_records(ROOT / 'content/traditions.txt')
    require_fields(TRADITIONS, ('h', 'p'), 'tradition')
    known = set(slugs)
    for crop in CROPS:
        for key in crop['head'][3].split(','):
            if key.strip() and key.strip() not in SOURCES:
                raise SystemExit(f'Unknown source {key} on {crop["head"][0]}')
        if crop['head'][1] not in CATS or crop['head'][2] not in ('wax', 'wane', 'mixed'):
            raise SystemExit(f'Bad crop header {crop["head"]}')
    for record in list(MONTHS.values()) + GUIDES:
        blob = ' '.join(record['i18n']['en'].values())
        # slug checks happen against comma fields specifically below
    for month, record in MONTHS.items():
        for lang in LANGS:
            for field in ('northCrops', 'southCrops'):
                for slug in [part.strip() for part in record['i18n'][lang][field].split(',') if part.strip()]:
                    if slug not in known:
                        raise SystemExit(f'Month {month} {lang} unknown crop {slug}')


def crop_map():
    return {crop['head'][0]: crop for crop in CROPS}


def cat_label(c, cat):
    return c['cats'].split('|')[CATS.index(cat)]


def angle_at(when):
    index = bisect_right(TIMES, when) - 1
    index = min(max(index, 0), len(EVENTS) - 2)
    start, quarter = EVENTS[index]
    end = EVENTS[index + 1][0]
    span = (end - start).total_seconds() or 1
    fraction = (when - start).total_seconds() / span
    return (quarter * 90 + fraction * 90) % 360


def phase_index(angle):
    angle %= 360
    if angle < 22.5 or angle >= 337.5:
        return 0
    if angle < 67.5:
        return 1
    if angle < 112.5:
        return 2
    if angle < 157.5:
        return 3
    if angle < 202.5:
        return 4
    if angle < 247.5:
        return 5
    if angle < 292.5:
        return 6
    return 7


def illum_pct(angle):
    return round((1 - math.cos(math.radians(angle))) / 2 * 100)


def moon_svg(angle, label=None):
    attrs = f' role="img" aria-label="{esc(label)}"' if label else ' aria-hidden="true"'
    return (
        f'<svg viewBox="0 0 100 100"{attrs}>'
        f'<circle cx="50" cy="50" r="48" fill="#1c2633" stroke="#d5deea" stroke-width="1.25"/>'
        f'<path fill="#f4f0e4" d="{lit_path(angle, radius=46)}"/></svg>'
    )


# Photograph: NASA/GSFC/Arizona State University, Lunar Reconnaissance Orbiter
# Camera, nearside mosaic from mid-December 2010. Public domain.
# https://apod.nasa.gov/apod/ap110303.html
# Crop drawings beside the promo are original illustrations for this site.
MOON_AVIF = (
    ('/assets/moon/nasa-lro-nearside-v1-480.avif', 480),
    ('/assets/moon/nasa-lro-nearside-v1-640.avif', 640),
    ('/assets/moon/nasa-lro-nearside-v1-800.avif', 800),
    ('/assets/moon/nasa-lro-nearside-v1-1400.avif', 1400),
)
MOON_WEBP = (
    ('/assets/moon/nasa-lro-nearside-v1-480.webp', 480),
    ('/assets/moon/nasa-lro-nearside-v1-640.webp', 640),
    ('/assets/moon/nasa-lro-nearside-v1-800.webp', 800),
    ('/assets/moon/nasa-lro-nearside-v1-1200.webp', 1200),
)
MOON_SIZES = '(max-width: 700px) 240px, 280px'


def lit_path(angle, radius=50, cx=50, cy=50, steps=48):
    """Northern view: waxing light on the right. Same curve as assets/site.js."""
    angle = angle % 360
    mirror = angle > 180
    phi = math.radians(360 - angle if mirror else angle)
    right, term = [], []
    for step in range(steps + 1):
        y = -radius + (2 * radius * step) / steps
        half = math.sqrt(max(0, radius * radius - y * y))
        x_limb = cx + half
        x_term = cx + math.cos(phi) * half
        if mirror:
            x_limb = 2 * cx - x_limb
            x_term = 2 * cx - x_term
        right.append(f'{x_limb:.2f} {cy + y:.2f}')
        term.append(f'{x_term:.2f} {cy + y:.2f}')
    return 'M ' + ' L '.join(right + term[::-1]) + ' Z'


def moon_preload():
    srcset = ', '.join(f'{url} {width}w' for url, width in MOON_AVIF)
    return (
        f'<link rel="preload" as="image" type="image/avif" imagesrcset="{srcset}" '
        f'imagesizes="{MOON_SIZES}">'
    )


def moon_photo(angle, label, mask_id, eager=False):
    """Full-disc NASA photo with the unlit part covered. Northern orientation."""
    avif = ', '.join(f'{url} {width}w' for url, width in MOON_AVIF)
    webp = ', '.join(f'{url} {width}w' for url, width in MOON_WEBP)
    loading = 'eager' if eager else 'lazy'
    fetch = 'high' if eager else 'low'
    labelled = f' role="img" aria-label="{esc(label)}"' if label else ' aria-hidden="true"'
    return (
        f'<div class="moon-photo"{labelled}>'
        f'<picture><source type="image/avif" srcset="{avif}" sizes="{MOON_SIZES}">'
        f'<img src="/assets/moon/nasa-lro-nearside-v1-800.webp" srcset="{webp}" sizes="{MOON_SIZES}" '
        f'width="280" height="280" alt="" decoding="async" loading="{loading}" fetchpriority="{fetch}"></picture>'
        f'<svg class="moon-shade" viewBox="0 0 100 100" aria-hidden="true"><defs>'
        f'<mask id="{mask_id}"><rect width="100" height="100" fill="#fff"/>'
        f'<path data-moon-lit d="{lit_path(angle)}"/></mask></defs>'
        f'<circle cx="50" cy="50" r="50" fill="#05080c" mask="url(#{mask_id})"/>'
        f'<circle cx="50" cy="50" r="49.25" fill="none" stroke="rgba(213,222,234,.5)" stroke-width="0.6"/>'
        f'</svg></div>'
    )


def crop_garland():
    """Small botanical drawings for the promo. Original artwork, night palette."""
    drawings = {
        'tomato': '''<svg viewBox="0 0 80 80" aria-hidden="true"><ellipse cx="40" cy="48" rx="22" ry="20" fill="#c94b3c"/><ellipse cx="32" cy="42" rx="8" ry="5" fill="#f0b2a8" opacity=".5"/><path fill="#7ea84e" d="M40 30c1.5-7 7-9 11-7-3.5 1.6-5.5 5-5.5 7.2 5.2-.2 10.2-2 12.4 1.6-5.4 1.6-9 1-12 .2.2 3.4-1.6 7-5.9 7s-6.1-3.6-5.9-7c-3 .8-6.6 1.4-12-.2 2.2-3.6 7.2-1.8 12.4-1.6 0-2.2-2-5.6-5.5-7.2 4-2 9.5 0 11 7z"/><path fill="#d8f56a" d="M37 16c1.4 2.2 1.6 3.2.4 4.2-1.6-1.2-2.6-2.6-1.6-4.6.4.1.8.2 1.2.4z"/></svg>''',
        'carrot': '''<svg viewBox="0 0 80 80" aria-hidden="true"><path fill="#e07a32" d="M36 24c7 12 16 30 10 44-1.6 3.2-7 3.4-9 .2C27 50 28 34 36 24z"/><path fill="#f3c396" opacity=".55" d="M40 30c2.4 8 3.2 18 2.2 30-5.4-8-7.4-18-2.2-30z"/><path fill="#6f9a4e" d="M34 26C30 16 36 10 44 10c1.4 5.2-2.2 8.6-6.2 10.4 6.4-1.2 13.2-.4 15.4 4.2-6.6.4-11.2 2.2-15.6 5-1.6-4.6-5.4-6.6-3.6-3.6z"/><path fill="#d8f56a" d="M42 12c2 3.2 1.6 5.2-.4 6.4-1.6-2-2.8-4-1.2-6.8.6.1 1.1.2 1.6.4z"/></svg>''',
        'cabbage': '''<svg viewBox="0 0 80 80" aria-hidden="true"><ellipse cx="40" cy="46" rx="26" ry="20" fill="#4f7d48"/><ellipse cx="40" cy="46" rx="19" ry="15" fill="#8fbf62"/><ellipse cx="40" cy="46" rx="11" ry="8" fill="#e4efd4"/><path fill="#6f9a4e" d="M40 22c7 5 12 9 10 16-6-3.6-12-3.2-18 .4-1.4-6.4.6-11.4 8-16.4z"/><path fill="#d8f56a" d="M36 24c3 2 6 2.4 8 .6-3 .2-5.2-.4-8-.6z"/></svg>''',
        'pumpkin': '''<svg viewBox="0 0 80 80" aria-hidden="true"><ellipse cx="40" cy="48" rx="26" ry="18" fill="#e0943a"/><ellipse cx="27" cy="48" rx="10" ry="16" fill="#c97828"/><ellipse cx="53" cy="48" rx="10" ry="16" fill="#c97828"/><path fill="#f2c07a" opacity=".4" d="M34 34c2 8 2 18 0 26-3-8-3-18 0-26z"/><path fill="#6f9a4e" d="M36 18h8c1 6-1 10-4 12-3-2-5-6-4-12z"/><path fill="#d8f56a" d="M44 16c4 2 6 6 5 10-3-1-5-4-5-10z"/></svg>''',
        'herb': '''<svg viewBox="0 0 80 80" aria-hidden="true"><path d="M40 72c1-18 2-32 0-48" fill="none" stroke="#6f9a4e" stroke-width="2" stroke-linecap="round"/><ellipse cx="27" cy="40" rx="13" ry="7" transform="rotate(-32 27 40)" fill="#7ea84e"/><ellipse cx="53" cy="36" rx="13" ry="7" transform="rotate(30 53 36)" fill="#b6d96e"/><ellipse cx="29" cy="54" rx="12" ry="6" transform="rotate(-18 29 54)" fill="#5f8a46"/><ellipse cx="52" cy="52" rx="12" ry="6" transform="rotate(20 52 52)" fill="#9dcc6a"/><ellipse cx="40" cy="20" rx="6" ry="10" fill="#d8f56a"/></svg>''',
    }
    return ''.join(f'<span class="crop crop-{name}">{svg}</span>' for name, svg in drawings.items())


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


def date_label(lang, month_name, year):
    return f'{year}年{month_name}' if lang == 'ja' else f'{month_name} {year}'


def published_label(lang, c, ymd=PUBLISHED):
    return format_date(lang, c, *ymd)


def sources_aside(c, keys):
    seen = []
    for key in keys:
        key = key.strip()
        if key and key not in seen:
            seen.append(key)
    if not seen:
        return ''
    links = ' · '.join(f'<a href="{esc(SOURCES[key][1])}">{esc(SOURCES[key][0])}</a>' for key in seen)
    return f'<aside class="sources"><h2>{esc(c["sources"])}</h2><p>{links}</p></aside>'


def badge(c, tradition):
    word = {'wax': c['waxBadge'], 'wane': c['waneBadge'], 'mixed': c['mixedBadge']}[tradition]
    return f'<span class="badge {tradition}">{esc(word)}</span>'


def crop_link(lang, c, slug):
    crop = crop_map()[slug]
    return f'<a href="/{lang}/crops/{slug}/">{esc(crop["i18n"][lang]["name"])}</a>'


def month_links(lang, c, year):
    months = c['months'].split('|')
    links = ''.join(
        f'<a href="/{lang}/{year}/{month:02}/"><small>{month:02}</small>{esc(name)}</a>'
        for month, name in enumerate(months, 1)
    )
    return f'<nav class="months">{links}</nav>'


def promo(c, lang):
    return f'''<aside class="promo" aria-label="Moonplan">
<div><a class="brandish" href="{APP}"><img class="icon" src="/assets/moonplan/app-icon.webp" width="36" height="36" alt="">{esc(c["cta"])}</a>
<h2>{esc(c["cta"])}</h2><p>{esc(c["ctaBody"])}</p>
<p>{esc(c["moonplanBody"])} <a href="{MOONPLAN}{lang}/">{esc(c["moonplanLink"])}</a></p>
<div class="promo-links"><a href="{APP}"><img src="/assets/app-store-{lang}.svg" width="135" height="45" alt="{esc(c["appAlt"])}"></a>
<a class="qr" href="{APP}"><img src="/assets/moonplan/app-qr.svg" width="72" height="72" alt="{esc(c["appAlt"])}"></a></div></div>
<div class="promo-art" aria-hidden="true">{crop_garland()}<div class="moon-stage">{moon_photo(180, None, "moon-mask-promo")}</div></div></aside>'''


def contextual(c, lang):
    return f'<p class="note">{esc(c["moonplanBody"])} <a href="{MOONPLAN}{lang}/">{esc(c["moonplanLink"])}</a></p>'


def nav_html(c, path, items, cls):
    parts = []
    for route, key in items:
        on = path.startswith(('2026/', '2027/')) if route == '2027/' else path.startswith(route)
        current = ' aria-current="page"' if on else ''
        parts.append(f'<a href="/{{lang}}/{route}"{current}>{esc(c[key])}</a>')
    return f'<nav class="{cls}">' + ''.join(parts) + '</nav>'


def write_page(lang, c, path, title, desc, body, kind='WebPage', crumbs=None, article=None, extra_head=''):
    route = f'/{lang}/{path}'
    title_e, desc_e = esc(title), esc(desc)
    nav = nav_html(c, path, NAV, 'nav').replace('{lang}', lang)
    sub = nav_html(c, path, NAV, 'subnav').replace('{lang}', lang)
    foot_items = NAV + (('archive/', 'archive'), ('faq/', 'faq'), ('glossary/', 'glossary'))
    foot = nav_html(c, path, foot_items, 'footnav').replace('{lang}', lang)
    switches = ''.join(
        f'<a href="/{code}/{path}"{" aria-current=\"true\"" if code == lang else ""}>{esc(NAMES[code])}</a>'
        for code in LANGS
    )
    alts = ''.join(
        f'<link rel="alternate" hreflang="{tag(code)}" href="{ORIGIN}/{code}/{path}">'
        for code in LANGS
    )
    default = '/en/' + path if path else '/'
    crumb_bits = []
    crumb_data = [('/', c['brand'])]
    if crumbs:
        crumb_data.extend(crumbs)
        crumb_bits.append(f'<a href="/{lang}/">{esc(c["brand"])}</a>')
        for href, name in crumbs[:-1]:
            crumb_bits.append(f'<a href="{esc(href)}">{esc(name)}</a>')
        crumb_bits.append(f'<span>{esc(crumbs[-1][1])}</span>')
    crumb = '' if not crumb_bits else '<nav class="crumb" aria-label="Breadcrumb">' + ' / '.join(crumb_bits) + '</nav>'
    graph = schema_graph(lang, route, title, desc, [(f'/{lang}/', c['brand']), *[(href, name) for href, name in (crumbs or [])]], kind, article)
    payload = json.dumps(graph, ensure_ascii=False).replace('<', '\\u003c')
    fonts = f'<link rel="preload" href="{STATIC["latin"]}" as="font" type="font/woff2" crossorigin>'
    if lang == 'ru':
        fonts += f'<link rel="preload" href="{STATIC["cyr"]}" as="font" type="font/woff2" crossorigin>'
    if lang == 'ja' and STATIC.get('jp'):
        fonts += f'<link rel="preload" href="{STATIC["jp"]}" as="font" type="font/woff2" crossorigin>'
    theme = (
        '<script>try{var t=localStorage.getItem("theme");'
        'if(t!=="dark"&&t!=="light")t=matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";'
        'document.documentElement.setAttribute("data-theme",t);}catch(e){}</script>'
    )
    logo = f'<img src="/assets/mark.svg" width="34" height="34" alt="">{esc(c["brand"])}'
    html = f'''<!doctype html><html lang="{tag(lang)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">{theme}
<title>{title_e} · {esc(c["brand"])}</title><meta name="description" content="{desc_e}">
<link rel="canonical" href="{ORIGIN}{route}">{alts}<link rel="alternate" hreflang="x-default" href="{ORIGIN}{default}">
<meta property="og:title" content="{title_e}"><meta property="og:description" content="{desc_e}"><meta property="og:url" content="{ORIGIN}{route}">
<meta property="og:type" content="{'article' if kind == 'Article' else 'website'}"><meta property="og:image" content="{ORIGIN}/assets/night-garden.webp">
<meta property="og:locale" content="{OG_LOCALE[lang]}"><meta property="og:site_name" content="{esc(c["brand"])}">
<meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#eef2ec">
<meta name="apple-itunes-app" content="app-id=6830957447"><link rel="icon" href="/assets/mark.svg">{fonts}{extra_head}
<link rel="stylesheet" href="{STATIC["css"]}"><script type="application/ld+json">{payload}</script></head>
<body><a class="skip" href="#main">{esc(c["skip"])}</a>
<header><div class="bar"><a class="brand" href="/{lang}/">{logo}</a>{nav}
<div class="tools"><button type="button" class="theme" data-theme-toggle data-to-dark="{esc(c["themeToDark"])}" data-to-light="{esc(c["themeToLight"])}" aria-pressed="false"><svg class="moon" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M14.5 2.5a9 9 0 1 0 7 14 7 7 0 0 1-7-14Z"/></svg><svg class="sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4" fill="currentColor"/><path stroke="currentColor" stroke-width="2" d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M19.1 4.9l-1.8 1.8M6.7 17.3l-1.8 1.8"/></svg></button>
<details class="langs"><summary aria-label="{esc(c["language"])}">{esc(NAMES[lang])}</summary><div>{switches}</div></details></div></div>{sub}</header>
<main id="main" class="wrap">{crumb}{body}</main>
<footer><div class="foot"><div><a class="brand" href="/{lang}/">{logo}</a><p class="note">{esc(c["footerNote"])}</p><small>© Aurelia Labs LLC · <a href="mailto:admin@aurelialabs.io">admin@aurelialabs.io</a></small></div>{foot}</div></footer>
<script src="{STATIC["js"]}"></script></body></html>'''
    target = OUT / route.strip('/') / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding='utf-8')
    SITEMAP.append((route, CONTENT_DATE if not (article and article.get('datePublished') == '2026-11-18') else '2026-11-18'))


def schema_graph(lang, route, title, desc, crumbs, kind, article):
    org = ORIGIN + '/#organization'
    site = ORIGIN + '/#website'
    url = ORIGIN + route
    graph = [
        {
            '@type': 'Organization', '@id': org, 'name': 'Aurelia Labs LLC',
            'url': ORIGIN + '/', 'email': 'admin@aurelialabs.io',
            'logo': {'@type': 'ImageObject', 'url': ORIGIN + '/assets/mark.svg'},
            'sameAs': [MOONPLAN, APP],
        },
        {
            '@type': 'WebSite', '@id': site, 'name': 'Lunar Almanac', 'url': ORIGIN + '/',
            'publisher': {'@id': org}, 'inLanguage': [tag(code) for code in LANGS],
        },
    ]
    page = {
        '@type': kind, '@id': url + '#webpage', 'url': url, 'name': title,
        'description': desc, 'isPartOf': {'@id': site}, 'inLanguage': tag(lang),
        'publisher': {'@id': org},
    }
    if article:
        page.update(article)
    graph.append(page)
    if len(crumbs) > 1:
        graph.append({
            '@type': 'BreadcrumbList',
            'itemListElement': [
                {'@type': 'ListItem', 'position': index, 'name': name, 'item': ORIGIN + href}
                for index, (href, name) in enumerate(crumbs, 1)
            ],
        })
    return {'@context': 'https://schema.org', '@graph': graph}


def hero(lang, c):
    now = datetime.now(timezone.utc)
    angle = angle_at(now)
    names = c['phaseEight'].split('|')
    phase = names[phase_index(angle)]
    waxing = angle < 180
    cycle = c['growth'].split('|')[0 if waxing else 1]
    nxt = next((item for item in EVENTS if item[0] > now), None)
    nxt_label = ''
    if nxt:
        nxt_label = f'{c["nextPhase"]} · {names[nxt[1] * 2]} · {nxt[0]:%Y-%m-%d %H:%M} UTC'
    events = json.dumps([[int(moment.timestamp() * 1000), quarter] for moment, quarter in EVENTS])
    this_year = now.year if now.year in YEARS else 2027
    this_month = f'/{lang}/{this_year}/{now.month:02}/' if now.year in YEARS else f'/{lang}/2027/'
    return f'''<section class="hero"><div>
<p class="kicker">{esc(c["edition"])} · 2026–2027</p>
<h1>{esc(c["title"])}</h1>
<p class="lede">{esc(c["intro"])}</p>
<div class="actions"><a class="btn" href="/{lang}/2027/">{esc(c["open"])}</a>
<a class="btn ghost" data-this-month href="{this_month}">{esc(c["thisMonth"])}</a></div></div>
<div class="hero-moon" data-moon data-phases="{esc(c["phaseEight"])}" data-wax="{esc(c["growth"].split("|")[0])}" data-wane="{esc(c["growth"].split("|")[1])}" data-next="{esc(c["nextPhase"])}" data-local="{esc(c["localTime"])}">
<div class="moon-stage" data-moon-stage>{moon_photo(angle, phase, "moon-mask-hero", eager=True)}</div>
<p class="kicker">{esc(c["moonNow"])}</p>
<p class="moon-phase" data-moon-phase>{esc(phase)}</p>
<p class="moon-illum" data-moon-illum>{illum_pct(angle)}%</p>
<p><span class="pill {"is-wax" if waxing else "is-wane"}" data-moon-pill><span data-moon-cycle>{esc(cycle)}</span></span></p>
<p class="moon-next" data-moon-next>{esc(nxt_label)}</p>
<p class="moon-note">{esc(c["northView"])} {esc(c["approx"])}</p>
</div></section><script type="application/json" id="phase-events">{events}</script>'''


def home(lang, c):
    phases = c['phases'].split('|')
    stories = c['phaseStory'].split('|')
    cards = ''.join(
        f'<article class="phase-card">{moon_svg(index * 90, phases[index])}<h3>{esc(phases[index])}</h3><p>{esc(stories[index])}</p></article>'
        for index in range(4)
    )
    featured = ('tomato', 'garlic', 'lettuce', 'basil', 'strawberry', 'apple')
    cards_html = ''.join(crop_card(lang, c, crop_map()[slug]) for slug in featured)
    body = hero(lang, c) + f'''
<section class="section"><p class="kicker">01</p><h2>{esc(c["phaseTitle"])}</h2><p class="lede">{esc(c["phaseNote"])}</p>
<div class="phase-grid">{cards}</div></section>
<section class="section split"><article class="panel"><p class="kicker">02</p><h2>{esc(c["homeTradTitle"])}</h2><p>{esc(c["homeTradBody"])}</p><p><a href="/{lang}/traditions/">{esc(c["trad"])}</a></p></article>
<article class="panel"><p class="kicker">03</p><h2>{esc(c["homeScienceTitle"])}</h2><p>{esc(c["homeScienceBody"])}</p><p><a href="/{lang}/traditions/">{esc(c["read"])}</a></p></article></section>
<section class="section"><p class="kicker">04</p><h2>{esc(c["crops"])}</h2><p class="lede">{esc(c["cropIntro"])}</p>
<div class="card-grid">{cards_html}</div><p><a class="btn" href="/{lang}/crops/">{esc(c["browse"])}</a></p></section>
<section class="section"><p class="kicker">05</p><h2>{esc(c["guides"])}</h2><p>{esc(c["guidesIntro"])}</p><p><a href="/{lang}/guides/">{esc(c["guides"])}</a></p></section>
<section class="section split"><article><p class="kicker">{esc(c["news"])}</p><h2>{esc(c["story"])}</h2><p>{esc(c["newsBody"].split("|")[0])}</p><p><a href="/{lang}/news/2027-edition/">{esc(c["read"])}</a></p></article>
<article><p class="kicker">2026 / 2027</p><h2>{esc(c["archive"])}</h2><p>{esc(c["archiveNote"])}</p><p><a href="/{lang}/archive/">{esc(c["archive"])}</a></p></article></section>
{promo(c, lang)}'''
    write_page(lang, c, '', c['title'], c['intro'], body, extra_head=moon_preload())


def crop_card(lang, c, crop):
    slug, cat, tradition = crop['head'][0], crop['head'][1], crop['head'][2]
    text = crop['i18n'][lang]
    return (
        f'<a class="card" href="/{lang}/crops/{slug}/">{badge(c, tradition)}'
        f'<span class="kicker">{esc(cat_label(c, cat))}</span>'
        f'<span class="name">{esc(text["name"])}</span><p class="sum">{esc(text["summary"])}</p></a>'
    )


def crops_page(lang, c):
    groups = []
    for cat in CATS:
        members = [crop for crop in CROPS if crop['head'][1] == cat]
        cards = ''.join(crop_card(lang, c, crop) for crop in members)
        groups.append(f'<section class="crop-groups" id="{cat}"><h2>{esc(cat_label(c, cat))}</h2><div class="crop-row">{cards}</div></section>')
    body = f'<header class="lead"><p class="kicker">{esc(c["edition"])}</p><h1>{esc(c["crops"])}</h1><p class="lede">{esc(c["cropIntro"])}</p></header>' + ''.join(groups) + contextual(c, lang)
    write_page(lang, c, 'crops/', c['crops'], c['cropIntro'], body, 'CollectionPage', [(f'/{lang}/crops/', c['crops'])])


def crop_page(lang, c, crop):
    slug, cat, tradition, source_keys = crop['head'][0], crop['head'][1], crop['head'][2], crop['head'][3]
    related = crop['head'][4] if len(crop['head']) > 4 else ''
    text = crop['i18n'][lang]
    sections = ''.join(
        f'<section><h2>{esc(label)}</h2>{body}</section>'
        for label, body in (
            (c['sowLabel'], f'<p>{esc(text["sow"])}</p>'),
            (c['transplantLabel'], f'<p>{esc(text["transplant"])}</p>'),
            (c['harvestLabel'], f'<p>{esc(text["harvest"])}</p>'),
            (c['tipsLabel'], bullets(text['tips'])),
            (c['regionLabel'], f'<p>{esc(text["region"])}</p>'),
            (c['loreLabel'], f'<p>{esc(text["lore"])}</p>'),
        )
    )
    guide_links = ' · '.join(
        f'<a href="/{lang}/guides/{item.strip()}/">{esc(next(g["i18n"][lang]["title"] for g in GUIDES if g["head"][0] == item.strip()))}</a>'
        for item in related.split(',') if item.strip()
    )
    related_html = f'<p class="note">{esc(c["related"])}: {guide_links}</p>' if guide_links else ''
    body = (
        f'<header class="lead"><p class="kicker">{esc(cat_label(c, cat))}</p><h1>{esc(text["title"])}</h1>'
        f'<p class="lede">{esc(text["summary"])}</p>{badge(c, tradition)}'
        f'<p class="note">{esc(c["climate"])}</p></header><div class="advice">{sections}</div>'
        f'<section class="section"><h2>{esc(c["calendar"])} · 2027</h2><p>{esc(c["yearIntro"])}</p>{month_links(lang, c, 2027)}</section>'
        f'{related_html}{sources_aside(c, source_keys.split(",") + ["study"])}{contextual(c, lang)}'
    )
    crumbs = [(f'/{lang}/crops/', c['crops']), (f'/{lang}/crops/{slug}/', text['name'])]
    write_page(lang, c, f'crops/{slug}/', text['title'], text['summary'], body, 'WebPage', crumbs)


def guides_page(lang, c):
    cards = ''.join(
        f'<a class="guide-card" href="/{lang}/guides/{guide["head"][0]}/"><h2>{esc(guide["i18n"][lang]["title"])}</h2><p>{esc(guide["i18n"][lang]["desc"])}</p></a>'
        for guide in GUIDES
    )
    body = f'<header class="lead"><p class="kicker">{esc(c["edition"])}</p><h1>{esc(c["guides"])}</h1><p class="lede">{esc(c["guidesIntro"])}</p></header><div class="card-grid">{cards}</div>{contextual(c, lang)}'
    write_page(lang, c, 'guides/', c['guides'], c['guidesIntro'], body, 'CollectionPage', [(f'/{lang}/guides/', c['guides'])])


def guide_page(lang, c, guide):
    text = guide['i18n'][lang]
    sections = ''.join(
        f'<section><h2>{esc(text[f"s{n}h"])}</h2>{paras(text[f"s{n}"])}</section>'
        for n in range(1, 5)
    )
    related = guide['head'][2] if len(guide['head']) > 2 else ''
    links = ' · '.join(crop_link(lang, c, slug.strip()) for slug in related.split(',') if slug.strip())
    related_html = f'<p>{esc(c["crops"])}: {links}</p>' if links else ''
    when = published_label(lang, c, (2026, 11, 29))
    body = (
        f'<article class="prose"><header class="lead"><p class="kicker">{esc(c["guides"])}</p><h1>{esc(text["title"])}</h1>'
        f'<p><time datetime="{CONTENT_DATE}">{esc(when)}</time></p><p class="lede">{esc(text["desc"])}</p></header>'
        f'{sections}{related_html}</article>{sources_aside(c, guide["head"][1].split(","))}{contextual(c, lang)}'
    )
    article = {
        'headline': text['title'], 'datePublished': CONTENT_DATE, 'dateModified': CONTENT_DATE,
        'author': {'@id': ORIGIN + '/#organization'},
        'image': ORIGIN + '/assets/night-garden.webp',
    }
    crumbs = [(f'/{lang}/guides/', c['guides']), (f'/{lang}/guides/{guide["head"][0]}/', text['title'])]
    write_page(lang, c, f'guides/{guide["head"][0]}/', text['title'], text['desc'], body, 'Article', crumbs, article)


def faq_page(lang, c):
    blocks = ''.join(
        f'<article><h2>{esc(item["i18n"][lang]["q"])}</h2>{paras(item["i18n"][lang]["a"])}</article>'
        for item in FAQS
    )
    body = f'<header class="lead"><p class="kicker">{esc(c["edition"])}</p><h1>{esc(c["faq"])}</h1><p class="lede">{esc(c["faqIntro"])}</p></header><div class="faq">{blocks}</div>{contextual(c, lang)}'
    write_page(lang, c, 'faq/', c['faq'], c['faqIntro'], body, 'WebPage', [(f'/{lang}/faq/', c['faq'])])


def glossary_page(lang, c):
    rows = ''.join(
        f'<div><dt>{esc(item["i18n"][lang]["term"])}</dt><dd>{esc(item["i18n"][lang]["def"])}</dd></div>'
        for item in GLOSSARY
    )
    body = f'<header class="lead"><p class="kicker">{esc(c["edition"])}</p><h1>{esc(c["glossary"])}</h1><p class="lede">{esc(c["glossaryIntro"])}</p></header><dl class="dl">{rows}</dl>'
    write_page(lang, c, 'glossary/', c['glossary'], c['glossaryIntro'], body, 'WebPage', [(f'/{lang}/glossary/', c['glossary'])])


def traditions_page(lang, c):
    extra = ''.join(
        f'<section><h2>{esc(item["i18n"][lang]["h"])}</h2>{paras(item["i18n"][lang]["p"])}</section>'
        for item in TRADITIONS
    )
    table = f'''<table><caption>{esc(c["trad"])}</caption><thead><tr><th scope="col">{esc(c["partHead"])}</th><th scope="col">{esc(c["phaseHead"])}</th></tr></thead>
<tbody><tr><th scope="row">{esc(c["aboveRow"])}</th><td>{esc(c["abovePhase"])}</td></tr>
<tr><th scope="row">{esc(c["belowRow"])}</th><td>{esc(c["belowPhase"])}</td></tr>
<tr><th scope="row">{esc(c["pauseRow"])}</th><td>{esc(c["pausePhase"])}</td></tr></tbody></table>'''
    phases = c['phases'].split('|')
    stories = c['phaseStory'].split('|')
    cards = ''.join(
        f'<article class="phase-card">{moon_svg(index * 90, phases[index])}<h3>{esc(phases[index])}</h3><p>{esc(stories[index])}</p></article>'
        for index in range(4)
    )
    body = (
        f'<header class="lead"><p class="kicker">{esc(c["edition"])}</p><h1>{esc(c["trad"])}</h1></header>'
        f'<div class="prose">{paras(c["tradBody"].replace("|", "||"))}</div>'
        f'<div class="table-wrap">{table}</div><div class="prose">{extra}</div>'
        f'<div class="phase-grid">{cards}</div>{sources_aside(c, ("lore", "roots", "roman", "flowers", "study", "illinois", "wsu", "astro"))}{promo(c, lang)}'
    )
    write_page(lang, c, 'traditions/', c['trad'], c['tradBody'].split('|')[0], body, 'WebPage', [(f'/{lang}/traditions/', c['trad'])])


def news_pages(lang, c):
    note = c['newsBody'].split('|')
    when = published_label(lang, c)
    card = (
        f'<a class="story" href="/{lang}/news/2027-edition/"><time datetime="2026-11-18">{esc(when)}</time>'
        f'<h2>{esc(c["story"])}</h2><p>{esc(note[0])}</p><p>{esc(note[1])}</p></a>'
    )
    body = f'<header class="lead"><p class="kicker">{esc(c["edition"])}</p><h1>{esc(c["news"])}</h1><p class="lede">{esc(c["newsPolicy"])}</p></header><div class="stories">{card}</div>'
    write_page(lang, c, 'news/', c['news'], note[0], body, 'CollectionPage', [(f'/{lang}/news/', c['news'])])
    article_body = (
        f'<article class="prose"><header class="lead"><p class="kicker">{esc(c["news"])}</p><h1>{esc(c["story"])}</h1>'
        f'<p><time datetime="2026-11-18">{esc(when)}</time></p></header>{paras(c["newsBody"].replace("|", "||"))}'
        f'<p><a class="btn" href="/{lang}/2027/">{esc(c["open"])}</a></p></article>'
    )
    article = {
        'headline': c['story'], 'datePublished': '2026-11-18', 'dateModified': '2026-11-18',
        'author': {'@type': 'Organization', 'name': 'Aurelia Labs LLC', '@id': ORIGIN + '/#organization'},
        'image': ORIGIN + '/assets/night-garden.webp',
    }
    write_page(
        lang, c, 'news/2027-edition/', c['story'], note[0], article_body, 'Article',
        [(f'/{lang}/news/', c['news']), (f'/{lang}/news/2027-edition/', c['story'])], article,
    )


def archive_page(lang, c):
    blocks = ''.join(f'<h2><a href="/{lang}/{year}/">{year}</a></h2>{month_links(lang, c, year)}' for year in reversed(YEARS))
    body = f'<header class="lead"><p class="kicker">{esc(c["edition"])}</p><h1>{esc(c["archive"])}</h1><p class="lede">{esc(c["archiveNote"])}</p><p>{esc(c["newsPolicy"])}</p></header>{blocks}'
    write_page(lang, c, 'archive/', c['archive'], c['archiveNote'], body, 'CollectionPage', [(f'/{lang}/archive/', c['archive'])])


def year_page(lang, c, year):
    title = f'{c["calendar"]} · {year}'
    body = (
        f'<header class="lead"><p class="kicker">{esc(c["edition"])}</p><h1>{esc(title)}</h1><p class="lede">{esc(c["yearIntro"])}</p></header>'
        f'{month_links(lang, c, year)}<p><a href="/{lang}/crops/">{esc(c["crops"])}</a> · <a href="/{lang}/archive/">{esc(c["archive"])}</a></p>'
    )
    write_page(lang, c, f'{year}/', title, c['yearIntro'], body, 'CollectionPage', [(f'/{lang}/{year}/', str(year))])


def day_facts(c, year, month, day):
    noon = datetime(year, month, day, 12, tzinfo=timezone.utc)
    angle = angle_at(noon)
    pause = any(moment.date() == noon.date() and quarter in (0, 2) for moment, quarter in EVENTS)
    waxing = angle < 180
    if pause:
        trad, avoid, tag, klass = c['tradPause'], c['avoidPause'], c['pause'], 'pause ' + ('wax' if waxing else 'wane')
    elif waxing:
        trad, avoid, tag, klass = c['tradSow'], c['avoidWax'], c['waxShort'], 'wax'
    else:
        trad, avoid, tag, klass = c['tradRoot'], c['avoidWane'], c['waneShort'], 'wane'
    return {
        'angle': angle, 'pct': illum_pct(angle), 'name': c['phaseEight'].split('|')[phase_index(angle)],
        'cycle': c['growth'].split('|')[0 if waxing else 1], 'trad': trad, 'avoid': avoid,
        'tag': tag, 'class': klass, 'waxing': waxing, 'pause': pause,
    }


def month_page(lang, c, year, month):
    name = date_label(lang, c['months'].split('|')[month - 1], year)
    title = f'{c["calendar"]} · {name}'
    first, days = calendar.monthrange(year, month)
    weekdays = ''.join(f'<strong>{esc(day)}</strong>' for day in c['days'].split('|'))
    cells = '<span class="day gap" aria-hidden="true"></span>' * first
    rows = []
    counts = [0, 0]
    for day in range(1, days + 1):
        info = day_facts(c, year, month, day)
        counts[0 if info['waxing'] else 1] += 1
        label = f'{format_date(lang, c, year, month, day, False)} · {info["name"]} · {info["pct"]}% · {info["tag"]}. {info["trad"]}'
        cells += (
            f'<div class="day {info["class"]}" data-day="{day}" aria-label="{esc(label)}">'
            f'<span class="day-n">{day}</span><span class="day-row">{moon_svg(info["angle"])}'
            f'<span class="day-pct">{info["pct"]}%</span></span><span class="day-tag">{esc(info["tag"])}</span></div>'
        )
        rows.append(
            '<tr>'
            f'<th scope="row"><time datetime="{year}-{month:02}-{day:02}">{esc(format_date(lang, c, year, month, day, False))}</time></th>'
            f'<td>{esc(info["name"])}</td><td>{info["pct"]}%</td><td>{esc(info["cycle"])}</td>'
            f'<td>{esc(info["trad"])}</td><td>{esc(info["avoid"])}</td></tr>'
        )
    labels = c['phases'].split('|')
    transitions = [
        (moment, quarter) for moment, quarter in EVENTS
        if (moment.year, moment.month) == (year, month)
    ]
    trans_rows = ''.join(
        f'<tr><td><time datetime="{moment.date().isoformat()}">{esc(format_date(lang, c, moment.year, moment.month, moment.day, False))}</time></td>'
        f'<td>{esc(labels[quarter])}</td><td>{moment:%H:%M}</td></tr>'
        for moment, quarter in transitions
    )
    heads = ''.join(f'<th scope="col">{esc(label)}</th>' for label in c['table'].split('|'))
    growth = c['growth'].split('|')
    meters = ''.join(
        f'<div class="meter"><span>{esc(label)}</span><meter class="{kind}" min="0" max="{days}" value="{count}">{count}/{days}</meter><b>{count}</b></div>'
        for label, count, kind in ((growth[0], counts[0], 'wax-m'), (growth[1], counts[1], 'wane-m'))
    )
    record = MONTHS[month]['i18n'][lang]
    tasks = (
        f'<div class="task-grid"><article class="task-card"><h3>{esc(c["north"])}</h3>{bullets(record["north"])}</article>'
        f'<article class="task-card"><h3>{esc(c["south"])}</h3>{bullets(record["south"])}</article></div>'
    )
    timely = (
        f'<h3>{esc(c["north"])}</h3><p>' + ' · '.join(crop_link(lang, c, slug.strip()) for slug in record['northCrops'].split(',') if slug.strip()) + '</p>'
        f'<h3>{esc(c["south"])}</h3><p>' + ' · '.join(crop_link(lang, c, slug.strip()) for slug in record['southCrops'].split(',') if slug.strip()) + '</p>'
    )
    links = [f'<a href="/{lang}/{year}/">{year}</a>']
    for index in (year * 12 + month - 2, year * 12 + month):
        other_year, other_month = divmod(index, 12)
        if other_year in YEARS:
            links.append(f'<a href="/{lang}/{other_year}/{other_month + 1:02}/">{esc(date_label(lang, c["months"].split("|")[other_month], other_year))}</a>')
    daily_heads = ''.join(
        f'<th scope="col">{esc(label)}</th>'
        for label in (c['table'].split('|')[0], c['table'].split('|')[1], c['illum'], c['cycle'], c['traditionCol'], c['avoidCol'])
    )
    legend = (
        f'<ul class="legend"><li><i class="swatch wax"></i>{esc(c["legendWax"])}</li>'
        f'<li><i class="swatch wane"></i>{esc(c["legendWane"])}</li>'
        f'<li><i class="swatch pause"></i>{esc(c["legendPause"])}</li></ul>'
    )
    grid = f'<div class="cal" data-year="{year}" data-month="{month}" data-today="{esc(c["today"])}">{weekdays}{cells}</div>'
    body = (
        f'<header class="lead"><p class="kicker">{esc(c["calendar"])}</p><h1>{esc(name)}</h1><p class="lede">{esc(c["monthIntro"])}</p>'
        f'<p class="note">{esc(c["weekStart"])} {esc(c["built"])}</p></header>'
        f'<nav class="localnav">{" · ".join(links)}</nav>'
        f'<div class="spread"><section class="cal-card"><h2>{esc(c["howTo"])}</h2>{legend}{grid}</section>'
        f'<section><h2>{esc(c["quarters"])}</h2><div class="table-wrap"><table><caption>{esc(name)}</caption><thead><tr>{heads}</tr></thead><tbody>{trans_rows}</tbody></table></div>'
        f'<h3>{esc(c["chart"])}</h3><p class="note">{esc(c["chartNote"])}</p>{meters}</section></div>'
        f'<section class="section"><h2>{esc(c["dailyTitle"])}</h2><p class="note">{esc(c["approx"])}</p>'
        f'<div class="table-wrap"><table><thead><tr>{daily_heads}</tr></thead><tbody>{"".join(rows)}</tbody></table></div></section>'
        f'<section class="section"><h2>{esc(c["tasksTitle"])}</h2><p>{esc(c["tasksNote"])}</p>{tasks}</section>'
        f'<section class="section"><h2>{esc(c["timely"])}</h2>{timely}</section>'
        f'{sources_aside(c, ("astro", "lore", "study"))}{contextual(c, lang)}'
    )
    desc = f'{name}. {c["monthIntro"]}'
    write_page(lang, c, f'{year}/{month:02}/', title, desc, body, 'WebPage', [
        (f'/{lang}/{year}/', str(year)),
        (f'/{lang}/{year}/{month:02}/', name),
    ])


def edition(lang, c):
    if len(c['phaseEight'].split('|')) != 8 or len(c['cats'].split('|')) != 6 or len(c['phases'].split('|')) != 4:
        raise SystemExit(f'{lang}: phase or category lists have the wrong length')
    home(lang, c)
    crops_page(lang, c)
    for crop in CROPS:
        crop_page(lang, c, crop)
    guides_page(lang, c)
    for guide in GUIDES:
        guide_page(lang, c, guide)
    faq_page(lang, c)
    glossary_page(lang, c)
    traditions_page(lang, c)
    news_pages(lang, c)
    archive_page(lang, c)
    for year in YEARS:
        year_page(lang, c, year)
        for month in range(1, 13):
            month_page(lang, c, year, month)


def selector():
    alts = ''.join(f'<link rel="alternate" hreflang="{tag(code)}" href="{ORIGIN}/{code}/">' for code in LANGS)
    links = ''.join(f'<a href="/{code}/"><small>{esc(tag(code))}</small>{esc(name)}</a>' for code, name in NAMES.items())
    graph = schema_graph('en', '/', 'Lunar Almanac', 'A lunar planting calendar in eight languages.', [('/', 'Lunar Almanac')], 'WebPage', None)
    payload = json.dumps(graph, ensure_ascii=False).replace('<', '\\u003c')
    theme = (
        '<script>try{var t=localStorage.getItem("theme");'
        'if(t!=="dark"&&t!=="light")t=matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";'
        'document.documentElement.setAttribute("data-theme",t);}catch(e){}</script>'
    )
    html = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">{theme}
<title>Lunar Almanac · eight languages</title>
<meta name="description" content="A lunar planting calendar in eight languages: sowing dates, crop guides and monthly moon-phase tables for 2026 and 2027.">
<link rel="canonical" href="{ORIGIN}/">{alts}<link rel="alternate" hreflang="x-default" href="{ORIGIN}/">
<meta property="og:title" content="Lunar Almanac"><meta property="og:description" content="Sowing calendars and crop guides in eight languages.">
<meta property="og:url" content="{ORIGIN}/"><meta property="og:type" content="website"><meta property="og:image" content="{ORIGIN}/assets/night-garden.webp">
<meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#eef2ec">
<link rel="icon" href="/assets/mark.svg"><link rel="preload" href="{STATIC["latin"]}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{STATIC["css"]}"><script type="application/ld+json">{payload}</script></head>
<body><main class="wrap selector"><img src="/assets/mark.svg" width="64" height="64" alt=""><p class="kicker">2026–2027</p>
<h1>Lunar Almanac</h1><p class="lede">A lunar planting calendar in eight languages. Choose one to open the sowing tables and crop guides.</p>
<nav class="months">{links}</nav></main><script src="{STATIC["js"]}"></script></body></html>'''
    (OUT / 'index.html').write_text(html, encoding='utf-8')
    SITEMAP.append(('/', CONTENT_DATE))


def publish(src, rel):
    data = src.read_bytes()
    digest = hashlib.sha256(data).hexdigest()[:10]
    path = Path(rel)
    name = f'{path.stem}.{digest}{path.suffix}'
    dest = OUT / 'assets' / path.parent / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    return '/' + (Path('assets') / path.parent / name).as_posix()


def font_faces():
    jp = ''
    if STATIC.get('jp'):
        jp = (
            '@font-face{font-family:"Noto Sans JP";'
            + f'src:url("{STATIC["jp"]}") format("woff2");font-weight:400 700;font-display:swap;'
            + '}'
        )
    return (
        '@font-face{font-family:Manrope;font-style:normal;font-weight:200 800;font-display:swap;'
        f'src:url("{STATIC["cyr"]}") format("woff2");'
        'unicode-range:U+0301,U+0400-045F,U+0490-0491,U+2116}'
        '@font-face{font-family:Manrope;font-style:normal;font-weight:200 800;font-display:swap;'
        f'src:url("{STATIC["latin"]}") format("woff2");'
        'unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2190-2193,U+2212,U+2215,U+25CF}'
        + jp
    )


def prepare_output():
    if OUT.exists():
        shutil.rmtree(OUT)
    ignore = shutil.ignore_patterns(
        'site.css', 'site.js', '*.ttf', 'moon_4k.webp', 'moon_2k.webp', 'normal_1k.webp',
        'banner.js', 'banner.css', 'moonphase.js', 'stars.svg', '*.woff2',
    )
    shutil.copytree(ROOT / 'assets', OUT / 'assets', ignore=ignore)
    STATIC['latin'] = publish(ROOT / 'assets/fonts/manrope-latin.woff2', 'fonts/manrope-latin.woff2')
    STATIC['cyr'] = publish(ROOT / 'assets/fonts/manrope-cyrillic.woff2', 'fonts/manrope-cyrillic.woff2')
    jp = ROOT / 'assets/fonts/noto-jp.woff2'
    STATIC['jp'] = publish(jp, 'fonts/noto-jp.woff2') if jp.exists() else ''
    css = font_faces() + '\n' + (ROOT / 'assets/site.css').read_text(encoding='utf-8')
    digest = hashlib.sha256(css.encode()).hexdigest()[:10]
    (OUT / 'assets' / f'site.{digest}.css').write_text(css, encoding='utf-8')
    STATIC['css'] = f'/assets/site.{digest}.css'
    STATIC['js'] = publish(ROOT / 'assets/site.js', 'site.js')


def write_sitemap():
    ns = 'http://www.sitemaps.org/schemas/sitemap/0.9'
    ET.register_namespace('', ns)
    urlset = ET.Element(f'{{{ns}}}urlset')
    for route, lastmod in SITEMAP:
        url = ET.SubElement(urlset, f'{{{ns}}}url')
        ET.SubElement(url, f'{{{ns}}}loc').text = ORIGIN + route
        ET.SubElement(url, f'{{{ns}}}lastmod').text = lastmod
    ET.ElementTree(urlset).write(OUT / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
    (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {ORIGIN}/sitemap.xml\n', encoding='utf-8')


def build():
    load_content()
    prepare_output()
    for lang in LANGS:
        edition(lang, read(lang))
    selector()
    write_sitemap()
    print(len(SITEMAP), 'pages')


if __name__ == '__main__':
    build()
