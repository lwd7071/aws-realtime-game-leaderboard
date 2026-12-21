// Run on the S3 leaderboard before starting the load. Call window.exportWeek3Samples() after the observation window.
(() => {
  const body = document.querySelector('#players');
  const generated = document.querySelector('#generated-at');
  if (!body || !generated) throw new Error('Open the Top 10 website before installing the observer.');

  const previous = window.week3Observer;
  if (previous) previous.disconnect();
  const samples = new Map();

  function record() {
    const observedAtMs = Date.now();
    const generatedAtMs = Date.parse(generated.dateTime);
    for (const row of body.querySelectorAll('[data-update-id]')) {
      const id = row.dataset.updateId;
      if (id.startsWith('load-w3-probe-') && !samples.has(id)) {
        samples.set(id, {
          updateId: id,
          observedAtMs,
          generatedAtMs: Number.isFinite(generatedAtMs) ? generatedAtMs : '',
        });
      }
    }
  }

  window.week3Observer = new MutationObserver(record);
  window.week3Observer.observe(body, {childList: true});
  window.exportWeek3Samples = () => {
    const rows = [['updateId', 'observedAtMs', 'generatedAtMs']];
    for (const sample of samples.values()) {
      rows.push([sample.updateId, sample.observedAtMs, sample.generatedAtMs]);
    }
    const link = document.createElement('a');
    const url = URL.createObjectURL(new Blob([rows.map(row => row.join(',')).join('\n') + '\n'],
      {type: 'text/csv'}));
    link.href = url;
    link.download = 'week3-browser-samples.csv';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
})();
