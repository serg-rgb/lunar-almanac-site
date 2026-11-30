"""IndexNow diff, batching, and POST body. Does not call api.indexnow.org."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

import indexnow

ORIGIN = 'https://lunarplantingcalendar.com'
NS = 'http://www.sitemaps.org/schemas/sitemap/0.9'
XHTML = 'http://www.w3.org/1999/xhtml'


def sitemap(entries):
    lines = [
        "<?xml version='1.0' encoding='utf-8'?>",
        f'<urlset xmlns="{NS}" xmlns:xhtml="{XHTML}">',
    ]
    for loc, lastmod, alternates in entries:
        lines.append(f'<url><loc>{loc}</loc><lastmod>{lastmod}</lastmod>')
        for lang, href in alternates:
            lines.append(f'<xhtml:link rel="alternate" hreflang="{lang}" href="{href}"/>')
        lines.append('</url>')
    lines.append('</urlset>')
    return '\n'.join(lines)


class IndexNowTests(unittest.TestCase):
    def test_changed_urls_keep_every_locale(self):
        current = [
            (f'{ORIGIN}/en/crops/tomato/', '2026-11-29'),
            (f'{ORIGIN}/pt-br/crops/tomato/', '2026-11-30'),
            (f'{ORIGIN}/pt-br/crops/garlic/', '2026-11-29'),
            (f'{ORIGIN}/ja/', '2026-11-29'),
            (f'{ORIGIN}/de/news/2027-edition/', '2026-11-18'),
        ]
        previous = [
            (f'{ORIGIN}/en/crops/tomato/', '2026-11-29'),
            (f'{ORIGIN}/pt-br/crops/tomato/', '2026-11-29'),
            (f'{ORIGIN}/ja/', '2026-11-29'),
            (f'{ORIGIN}/ru/crops/garlic/', '2026-11-29'),
        ]
        self.assertEqual(indexnow.changed_urls(current, previous), [
            f'{ORIGIN}/pt-br/crops/tomato/',
            f'{ORIGIN}/pt-br/crops/garlic/',
            f'{ORIGIN}/de/news/2027-edition/',
        ])

    def test_all_flag_lists_every_sitemap_url(self):
        current = [
            (f'{ORIGIN}/pt-br/', '2026-11-29'),
            (f'{ORIGIN}/en/', '2026-11-29'),
        ]
        self.assertEqual(
            indexnow.select_urls(current, [(f'{ORIGIN}/pt-br/', '2026-11-29')], True),
            [f'{ORIGIN}/pt-br/', f'{ORIGIN}/en/'],
        )

    def test_batches_and_payload_shape(self):
        urls = [f'{ORIGIN}/{locale}/' for locale in ('en', 'de', 'es', 'fr', 'it', 'pt-br', 'ru', 'ja')]
        parts = indexnow.batches(urls, 3)
        self.assertEqual([len(part) for part in parts], [3, 3, 2])
        body = indexnow.payload('lunarplantingcalendar.com', 'a' * 32, f'{ORIGIN}/{"a" * 32}.txt', parts[0])
        self.assertEqual(list(body), ['host', 'key', 'keyLocation', 'urlList'])
        self.assertEqual(body['urlList'][0], f'{ORIGIN}/en/')
        self.assertIn('pt-br', indexnow.locale_counts(urls))

    def test_parse_ignores_xhtml_links(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'sitemap.xml'
            path.write_text(sitemap([
                (f'{ORIGIN}/pt-br/crops/tomato/', '2026-11-30', [('pt-BR', f'{ORIGIN}/pt-br/crops/tomato/')]),
            ]), encoding='utf-8')
            self.assertEqual(indexnow.parse_sitemap(path), [(f'{ORIGIN}/pt-br/crops/tomato/', '2026-11-30')])

    def test_post_sends_json_batches(self):
        seen = []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get('Content-Length', '0'))
                raw = self.rfile.read(length)
                seen.append((self.path, self.headers.get('Content-Type'), json.loads(raw.decode())))
                body = b'{"ok":true}'
                self.send_response(200)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, fmt, *args):
                return

        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            urls = [f'{ORIGIN}/{locale}/crops/tomato/' for locale in ('en', 'de', 'es', 'fr', 'it', 'pt-br', 'ru', 'ja')]
            key = 'a0229c729bdbb1f3b1625f6e5cc2792e'
            endpoint = f'http://127.0.0.1:{server.server_address[1]}/indexnow'
            bodies = indexnow.submit(urls, key, endpoint, batch_size=3, dry_run=False, wait=False)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
        self.assertEqual(len(seen), 3)
        self.assertEqual(seen[0][0], '/indexnow')
        self.assertTrue(seen[0][1].startswith('application/json'))
        posted = [item[2] for item in seen]
        self.assertEqual(posted, bodies)
        flat = [url for body in posted for url in body['urlList']]
        self.assertEqual(flat, urls)
        self.assertIn(f'{ORIGIN}/pt-br/crops/tomato/', flat)
        self.assertEqual(posted[0]['host'], 'lunarplantingcalendar.com')
        self.assertEqual(posted[0]['keyLocation'], f'{ORIGIN}/{key}.txt')

    def test_dry_run_does_not_post(self):
        def fail(endpoint, body):
            raise AssertionError(endpoint)

        original = indexnow.post_json
        indexnow.post_json = fail
        try:
            urls = [f'{ORIGIN}/pt-br/']
            bodies = indexnow.submit(urls, 'b' * 32, indexnow.ENDPOINT, 10, dry_run=True)
        finally:
            indexnow.post_json = original
        self.assertEqual(bodies[0]['urlList'], urls)
        self.assertEqual(indexnow.ENDPOINT, 'https://api.indexnow.org/indexnow')


if __name__ == '__main__':
    unittest.main()
