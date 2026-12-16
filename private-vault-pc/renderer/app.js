'use strict';
(() => {
  const pv = window.pv;
  const $ = id => document.getElementById(id);
  const screens = ['loading', 'setup', 'unlock', 'vault'];
  const THUMB_MAX = 320;
  let items = [];
  let current = null;   // item open in the viewer
  let busy = false;

  // ---------- no way out: no drag, copy, context menu, print or file drop ----------
  for (const ev of ['dragstart', 'drop', 'dragover', 'contextmenu', 'copy', 'cut']) {
    document.addEventListener(ev, e => {
      if ((ev === 'copy' || ev === 'cut') && e.target instanceof HTMLInputElement) return; // typed text only
      e.preventDefault();
    }, true);
  }
  window.print = () => {};

  // ---------- activity -> main-process idle timer ----------
  let lastPing = 0;
  const ping = () => {
    const now = Date.now();
    if (now - lastPing > 5000) { lastPing = now; pv.activity(); }
  };
  for (const ev of ['pointerdown', 'pointermove', 'keydown', 'wheel']) document.addEventListener(ev, ping, { capture: true, passive: true });

  function show(name) {
    for (const s of screens) $('screen-' + s).hidden = s !== name;
    document.body.dataset.screen = name;
    const first = $('screen-' + name).querySelector('input');
    if (first) first.focus();
  }
  const setStatus = t => { $('status').textContent = t; };
  const fmtWait = ms => `Try again in ${Math.ceil(ms / 1000)} s.`;

  function confirmBox(text, okLabel, word) {
    return new Promise(resolve => {
      const input = $('modal-input');
      $('modal-text').textContent = text;
      $('modal-ok').textContent = okLabel;
      input.hidden = !word;
      input.value = '';
      $('modal-ok').disabled = !!word;
      input.oninput = () => { $('modal-ok').disabled = input.value.trim() !== word; };
      const done = v => { $('modal').hidden = true; input.oninput = null; resolve(v); };
      $('modal-ok').onclick = () => done(true);
      $('modal-cancel').onclick = () => done(false);
      $('modal').hidden = false;
      (word ? input : $('modal-cancel')).focus();
    });
  }

  // ---------- setup / unlock ----------
  $('setup-form').addEventListener('submit', async e => {
    e.preventDefault();
    if (busy) return;
    const a = $('setup-pw').value, b = $('setup-pw2').value;
    const err = $('setup-error');
    if ([...a].length < 10) { err.textContent = 'The password must be at least 10 characters.'; return; }
    if (a !== b) { err.textContent = 'The two passwords do not match.'; return; }
    busy = true; $('setup-go').disabled = true; err.textContent = 'Creating vault…';
    const r = await pv.create(a);
    busy = false; $('setup-go').disabled = false;
    $('setup-pw').value = ''; $('setup-pw2').value = '';
    if (!r.ok) {
      if (r.code === 'LOCKED') { await start(); return; } // created, but a lock request arrived meanwhile
      err.textContent = r.message || 'Could not create the vault.';
      return;
    }
    err.textContent = '';
    await openVault();
  });

  $('unlock-form').addEventListener('submit', async e => {
    e.preventDefault();
    if (busy) return;
    const err = $('unlock-error');
    const p = $('unlock-pw').value;
    if (!p) return;
    busy = true; $('unlock-go').disabled = true; err.textContent = 'Unlocking…';
    const r = await pv.unlock(p);
    busy = false; $('unlock-go').disabled = false;
    $('unlock-pw').value = '';
    if (r.ok) { err.textContent = ''; await openVault(); return; }
    if (r.code === 'WRONG_PASSWORD') err.textContent = 'Wrong password. ' + fmtWait(r.waitMs);
    else if (r.code === 'WAIT') err.textContent = 'Too many wrong attempts. ' + fmtWait(r.waitMs);
    else if (r.code === 'LOCKED') err.textContent = 'The vault was locked again. Enter your password.';
    else err.textContent = r.message || 'Could not unlock.';
    $('unlock-pw').focus();
  });

  async function wipe() {
    const ok = await confirmBox('Wipe the vault? Every photo and video in it is destroyed permanently. This cannot be undone. Type WIPE to confirm.', 'Wipe everything', 'WIPE');
    if (!ok) return;
    const r = await pv.wipe(); // the main process asks once more in a native dialog the page cannot click
    if (!r.ok && (r.code === 'CANCELLED' || r.code === 'BUSY')) return;
    clearUi();
    await start();
    if (!r.ok) {
      document.body.dataset.wipe = 'incomplete';
      await confirmBox(r.code === 'WIPE_INCOMPLETE' ? r.message
        : 'The wipe did not finish: some files could not be deleted. Restart the app and wipe again.', 'OK');
    }
  }
  $('unlock-wipe').addEventListener('click', wipe);
  $('btn-wipe').addEventListener('click', wipe);
  $('btn-lock').addEventListener('click', () => { clearUi(); pv.lock(); }); // main reloads this page

  function clearUi() {
    closeViewer();
    $('grid').replaceChildren();
    items = [];
  }

  // ---------- grid ----------
  function placeholder(item) {
    const d = document.createElement('div');
    d.className = 'ph';
    const b = document.createElement('b');
    b.textContent = 'Preview not supported';
    const s = document.createElement('span');
    s.textContent = item.name;
    d.append(b, s);
    return d;
  }

  function tile(item) {
    const t = document.createElement('button');
    t.type = 'button';
    t.className = 'tile';
    t.dataset.id = item.id;
    t.dataset.thumb = item.thumb;
    t.title = item.name;
    t.draggable = false;
    if (item.thumb === 'ok') {
      const img = document.createElement('img');
      img.alt = item.name;
      img.draggable = false;
      img.addEventListener('error', () => { t.dataset.thumb = 'none'; img.replaceWith(placeholder(item)); });
      img.src = `/thumb/${item.id}`;
      t.append(img);
    } else if (item.thumb === 'none') {
      t.append(placeholder(item));
    } else {
      const d = document.createElement('div');
      d.className = 'ph';
      d.textContent = 'Preparing…';
      t.append(d);
    }
    if (item.video) {
      const b = document.createElement('span');
      b.className = 'badge';
      b.textContent = '▶ video';
      t.append(b);
    }
    t.addEventListener('click', () => openViewer(item));
    return t;
  }

  async function refresh() {
    const r = await pv.list();
    if (!r.ok) { if (r.code === 'LOCKED') await start(); return; }
    items = r.items;
    $('grid').replaceChildren(...items.map(tile));
    $('empty').hidden = items.length !== 0;
    document.body.dataset.count = String(items.length);
    await makeThumbs();
  }

  const waitFor = (el, okEv, ms) => new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('timeout')), ms);
    el.addEventListener(okEv, () => { clearTimeout(timer); resolve(); }, { once: true });
    el.addEventListener('error', () => { clearTimeout(timer); reject(new Error('decode')); }, { once: true });
  });

  // Thumbnails are drawn here from the decrypted stream and sent back to be stored encrypted.
  // Nothing is written to disk in the clear; formats Chromium cannot decode get a placeholder.
  async function renderThumb(item) {
    const url = `/media/${item.id}`;
    let src, w, h, video = null;
    try {
      if (item.video) {
        video = document.createElement('video');
        video.muted = true;
        video.preload = 'auto';
        video.src = url;
        await waitFor(video, 'loadeddata', 20000);
        const t = Math.min(1, (video.duration || 0) / 2);
        if (t > 0) { video.currentTime = t; await waitFor(video, 'seeked', 20000); }
        src = video; w = video.videoWidth; h = video.videoHeight;
      } else {
        const img = new Image();
        img.src = url;
        await img.decode();
        src = img; w = img.naturalWidth; h = img.naturalHeight;
      }
      if (!w || !h) throw new Error('empty');
      const k = Math.min(1, THUMB_MAX / Math.max(w, h));
      const c = document.createElement('canvas');
      c.width = Math.max(1, Math.round(w * k));
      c.height = Math.max(1, Math.round(h * k));
      const ctx = c.getContext('2d');
      ctx.fillStyle = '#000';
      ctx.fillRect(0, 0, c.width, c.height);
      ctx.drawImage(src, 0, 0, c.width, c.height);
      const blob = await new Promise(r => c.toBlob(r, 'image/jpeg', 0.8));
      c.width = c.height = 0;
      if (!blob) throw new Error('encode');
      return new Uint8Array(await blob.arrayBuffer());
    } finally {
      if (video) { video.removeAttribute('src'); video.load(); }
    }
  }

  async function makeThumbs() {
    for (const item of items.filter(i => i.thumb === 'pending')) {
      let bytes = null;
      try { bytes = await renderThumb(item); } catch { bytes = null; }
      const r = await pv.setThumb(item.id, bytes);
      if (!r.ok) { if (r.code === 'LOCKED') return; bytes = null; }
      item.thumb = bytes ? 'ok' : 'none';
      const old = $('grid').querySelector(`[data-id="${item.id}"]`);
      if (old) old.replaceWith(tile(item));
    }
    document.body.dataset.thumbs = 'done';
  }

  // ---------- import ----------
  $('chk-remove').addEventListener('change', () => { $('remove-note').hidden = !$('chk-remove').checked; });
  pv.onImportProgress(p => {
    const pct = p.total ? Math.floor((p.done / p.total) * 100) : 0;
    const verb = p.phase === 'verify' ? 'Verifying' : p.phase === 'remove' ? 'Removing original' : 'Encrypting';
    setStatus(`${verb} ${p.index + 1} of ${p.count} (${pct}%)…`);
  });

  $('btn-import').addEventListener('click', async () => {
    if (busy) return;
    const remove = $('chk-remove').checked;
    if (remove) {
      const ok = await confirmBox('After each file is encrypted and verified, the original will be overwritten and deleted (not moved to the Recycle Bin). Copies on SSDs, in backups or in cloud-synced folders such as OneDrive may remain. Continue?', 'Import and remove originals');
      if (!ok) return;
    }
    busy = true; $('btn-import').disabled = true;
    document.body.dataset.thumbs = 'working';
    setStatus('Choose files…');
    const r = await pv.importMedia(remove);
    busy = false; $('btn-import').disabled = false;
    if (!r.ok) {
      setStatus(r.code === 'LOCKED' ? '' : (r.message || 'Import failed.'));
      document.body.dataset.thumbs = 'done';
      if (r.code === 'LOCKED') await start();
      return;
    }
    const parts = [`Added ${r.imported}.`];
    if (r.failed.length) parts.push(`Failed: ${r.failed.map(f => `${f.name} (${f.reason})`).join(', ')}.`);
    if (remove) parts.push(`Originals removed: ${r.removed}.`);
    if (r.removeFailed.length) parts.push(`Could not remove: ${r.removeFailed.join(', ')} — delete these yourself.`);
    setStatus(parts.join(' '));
    $('status').title = parts.join(' ');
    document.body.dataset.imported = String(r.imported);
    await refresh();
  });

  // ---------- viewer ----------
  function unsupported(item) {
    const d = document.createElement('div');
    d.className = 'ph';
    d.id = 'viewer-unsupported';
    d.textContent = `Preview not supported for this format (${item.name}). The file is stored encrypted in the vault.`;
    return d;
  }

  function openViewer(item) {
    closeViewer();
    current = item;
    $('viewer-name').textContent = item.name;
    let el;
    if (item.video) {
      el = document.createElement('video');
      el.controls = true;
      el.autoplay = true;
      el.disablePictureInPicture = true;
      el.disableRemotePlayback = true;
      el.setAttribute('controlsList', 'nodownload nofullscreen noremoteplayback');
    } else {
      el = document.createElement('img');
      el.alt = item.name;
    }
    el.id = 'viewer-media';
    el.draggable = false;
    el.addEventListener('error', () => { if (current === item) $('viewer-stage').replaceChildren(unsupported(item)); });
    el.src = `/media/${item.id}`;
    $('viewer-stage').replaceChildren(el);
    $('viewer').hidden = false;
  }

  function closeViewer() {
    const v = $('viewer-stage').querySelector('video');
    if (v) { v.pause(); v.removeAttribute('src'); v.load(); }
    $('viewer-stage').replaceChildren();
    $('viewer').hidden = true;
    current = null;
  }
  $('viewer-close').addEventListener('click', closeViewer);
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && $('modal').hidden && !$('viewer').hidden) closeViewer();
  });
  $('viewer-delete').addEventListener('click', async () => {
    const item = current;
    if (!item) return;
    const ok = await confirmBox(`Delete "${item.name}" from the vault permanently?`, 'Delete');
    if (!ok) return;
    closeViewer();
    await pv.remove(item.id);
    await refresh();
  });

  // ---------- start ----------
  async function openVault() {
    show('vault');
    setStatus('');
    await refresh();
  }

  async function start() {
    const s = await pv.state();
    if (!s.exists) {
      $('setup-os').hidden = !s.osLayer;
      show('setup');
    } else if (!s.unlocked) {
      show('unlock');
      $('unlock-error').textContent = s.waitMs > 0 ? 'Too many wrong attempts. ' + fmtWait(s.waitMs) : '';
    } else {
      await openVault();
    }
  }
  start();
})();
