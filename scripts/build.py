"""Build the static Korean constituency guideline with Python's standard library."""
from pathlib import Path
from html import escape
from html.parser import HTMLParser
import json,re,shutil,hashlib
from import_guideline import import_guideline
from trees import parse,labels,load_svg
from experiments import build_experiments
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT
TITLE='한국어 통합 구구조 지침';CORPUS={'sejong':'세종','kaist':'KAIST','penn':'Penn Korean','klue':'KLUE'}

def inline(s):
    at=0
    def group():
        nonlocal at
        assert s[at]=='{';at+=1;start=at;depth=1
        while at<len(s):
            if s[at]=='\\' and at+1<len(s) and not s[at+1].isalpha():at+=2;continue
            if s[at]=='{':depth+=1
            elif s[at]=='}':
                depth-=1
                if depth==0:
                    x=s[start:at];at+=1;return x
            at+=1
        raise ValueError('Unclosed LaTeX text group')
    out=[]
    while at<len(s):
        c=s[at]
        if c=='{':out.append(inline(group()));continue
        if c=='$':at+=1;continue
        if c=='~':out.append(' ');at+=1;continue
        if c!='\\':out.append(escape(c));at+=1;continue
        at+=1
        if at<len(s) and not s[at].isalpha():out.append(escape(s[at]));at+=1;continue
        m=re.match(r'[a-zA-Z]+',s[at:]);assert m;sname=m[0];at+=len(sname)
        if sname in {'texttt','textbf','textit','textsc','textsubscript'}:
            val=inline(group());tag={'texttt':'code','textbf':'strong','textit':'em','textsc':'span','textsubscript':'sub'}[sname];out.append(f'<{tag}>{val}</{tag}>')
        elif sname=='ref':
            ref=group();assert ref.startswith('guide-');ident=ref[6:];num='.'.join(str(int(x)) for x in ident.split('-'));out.append(f'<a href="guide-{ident}.html">{num}</a>')
        elif sname=='allowbreak':
            if s[at:at+2]=='{}':at+=2
            out.append('<wbr>')
        elif sname in {'alpha','beta','ldots','textbar'}:
            out.append({'alpha':'α','beta':'β','ldots':'…','textbar':'|'}[sname])
            if s[at:at+2]=='{}':at+=2
        elif sname in {'small','noindent','par','medskip','singlespacing'}:pass
        else:raise ValueError('Unsupported prose command '+sname)
    return ''.join(out)

class Text(HTMLParser):
    def __init__(self,s):super().__init__();self.parts=[];self.feed(s)
    def handle_data(self,s):self.parts.append(s)
    @property
    def text(self):return ''.join(self.parts)

def plain(s):return Text(inline(s)).text

def page(title,body,current='',description='한국어 구구조의 문형별 판정 기준과 실제 트리뱅크 용례.'):
    nav=[('index.html#patterns','문형 색인','index'),('principles.html','적용 원칙','principles'),('notation.html','범주와 기능','notation'),('experiments.html','실험 결과','experiments'),('resources.html','자료','resources')]
    links=''.join(f'<a href="{url}"'+(' aria-current="page"' if current==key else '')+f'>{label}</a>' for url,label,key in nav)
    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} | {TITLE}</title><meta name="description" content="{escape(description,quote=True)}"><meta name="color-scheme" content="light"><link rel="stylesheet" href="assets/style.css"><script src="assets/app.js" defer></script></head>
<body><a class="skip" href="#main">본문으로 건너뛰기</a><header class="mast"><nav class="shell" aria-label="주 메뉴"><a class="brand" href="index.html">{TITLE}</a><div class="nav-links">{links}</div></nav></header>
{body}
<footer><div class="shell footer-inner"><span>한국어 통합 구구조 지침</span><div><a href="https://jungyeul.github.io/k-ud-deprel/">한국어 UD 지침</a><a href="https://github.com/jungyeul/k-constituency-harmonisation">GitHub</a><a href="source/guidelines.pdf">PDF</a></div></div></footer></body></html>'''

def write(name,s): (OUT/name).write_text(s,encoding='utf-8')

def example(x,number,total):
    root=parse(x['tree']);assert root.leaves()==[(t['upos'],t['form']) for t in x['tokens']]
    assert not any(t in {'ADCP','DANP','DNP','LV','CV'} or 'LV' in t.split('-')[1:] for t in labels(root))
    ident=x['id'];filename=f'assets/trees/{ident}.svg';w,h=load_svg(OUT/filename,x['tree']);asset_url=filename+'?v='+hashlib.sha256((OUT/filename).read_bytes()).hexdigest()[:12]
    contrast=x['coverage']=='contrast';title='대조 예문' if contrast else '예문';title+=f' {number}' if total>1 else ''
    meta=f'{CORPUS[x["corpus"]]} · {x["split"]} · <code>{escape(x["sentence_id"])}</code> · 토큰 {x["span"][0]}–{x["span"][1]}'
    native='세종' if x['corpus'] in {'sejong','klue'} else CORPUS[x['corpus']]
    analyses=''.join(f'<tr><th scope="row">{escape(t["form"])}</th><td><code>{escape(t["analysis"])}</code></td><td><code>{escape(t["upos"])}</code></td></tr>' for t in x['tokens'])
    return f'''<article class="example{' contrast' if contrast else ''}" id="example-{ident}"><div class="example-heading"><h3>{title}</h3><a href="{asset_url}" download="{ident}.svg">그림 저장</a></div><p class="sentence">{escape(x['text'])}</p><p class="metadata">{meta}</p>
