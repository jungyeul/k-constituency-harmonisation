"""Exact constituency-tree records and validation of Forest SVG assets."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json
import math
import re
import xml.etree.ElementTree as ET

PUNCT = {'-LRB-': '(', '-RRB-': ')', '-LSB-': '[', '-RSB-': ']', '-LCB-': '{', '-RCB-': '}'}
SVG_NS = 'http://www.w3.org/2000/svg'


@dataclass
class Node:
    label: str
    children: list

    @property
    def preterminal(self):
        return len(self.children) == 1 and isinstance(self.children[0], str)

    def leaves(self):
        if self.preterminal:
            return [(self.label, PUNCT.get(self.children[0], self.children[0]))]
        return [v for child in self.children for v in child.leaves()]


def parse(text):
    tokens = re.findall(r'\(|\)|[^\s()]+', text)
    at = 0

    def node():
        nonlocal at
        assert tokens[at] == '('
        at += 1
        label = tokens[at]
        at += 1
        children = []
        while tokens[at] != ')':
            if tokens[at] == '(':
                children.append(node())
            else:
                children.append(tokens[at])
                at += 1
        at += 1
        assert children
        return Node(label, children)

    root = node()
    assert at == len(tokens)
    root.leaves()
    return root


def labels(node):
    if not node.preterminal:
        yield node.label
        for child in node.children:
            yield from labels(child)


def node_records(tree):
    """Preorder node/parent records, including every POS and surface terminal."""
    records = []

    def visit(node, parent=None):
        index = len(records)
        role = 'pos' if node.preterminal else 'phrase'
        records.append({'id': index, 'parent': parent, 'role': role, 'label': node.label})
        if node.preterminal:
            records.append({'id': len(records), 'parent': index, 'role': 'word',
                            'label': PUNCT.get(node.children[0], node.children[0])})
        else:
            for child in node.children:
                visit(child, index)

    visit(parse(tree))
    return records


def validate_svg(root, tree):
    """Check exact labels and dominance, with no embedded raster or web fonts."""
    ns = {'s': SVG_NS}
    annotation = root.find("s:metadata[@id='tree-annotation']", ns)
    assert annotation is not None, 'Regenerate this tree with scripts/render_forest.py'
    data = json.loads(annotation.text)
    assert data['renderer'] == 'latex-forest'
    assert data['tree'] == tree
    assert data['tree_sha256'] == sha256(tree.encode()).hexdigest()
    assert data['nodes'] == node_records(tree)
    assert data['edge_count'] == len(data['nodes']) - 1
    assert data['pdf_edges_checked'] == data['edge_count']
    assert data.get('edge_glyph_overlaps', 0) == 0
    assert root.find('s:title', ns) is not None
    assert root.find('s:desc', ns) is not None
    assert not root.findall('.//s:image', ns), 'Raster image in a vector tree'
    assert not root.findall('.//s:text', ns), 'All font outlines must be embedded'
    assert root.findall('.//s:path', ns), 'Empty tree graphics'
    for el in root.iter():
        for key, value in el.attrib.items():
            if key.endswith('href'):
                assert value.startswith('#'), 'External dependency in SVG'
    return data


def load_svg(path, tree):
    root = ET.parse(path).getroot()
    validate_svg(root, tree)
    width, height = (float(root.get(key)) for key in ('width', 'height'))
    assert width > 0 and height > 0
    return math.ceil(width), math.ceil(height)
