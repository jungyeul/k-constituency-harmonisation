# 한국어 통합 구구조 지침

[온라인 지침](https://jungyeul.github.io/k-constituency-harmonisation/) · [최종 실험 결과](https://jungyeul.github.io/k-constituency-harmonisation/experiments.html) · [한국어 UD 지침](https://jungyeul.github.io/k-ud-deprel/)

한국어 구범주, 문법 기능과 구성소의 계층 관계를 설명하는 지침입니다. 11개 절의 77개 문형 항목에 판정 기준과 실제 트리뱅크 용례 88개를 제공합니다.

- 문형·구범주·예문 검색
- 통합 구구조 트리와 어절 UPOS 표시
- 용례별 출처, 문장 ID, 토큰 범위와 native 형태소·XPOS
- 괄호 표기 복사, SVG 그림 저장, PDF·TeX 내려받기

용례는 세종·KAIST·Penn Korean·KLUE에서 가져온 해당 구간입니다. 각 원자료의 이용 조건은 그대로 적용됩니다. 대조 예문은 해당 분석으로 확정할 수 없는 용례로 구별합니다.


## 자료 구성

| 경로 | 내용 |
| --- | --- |
| `index.html` | 문형 색인과 검색 |
| `guide-*.html` | 문형별 판정 기준과 실제 용례 |
| `principles.html` | 적용 원칙 |
| `notation.html` | 구범주와 문법 기능 |
| `resources.html` | 지침서와 참고 자료 |
| `experiments.html` | v12 최종 실험 결과와 평가 설정 |
| `content/experiments.json` | 검증된 18개 최종 평가 기록 |
| `results/final-v12.{json,csv}` | 점수·구성소 수·선택 회차 내려받기 |
| `assets/` | 스타일·검색 기능·트리 SVG |
| `source/guidelines.tex` | 지침의 단일 LaTeX 원본 |
| `source/guidelines.pdf` | 해당 원본의 PDF |
| `content/examples.json` | 용례의 출처·범위·트리·형태소 분석 |
| `content/editorial.json` | 웹 적용 원칙과 현행 기준의 간결한 설명 |
| `content/guidelines.json` | 원본에서 추출한 문형별 웹 자료 |
| `scripts/` | 문형 추출, 웹페이지·Forest SVG 생성과 검증 |
| `requirements-render.txt` | 그림 재생성에 사용하는 Python 의존성 |
| `web/` | CSS·JavaScript 원본 |


