# 한국어 통합 구구조 지침

[온라인 지침](https://jungyeul.github.io/k-constituency-harmonisation/) · [한국어 UD 지침](https://jungyeul.github.io/k-ud-deprel/)

한국어 구범주, 문법 기능과 구성소의 계층 관계를 설명하는 지침입니다. 11개 절의 77개 문형 항목에 판정 기준과 실제 트리뱅크 용례 88개를 제공합니다. 웹페이지는 현행 주석 기준을 설명합니다.

- 문형·구범주·예문 검색
- 통합 구구조 트리와 어절 UPOS 표시
- 용례별 출처, 문장 ID, 토큰 범위와 native 형태소·XPOS
- 괄호 표기 복사, SVG 그림 저장, PDF·TeX 내려받기

용례는 세종·KAIST·Penn Korean·KLUE에서 가져온 해당 구간입니다. 전체 코퍼스를 배포하지 않으며, 각 원자료의 이용 조건은 그대로 적용됩니다. 대조 예문은 해당 분석으로 확정할 수 없는 용례로 구별합니다.

## 로컬에서 보기

Python 3.10 이상만 필요합니다. 추가 패키지나 LaTeX 재컴파일 없이 정적 웹페이지를 생성합니다.

```sh
python3 scripts/build.py
python3 scripts/check_site.py
python3 -m http.server 8000 --directory docs
```

브라우저에서 <http://localhost:8000>을 엽니다. 생성 결과인 `docs/`는 Git에 넣지 않습니다.

## 자료 구성

| 경로 | 내용 |
| --- | --- |
| `source/guidelines.tex` | 지침의 단일 LaTeX 원본 |
| `source/guidelines.pdf` | 해당 원본의 PDF |
| `content/examples.json` | 용례의 출처·범위·트리·형태소 분석 |
| `content/editorial.json` | 웹 적용 원칙과 현행 기준의 간결한 설명 |
| `content/guidelines.json` | 원본에서 추출한 문형별 웹 자료 |
| `scripts/import_guideline.py` | TeX 문형·판정·용례 주석 추출 |
| `scripts/trees.py` | 괄호 트리 읽기와 SVG 생성 |
| `scripts/build.py` | 웹페이지 생성 |
| `scripts/check_site.py` | 연결·용례 대응·그림 검증 |
| `web/` | 스타일과 검색·그림 표시 기능 |

원본과 용례를 갱신한 뒤 `build.py`와 `check_site.py`를 다시 실행합니다. 트리 그림은 저장된 괄호 트리를 직접 그리며, 생성 과정에서 구문 구조를 추정하거나 변경하지 않습니다. 용례의 종단·UPOS는 형태소 분석에 대응하는 어절·UPOS와 정확히 일치해야 합니다. TeX와 PDF를 갱신할 때에는 둘을 함께 교체합니다.

## GitHub Pages

`.github/workflows/pages.yml`이 `main`의 변경을 검증한 뒤 사이트를 배포합니다. 저장소의 **Settings → Pages → Build and deployment → Source**는 **GitHub Actions**를 선택합니다.

## 참고 지침

- Chung-Hye Han, Na-Rae Han, Eon-Suk Ko. 2001. [Bracketing Guidelines for Penn Korean TreeBank](https://repository.upenn.edu/items/06da722a-130e-4753-a3af-fffa697e8097). IRCS Technical Report 01-10, University of Pennsylvania.
- Ann Bies, Mark Ferguson, Karen Katz, Robert MacIntyre. 1995. [Bracketing Guidelines for Treebank II Style](https://svn.spraakdata.gu.se/repos/richard/pub/kl2013_web/penn-manual.pdf). Penn Treebank Project.
