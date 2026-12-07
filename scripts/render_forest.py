"""Typeset exact annotated trees with LaTeX/Forest and export outlined SVGs.

Required only when rebuilding the graphics: latex, dvipdfmx, KoTeX, Forest,
and the PyMuPDF version in requirements-render.txt. Normal HTML generation
and GitHub Pages publication use the committed SVGs directly.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import tempfile
import unicodedata
import xml.etree.ElementTree as ET

from trees import PUNCT, SVG_NS, node_records, parse, validate_svg

ROOT = Path(__file__).resolve().parents[1]
STYLE = r'''for tree={
  font=\large,
  align=center,
  inner sep=1.8pt,
  outer sep=0pt,
  s sep=5mm,
  fit=band,
  l sep=5mm,
  parent anchor=south,
  child anchor=north,
  edge={black!65,line width=.45pt},
}
'''
PREAMBLE = r'''\documentclass[letterpaper]{article}
\usepackage[paperwidth=80cm,paperheight=80cm,margin=2cm]{geometry}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[cjk]{kotex}
\def\pgfsysdriver{pgfsys-dvipdfmx.def}
\usepackage[dvipdfmx]{graphicx}
\usepackage[dvipdfmx]{xcolor}
\usepackage{textcomp}
\usepackage[linguistics]{forest}
\pagestyle{empty}
\begin{document}
'''
SVG_SCALE = 1.5
MARGIN_PT = 12


def tex_text(text):
    replacements = {'\\': r'\textbackslash{}', '&': r'\&', '%': r'\%',
                    '$': r'\$', '#': r'\#', '_': r'\_', '{': r'\{', '}': r'\}',
                    '^': r'\textasciicircum{}', '~': r'\textasciitilde{}',
                    '"': r'\textquotedbl{}', "'": r'\textquotesingle{}'}
    return ''.join(replacements.get(char, char) for char in text)


def forest_tree(node, layout):
    if node.preterminal:
        word = PUNCT.get(node.children[0], node.children[0])
        tier = 'tier=pos, ' if layout['align_pos'] and (node.label != 'PUNCT' or layout['align_punct']) else ''
        return ('[{' + tex_text(node.label) + '}, ' + tier + 'font=\\small\\sffamily, text=black!60\n'
                '[{' + tex_text(word) + '}, tier=word, font=\\large, text=black]\n]')
    return '[{' + tex_text(node.label) + '}\n' + '\n'.join(forest_tree(c, layout) for c in node.children) + '\n]'


def document(examples, layout):
    parts = [PREAMBLE]
    style = STYLE.replace('  s sep=5mm,', f"  s sep={layout['spacing']}mm,")
    if layout['last']:
        style = style.replace('  fit=band,', '  fit=band,\n  calign=last,')
    for ex in examples:
        parts.extend(['\\begin{center}\n\\begin{forest}\n', style,
                      forest_tree(parse(ex['tree']), layout),
                      '\n\\end{forest}\n\\end{center}\n\\clearpage\n'])
    return ''.join(parts) + '\\end{document}\n'


def run(command, directory):
    result = subprocess.run(command, cwd=directory, capture_output=True, text=True, timeout=300)
    if result.returncode:
        raise RuntimeError(' '.join(command[:2]) + '\n' + (result.stdout + result.stderr)[-4500:])
    return result.stdout + result.stderr


def compact(text):
    return ''.join(unicodedata.normalize('NFC', text).split())


def export(page, example, pymupdf, layout):
    records = node_records(example['tree'])
    # Check actual typeset glyphs, not only the attached annotation metadata.
    expected = Counter(compact(''.join(r['label'] for r in records)))
    actual = Counter(compact(page.get_text()))
    assert actual == expected, (example['id'], 'Typeset label mismatch', expected - actual, actual - expected)
    drawings = page.get_drawings()
    assert len(drawings) == len(records) - 1, (example['id'], 'Edge count', len(drawings), len(records) - 1)
    assert all(d['type'] == 's' and len(d['items']) == 1 and d['items'][0][0] == 'l' for d in drawings)
    bounds = pymupdf.Rect()
    for _, bbox in page.get_bboxlog():
        bounds |= pymupdf.Rect(bbox)
    assert not bounds.is_empty
    bounds = bounds + (-MARGIN_PT, -MARGIN_PT, MARGIN_PT, MARGIN_PT)
    assert page.rect.contains(bounds), (example['id'], 'Tree exceeds page')
    page.set_cropbox(bounds)
    root = ET.fromstring(page.get_svg_image(matrix=pymupdf.Matrix(SVG_SCALE, SVG_SCALE), text_as_path=True))
    ET.register_namespace('', SVG_NS)
    ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
    title = ET.Element(f'{{{SVG_NS}}}title', id='tree-title')
    title.text = example['text']
    desc = ET.Element(f'{{{SVG_NS}}}desc', id='tree-description')
    desc.text = 'Forest로 조판한 구구조 트리. 어절·UPOS·구범주와 계층 관계: ' + example['tree']
    metadata = ET.Element(f'{{{SVG_NS}}}metadata', id='tree-annotation')
    metadata.text = json.dumps({'renderer': 'latex-forest', 'tree': example['tree'],
                               'tree_sha256': sha256(example['tree'].encode()).hexdigest(),
                               'style_sha256': sha256((PREAMBLE + STYLE + json.dumps(layout, sort_keys=True)).encode()).hexdigest(),
                               'layout': layout,
                               'nodes': records, 'edge_count': len(records) - 1,
                               'pdf_edges_checked': len(drawings)}, ensure_ascii=False, separators=(',', ':'))
    root.insert(0, title)
    root.insert(1, desc)
    root.insert(2, metadata)
    root.set('role', 'img')
    root.set('aria-labelledby', 'tree-title tree-description')
    # PyMuPDF uses pt suffixes; intrinsic SVG size is in CSS pixels.
    viewbox = [float(v) for v in root.get('viewBox').split()]
    root.set('width', f'{viewbox[2]:.3f}')
    root.set('height', f'{viewbox[3]:.3f}')
    validate_svg(root, example['tree'])
    return ET.tostring(root, encoding='unicode') + '\n'


def segment_hits_box(start, end, box):
    low, high = 0.0, 1.0
    for first, last, minimum, maximum in [(start.x, end.x, box.x0, box.x1),
                                          (start.y, end.y, box.y0, box.y1)]:
        delta = last - first
        if abs(delta) < 1e-8:
            if not minimum <= first <= maximum:
                return False
            continue
        left, right = sorted(((minimum - first) / delta, (maximum - first) / delta))
        low, high = max(low, left), min(high, right)
        if low > high:
            return False
    return True


def segments_cross(a, b, c, d):
    vx, vy, wx, wy = b.x-a.x, b.y-a.y, d.x-c.x, d.y-c.y
    denominator = vx*wy - vy*wx
    if abs(denominator) < 1e-7:
        if abs((c.x-a.x)*vy - (c.y-a.y)*vx) > 1e-5:
            return False
        axis = 'x' if abs(vx) > abs(vy) else 'y'
        first = sorted((getattr(a, axis), getattr(b, axis)))
        second = sorted((getattr(c, axis), getattr(d, axis)))
        return min(first[1], second[1]) - max(first[0], second[0]) > 0.5
    t = ((c.x-a.x)*wy - (c.y-a.y)*wx) / denominator
    u = ((c.x-a.x)*vy - (c.y-a.y)*vx) / denominator
    # A shared parent endpoint is an intended branch point.
    left = 0.5 / max((vx*vx+vy*vy)**0.5, 1e-8)
    right = 0.5 / max((wx*wx+wy*wy)**0.5, 1e-8)
    return left < t < 1-left and right < u < 1-right


def vector_overlaps(svg, pymupdf):
    source = pymupdf.open(stream=svg.encode(), filetype='svg')
    drawing = pymupdf.open(stream=source.convert_to_pdf(), filetype='pdf')
    paths = drawing[0].get_drawings()
    glyphs = [pymupdf.Rect(path['rect']) for path in paths if path['type'] == 'f']
    hits = []
    branches = []
    for path_id, path in enumerate(paths):
        if path['type'] != 's':
            continue
        for segment in path['items']:
            if segment[0] == 'l':
                lines = [(segment[1], segment[2])]
            elif segment[0] in {'re', 'qu'}:
                shape = segment[1]
                corners = [shape.tl, shape.tr, shape.br, shape.bl] if segment[0] == 're' else [shape.ul, shape.ur, shape.lr, shape.ll]
                lines = list(zip(corners, corners[1:] + corners[:1]))
            elif segment[0] == 'c':
                p0, p1, p2, p3 = segment[1:]
                points = []
                for index in range(41):
                    t = index / 40
                    points.append(p0 * (1-t)**3 + p1 * (3*(1-t)**2*t) + p2 * (3*(1-t)*t*t) + p3 * t**3)
                lines = list(zip(points, points[1:]))
            else:
                raise ValueError('Unknown vector path: ' + segment[0])
            branches.extend((path_id, start, end) for start, end in lines if abs(start-end) > 1e-6)
            if any(segment_hits_box(start, end, box) for start, end in lines for box in glyphs):
                hits.append(segment)
    for index, (first, a, b) in enumerate(branches):
        for second, c, d in branches[index+1:]:
            if first != second and segments_cross(a, b, c, d):
                hits.append(('branch-crossing', first, second))
    drawing.close()
    source.close()
    return hits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ids', nargs='*', help='Optional example IDs for a targeted regeneration')
    parser.add_argument('--output', type=Path, default=ROOT / 'assets/trees')
    args = parser.parse_args()
    try:
        import pymupdf
    except ImportError as error:
        raise SystemExit('Install the renderer dependencies: python -m pip install -r requirements-render.txt') from error
    for executable in ('latex', 'dvipdfmx'):
        if not shutil.which(executable):
            raise SystemExit('Missing TeX executable: ' + executable)
    examples = [ex for group in json.loads((ROOT / 'content/examples.json').read_text()).values() for ex in group]
    if args.ids:
        assert set(args.ids) <= {ex['id'] for ex in examples}
        examples = [ex for ex in examples if ex['id'] in args.ids]
    layouts = [
        {'align_pos': True, 'align_punct': True, 'last': False, 'spacing': 5},
        {'align_pos': True, 'align_punct': True, 'last': True, 'spacing': 5},
        {'align_pos': True, 'align_punct': False, 'last': False, 'spacing': 5},
        {'align_pos': True, 'align_punct': False, 'last': True, 'spacing': 5},
        {'align_pos': False, 'align_punct': False, 'last': False, 'spacing': 5},
        {'align_pos': False, 'align_punct': False, 'last': True, 'spacing': 5},
        {'align_pos': False, 'align_punct': False, 'last': False, 'spacing': 9},
    ]
    rendered = {}
    remaining = examples
    with tempfile.TemporaryDirectory(prefix='forest-svg-') as directory:
        temp = Path(directory)
        for layout in layouts:
            if not remaining:
                break
            (temp / 'trees.tex').write_text(document(remaining, layout))
            log = run(['latex', '-interaction=nonstopmode', '-halt-on-error', '-no-shell-escape', 'trees.tex'], temp)
            assert 'Missing character:' not in log, 'Missing glyph in TeX output'
            run(['dvipdfmx', '-o', 'trees.pdf', 'trees.dvi'], temp)
            pdf = pymupdf.open(temp / 'trees.pdf')
            assert len(pdf) == len(remaining), (len(pdf), len(remaining))
            retry = []
            for page, example in zip(pdf, remaining):
                svg = export(page, example, pymupdf, layout)
                if vector_overlaps(svg, pymupdf):
                    retry.append(example)
                else:
                    root = ET.fromstring(svg)
                    metadata = root.find(f"{{{SVG_NS}}}metadata")
                    data = json.loads(metadata.text)
                    data['edge_glyph_overlaps'] = 0
                    data['edge_crossings'] = 0
                    metadata.text = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
                    rendered[example['id']] = ET.tostring(root, encoding='unicode') + '\n'
            pdf.close()
            remaining = retry
            print(f"Checked {len(rendered)}/{len(examples)} collision-free Forest trees.", flush=True)
        assert not remaining, ('Layout needs adjustment', [ex['id'] for ex in remaining])
        # Write assets only after every page passes label/edge checks.
        args.output.mkdir(parents=True, exist_ok=True)
        for ident, svg in rendered.items():
            destination = args.output / f'{ident}.svg'
            draft = destination.with_suffix('.svg.tmp')
            draft.write_text(svg)
            os.replace(draft, destination)
        print(f'Rendered {len(rendered)} exact Forest SVG trees; glyph labels and all edges verified.')


if __name__ == '__main__':
    main()
