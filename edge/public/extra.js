const el = (tag, text, parent) => { const n = document.createElement(tag); n.textContent = text; parent.append(n); return n; };
el('style', '#lab,.card{background:#ffffff0a;border:1px solid #ffffff22;border-radius:20px;padding:20px;backdrop-filter:blur(12px)}meter{width:100%;height:18px}.agent{border-left:2px solid #3fd8ff;padding:6px 12px;margin:8px 0;animation:in .4s both}@keyframes in{from{opacity:0;translate:-8px}}input:not([type]){width:100%;padding:12px;border-radius:10px;border:1px solid #fff4;background:#0f1626;color:#fff;margin-bottom:8px}@media(prefers-reduced-motion:reduce){.agent{animation:none}}', document.head);

let model;
window.vfx = (c, out, canvas) => {
  el('meter', '', out).value = c.suspicion;
  el('h2', 'Agent trail', out);
  c.trace.forEach(([name, note], i) => { const d = el('div', '', out); d.className = 'agent'; d.style.animationDelay = i * 0.15 + 's'; el('b', name, d); el('div', note, d); });
  const b = el('button', 'Run on-device AI detector (large first download)', out), res = el('p', '', out);
  b.onclick = async () => {
    b.disabled = true; res.textContent = 'Loading model…';
    try {
      if (!model) {
        const { pipeline } = await import('https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.7.5');
        const id = 'onnx-community/ai-image-detect-distilled-ONNX';
        model = await pipeline('image-classification', id).catch(() => pipeline('image-classification', id, { dtype: 'fp32' }));
      }
      const scores = await model(canvas.toDataURL('image/png'));
      res.textContent = 'Model opinion (uncalibrated): ' + scores.map(s => `${s.label} ${Math.round(s.score * 100)}%`).join(', ');
    } catch (e) { res.textContent = 'Model failed to load: ' + e.message; b.disabled = false; }
  };
};

const box = el('section', '', document.querySelector('main')); box.className = 'card';
el('h2', 'Ask the forensics guide', box);
const q = el('input', '', box); q.placeholder = 'Why can a screenshot look edited?'; q.maxLength = 300;
const go = el('button', 'Ask', box), ans = el('p', '', box);
go.onclick = async () => {
  ans.textContent = 'Searching…';
  try {
    const r = await fetch('/api/ask', { method: 'POST', body: JSON.stringify({ question: q.value }) }), d = await r.json();
    ans.textContent = r.ok ? `${d.answer} (Retrieved: ${d.sources.join(', ') || 'none'})` : d.error;
  } catch { ans.textContent = 'Could not reach the server. Try again.'; }
};
