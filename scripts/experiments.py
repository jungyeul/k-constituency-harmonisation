"""Render the frozen final experiment tables without redistributing treebank data."""
import csv
import io
import json
from html import escape

CORPORA = {'sejong': '세종', 'kaist': 'KAIST', 'penn': 'Penn Korean'}
CONDITIONS = {'source-specific': '원본 구조', 'harmonised-single': '통합 · 단독 학습', 'harmonised-pooled': '통합 · 공동 학습'}
METRICS = {
    'evalb_with_functions': 'EVALB · 문법 기능 포함',
    'evalb_without_functions': 'EVALB · 문법 기능 제외',
    'jp_evalb_with_functions': 'JP-EVALB · 문법 기능 포함',
    'jp_evalb_without_functions': 'JP-EVALB · 문법 기능 제외',
}
DEFAULT = 'evalb_with_functions'


def build_experiments(root, page):
    data = json.loads((root / 'content/experiments.json').read_text())
    records = data['results']
    lookup = {(r['corpus'], r['condition'], r['system']): r for r in records}
    assert set(lookup) == {(c, q, m) for c in CORPORA for q in CONDITIONS for m in ('td', 'bu')}
    assert len(records) == 18
    assert all(r['seed'] == 1111 and r['training_passes'] == 10 for r in records)
    assert data['verification']['mlp_predictions_and_references_verified']
    for r in records:
        for score in r['scores'].values():
            assert abs(score['f1'] - 200 * score['matched'] / (score['gold'] + score['predicted'])) < 1e-10
    dest = root / 'results'
    dest.mkdir(exist_ok=True)
    (dest / 'final-v12.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    output = io.StringIO(newline='')
    columns = ['corpus', 'condition', 'system', 'seed', 'training_passes', 'checkpoint_epoch', 'sentences', 'evaluation', 'matched', 'gold', 'predicted', 'precision', 'recall', 'f1']
    writer = csv.DictWriter(output, fieldnames=columns)
    writer.writeheader()
    for r in records:
        for metric in METRICS:
            writer.writerow({**{k: r[k] for k in columns[:7]}, 'evaluation': metric, **r['scores'][metric]})
    (dest / 'final-v12.csv').write_text(output.getvalue(), encoding='utf-8')

    def value(c, q, m):
        return lookup[c, q, m]['scores'][DEFAULT]['f1']

    def cell(c, q, m):
        return f'<td data-score="{c}|{q}|{m}">{value(c, q, m):.2f}</td>'

    def delta(c, m):
        difference = value(c, 'harmonised-pooled', m) - value(c, 'harmonised-single', m)
        return f'<td data-difference="{c}|{m}">{difference:+.2f}</td>'

    rows = []
    for c, name in CORPORA.items():
        cells = ''.join(cell(c, 'harmonised-single', m) + cell(c, 'harmonised-pooled', m) + delta(c, m) for m in ('td', 'bu'))
        rows.append(f'<tr><th scope="row">{name}</th>{cells}</tr>')
    avg = ''
    for m in ('td', 'bu'):
        means = {q: sum(value(c, q, m) for c in CORPORA) / 3 for q in ('harmonised-single', 'harmonised-pooled')}
        avg += ''.join(f'<td data-average="{q}|{m}">{v:.2f}</td>' for q, v in means.items())
        avg += f'<td data-average-difference="{m}">{means["harmonised-pooled"] - means["harmonised-single"]:+.2f}</td>'
    rows.append(f'<tr class="average-row"><th scope="row">3개 자료 평균</th>{avg}</tr>')
    baselines = ''.join(f'<tr><th scope="row">{name}</th>' + ''.join(cell(c, 'source-specific', m) for m in ('td', 'bu')) + '</tr>' for c, name in CORPORA.items())
    checkpoints = ''.join(f'<tr><th scope="row">{CORPORA[r["corpus"]]}</th><td>{CONDITIONS[r["condition"]]}</td><td>{r["system"].upper()}</td><td>{r["checkpoint_epoch"]}</td></tr>' for r in records)
    options = ''.join(f'<option value="{key}">{label}</option>' for key, label in METRICS.items())
    summary = []
    for m in ('td', 'bu'):
        change = sum(value(c, 'harmonised-pooled', m) - value(c, 'harmonised-single', m) for c in CORPORA) / 3
        summary.append(f'<div><dt>{m.upper()} 평균 변화</dt><dd data-summary-difference="{m}">{change:+.2f}<small> F1점</small></dd></div>')
    public = json.dumps(records, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    body = f'''<main class="reading experiment-page" id="main">
<a class="breadcrumb" href="index.html">한국어 통합 구구조 지침</a>
<div class="entry-title"><p class="eyebrow">Final parsing results · v12</p><h1>통합 구구조 실험 결과</h1><p class="definition">세종·KAIST·Penn Korean을 같은 구구조 체계로 변환한 뒤, 자료별 단독 학습과 세 자료의 공동 학습을 비교했습니다.</p><p class="metadata">최종 평가 2026-12-16 · 결과 검증 2026-12-17 · seed 1111 · 전체 학습 자료 10회</p></div>
<nav class="experiment-nav" aria-label="실험 결과 목차"><a href="#harmonised-results">통합 학습 결과</a><a href="#source-results">원본 구조 결과</a><a href="#protocol">실험 설정</a><a href="#downloads">결과 내려받기</a></nav>
<section class="section" id="harmonised-results"><h2>통합 구구조: 단독 학습과 공동 학습</h2><p>TD는 하향식, BU는 상향식 구구조 파서입니다. 공동 학습에서는 세 자료의 학습 문장을 합치고, TD 모델 하나와 BU 모델 하나로 각 시험 자료를 평가합니다.</p>
<div class="metric-controls" id="metric-controls" hidden><label for="evaluation-metric">평가 기준</label><select id="evaluation-metric">{options}</select></div>
<p id="metric-note" class="metadata" role="status" aria-live="polite">EVALB · 문장부호 제외 · 문법 기능 포함</p>
<dl class="result-summary">{''.join(summary)}</dl>
<div class="table-frame" tabindex="0" role="region" aria-label="통합 구구조 F1 결과, 작은 화면에서는 가로 이동 가능"><table class="result-table"><caption>시험 자료의 labeled F1 (%) · 변화 = 공동 학습 − 단독 학습</caption><thead><tr><th scope="col" rowspan="2">자료</th><th scope="colgroup" colspan="3">TD</th><th scope="colgroup" colspan="3">BU</th></tr><tr><th scope="col">단독</th><th scope="col">공동</th><th scope="col">변화</th><th scope="col">단독</th><th scope="col">공동</th><th scope="col">변화</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<p class="metadata">평균은 세 자료의 F1을 같은 비중으로 평균한 값입니다. 변화는 반올림 전 점수에서 계산합니다. 한 seed의 결과이며 통계적 유의성을 검정하지 않았습니다.</p></section>
<section class="section" id="source-results"><h2>원본 구구조의 기준 결과</h2><p>동일한 형태소 입력과 고정된 예측 품사를 사용해 각 자료의 원본 구구조를 학습했습니다. 원본 조건과 통합 조건은 서로 다른 참조 구조를 평가하므로, 두 조건 사이의 점수 차이를 변환의 개선·악화로 직접 해석할 수 없습니다.</p>
<div class="table-frame"><table><caption>자료별 원본 구조의 시험 F1 (%) · 위에서 선택한 평가 기준 적용</caption><thead><tr><th scope="col">자료</th><th scope="col">TD</th><th scope="col">BU</th></tr></thead><tbody>{baselines}</tbody></table></div></section>
<section class="section" id="protocol"><h2>실험 설정</h2>
<div class="table-frame"><table><caption>파서 학습·평가에 사용한 문장 수</caption><thead><tr><th scope="col">자료</th><th scope="col">Train</th><th scope="col">Dev</th><th scope="col">Test</th></tr></thead><tbody><tr><th scope="row">세종</th><td>32,425</td><td>4,054</td><td>4,051</td></tr><tr><th scope="row">KAIST</th><td>23,010</td><td>2,066</td><td>2,287</td></tr><tr><th scope="row">Penn Korean</th><td>3,870</td><td>428</td><td>685</td></tr><tr class="average-row"><th scope="row">합계</th><td>59,305</td><td>6,548</td><td>7,023</td></tr></tbody></table></div>
<ul class="protocol-list"><li><strong>입력과 품사.</strong> 주어진 형태소와 native XPOS 예측을 사용합니다. 세 자료의 POS 모델을 고정하고, 같은 자료의 TD·BU와 구조별 비교 조건에서 해당 품사 예측을 공유합니다. 공동 파서는 자료별 native 품사 앞에 출처 표지를 붙여 사용합니다.</li>
<li><strong>학습.</strong> 원본 6개, 통합 단독 6개, 통합 공동 2개로 총 14개 파서를 학습했습니다. seed는 1111, 각 파서의 학습은 전체 자료 10회이며 조기 종료나 추가 학습은 없습니다.</li>
<li><strong>모델 선택.</strong> 원본·단독 모델은 해당 자료의 개발 F1으로 선택합니다. 공동 모델은 세 개발 자료 F1의 산술평균으로 하나의 체크포인트를 선택하고 세 시험 자료에 공통으로 적용합니다. 동률이면 먼저 나온 체크포인트를 선택합니다. 시험 점수로 모델을 선택하지 않습니다.</li>
<li><strong>평가.</strong> 예측을 어절 단위로 투사한 뒤 labeled bracket F1을 구합니다. POS 전단말과 관리용 최상위 노드는 제외합니다. EVALB는 문장부호를 제외하고, JP-EVALB는 문장부호를 포함합니다. 문법 기능 제외 조건에서는 NP-SBJ·NP-OBJ 등을 NP로 평가합니다.</li>
<li><strong>분할.</strong> 개발·시험 분할은 유지합니다. 정해진 표면형 중복 규칙에 따라 학습에서만 세종 56문장과 Penn 7문장을 제외했습니다. 이 비교에는 KLUE를 포함하지 않습니다.</li>
<li><strong>자료 판.</strong> 구구조 기준은 <code>k-synt-guide-v12</code>입니다. <code>v12b</code>는 동일 자료의 native 9열 표현으로, 이 실험의 형태소·구구조·파서 입력은 그대로 유지됩니다.</li></ul>
<details class="analysis"><summary>개발 자료로 선택한 체크포인트 보기</summary><p class="metadata">회차는 전체 학습 자료를 지난 횟수입니다. 공동 TD·BU의 각 모델은 세 자료에 같은 10회차 체크포인트를 사용합니다.</p><div class="table-frame"><table><thead><tr><th scope="col">평가 자료</th><th scope="col">학습 조건</th><th scope="col">파서</th><th scope="col">선택 회차</th></tr></thead><tbody>{checkpoints}</tbody></table></div></details></section>
<section class="section" id="downloads"><h2>최종 결과 내려받기</h2><p>18개 평가 조합을 네 가지 평가 기준으로 정리했습니다. JSON과 CSV에는 반올림 전 점수, 정답·예측·일치 구성소 수, 선택 회차가 포함됩니다. JSON에는 입력·예측 파일의 SHA-256도 기록되어 있습니다.</p><ul class="download-list"><li><a href="results/final-v12.csv" download>전체 결과 CSV</a><span>72행 · 18개 평가 조합 × 4개 평가 기준</span></li><li><a href="results/final-v12.json" download>전체 결과 JSON</a><span>평가 설정 · 점수 · 입력 및 예측 파일 해시</span></li></ul><p class="metadata">다운로드 자료는 집계 결과입니다. 트리뱅크 문장과 모델 파일은 포함하지 않습니다.</p></section>
<script type="application/json" id="experiment-data">{public}</script><script src="assets/experiments.js" defer></script></main>'''
    (root / 'experiments.html').write_text(page('통합 구구조 실험 결과', body, 'experiments', '세종·KAIST·Penn Korean 통합 구구조의 최종 단독·공동 학습 결과와 평가 설정.'), encoding='utf-8')
    return 'experiments.html'
