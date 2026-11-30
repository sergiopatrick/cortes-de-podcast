// Roteiro do envio no YouTube Studio, colado na página pelo javascript_tool do Claude in Chrome.
// O anexo do Chrome trava acima de 10 MB, então a página busca o vídeo no servidor local
// (motor/servir_envio.py, 127.0.0.1:8777) e entrega ao campo de envio do próprio Studio.
//
// Uso, numa aba do Studio já no canal certo
//   1. .venv/bin/python -m motor.servir_envio "<episódio>/para-subir"   (em segundo plano)
//   2. colar este arquivo inteiro com o javascript_tool
//   3. await __fazer('s08')            preenche tudo e deixa a data e a hora prontas (cabe em 45 s)
//   4. await __esperarEConfirmar('s08', 35000)   espera o envio e clica em Programar
//      Arquivo grande demora mais que 45 s, então repetir __ate(...) até o envio acabar.
// O CDP do Chrome corta cada chamada em 45 s, por isso o passo a passo em chamadas curtas.
// Canal novo tem limite de 10 envios por dia. No 11º aparece "O limite diário de envios foi alcançado".

window.__espera = ms => new Promise(r => setTimeout(r, ms));
window.__ate = async (fn, max = 30000) => { const t0 = Date.now(); while (Date.now() - t0 < max) { const v = fn(); if (v) return v; await window.__espera(300); } return null; };
window.__lista = await (await fetch('http://127.0.0.1:8777/envio.json', {cache: 'no-store'})).json();
window.__item = id => window.__lista.find(x => x.id === id);
window.__feitos = window.__feitos || {};

window.__escrever = (sel, texto) => {
  const el = document.querySelector(sel);
  if (!el) return 'sem ' + sel;
  el.focus();
  document.execCommand('selectAll', false, null);
  document.execCommand('insertText', false, texto);
  el.dispatchEvent(new Event('input', {bubbles: true}));
  return el.innerText.length;
};

window.__enviar = async (caminho, nome) => {
  const p = document.querySelector('ytcp-uploads-file-picker');
  const inp = p && p.querySelector('input[type=file]');
  if (!inp) return 'sem input';
  const r = await fetch('http://127.0.0.1:8777/' + caminho.split('/').map(encodeURIComponent).join('/'));
  if (!r.ok) return 'http ' + r.status;
  const b = await r.blob();
  const dt = new DataTransfer(); dt.items.add(new File([b], nome, {type: 'video/mp4', lastModified: Date.now()}));
  inp.files = dt.files;
  inp.dispatchEvent(new Event('change', {bubbles: true}));
  return 'ok ' + nome + ' ' + Math.round(b.size / 1e6) + ' MB';
};

window.__fecharAvisos = async () => {
  for (const sel of ['ytcp-video-share-dialog #close-button', 'ytcp-uploads-still-processing-dialog #close-button', 'ytcp-uploads-still-processing-dialog ytcp-button']) {
    const b = document.querySelector(sel); if (b && b.offsetParent) { b.click(); await window.__espera(700); }
  }
};

window.__abrirEnvio = async () => {
  await window.__fecharAvisos();
  const picker = () => { const p = document.querySelector('ytcp-uploads-file-picker'); return p && p.offsetParent ? p.querySelector('input[type=file]') : null; };
  if (!picker()) (document.querySelector('ytcp-icon-button#upload-icon') || document.querySelector('ytcp-button#upload-button')).click();
  return !!(await window.__ate(picker));
};

window.__subirArquivo = async (id) => {
  const it = window.__item(id);
  if (!(await window.__abrirEnvio())) return 'dialogo nao abriu';
  const r = await window.__enviar(it.arquivo, id + '.mp4');
  const ok = await window.__ate(() => document.querySelector('ytcp-uploads-dialog #title-textarea #textbox'), 30000);
  return r + (ok ? ' formulario aberto' : ' sem formulario');
};

window.__thumb = async (caminho) => {
  const inp = document.querySelector('ytcp-uploads-dialog ytcp-thumbnails-compact-editor-uploader input[type=file], ytcp-uploads-dialog #file-loader');
  if (!inp) return 'sem input thumb';
  const r = await fetch('http://127.0.0.1:8777/' + caminho);
  if (!r.ok) return 'thumb http ' + r.status;
  const b = await r.blob();
  const dt = new DataTransfer(); dt.items.add(new File([b], caminho.split('/').pop(), {type: 'image/jpeg'}));
  inp.files = dt.files; inp.dispatchEvent(new Event('change', {bubbles: true}));
  await window.__espera(2500);
  return 'thumb ' + Math.round(b.size / 1e3) + ' KB';
};

window.__selecionar = async (campo, opcao) => {
  if (!campo) return 'sem campo';
  if (campo.innerText.includes(opcao)) return 'ja ' + opcao;
  campo.scrollIntoView({block: 'center'});
  (campo.querySelector('ytcp-dropdown-trigger, #trigger, [role=button]') || campo).click();
  const item = await window.__ate(() => [...document.querySelectorAll('tp-yt-paper-item, [role=option]')].find(o => o.offsetParent && o.innerText.trim() === opcao));
  if (!item) return 'sem opcao ' + opcao;
  item.click(); await window.__espera(500);
  return campo.innerText.includes(opcao) ? 'ok ' + opcao : 'nao pegou ' + opcao;
};