<div class="tree-tools"><button type="button" data-fit="tree-{ident}" aria-pressed="false">전체 보기</button></div><div class="tree-frame" id="tree-{ident}" tabindex="0" role="region" aria-label="{escape(x['text'],quote=True)} 구구조 트리, 가로 이동 가능"><img src="{asset_url}" width="{w}" height="{h}" alt="{escape(x['text'],quote=True)} — 어절과 UPOS를 표시한 구구조 트리" loading="lazy"></div>
<details class="analysis"><summary>괄호 표기와 형태소 분석</summary><div class="code-tools"><span>괄호 표기</span><button type="button" data-copy="brackets-{ident}">복사</button></div><pre id="brackets-{ident}"><code>{escape(x['tree'])}</code></pre><div class="table-frame"><table><caption>{native} 형태소 분석과 어절 UPOS</caption><thead><tr><th scope="col">어절</th><th scope="col">형태소와 XPOS</th><th scope="col">UPOS</th></tr></thead><tbody>{analyses}</tbody></table></div></details></article>'''

def build():
    content=import_guideline(ROOT/'source/guidelines.tex',json.loads((ROOT/'content/examples.json').read_text()),json.loads((ROOT/'content/editorial.json').read_text()));(ROOT/'content/guidelines.json').write_text(json.dumps(content,ensure_ascii=False,indent=2)+'\n')
    OUT.mkdir(exist_ok=True);(OUT/'assets/trees').mkdir(parents=True,exist_ok=True)
    for name in ('style.css','app.js','experiments.js'):shutil.copy2(ROOT/'web'/name,OUT/'assets'/name)
    (OUT/'.nojekyll').write_text('');items=content['items'];byid={x['id']:x for x in items};sections=content['sections']
    sections_nav=''.join(f'<li><a href="#section-{s["id"]}">{escape(s["title"])}</a></li>' for s in sections)
    groups=[]
    for s in sections:
        lis=[]
        for key in s['items']:
            x=byid[key];text=' '.join([x['title'],*map(plain,x['patterns']),plain(x['criteria']),*(e['text'] for e in x['examples']),*(e['tree'] for e in x['examples'])]);num='.'.join(str(int(q)) for q in key.split('-'))
            lis.append(f'<li class="topic" data-search="{escape(text,quote=True)}"><a href="guide-{key}.html"><span class="topic-number">{num}</span><span>{escape(x["title"])}</span></a></li>')
        groups.append(f'<section class="topic-group section" id="section-{s["id"]}"><div class="section-heading"><h2>{escape(s["title"])}</h2><span class="metadata">{len(s["items"])}개 항목</span></div><ul class="topic-list">'+''.join(lis)+'</ul></section>')
    body=f'''<main class="shell" id="main"><div class="hero"><p class="eyebrow">Korean constituency guidelines</p><h1>{TITLE}</h1><p>한국어 문장의 구범주, 문법 기능과 구성소의 계층 관계를 설명합니다.<br class="wide-only">문형별 판정 기준과 트리뱅크의 실제 용례를 살펴볼 수 있습니다.</p><div class="hero-links"><a href="principles.html">적용 원칙 읽기</a><a href="source/guidelines.pdf">PDF 전체 보기</a><a href="source/guidelines.tex" download>TeX 원본</a><a href="experiments.html">실험 결과</a></div></div>
