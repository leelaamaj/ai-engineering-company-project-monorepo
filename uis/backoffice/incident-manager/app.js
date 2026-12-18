const $ = (id) => document.getElementById(id);
const translations = {
  home: ['Home','Inicio'], manager: ['Incident Manager','Gestor de incidencias'], intro: ['Register, track and resolve operational incidents across TrackFlow.','Registra, supervisa y resuelve las incidencias operativas de TrackFlow.'],
  signin: ['Sign in','Iniciar sesión'], logout: ['Sign out','Cerrar sesión'], email: ['Email','Correo electrónico'], password: ['Password','Contraseña'], register: ['Register incident','Registrar incidencia'], listing: ['Incident list','Lista de incidencias'], summary: ['Summary','Resumen'], required: ['All fields are required. ID and timestamps are assigned automatically.','Todos los campos son obligatorios. El ID y las fechas se asignan automáticamente.'],
  title: ['Title','Título'], description: ['Description','Descripción'], category: ['Category','Categoría'], origin: ['Origin','Origen'], branch: ['Branch','Sede'], status: ['Status','Estado'], create: ['Create incident','Crear incidencia'], created: ['Created','Creada'], updated: ['Updated','Actualizada'], retry: ['Retry','Reintentar'], all: ['All','Todos'], choose: ['Choose…','Seleccionar…'],
  missing: ['This field is required.','Este campo es obligatorio.'], invalid: ['Enter a valid value.','Introduce un valor válido.'], saving: ['Creating incident…','Creando incidencia…'], saved: ['Incident created successfully.','Incidencia creada correctamente.'], error: ['Something went wrong. Please try again.','Ocurrió un error. Inténtalo de nuevo.'], failed: ['Could not load incidents. Retry.','No se pudieron cargar las incidencias. Reintenta.'], empty: ['No incidents match the current filters.','No hay incidencias que coincidan con los filtros.'], loading: ['Loading…','Cargando…'], updatedStatus: ['Status updated.','Estado actualizado.'], updateFailed: ['The status could not be updated. Please try again.','No se pudo actualizar el estado. Inténtalo de nuevo.'], loginFailed: ['Could not sign in. Check your credentials and try again.','No se pudo iniciar sesión. Comprueba tus credenciales.'], total: ['Total incidents','Total de incidencias'], count: ['incidents','incidencias'],
};
const choices = {
  status: {open:['Open','Abierta'],in_progress:['In progress','En curso'],resolved:['Resolved','Resuelta'],discarded:['Discarded','Descartada']},
  origin: {customer:['Customer','Cliente'],branch:['Branch','Sede'],internal:['Internal','Interna']},
  branch: {central:['Central','Central'],la_warehouse:['Los Angeles — Warehouse','Los Ángeles — Almacén'],la_office:['Los Angeles — Office','Los Ángeles — Oficina'],zaragoza_warehouse:['Zaragoza — Warehouse','Zaragoza — Almacén'],zaragoza_office:['Zaragoza — Office','Zaragoza — Oficina']},
  category: {lost_parcel:['Lost parcel','Paquete perdido'],delivery_failure:['Delivery failure','Fallo de entrega'],inventory_discrepancy:['Inventory discrepancy','Discrepancia de inventario'],carrier_issue:['Carrier issue','Problema de transportista'],returns_issue:['Returns issue','Problema de devoluciones'],warehouse_incident:['Warehouse incident','Incidencia de almacén'],system_failure:['System failure','Fallo de sistema'],client_complaint:['Client complaint','Queja de cliente'],other:['Other','Otro']},
};
const transitions = {open:['in_progress','discarded'],in_progress:['resolved','discarded'],resolved:[],discarded:[]};
const fields = ['title','description','category','status','origin','branch'];
let language = localStorage.getItem('trackflow.incidentLanguage') === 'es' ? 1 : 0;
let token = localStorage.getItem('trackflow.accessToken');
let listVersion = 0, summaryVersion = 0;
let records = [], metrics = null;
const t = (key) => translations[key]?.[language] ?? key;
const label = (field, value) => choices[field][value]?.[language] ?? value;
function message(id, key) { const target = $(id); target.dataset.message = key; target.textContent = key ? t(key) : ''; }
function selectOptions(select, field, placeholder, allowed = Object.keys(choices[field])) {
  const previous = select.value;
  const options = allowed.map((value) => new Option(label(field,value),value));
  if (placeholder) options.unshift(new Option(t(placeholder),''));
  select.replaceChildren(...options);
  if ([...select.options].some((option) => option.value === previous)) select.value = previous;
}
function localize() {
  document.documentElement.lang = language ? 'es' : 'en';
  $('language').textContent = language ? 'English' : 'Español';
  document.querySelectorAll('[data-text]').forEach((node) => { node.textContent = t(node.dataset.text); });
  document.querySelectorAll('[data-message]').forEach((node) => { node.textContent = t(node.dataset.message) || ''; });
  for (const field of Object.keys(choices)) {
    selectOptions($(field), field, field === 'status' ? '' : 'choose');
    selectOptions($(`filter-${field}`), field, 'all');
  }
  if (!$('incident-table').hidden) renderList(records);
  if (metrics) renderSummary(metrics);
}
function showWorkspace(active) { $('signin').hidden = active; $('workspace').hidden = !active; $('logout').hidden = !active; }
function signout() { token = null; localStorage.removeItem('trackflow.accessToken'); ++listVersion; ++summaryVersion; showWorkspace(false); }
async function api(path, options = {}) {
  const requestToken = token;
  const response = await fetch(path, {...options, headers: {...options.headers, Authorization:`Bearer ${requestToken}`}, cache:'no-store'});
  if (response.status === 401 && token === requestToken) signout();
  return response;
}
async function start() {
  if (!token) return;
  try { if (!(await api('/auth/me')).ok) return; showWorkspace(true); await Promise.all([loadList(),loadSummary()]); }
  catch { message('login-error','error'); }
}
$('login-form').addEventListener('submit', async (event) => {
  event.preventDefault(); const button = event.target.querySelector('button'); button.disabled = true; message('login-error','');
  try {
    const response = await fetch('/auth/login',{method:'POST',body:new URLSearchParams(new FormData(event.target))});
    if (!response.ok) throw Error(); token = (await response.json()).access_token;
    localStorage.setItem('trackflow.accessToken',token); event.target.reset(); await start();
  } catch { message('login-error','loginFailed'); } finally { button.disabled = false; }
});
$('logout').addEventListener('click',signout);
$('language').addEventListener('click',() => { language = 1-language; localStorage.setItem('trackflow.incidentLanguage',language ? 'es' : 'en'); localize(); });
function fieldError(field, key) { $(field).setAttribute('aria-invalid',String(Boolean(key))); message(`${field}-error`,key); }
function highlightBranch() { $('branch-wrap').classList.toggle('highlight',$('origin').value === 'branch'); }
$('origin').addEventListener('change',highlightBranch);
$('incident-form').addEventListener('submit', async (event) => {
  event.preventDefault(); message('form-message',''); const data = Object.fromEntries(new FormData(event.target));
  fields.forEach((field) => fieldError(field,'')); const missing = fields.filter((field) => !data[field]?.trim());
  if (missing.length) { missing.forEach((field) => fieldError(field,'missing')); $(missing[0]).focus(); return; }
  $('submit').disabled = true; event.target.setAttribute('aria-busy','true'); message('form-message','saving');
  try {
    const response = await api('/api/incidents',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
    if (response.status === 400) {
      const error = await response.json(); const failures = error.errors || [error];
      failures.forEach(({field}) => { if (fields.includes(field)) fieldError(field,'invalid'); });
      message('form-message','error'); return;
    }
    if (!response.ok) throw Error(); event.target.reset(); highlightBranch(); message('form-message','saved'); await Promise.all([loadList(),loadSummary()]);
  } catch { message('form-message','error'); }
  finally { $('submit').disabled = false; event.target.removeAttribute('aria-busy'); }
});
function cell(text) { const item = document.createElement('td'); item.textContent = text; return item; }
function renderList(rows) {
  const date = new Intl.DateTimeFormat(language ? 'es-ES' : 'en-US',{dateStyle:'medium',timeStyle:'short'});
  $('incident-rows').replaceChildren(...rows.map((row) => {
    const tr = document.createElement('tr'); const title = cell(row.title); const details = document.createElement('details'); const description = document.createElement('summary'); description.textContent = t('description'); const body = document.createElement('p'); body.textContent = row.description; details.append(description,body); title.append(details);
    const state = cell(''); const select = document.createElement('select'); select.setAttribute('aria-label',`${t('status')}: ${row.title}`);
    selectOptions(select,'status','',[row.status,...transitions[row.status]]); select.value = row.status; select.disabled = !transitions[row.status].length;
    select.addEventListener('change', async () => {
      const next = select.value; const previous = row.status; select.disabled = true;
      try {
        const response = await api(`/api/incidents/${row.id}/status`,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({status:next})});
        if (!response.ok) throw Error(); await Promise.all([loadList(),loadSummary()]); message('list-message','updatedStatus');
      } catch { select.value = previous; select.disabled = false; message('list-message','updateFailed'); }
    }); state.append(select);
    tr.append(title,cell(label('branch',row.branch)),cell(label('category',row.category)),cell(label('origin',row.origin)),state,cell(date.format(new Date(row.created_at))),cell(date.format(new Date(row.updated_at)))); return tr;
  }));
}
async function loadList() {
  const version = ++listVersion; message('list-message','loading'); $('retry-list').hidden = true; $('incident-table').hidden = true;
  const params = new URLSearchParams(); for (const field of Object.keys(choices)) { const value = $(`filter-${field}`).value; if (value) params.set(field,value); }
  try {
    const response = await api(`/api/incidents?${params}`); if (!response.ok) throw Error(); const rows = await response.json(); if (version !== listVersion) return;
    records = rows; renderList(rows); $('incident-table').hidden = !rows.length; message('list-message',rows.length ? '' : 'empty');
  } catch { if (version === listVersion) { message('list-message','failed'); $('retry-list').hidden = false; } }
}
function renderSummary(summary) {
  const total = document.createElement('div'); total.className = 'metric-card total-card'; const heading = document.createElement('h3'); heading.textContent = t('total'); const count = document.createElement('strong'); count.textContent = summary.total; total.append(heading,count);
  const cards = Object.keys(choices).map((field) => {
    const card = document.createElement('div'); card.className = 'metric-card'; const title = document.createElement('h3'); title.textContent = t(field); const list = document.createElement('ul');
    list.replaceChildren(...Object.entries(summary[`by_${field}`]).map(([value,number]) => { const item = document.createElement('li'); const name = document.createElement('span'); name.textContent = label(field,value); const amount = document.createElement('strong'); amount.textContent = number; item.append(name,amount); return item; })); card.append(title,list); return card;
  }); $('metrics').replaceChildren(total,...cards);
}
async function loadSummary() {
  const version = ++summaryVersion; message('summary-message','loading'); $('retry-summary').hidden = true;
  try { const response = await api('/api/incidents/summary'); if (!response.ok) throw Error(); const result = await response.json(); if (version !== summaryVersion) return; metrics = result; renderSummary(result); message('summary-message',''); }
  catch { if (version === summaryVersion) { message('summary-message','error'); $('retry-summary').hidden = false; } }
}
$('filters').addEventListener('change',loadList); $('retry-list').addEventListener('click',loadList); $('retry-summary').addEventListener('click',loadSummary);
localize(); start();