window.__detalhes = async (id) => {
  const it = window.__item(id), d = document.querySelector('ytcp-uploads-dialog'), out = [];
  out.push(window.__escrever('ytcp-uploads-dialog #title-textarea #textbox', it.titulo) === it.titulo.length ? 'titulo ok' : 'titulo DIFERENTE');
  window.__escrever('ytcp-uploads-dialog #description-textarea #textbox', it.descricao);
  out.push('desc ' + d.querySelector('#description-textarea #textbox').innerText.length + '/' + it.descricao.length);
  if (it.thumb) out.push(await window.__thumb(it.thumb));
  const nk = d.querySelector('tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"]'); nk.click();
  out.push('kids ' + nk.getAttribute('aria-checked'));
  const t = d.querySelector('#toggle-button');
  if (t && /mais/i.test(t.innerText)) { t.click(); await window.__espera(1200); }
  const inp = d.querySelector('ytcp-free-text-chip-bar input, #tags-container input');
  inp.scrollIntoView({block: 'center'}); inp.focus();
  document.execCommand('insertText', false, it.tags.join(',') + ',');
  inp.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true}));
  await window.__espera(600);
  out.push('tags ' + d.querySelectorAll('ytcp-free-text-chip-bar ytcp-chip').length + '/' + it.tags.length + (inp.value ? ' sobrou' : ''));
  out.push(await window.__selecionar(d.querySelector('#language-input ytcp-form-select') || d.querySelector('ytcp-form-language-input'), 'Português (Brasil)'));
  out.push(await window.__selecionar(d.querySelector('ytcp-form-select#category'), 'Ciência e tecnologia'));
  return out;
};

window.__irVisibilidade = async () => {
  const d = document.querySelector('ytcp-uploads-dialog');
  for (let i = 0; i < 4 && !d.querySelector('#second-container-expand-button')?.offsetParent; i++) { d.querySelector('#next-button').click(); await window.__espera(1500); }
  d.querySelector('#second-container-expand-button').click(); await window.__espera(1000);
  return !!d.querySelector('#datepicker-trigger');
};

window.__dataTexto = iso => {
  const M = ['jan.','fev.','mar.','abr.','mai.','jun.','jul.','ago.','set.','out.','nov.','dez.'];
  const [a, m, dd] = iso.split('-').map(Number);
  return `${dd} de ${M[m - 1]} de ${a}`;
};

window.__data = async (iso) => {
  const txt = window.__dataTexto(iso);
  let dp = [...document.querySelectorAll('ytcp-date-picker')].find(e => e.offsetParent);
  if (!dp) { document.querySelector('ytcp-uploads-dialog #datepicker-trigger ytcp-dropdown-trigger').click(); await window.__espera(800); dp = [...document.querySelectorAll('ytcp-date-picker')].find(e => e.offsetParent); }
  const i = dp.querySelector('input');
  i.focus(); i.select();
  document.execCommand('insertText', false, txt);
  i.dispatchEvent(new Event('input', {bubbles: true}));
  i.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true}));
  i.dispatchEvent(new Event('change', {bubbles: true}));
  await window.__espera(800);
  document.body.click(); await window.__espera(400);
  return txt;
};

window.__hora = async (hhmm) => {
  const s = document.querySelector('ytcp-uploads-dialog ytcp-visibility-scheduler');
  const i = [...s.querySelectorAll('input')].find(x => /^\d{1,2}:\d{2}/.test(x.value));
  i.focus(); i.select();
  document.execCommand('insertText', false, hhmm);
  i.dispatchEvent(new Event('input', {bubbles: true}));
  i.dispatchEvent(new Event('change', {bubbles: true}));
  i.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, bubbles: true}));
  i.blur();
  await window.__espera(500);
  return i.value;
};

window.__progresso = () => document.querySelector('ytcp-uploads-dialog .progress-label, ytcp-uploads-dialog ytcp-video-upload-progress')?.innerText.replace(/\s+/g, ' ').trim() || '';

window.__limite = () => /limite diário de envios/i.test(document.body.innerText);

window.__fazer = async (id) => {
  const it = window.__item(id), log = [id];
  log.push(await window.__subirArquivo(id));
  if (window.__limite()) return [...log, 'LIMITE DIARIO'];
  log.push(...(await window.__detalhes(id)));
  await window.__irVisibilidade();
  await window.__data(it.data);
  log.push(document.querySelector('ytcp-uploads-dialog #datepicker-trigger').innerText.trim());
  log.push(await window.__hora(it.hora));
  log.push(window.__progresso());
  return log;
};

window.__confirmar = async (id) => {
  const it = window.__item(id), d = document.querySelector('ytcp-uploads-dialog');
  if (window.__limite()) return [id, 'LIMITE DIARIO'];
  const trig = d.querySelector('#datepicker-trigger').innerText.trim();
  const hora = [...d.querySelector('ytcp-visibility-scheduler').querySelectorAll('input')].find(x => /^\d{1,2}:\d{2}/.test(x.value))?.value;
  if (trig !== window.__dataTexto(it.data) || hora !== it.hora) return ['NAO CONFIRMEI', trig, hora, it.data, it.hora];
  const link = [...d.querySelectorAll('a')].map(x => x.href).find(h => /youtu\.be|youtube\.com\/(shorts|watch)/.test(h));
  d.querySelector('#done-button').click();
  const sh = await window.__ate(() => [...document.querySelectorAll('ytcp-video-share-dialog, ytcp-uploads-still-processing-dialog')].find(s => s.offsetParent && /programado|ficará público|vai se tornar público/i.test(s.innerText)), 20000);
  if (sh && link) window.__feitos[id] = link;
  return [id, link, sh ? sh.innerText.replace(/\s+/g, ' ').slice(0, 140) : 'sem confirmacao'];
};

window.__esperarEConfirmar = async (id, max = 35000) => {
  const fim = await window.__ate(() => /Envio em/.test(window.__progresso()) ? null : 'ok', max);
  if (!fim) return ['ainda enviando', window.__progresso()];
  return await window.__confirmar(id);
};

'roteiro do Studio carregado, ' + window.__lista.length + ' cortes na lista';
