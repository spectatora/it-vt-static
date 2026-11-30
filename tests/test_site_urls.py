import importlib.util
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('site_build', ROOT / 'build.py')
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)

class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.canonical = None
    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonical = attrs.get('href')
        for name in ('href', 'src'):
            if name in attrs:
                self.links.append(attrs[name])

class SiteUrlsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        site.build()

    def test_homepage_css_and_navigation_under_both_mounts(self):
        html = (site.OUT / 'index.html').read_text(encoding='utf-8')
        refs = References()
        refs.feed(html)
        self.assertIn('assets/style.css', refs.links)
        self.assertIn('assets/site.js', refs.links)
        self.assertIn('page/23/', refs.links)
        for base in ('https://example.test/', 'https://example.test/it-vt-static/'):
            self.assertEqual(urljoin(base, 'assets/style.css'), base + 'assets/style.css')
            self.assertEqual(urljoin(base, 'page/23/'), base + 'page/23/')
        self.assertEqual(refs.canonical, 'https://it-vt.eu/')

    def test_all_generated_links_resolve_on_root_and_project_site(self):
        for mount in ('/', '/it-vt-static/'):
            for file in site.OUT.rglob('index.html'):
                directory = file.parent.relative_to(site.OUT).as_posix()
                page = 'https://example.test' + mount + ('' if directory == '.' else directory + '/')
                refs = References()
                refs.feed(file.read_text(encoding='utf-8'))
                for reference in refs.links:
                    resolved = urlsplit(urljoin(page, reference))
                    if resolved.scheme not in ('http', 'https') or resolved.netloc != 'example.test':
                        continue
                    self.assertTrue(resolved.path.startswith(mount), (page, reference, resolved.path))
                    target = site.OUT / unquote(resolved.path[len(mount):])
                    self.assertTrue(target.exists(), (page, reference, target))

    def test_external_links_and_css_image_urls(self):
        fragment = '<a href="https://example.com/">x</a><img src="/img.png"><div style="background:url(/bg.jpg)"></div>'
        actual = site.relative_urls(fragment, 'page/23')
        self.assertIn('href="https://example.com/"', actual)
        self.assertIn('src="../../img.png"', actual)
        self.assertIn('url(../../bg.jpg)', actual)

if __name__ == '__main__':
    unittest.main()
