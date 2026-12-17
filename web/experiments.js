'use strict';
(() => {
  const data = document.querySelector('#experiment-data');
  if (!data) return;
  const records = JSON.parse(data.textContent);
  const byKey = new Map(records.map(row => [[row.corpus, row.condition, row.system].join('|'), row]));
  const corpora = ['sejong', 'kaist', 'penn'];
  const choice = document.querySelector('#evaluation-metric');
  const controls = document.querySelector('#metric-controls');
  const fixed = n => n.toFixed(2);
  const signed = n => `${n >= 0 ? '+' : ''}${fixed(n)}`;
  function update() {
    const metric = choice.value;
    const score = (corpus, condition, method) => byKey.get([corpus, condition, method].join('|')).scores[metric].f1;
    const average = (condition, method) => corpora.reduce((n, c) => n + score(c, condition, method), 0) / corpora.length;
    document.querySelectorAll('[data-score]').forEach(cell => {cell.textContent = fixed(byKey.get(cell.dataset.score).scores[metric].f1);});
    document.querySelectorAll('[data-difference]').forEach(cell => {
      const [c, m] = cell.dataset.difference.split('|');
      cell.textContent = signed(score(c, 'harmonised-pooled', m) - score(c, 'harmonised-single', m));
    });
    document.querySelectorAll('[data-average]').forEach(cell => {cell.textContent = fixed(average(...cell.dataset.average.split('|')));});
    document.querySelectorAll('[data-average-difference]').forEach(cell => {
      const m = cell.dataset.averageDifference;
      cell.textContent = signed(average('harmonised-pooled', m) - average('harmonised-single', m));
    });
    document.querySelectorAll('[data-summary-difference]').forEach(cell => {
      const m = cell.dataset.summaryDifference;
      cell.replaceChildren(document.createTextNode(signed(average('harmonised-pooled', m) - average('harmonised-single', m))));
      const unit = document.createElement('small'); unit.textContent = ' F1점'; cell.append(unit);
    });
    const punctuation = metric.startsWith('jp_') ? '문장부호 포함' : '문장부호 제외';
    const functions = metric.includes('without_functions') ? '문법 기능 제외' : '문법 기능 포함';
    document.querySelector('#metric-note').textContent = `${metric.startsWith('jp_') ? 'JP-EVALB' : 'EVALB'} · ${punctuation} · ${functions}`;
  }
  choice.addEventListener('change', update);
  controls.hidden = false;
  update();
})();
