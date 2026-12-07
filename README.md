# 한국어 통합 구구조 지침

[온라인 지침](https://jungyeul.github.io/k-constituency-harmonisation/) · [한국어 UD 지침](https://jungyeul.github.io/k-ud-deprel/)

한국어 구범주, 문법 기능과 구성소의 계층 관계를 설명하는 지침입니다. 11개 절의 77개 문형 항목에 판정 기준과 실제 트리뱅크 용례 88개를 제공합니다.

- 문형·구범주·예문 검색
- 통합 구구조 트리와 어절 UPOS 표시
- 용례별 출처, 문장 ID, 토큰 범위와 native 형태소·XPOS
- 괄호 표기 복사, SVG 그림 저장, PDF·TeX 내려받기

용례는 세종·KAIST·Penn Korean·KLUE에서 가져온 해당 구간입니다. 각 원자료의 이용 조건은 그대로 적용됩니다. 대조 예문은 해당 분석으로 확정할 수 없는 용례로 구별합니다.

## GitHub Pages

[K-UD 지침 저장소](https://github.com/jungyeul/k-ud-deprel)와 같이 HTML 페이지를 저장소 최상위에 보관하고 직접 게시합니다.

저장소의 **Settings → Pages → Build and deployment**에서 다음을 선택합니다.

- **Source:** Deploy from a branch
- **Branch:** main
- **Folder:** / (root)

**Save**를 누르면 저장소의 `index.html`이 사이트 첫 페이지로 게시됩니다.

## 지침 갱신

Python 3.10 이상으로 웹페이지를 생성하고 검사합니다.

```sh
python3 scripts/build.py
python3 scripts/check_site.py
```

생성된 HTML·CSS·JavaScript·SVG 파일과 갱신한 원본 자료를 함께 커밋합니다. GitHub Pages는 저장된 정적 파일을 게시합니다.

로컬에서 확인하려면 다음 명령을 실행한 뒤 <http://127.0.0.1:8000>을 엽니다.

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

## 자료 구성

| 경로 | 내용 |
| --- | --- |
| `index.html` | 문형 색인과 검색 |
| `guide-*.html` | 문형별 판정 기준과 실제 용례 |
| `principles.html` | 적용 원칙 |
| `notation.html` | 구범주와 문법 기능 |
| `resources.html` | 지침서와 참고 자료 |
| `assets/` | 스타일·검색 기능·트리 SVG |
| `source/guidelines.tex` | 지침의 단일 LaTeX 원본 |
| `source/guidelines.pdf` | 해당 원본의 PDF |
| `content/examples.json` | 용례의 출처·범위·트리·형태소 분석 |
| `content/editorial.json` | 웹 적용 원칙과 현행 기준의 간결한 설명 |
| `content/guidelines.json` | 원본에서 추출한 문형별 웹 자료 |
| `scripts/` | 문형 추출, 웹페이지·트리 생성과 검증 |
| `web/` | CSS·JavaScript 원본 |

트리 그림은 저장된 괄호 트리를 직접 그립니다. 생성 과정에서 구문 구조를 추정하거나 변경하지 않습니다. 용례의 종단·UPOS는 해당 어절·UPOS 정보와 정확히 일치해야 합니다. TeX와 PDF를 갱신할 때에는 둘을 함께 교체합니다.

## 참고 지침

- Chung-Hye Han, Na-Rae Han, Eon-Suk Ko. 2001. [Bracketing Guidelines for Penn Korean TreeBank](https://repository.upenn.edu/items/06da722a-130e-4753-a3af-fffa697e8097). IRCS Technical Report 01-10, University of Pennsylvania.
- Ann Bies, Mark Ferguson, Karen Katz, Robert MacIntyre. 1995. [Bracketing Guidelines for Treebank II Style](https://svn.spraakdata.gu.se/repos/richard/pub/kl2013_web/penn-manual.pdf). Penn Treebank Project.
