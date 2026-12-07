"""Dependency-free constituency tree parsing and accessible vector rendering."""
from dataclasses import dataclass
from html import escape
import re,unicodedata

PUNCT={'-LRB-':'(','-RRB-':')','-LSB-':'[','-RSB-':']','-LCB-':'{','-RCB-':'}'}
@dataclass
class Node:
    label:str
    children:list
    @property
    def preterminal(self):return len(self.children)==1 and isinstance(self.children[0],str)
    def leaves(self):
        if self.preterminal:return [(self.label,PUNCT.get(self.children[0],self.children[0]))]
        return [v for ch in self.children for v in ch.leaves()]

def parse(text):
    tokens=re.findall(r'\(|\)|[^\s()]+',text);at=0
    def node():
        nonlocal at
        assert tokens[at]=='(';at+=1;label=tokens[at];at+=1;children=[]
        while tokens[at]!=')':
            if tokens[at]=='(':children.append(node())
            else:children.append(tokens[at]);at+=1
        at+=1;assert children
        return Node(label,children)
    n=node();assert at==len(tokens);n.leaves();return n

def labels(n):
    if not n.preterminal:
        yield n.label
        for c in n.children:yield from labels(c)

def width(text,size=16):
    return sum((1 if unicodedata.east_asian_width(c) in 'WF' else .65 if c.isupper() else .58)*size for c in text)

def svg(tree,title):
    root=parse(tree);sizes={};heights={};positions={};gap=18;level=54;margin=26
    def measure(n):
        if n.preterminal:
            sizes[id(n)]=max(width(n.label),width(PUNCT.get(n.children[0],n.children[0])))+20;heights[id(n)]=1
        else:
            for ch in n.children:measure(ch)
            sizes[id(n)]=max(width(n.label)+22,sum(sizes[id(ch)] for ch in n.children)+gap*(len(n.children)-1));heights[id(n)]=1+max(heights[id(ch)] for ch in n.children)
    measure(root);rh=heights[id(root)];w=round(sizes[id(root)]+2*margin);h=round(2*margin+(rh-1)*level+38)
    def place(n,left):
        x=left+sizes[id(n)]/2;y=margin+(rh-heights[id(n)])*level;positions[id(n)]=(x,y)
        if not n.preterminal:
            children_width=sum(sizes[id(ch)] for ch in n.children)+gap*(len(n.children)-1);at=left+(sizes[id(n)]-children_width)/2
            for ch in n.children:place(ch,at);at+=sizes[id(ch)]+gap
    place(root,margin);out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="tree-title tree-description">',f'<title id="tree-title">{escape(title)}</title>',f'<desc id="tree-description">{escape(" ".join(w for t,w in root.leaves()))}. 구범주 아래에 어절과 UPOS를 표시한 구구조 트리.</desc>', '<style>text{font-family:"Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic",sans-serif;font-size:16px;text-anchor:middle;fill:#242a3a}.phrase{fill:#353779;font-family:Georgia,"Times New Roman",serif}.pos{fill:#46615c;font-size:14px}.edge{stroke:#979da8;stroke-width:1.1;fill:none}.word{font-family:"AppleMyungjo","Noto Serif KR",Batang,serif}</style>']
    def draw(n):
        x,y=positions[id(n)]
        if n.preterminal:
            word=PUNCT.get(n.children[0],n.children[0]);out.extend([f'<path class="edge" d="M{x:.1f} {y+8:.1f}V{y+23:.1f}"/>',f'<text class="pos" x="{x:.1f}" y="{y:.1f}">{escape(n.label)}</text>',f'<text class="word" x="{x:.1f}" y="{y+39:.1f}">{escape(word)}</text>'])
        else:
            for ch in n.children:
                cx,cy=positions[id(ch)];out.append(f'<path class="edge" d="M{x:.1f} {y+8:.1f}L{cx:.1f} {cy-16:.1f}"/>')
            out.append(f'<text class="phrase" x="{x:.1f}" y="{y:.1f}">{escape(n.label)}</text>')
            for ch in n.children:draw(ch)
    draw(root);out.append('</svg>');return '\n'.join(out),w,h
