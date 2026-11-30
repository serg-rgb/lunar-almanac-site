"""Submit changed Lunar Almanac URLs to IndexNow.

A URL is changed when its sitemap lastmod differs from the previous deploy, or
when the previous sitemap did not list it. --all submits every sitemap URL.
"""
import argparse
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITEMAP_NS = 'http://www.sitemaps.org/schemas/sitemap/0.9'
ENDPOINT = 'https://api.indexnow.org/indexnow'
MAX_BATCH = 10000
KEY_NAME = re.compile(r'[0-9a-f]{32}\.txt')


def key_file(root=ROOT):
    found = [path for path in Path(root).iterdir() if path.is_file() and KEY_NAME.fullmatch(path.name)]
    if len(found) != 1:
        names = ', '.join(path.name for path in found) or 'none'
        raise SystemExit(f'expected one 32-hex IndexNow key file, found {names}')
    return found[0]


def read_key(path):
    raw = Path(path).read_bytes()
    key = raw.decode('utf-8').strip()
    if not re.fullmatch(r'[0-9a-f]{32}', key) or raw not in (key.encode('ascii'), key.encode('ascii') + b'\n'):
        raise SystemExit(f'{path} must contain only the 32-hex key')
    return key


def parse_sitemap(path):
    root = ET.parse(path).getroot()
    urls = []
    for node in root.findall(f'{{{SITEMAP_NS}}}url'):
        loc = node.find(f'{{{SITEMAP_NS}}}loc')
        lastmod = node.find(f'{{{SITEMAP_NS}}}lastmod')
        if loc is None or not (loc.text or '').strip():
            raise SystemExit(f'{path}: url without loc')
        urls.append(((loc.text or '').strip(), (lastmod.text or '').strip() if lastmod is not None else ''))
    if not urls:
        raise SystemExit(f'{path}: no URLs')
    return urls


def changed_urls(current, previous):
    prior = {loc: lastmod for loc, lastmod in previous}
    return [loc for loc, lastmod in current if prior.get(loc) != lastmod]


def origin_of(urls):
    parsed = [urlparse(url) for url in urls]
    hosts = {item.netloc for item in parsed}
    schemes = {item.scheme for item in parsed}
    if len(hosts) != 1 or len(schemes) != 1 or '' in hosts or '' in schemes:
        raise SystemExit(f'sitemap URLs must share one origin, found schemes={sorted(schemes)} hosts={sorted(hosts)}')
    host = next(iter(hosts))
    return host, f'{next(iter(schemes))}://{host}'


def batches(urls, size):
    if size < 1 or size > MAX_BATCH:
        raise SystemExit(f'batch size must be 1..{MAX_BATCH}')
    return [urls[index:index + size] for index in range(0, len(urls), size)]


def payload(host, key, key_location, urls):
    return {'host': host, 'key': key, 'keyLocation': key_location, 'urlList': list(urls)}


def locale_counts(urls):
    counts = {}
    for url in urls:
        parts = [part for part in urlparse(url).path.split('/') if part]
        locale = parts[0] if parts else '/'
        counts[locale] = counts.get(locale, 0) + 1
    return counts


def post_json(endpoint, body, attempts=3):
    data = json.dumps(body, ensure_ascii=False).encode('utf-8')
    delay = 2
    for attempt in range(1, attempts + 1):
        request = urllib.request.Request(
            endpoint,
            data=data,
            method='POST',
            headers={
                'Content-Type': 'application/json; charset=utf-8',
                'User-Agent': 'lunar-almanac-indexnow',
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                response.read()
                return response.status
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode('utf-8', 'replace')[:500]
            if exc.code in (429, 500, 503) and attempt < attempts:
                time.sleep(delay)
                delay *= 2
                continue
            raise SystemExit(f'IndexNow HTTP {exc.code}: {detail}') from None
        except urllib.error.URLError as exc:
            if attempt < attempts:
                time.sleep(delay)
                delay *= 2
                continue
            raise SystemExit(f'IndexNow request failed: {exc.reason}') from None
    raise SystemExit('IndexNow request failed')


def wait_for_key(key_location, key, timeout=180, pause=5):
    deadline = time.time() + timeout
    last_error = 'not checked'
    while True:
        try:
            with urllib.request.urlopen(key_location, timeout=20) as response:
                body = response.read().decode('utf-8').strip()
            if body == key:
                print(f'key file live at {key_location}')
                return
            last_error = f'body did not match the key ({body[:40]!r})'
        except urllib.error.HTTPError as exc:
            exc.read()
            last_error = f'HTTP {exc.code}'
        except urllib.error.URLError as exc:
            last_error = str(exc.reason)
        if time.time() >= deadline:
            raise SystemExit(f'key file not live at {key_location}: {last_error}')
        time.sleep(pause)


def select_urls(current, previous, submit_all):
    if submit_all:
        return [loc for loc, _lastmod in current]
    if previous is None:
        raise SystemExit('pass --previous or --all')
    return changed_urls(current, previous)


def submit(urls, key, endpoint, batch_size, dry_run=False, wait=True):
    host, origin = origin_of(urls)
    key_location = f'{origin}/{key}.txt'
    bodies = [payload(host, key, key_location, batch) for batch in batches(urls, batch_size)]
    print(f'host {host}')
    print(f'keyLocation {key_location}')
    print(f'urls {len(urls)} batches {len(bodies)}')
    print(f'locales {json.dumps(locale_counts(urls), sort_keys=True)}')
    if dry_run:
        for index, body in enumerate(bodies, 1):
            print(f'dry-run batch {index}/{len(bodies)} urls {len(body["urlList"])}')
        return bodies
    if wait:
        wait_for_key(key_location, key)
    for index, body in enumerate(bodies, 1):
        status = post_json(endpoint, body)
        if status not in (200, 202):
            raise SystemExit(f'IndexNow HTTP {status}')
        print(f'batch {index}/{len(bodies)} urls {len(body["urlList"])} -> {status}')
    return bodies


def main(argv=None):
    parser = argparse.ArgumentParser(description='Submit sitemap URLs to IndexNow')
    parser.add_argument('--current', type=Path, default=ROOT / 'dist' / 'sitemap.xml')
    parser.add_argument('--previous', type=Path)
    parser.add_argument('--all', action='store_true', help='submit every URL in the current sitemap')
    parser.add_argument('--key-file', type=Path)
    parser.add_argument('--batch-size', type=int, default=MAX_BATCH)
    parser.add_argument('--endpoint', default=ENDPOINT)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--no-wait', action='store_true', help='do not wait for the key file to be live')
    args = parser.parse_args(argv)
    key = read_key(args.key_file or key_file())
    current = parse_sitemap(args.current)
    previous = None if args.all or args.previous is None else parse_sitemap(args.previous)
    urls = select_urls(current, previous, args.all)
    print(f'current {len(current)} previous {0 if previous is None else len(previous)} changed {len(urls)}')
    if not urls:
        print('no URLs to submit')
        return 0
    if len(urls) <= 20:
        print('\n'.join(urls))
    submit(urls, key, args.endpoint, args.batch_size, dry_run=args.dry_run, wait=not args.dry_run and not args.no_wait)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
