"""Check built HTML: status via files, internal links, hreflang, one h1, JSON-LD."""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
HREF = re.compile(r'href="([^"]+)"')
CANON = re.compile(r'rel="canonical" href="([^"]+)"')
HREFLANG = re.compile(r'rel="alternate" hreflang="([^"]+)" href="([^"]+)"')
H1 = re.compile(r'<h1[\s>]')
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
SITEMAP_NS = 'http://www.sitemaps.org/schemas/sitemap/0.9'
XHTML_NS = 'http://www.w3.org/1999/xhtml'
LOCALES = ('en', 'de', 'es', 'fr', 'it', 'pt-br', 'ru', 'ja')


def route_of(path: Path) -> str:
    rel = path.relative_to(DIST).as_posix()
    if rel == 'index.html':
        return '/'
    if rel.endswith('/index.html'):
        return '/' + rel[: -len('index.html')]
    return '/' + rel


def file_for(route: str) -> Path:
    if route == '/':
        return DIST / 'index.html'
    return DIST / route.strip('/') / 'index.html'


def check_indexnow_key(errors):
    keys = [path for path in DIST.iterdir() if path.is_file() and re.fullmatch(r'[0-9a-f]{32}\.txt', path.name)]
    if len(keys) != 1:
        errors.append(f'expected one IndexNow key file in dist, found {len(keys)}')
        return
    raw = keys[0].read_bytes()
    key = keys[0].stem.encode('ascii')
    if raw not in (key, key + b'\n'):
        errors.append(f'{keys[0].name} must contain only the key')
        return
    print(f'indexnow key file /{keys[0].name}')


def check_sitemap(by_route, errors):
    path = DIST / 'sitemap.xml'
    if not path.exists():
        errors.append('missing sitemap.xml')
        return
    root = ET.parse(path).getroot()
    seen = []
    locales = set()
    for url in root.findall(f'{{{SITEMAP_NS}}}url'):
        loc = url.find(f'{{{SITEMAP_NS}}}loc')
        route = urlparse((loc.text or '').strip()).path or '/'
        links = [
            (link.get('hreflang'), link.get('href'))
            for link in url.findall(f'{{{XHTML_NS}}}link')
            if link.get('rel') == 'alternate'
        ]
        seen.append(route)
        parts = [part for part in route.split('/') if part]
        if parts:
            locales.add(parts[0])
        html = by_route.get(route)
        if html is None:
            errors.append(f'sitemap loc {route} has no page')
            continue
        expected = HREFLANG.findall(html)
        if links != expected:
            errors.append(f'{route} sitemap hreflang does not match the HTML page')
    missing_locales = [code for code in LOCALES if code not in locales]
    if missing_locales:
        errors.append(f'sitemap missing locales {", ".join(missing_locales)}')
    if len(seen) != len(set(seen)) or set(seen) != set(by_route):
        errors.append(f'sitemap has {len(seen)} urls for {len(by_route)} pages')


def main():
    pages = sorted(DIST.rglob('index.html'))
    errors = []
    by_route = {}
    for path in pages:
        text = path.read_text(encoding='utf-8')
        route = route_of(path)
        by_route[route] = text
        if len(H1.findall(text)) != 1:
            errors.append(f'{route} h1 count {len(H1.findall(text))}')
        if not CANON.search(text):
            errors.append(f'{route} missing canonical')
        if '<html lang=' not in text:
            errors.append(f'{route} missing lang')
        for block in LD.findall(text):
            try:
                json.loads(block)
            except json.JSONDecodeError as exc:
                errors.append(f'{route} jsonld {exc}')
        for href in HREF.findall(text):
            if href.startswith(('http://', 'https://', 'mailto:', '#')):
                continue
            target = href.split('#', 1)[0].split('?', 1)[0]
            if not target.startswith('/'):
                errors.append(f'{route} relative link {href}')
                continue
            if target.startswith('/assets/'):
                asset = DIST / target.lstrip('/')
                if not asset.exists():
                    errors.append(f'{route} missing asset {target}')
                continue
            if not target.endswith('/'):
                errors.append(f'{route} link without slash {target}')
            elif not file_for(target).exists():
                errors.append(f'{route} broken {target}')
    # hreflang reciprocity on a sample of content routes
    langs = ('en', 'de', 'es', 'fr', 'it', 'pt-BR', 'ru', 'ja')
    for route, text in by_route.items():
        alts = dict(HREFLANG.findall(text))
        if route == '/':
            continue
        parts = route.strip('/').split('/')
        lang = parts[0]
        tail = '/'.join(parts[1:])
        tail = f'{tail}/' if tail else ''
        present = []
        for code in langs:
            folder = 'pt-br' if code == 'pt-BR' else code
            expect = f'/{folder}/{tail}'
            if expect in by_route:
                present.append((code, expect))
        for code, expect in present:
            href = alts.get(code)
            if href is None or not href.endswith(expect):
                errors.append(f'{route} hreflang {code} -> {href} expected *{expect}')
                break
            other = by_route.get(expect)
            back = dict(HREFLANG.findall(other))
            tag = 'pt-BR' if lang == 'pt-br' else lang
            if not back.get(tag, '').endswith(route):
                errors.append(f'{route} not reciprocated from {expect}')
                break
        for code, href in alts.items():
            if code in ('x-default',):
                continue
            folder = 'pt-br' if code == 'pt-BR' else code
            expect = f'/{folder}/{tail}'
            if expect not in by_route:
                errors.append(f'{route} hreflang points at missing {expect}')
                break
    html_pages = sorted(DIST.rglob('*.html'))
    missing_banner = []
    for path in html_pages:
        text = path.read_text(encoding='utf-8')
        route = route_of(path) if path.name == 'index.html' else '/' + path.relative_to(DIST).as_posix()
        if route == '/404.html':
            lang = 'en'
        elif route == '/':
            lang = 'en'
        else:
            lang = route.strip('/').split('/')[0]
        store = {'en': 'us', 'de': 'de', 'es': 'es', 'fr': 'fr', 'it': 'it', 'pt-br': 'br', 'ru': 'ru', 'ja': 'jp'}[lang]
        ok = (
            text.count('class="promo"') == 1
            and f'https://apps.apple.com/{store}/app/id6830957447' in text
            and f'/assets/app-store-{lang}.svg' in text
            and 'nasa-lro-nearside-v1-' in text
        )
        if not ok:
            missing_banner.append(route)
            errors.append(f'{route} missing Moonplan banner')
    check_indexnow_key(errors)
    check_sitemap(by_route, errors)
    print(f'{len(html_pages)} pages, {len(html_pages) - len(missing_banner)} with Moonplan banner')
    print(f'{len(pages)} pages, {len(errors)} errors')
    for line in errors[:40]:
        print(line)
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
