const apiBase = "";
const queryInput = document.getElementById('query-input');
const queryBtn = document.getElementById('query-btn');
const statusDiv = document.getElementById('status');
const historyEl = document.getElementById('history');
const reportView = document.getElementById('report-view');

async function fetchReports(){
  const res = await fetch('/reports');
  const data = await res.json();
  historyEl.innerHTML = '';
  data.forEach(r => {
    const li = document.createElement('li');
    li.textContent = `${r.title || r.query} — ${new Date(r.created_at).toLocaleString()}`;
    if((r.title||'').toLowerCase().startsWith('processing')){
      li.style.fontStyle = 'italic';
      li.style.opacity = '0.7';
    }
    li.onclick = () => loadReport(r.id);
    historyEl.appendChild(li);
  });
}

async function loadReport(id){
  const res = await fetch(`/report/${id}`);
  const data = await res.json();
  reportView.innerHTML = `<h3>${data.title}</h3><p>${data.summary.replace(/\n/g,'<br>')}</p><h4>Sources</h4><ul>${data.sources.map(s=>`<li><a href="${s.url}" target="_blank">${s.title||s.url}</a> — ${s.snippet}</li>`).join('')}</ul>`;
}

queryBtn.onclick = async () => {
  const q = queryInput.value.trim();
  if(!q) return;
  statusDiv.textContent = 'Submitting query...';
  await fetch('/query', {method:'POST',headers:{'Content-Type':'application/json'}, body: JSON.stringify({query:q})});
  statusDiv.textContent = 'Processing in background. Refreshing history...';
  setTimeout(fetchReports, 2000);
}

fetchReports();
setInterval(fetchReports, 5000);
