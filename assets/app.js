'use strict';
const search = document.getElementById('search');
if (search) {
  const topics = [...document.querySelectorAll('.topic')];
  const groups = [...document.querySelectorAll('.topic-group')];
  const normalize = value => value.normalize('NFKC').toLocaleLowerCase('ko').replace(/\s+/gu, '');
  const index = new Map(topics.map(topic => [topic, normalize(topic.dataset.search)]));
  const apply = () => {
    const words = search.value.trim().split(/\s+/u).map(normalize).filter(Boolean);
    let count = 0;
    for (const topic of topics) {
      topic.hidden = !words.every(word => index.get(topic).includes(word));
      if (!topic.hidden) count++;
    }
    for (const group of groups) group.hidden = ![...group.querySelectorAll('.topic')].some(topic => !topic.hidden);
    document.getElementById('search-count').textContent = words.length ? `${count}개 항목` : '77개 항목 · 88개 용례';
    document.getElementById('no-results').hidden = count !== 0;
    const url = new URL(location.href);
    if (search.value.trim()) url.searchParams.set('q', search.value.trim()); else url.searchParams.delete('q');
    history.replaceState(null, '', url);
  };
  search.value = new URLSearchParams(location.search).get('q') || '';
  search.addEventListener('input', apply);
  search.form.addEventListener('submit', event => { event.preventDefault(); apply(); });
  search.form.addEventListener('reset', () => { search.value = ''; apply(); search.focus(); });
  apply();
}
for (const button of document.querySelectorAll('[data-fit]')) {
  button.addEventListener('click', () => {
    const frame = document.getElementById(button.dataset.fit);
    const fit = frame.classList.toggle('fit');
    button.setAttribute('aria-pressed', String(fit));
    button.textContent = fit ? '원래 크기' : '전체 보기';
  });
}
for (const button of document.querySelectorAll('[data-copy]')) {
  button.addEventListener('click', async () => {
    const text = document.getElementById(button.dataset.copy).textContent;
    try {
      await navigator.clipboard.writeText(text);
      button.textContent = '복사됨';
      setTimeout(() => { button.textContent = '복사'; }, 1500);
    } catch {
      const range = document.createRange();
      range.selectNodeContents(document.getElementById(button.dataset.copy));
      const selection = window.getSelection(); selection.removeAllRanges(); selection.addRange(range);
      button.textContent = '텍스트 선택됨';
    }
  });
}
