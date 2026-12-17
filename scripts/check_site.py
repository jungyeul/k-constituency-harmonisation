"""Validate generated pages, source links and exact example-tree correspondence."""
from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import re
import xml.etree.ElementTree as ET

from trees import parse, validate_svg

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.links = []
        self.images = []
        self.text = []
        self.skip = 0
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            assert attrs['id'] not in self.ids, f"Duplicate ID: {attrs['id']}"
            self.ids.add(attrs['id'])
        if tag in {'script', 'style'}:
            self.skip += 1
        for key in ('href', 'src'):
            if key in attrs:
                self.links.append(attrs[key])
        if tag == 'img':
            self.images.append(attrs)

    def handle_endtag(self, tag):
        if tag in {'script', 'style'}:
            self.skip -= 1

    def handle_data(self, text):
        if not self.skip:
            self.text.append(text)


def main():
    manifest = json.loads((SITE / 'site-manifest.json').read_text())
    content = json.loads((ROOT / 'content/guidelines.json').read_text())
    assert (manifest['sections'], manifest['entries'], manifest['examples']) == (11, 77, 88)
    names = set(manifest['pages'])
    assert names == {p.name for p in SITE.glob('*.html')}
    assert len(names) == 82
    pages = {name: Page((SITE / name).read_text()) for name in names}
    for name, page in pages.items():
        assert 'main' in page.ids, name
        visible = ''.join(page.text)
        assert not re.search(r'\\(?:texttt|textbf|ref|begin|end|allowbreak)\b', visible), name
        assert not re.search(r'\b(?:ADCP|DANP|DNP|LV|CV)\b', visible), name
        for link in page.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                assert url.scheme == 'https', (name, link)
                continue
            target = (SITE / name).parent / unquote(url.path) if url.path else SITE / name
            target = target.resolve()
            assert target.is_relative_to(SITE.resolve()), (name, link)
            assert target.is_file(), (name, link)
            if url.fragment and target.suffix == '.html':
                assert unquote(url.fragment) in pages[target.name].ids, (name, link)
        for img in page.images:
            assert img.get('alt') and int(img['width']) > 0 and int(img['height']) > 0, name
    results = json.loads((SITE / 'results/final-v12.json').read_text())
    assert results == json.loads((ROOT / 'content/experiments.json').read_text())
    rows = results['results']
    keys = {(r['corpus'],r['condition'],r['system']) for r in rows}
    assert len(rows) == len(keys) == 18
    assert results['verification']['mlp_predictions_and_references_verified']
    for r in rows:
        assert r['seed'] == 1111 and r['training_passes'] == 10
        for score in r['scores'].values():
            assert abs(score['f1'] - 200*score['matched']/(score['gold']+score['predicted'])) < 1e-10
    import csv
    with (SITE / 'results/final-v12.csv').open(newline='') as handle:
        assert len(list(csv.DictReader(handle))) == 72
    assert 'experiments.html' in pages['index.html'].links
    assert 'experiments.html' in pages['resources.html'].links
    examples = [ex for item in content['items'] for ex in item['examples']]
    assert len({ex['id'] for ex in examples}) == 88
    assert Counter(ex['coverage'] for ex in examples) == {'positive': 86, 'contrast': 2}
    assert len(list((SITE / 'assets/trees').glob('*.svg'))) == 88
    for ex in examples:
        leaves = parse(ex['tree']).leaves()
        assert leaves == [(t['upos'], t['form']) for t in ex['tokens']], ex['id']
        assert ex['text'] == ' '.join(t['form'] for t in ex['tokens']), ex['id']
        assert len(leaves) == ex['span'][1] - ex['span'][0] + 1, ex['id']
        svg = ET.parse(SITE / 'assets/trees' / f"{ex['id']}.svg").getroot()
        ns = {'s': 'http://www.w3.org/2000/svg'}
        assert svg.find('s:title', ns) is not None and svg.find('s:desc', ns) is not None
        annotation = validate_svg(svg, ex['tree'])
        assert annotation['edge_glyph_overlaps'] == annotation['edge_crossings'] == 0, ex['id']
        svg_leaves = [node['label'] for node in annotation['nodes'] if node['role'] == 'word']
        assert svg_leaves == [word for tag, word in leaves], ex['id']
        svg_pos = [node['label'] for node in annotation['nodes'] if node['role'] == 'pos']
        assert svg_pos == [tag for tag, word in leaves], ex['id']
    assert (SITE / 'source/guidelines.pdf').read_bytes().startswith(b'%PDF-')
    assert sha256((ROOT / 'source/guidelines.tex').read_bytes()).hexdigest() == manifest['source_sha256']
    print('Checked 82 pages, all local links and anchors, 88 exact trees, source downloads and current-guideline prose.')


if __name__ == '__main__':
    main()
