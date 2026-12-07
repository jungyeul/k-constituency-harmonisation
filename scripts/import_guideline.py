"""Import the guideline's headings, patterns, criteria and notes from LaTeX.

Only a small declarative LaTeX subset is interpreted; nothing is executed.
Public examples contain the cited spans, not complete corpus records.
"""
from pathlib import Path
import argparse,json,re,hashlib

def import_guideline(tex,examples,editorial):
    text=tex.read_text(encoding='utf-8')
    headings=list(re.finditer(r'\\section\{([^}]+)\}|\\subsection\{([^}]+)\}\s*\\label\{guide-(\d\d-\d\d)\}',text))
    sections=[];items=[];group=None
    for i,h in enumerate(headings):
        if h[1]:
            group={'id':f'{len(sections)+1:02d}','title':h[1],'items':[]};sections.append(group);continue
        assert group is not None
        ident=h[3];body=text[h.end():headings[i+1].start() if i+1<len(headings) else text.index(r'\end{document}')]
        desc=re.search(r'\\begin\{description\}(.*?)\\end\{description\}',body,re.S);assert desc,ident
        fields=re.findall(r'\\item\[(.*?)\]\s*(.*?)(?=\\item\[|$)',desc[1],re.S)
        patterns=[v.strip() for k,v in fields if k=='문형'];criteria=[v.strip() for k,v in fields if k=='판정'];assert patterns and criteria,ident
        families=[]
        for line in body.splitlines():
            if '관련 트리 패밀리:' in line:families=re.findall(r'\\texttt\{(T.*?)\}(?=[,}])',line);families=[x.replace(r'\allowbreak{}','') for x in families]
        note=re.sub(r'\\noindent\\begin\{minipage\}\{\\linewidth\}.*?\\end\{minipage\}','',body,flags=re.S)
        note=re.sub(r'\\begin\{description\}.*?\\end\{description\}','',note,flags=re.S)
        note=re.sub(r'^.*관련 트리 패밀리:.*$','',note,flags=re.M)
        note=re.sub(r'\\(?:par|medskip|noindent|small)\b','',note).strip()
        notes=[p.strip() for p in re.split(r'\n\s*\n',note) if p.strip()]
        entry={'id':ident,'section_id':group['id'],'section_title':group['title'],'title':h[2],'patterns':patterns,'criteria':' '.join(criteria),'notes':notes,'families':families,'examples':examples[ident]}
        entry.update(editorial.get('items',{}).get(ident,{}));items.append(entry);group['items'].append(ident)
    assert len(sections)==11 and len(items)==77 and sum(len(x['examples']) for x in items)==88
    assert set(examples)=={x['id'] for x in items}
    return {'title':'한국어 통합 구구조 지침','updated':'2026-12-08','sections':sections,'items':items,'principles':editorial['principles'],'references':editorial['references'],'source_sha256':hashlib.sha256(text.encode()).hexdigest()}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tex',type=Path,default=Path('source/guidelines.tex'));p.add_argument('--examples',type=Path,default=Path('content/examples.json'));p.add_argument('--editorial',type=Path,default=Path('content/editorial.json'));p.add_argument('--output',type=Path,default=Path('content/guidelines.json'));a=p.parse_args()
    result=import_guideline(a.tex,json.loads(a.examples.read_text()),json.loads(a.editorial.read_text()));a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('Imported 77 guideline entries and 88 examples.')
if __name__=='__main__':main()