<section class="browse" aria-labelledby="browse-title"><h2 id="browse-title">문형 찾아보기</h2><ul class="section-nav">{sections_nav}</ul></section>
<section id="patterns" aria-labelledby="patterns-title"><div class="section-heading search-heading"><h2 id="patterns-title">문형 색인</h2><p id="search-count" class="metadata" aria-live="polite">77개 항목 · 88개 용례</p></div><form class="search" role="search" action="index.html"><label for="search">문형·구범주·예문 검색</label><div class="search-input"><input id="search" name="q" type="search" autocomplete="off" placeholder="예: 명사화, NP-OBJ, 따옴표" aria-describedby="search-count"><button type="reset" id="clear-search">지우기</button></div></form><p id="no-results" hidden>일치하는 항목이 없습니다. 다른 문형이나 예문으로 검색해 보세요.</p><div id="topic-groups">{''.join(groups)}</div></section></main>'''
    write('index.html',page(TITLE,body,'index'))
    texts=[]
    for i,x in enumerate(items):
        key=x['id'];num='.'.join(str(int(q)) for q in key.split('-'));patterns=''.join('<li>'+inline(p)+'</li>' for p in x['patterns']);examples=''.join(example(e,j,len(x['examples'])) for j,e in enumerate(x['examples'],1));notes=''.join('<p class="example-note">'+inline(n)+'</p>' for n in x['notes'])
        # Codes remain available as a secondary reference, outside the main explanation.
        family=''
        if x['families']:family='<details class="families"><summary>관련 문형 코드</summary><p>'+''.join('<code>'+escape(f)+'</code> ' for f in x['families'])+'</p></details>'
        neighbors=''
        for j,lab in [(i-1,'이전 항목'),(i+1,'다음 항목')]:
            if 0<=j<len(items):neighbors+=f'<a href="guide-{items[j]["id"]}.html"><small>{lab}</small><span>{escape(items[j]["title"])}</span></a>'
        body=f'''<main class="reading" id="main"><nav class="breadcrumb" aria-label="현재 위치"><a href="index.html#patterns">문형 색인</a><span>/</span><a href="index.html#section-{x['section_id']}">{escape(x['section_title'])}</a></nav><div class="entry-title"><p class="eyebrow">{num}</p><h1>{escape(x['title'])}</h1></div><section class="patterns" aria-labelledby="forms"><h2 id="forms">문형</h2><ul>{patterns}</ul></section><section class="criterion" aria-labelledby="criterion"><h2 id="criterion">판정</h2><p>{inline(x['criteria'])}</p></section><section class="examples section" aria-labelledby="examples"><h2 id="examples">트리뱅크 용례</h2>{examples}{notes}</section>{family}<nav class="neighbors" aria-label="앞뒤 항목">{neighbors}</nav></main>'''
        write(f'guide-{key}.html',page(x['title'],body,description=plain(x['criteria'])))
        for e in x['examples']:texts.append(f"{num} {x['title']}\n{e['text']}\n{CORPUS[e['corpus']]} · {e['split']} · {e['sentence_id']} · 토큰 {e['span'][0]}–{e['span'][1]}\n{e['tree']}\n"+'\n'.join(t['analysis'] for t in e['tokens']))
    principle_links=''.join(f'<li><a href="#principle-{i}">{escape(p["title"])}</a></li>' for i,p in enumerate(content['principles'],1));ps=''.join(f'<section class="section" id="principle-{i}"><h2>{escape(p["title"])}</h2><p>{escape(p["text"])}</p></section>' for i,p in enumerate(content['principles'],1))
    write('principles.html',page('적용 원칙',f'<main class="reading" id="main"><a class="breadcrumb" href="index.html">문형 색인</a><div class="entry-title"><h1>적용 원칙</h1><p class="definition">구범주·문법 기능과 실제 문장의 계층 관계를 판정하는 기준입니다.</p></div><ul class="principle-nav">{principle_links}</ul>{ps}</main>','principles'))
    categories=[('TOP','최상위 루트','트리 전체를 하나의 루트로 묶는다.'),('S','절','주어와 술어, 내부 논항으로 이루어진 절을 표시한다.'),('NP','명사구','명사 핵과 그 수식·논항·병렬 성분을 표시한다.'),('VP','동사구','동사 술어와 그 목적어·선택된 보충어를 표시한다.'),('ADJP','형용사구','형용사 술어와 그 보충어·수식어를 표시한다.'),('ADVP','부사구','부사 수식과 접속부사, 목적 표현 등의 범위를 표시한다.'),('INTJ','감탄 표현','독립적인 감탄·응답 표현을 표시한다.'),('PRN','삽입구','괄호·삽입 표현의 범위를 표시한다.'),('LST','목록 표지','목록을 여는 표지와 해당 범위를 표시한다.'),('X','범주 미확정 구성소','명확한 범주로 확정하기 어려운 구성소를 표시한다.')]
    funcs=[('-SBJ','주어','NP-SBJ · S-SBJ'),('-OBJ','목적어','NP-OBJ · S-OBJ'),('-COMP','선택된 보충어·보어','NP-COMP · S-COMP · ADVP-COMP'),('-ADV','부가어','NP-ADV'),('-VOC','호격어','NP-VOC')]
    rows=''.join(f'<tr><th scope="row"><code>{tag}</code></th><td>{label}</td><td>{desc}</td></tr>' for tag,label,desc in categories);fs=''.join(f'<tr><th scope="row"><code>{tag}</code></th><td>{label}</td><td><code>{forms}</code></td></tr>' for tag,label,forms in funcs)
    body=f'''<main class="reading" id="main"><a class="breadcrumb" href="index.html">문형 색인</a><div class="entry-title"><h1>범주와 기능</h1><p class="definition">구범주는 구성소의 종류를, 기능 지표는 술어와의 문법적 관계를 나타냅니다.</p></div><section class="section"><h2>구범주</h2><div class="table-frame"><table><thead><tr><th>표지</th><th>범주</th><th>설명</th></tr></thead><tbody>{rows}</tbody></table></div></section><section class="section"><h2>문법 기능</h2><p>기능 지표는 구범주 뒤에 붙입니다. 예를 들어 NP-OBJ는 목적어 기능의 명사구입니다.</p><div class="table-frame"><table><thead><tr><th>지표</th><th>기능</th><th>표기</th></tr></thead><tbody>{fs}</tbody></table></div></section><section class="section"><h2>어절과 품사</h2><p>어절은 종단에, UPOS는 그 바로 위 전단말에 표시합니다. NOUN·VERB·ADJ·CCONJ 등은 품사이며 구범주와 구별합니다. 형태소 분석과 native XPOS는 각 용례에서 펼쳐 볼 수 있습니다.</p><pre><code>(VP\n  (NP-OBJ (NOUN 요청을))\n  (VERB 하는))</code></pre><p>요청을은 목적어 명사구이고, 요청을 하는 전체는 동사구입니다.</p></section><section class="section"><h2>절과 명사구의 구별</h2><p>명사 핵이 없는 절 논항은 S-SBJ·S-OBJ·S-COMP로 표시합니다. 실제 명사 핵이 있으면 NP와 그 안의 수식절·보문 관계를 보존합니다.</p><p><a href="guide-05-01.html">명사화 주어절</a> · <a href="guide-05-02.html">명사화 목적어절</a> · <a href="guide-03-01.html">명사구 내부 구조</a></p></section></main>'''
    write('notation.html',page('범주와 기능',body,'notation'))
    refs=''.join(f'<li>{escape(r["authors"])}. {r["year"]}. <a href="{escape(r["url"],quote=True)}">{escape(r["title"])}</a>. {escape(r["publication"])}.</li>' for r in content['references'])
    body=f'''<main class="reading" id="main"><a class="breadcrumb" href="index.html">문형 색인</a><div class="entry-title"><h1>자료와 참고 지침</h1></div><section class="section"><h2>지침서</h2><ul class="download-list"><li><a href="source/guidelines.pdf">한국어 통합 구구조 지침 PDF</a><span>트리 그림을 포함한 전체 지침</span></li><li><a href="source/guidelines.tex" download>TeX 원본</a><span>하나의 LaTeX 문서와 Forest 트리</span></li><li><a href="examples.txt">용례 텍스트</a><span>문장·출처·토큰 범위·괄호 표기</span></li></ul></section><section class="section"><h2>용례 읽기</h2><p>용례의 출처는 세종·KAIST·Penn Korean·KLUE로 표시합니다. 문장 ID와 토큰 범위를 함께 기록하며, 부분구조는 문장 안의 해당 구성소만 보여 줍니다. 대조 예문은 해당 분석으로 확정할 수 없는 용례를 뜻합니다.</p><p>그림의 아래층에는 어절과 UPOS를 표시합니다. 각 용례의 ‘괄호 표기와 형태소 분석’에서 같은 트리의 괄호 표기와 해당 자료의 형태소·XPOS를 확인할 수 있습니다.</p></section><section class="section"><h2>참고 지침</h2><ol class="source-list">{refs}</ol></section><section class="section"><h2>함께 보기</h2><p><a href="https://jungyeul.github.io/k-ud-deprel/">다시 쓰는 한국어 UD 주석 지침</a></p><p><a href="https://github.com/jungyeul/k-constituency-harmonisation">구구조 지침 GitHub 저장소</a></p></section></main>'''
    write('resources.html',page('자료와 참고 지침',body,'resources'));write('examples.txt','\n\n'.join(texts)+'\n')
    build_experiments(ROOT,page)
    inventory={'sections':len(sections),'entries':len(items),'examples':sum(len(x['examples']) for x in items),'source_sha256':content['source_sha256'],'pages':['index.html','principles.html','notation.html','resources.html','experiments.html']+[f'guide-{x["id"]}.html' for x in items]};write('site-manifest.json',json.dumps(inventory,ensure_ascii=False,indent=2)+'\n');print(f'Built {len(inventory["pages"])} HTML pages and verified 88 Forest SVG trees in the repository root.')
if __name__=='__main__':build()
