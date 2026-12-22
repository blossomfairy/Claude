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
    closeShare();
    stopCamera(false);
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
      if (item.rot) img.dataset.rot = item.rot; // display rotation of a received item (style.css turns it)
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
    document.body.dataset.thumbs = 'working';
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
      if (unplayable(item)) throw new Error('unplayable');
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

  /** Upright play / seek / mute bar for a rotated video (its own controls would be turned with it). */
  function videoBar(v) {
    const mk = (tag, id) => { const e = document.createElement(tag); e.id = id; return e; };
    const bar = mk('div', 'viewer-controls'), play = mk('button', 'vc-play'), seek = mk('input', 'vc-seek');
    const time = mk('span', 'vc-time'), mute = mk('button', 'vc-mute');
    bar.className = 'vbar';
    play.type = mute.type = 'button';
    seek.type = 'range'; seek.min = '0'; seek.step = 'any'; seek.value = '0';
    const fmt = t => Number.isFinite(t) ? `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}` : '--:--';
    let dragging = false;
    const sync = () => {
      play.textContent = v.paused ? 'Play' : 'Pause';
      mute.textContent = v.muted ? 'Unmute' : 'Mute';
      seek.disabled = !Number.isFinite(v.duration);
      if (!seek.disabled) seek.max = String(v.duration);
      if (!dragging) seek.value = String(v.currentTime);
      time.textContent = `${fmt(v.currentTime)} / ${fmt(v.duration)}`;
    };
    play.addEventListener('click', () => { if (v.paused) v.play().catch(() => {}); else v.pause(); });
    mute.addEventListener('click', () => { v.muted = !v.muted; });
    seek.addEventListener('pointerdown', () => { dragging = true; });
    seek.addEventListener('pointerup', () => { dragging = false; });
    seek.addEventListener('input', () => { v.currentTime = Number(seek.value); });
    for (const e of ['play', 'pause', 'ended', 'timeupdate', 'durationchange', 'loadedmetadata', 'volumechange']) v.addEventListener(e, sync);
    sync();
    bar.append(play, seek, time, mute);
    return bar;
  }

  /** A received video whose type this PC's player cannot decode (e.g. MPEG-TS from an older Android vault). */
  const unplayable = item => item.video && item.mime === 'application/octet-stream';
  function cannotPlay(item) {
    const d = document.createElement('div');
    d.className = 'ph';
    d.id = 'viewer-unsupported';
    d.textContent = `This video (${item.name}, type ${item.type}) cannot be played on this PC. It is stored encrypted in the vault and can still be sent to a contact whose device plays it.`;
    return d;
  }

  function openViewer(item) {
    closeViewer();
    current = item;
    $('viewer-name').textContent = item.name;
    if (unplayable(item)) {
      $('viewer-stage').replaceChildren(cannotPlay(item));
      $('viewer').hidden = false;
      return;
    }
    let el, bar = null;
    if (item.video) {
      el = document.createElement('video');
      el.controls = !item.rot; // native controls would turn with a rotated video (style.css), so it gets an upright bar
      if (item.rot) bar = videoBar(el);
      el.autoplay = true;
      el.disablePictureInPicture = true;
      el.disableRemotePlayback = true;
      el.setAttribute('controlsList', 'nodownload nofullscreen noremoteplayback');
    } else {
      el = document.createElement('img');
      el.alt = item.name;
    }
    el.id = 'viewer-media';
    if (item.rot) el.dataset.rot = item.rot;
    el.draggable = false;
    el.addEventListener('error', () => { if (current === item) $('viewer-stage').replaceChildren(item.video ? cannotPlay(item) : unsupported(item)); });
    el.src = `/media/${item.id}`;
    $('viewer-stage').replaceChildren(...(bar ? [el, bar] : [el]));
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
    if (e.key === 'Escape' && $('modal').hidden && $('picker').hidden && !$('viewer').hidden) closeViewer();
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

  // ---------- camera ----------
  // Permission exists only between pv.cameraOpen() and pv.cameraClose() (the main process grants 'media' for this
  // page only then, and the microphone only while a recording with sound runs). Every frame goes over IPC to
  // the main process and is encrypted there; nothing is written anywhere in the clear.
  const cam = { stream: null, mode: null, rec: null, rid: null, seq: 0, chain: Promise.resolve(), started: 0, mic: null, failed: null, timer: null, scan: null };
  const camStatus = t => { $('cam-status').textContent = t; };
  const camError = e => {
    const n = e && e.name;
    if (n === 'NotAllowedError') return 'Camera access was refused. On Windows check Settings › Privacy & security › Camera (and "Let desktop apps access your camera").';
    if (n === 'NotFoundError' || n === 'OverconstrainedError') return 'No camera found.';
    if (n === 'NotReadableError') return 'The camera is in use by another program.';
    return 'The camera could not be started.';
  };

  async function startCamera(mode) {
    if (cam.stream) return true;
    cam.mode = mode;
    $('camera').dataset.mode = mode;
    $('cam-title').textContent = mode === 'scan' ? 'Scan a vault QR code' : 'Camera';
    camStatus(mode === 'scan' ? 'Hold the other vault\'s QR code in front of the camera.' : 'Starting camera…');
    $('cam-photo').disabled = $('cam-rec').disabled = true;
    $('camera').hidden = false;
    document.body.dataset.camera = 'starting';
    const r = await pv.cameraOpen();
    if (!r.ok) { camStatus(r.message || 'Camera not available.'); document.body.dataset.camera = 'error'; return false; }
    try {
      cam.stream = await navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false });
    } catch (e) {
      await pv.cameraClose();
      camStatus(camError(e));
      document.body.dataset.camera = 'error';
      return false;
    }
    // The <video> exists only while the camera is open.
    const v = document.createElement('video');
    v.id = 'cam-video';
    v.muted = true;
    v.playsInline = true;
    v.disablePictureInPicture = true;
    v.draggable = false;
    v.srcObject = cam.stream;
    $('cam-stage').replaceChildren(v);
    await v.play().catch(() => {});
    $('cam-photo').disabled = $('cam-rec').disabled = false;
    camStatus(mode === 'scan' ? 'Hold the other vault\'s QR code in front of the camera.' : '');
    document.body.dataset.camera = 'live';
    if (mode === 'scan') scanLoop();
    return true;
  }

  async function stopCamera(save = true) {
    if (cam.scan) { clearTimeout(cam.scan); cam.scan = null; }
    if (cam.rec) await stopRecording(save);
    if (cam.stream) for (const t of cam.stream.getTracks()) t.stop();
    cam.stream = null;
    const v = $('cam-video');
    if (v) { v.pause(); v.srcObject = null; }
    $('cam-stage').replaceChildren();
    $('camera').hidden = true;
    document.body.dataset.camera = 'off';
    await pv.cameraClose();
  }
  $('btn-camera').addEventListener('click', () => startCamera('capture'));
  $('cam-close').addEventListener('click', async () => {
    const wasScan = cam.mode === 'scan';
    await stopCamera(true);
    if (!wasScan) await refresh();
  });

  $('cam-photo').addEventListener('click', async () => {
    const v = $('cam-video');
    if (!cam.stream || !v || !v.videoWidth) return;
    $('cam-photo').disabled = true;
    const c = document.createElement('canvas');
    c.width = v.videoWidth;
    c.height = v.videoHeight;
    c.getContext('2d').drawImage(v, 0, 0);
    const blob = await new Promise(res => c.toBlob(res, 'image/jpeg', 0.92));
    c.width = c.height = 0;
    const r = blob ? await pv.photo(new Uint8Array(await blob.arrayBuffer())) : { ok: false };
    $('cam-photo').disabled = false;
    camStatus(r.ok ? 'Photo saved in the vault.' : (r.message || 'The photo could not be saved.'));
    if (r.ok) document.body.dataset.photos = String(Number(document.body.dataset.photos || 0) + 1);
  });

  // MP4 with H.264 plays in all three vault apps (iPhone AVPlayer, Android, this app). AAC sound first (Windows and
  // macOS Chromium encode it with the OS encoder); Linux Chromium has no AAC encoder, so H.264 + Opus next (iPhone
  // may not play Opus-in-MP4 sound; a recording without sound has no audio track at all). Plain 'video/mp4' is not
  // listed: Chromium then picks VP9, which the iPhone cannot play. WebM only as the last resort.
  const REC_TYPES = ['video/mp4;codecs=avc1.42E01F,mp4a.40.2', 'video/mp4;codecs=avc1,mp4a', 'video/mp4;codecs=avc1,opus',
    'video/webm;codecs=vp9,opus', 'video/webm;codecs=vp8,opus', 'video/webm;codecs=vp9', 'video/webm;codecs=vp8', 'video/webm'];
  function pickMime() {
    return REC_TYPES.find(t => MediaRecorder.isTypeSupported(t)) || '';
  }

  async function startRecording() {
    const withSound = $('cam-sound').checked;
    const mimeType = pickMime();
    const container = mimeType.startsWith('video/mp4') ? 'video/mp4' : 'video/webm';
    const r = await pv.recStart(withSound, container);
    if (!r.ok) { camStatus(r.message || 'Recording could not start.'); return; }
    let stream = cam.stream;
    if (withSound) {
      try {
        cam.mic = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
      } catch {
        await pv.recAbort(r.rid);
        camStatus('The microphone is not available. On Windows check Settings › Privacy & security › Microphone. Untick "Record sound" to record without it.');
        return;
      }
      stream = new MediaStream([...cam.stream.getVideoTracks(), ...cam.mic.getAudioTracks()]);
    }
    let rec;
    try {
      // MP4: a key frame (and so a fragment that is sent on) every second, as the iPhone app records; without it
      // Chromium writes one key frame at the start only and every seek decodes from there.
      const opts = container === 'video/mp4' ? { videoKeyFrameIntervalDuration: 1000 } : {};
      rec = new MediaRecorder(stream, { mimeType, videoBitsPerSecond: 5000000, ...opts });
      if (rec.mimeType && !rec.mimeType.startsWith(container)) throw new Error('container');
    } catch {
      await pv.recAbort(r.rid);
      if (cam.mic) { for (const t of cam.mic.getTracks()) t.stop(); cam.mic = null; }
      camStatus('Video recording is not supported here.');
      return;
    }
    Object.assign(cam, { rec, rid: r.rid, seq: 0, chain: Promise.resolve(), failed: null, started: performance.now() });
    const rid = r.rid;
    rec.ondataavailable = e => {
      if (!e.data || !e.data.size) return;
      const seq = cam.seq++;
      // strictly in order: each piece is sent only after the previous one was stored
      cam.chain = cam.chain.then(async () => {
        if (cam.failed) return;
        const res = await pv.recChunk(rid, seq, new Uint8Array(await e.data.arrayBuffer()));
        if (!res.ok) cam.failed = res;
      });
    };
    rec.start(1000);
    $('cam-rec').textContent = 'Stop';
    $('cam-rec').classList.add('recording');
    $('cam-photo').disabled = true;
    $('cam-sound').disabled = true;
    document.body.dataset.rec = 'on';
    cam.timer = setInterval(() => {
      const s = Math.floor((performance.now() - cam.started) / 1000);
      camStatus(`Recording${withSound ? ' with sound' : ''} ${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`);
    }, 500);
  }

  async function stopRecording(save = true) {
    const { rec, rid } = cam;
    if (!rec) return;
    cam.rec = null;
    clearInterval(cam.timer);
    const ms = performance.now() - cam.started;
    if (rec.state !== 'inactive') await new Promise(res => { rec.onstop = res; rec.stop(); });
    if (cam.mic) { for (const t of cam.mic.getTracks()) t.stop(); cam.mic = null; }
    await cam.chain;
    $('cam-rec').textContent = 'Record video';
    $('cam-rec').classList.remove('recording');
    $('cam-photo').disabled = false;
    $('cam-sound').disabled = false;
    let r;
    if (cam.failed || !save) r = await pv.recAbort(rid).then(() => cam.failed || { ok: false, message: 'Recording discarded.' });
    else r = await pv.recStop(rid, ms);
    document.body.dataset.rec = 'off';
    camStatus(r.ok ? 'Video saved in the vault.' : (r.message || 'The video could not be saved.'));
    if (r.ok) document.body.dataset.videos = String(Number(document.body.dataset.videos || 0) + 1);
  }
  $('cam-rec').addEventListener('click', async () => {
    $('cam-rec').disabled = true;
    try { if (cam.rec) await stopRecording(true); else await startRecording(); } finally { $('cam-rec').disabled = false; }
  });

  function scanLoop() {
    const c = document.createElement('canvas');
    const tick = async () => {
      cam.scan = null;
      const v = $('cam-video');
      if (!cam.stream || cam.mode !== 'scan' || !v) return;
      if (v.videoWidth) {
        const k = Math.min(1, 800 / v.videoWidth);
        c.width = Math.round(v.videoWidth * k);
        c.height = Math.round(v.videoHeight * k);
        const ctx = c.getContext('2d', { willReadFrequently: true });
        ctx.drawImage(v, 0, 0, c.width, c.height);
        const img = ctx.getImageData(0, 0, c.width, c.height);
        const code = window.jsQR ? window.jsQR(img.data, img.width, img.height, { inversionAttempts: 'attemptBoth' }) : null;
        if (code && typeof code.data === 'string' && code.data.startsWith('PVID1:')) {
          c.width = c.height = 0;
          await stopCamera(false);
          $('add-text').value = code.data;
          await checkCode();
          return;
        }
      }
      cam.scan = setTimeout(tick, 200);
    };
    cam.scan = setTimeout(tick, 200);
  }

  // ---------- sharing ----------
  const shareMsg = t => { $('share-msg').textContent = t; $('share-msg').title = t; };
  let shareBusy = false; // progress events that arrive after the result must not overwrite it
  pv.onShareProgress(p => {
    if (!shareBusy) return;
    const pct = p.total ? Math.floor((p.done / p.total) * 100) : 0;
    const t = `${p.phase === 'open' ? 'Checking and decrypting' : 'Encrypting'} (${pct}%)…`;
    if (!$('share').hidden) shareMsg(t); else setStatus(t);
  });

  function drawQr(canvas, text) {
    const q = window.qrcode(0, 'M');
    q.addData(text, 'Byte');
    q.make();
    const n = q.getModuleCount(), quiet = 4, cell = Math.max(3, Math.floor(280 / (n + 2 * quiet)));
    canvas.width = canvas.height = (n + 2 * quiet) * cell;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#fff';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = '#000';
    for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (q.isDark(r, c)) ctx.fillRect((c + quiet) * cell, (r + quiet) * cell, cell, cell);
  }

  async function loadIdentity() {
    const r = await pv.identity();
    if (!r.ok) { shareMsg(r.message || 'Could not load the vault code.'); return; }
    $('my-code').value = r.string;
    $('my-name').value = r.name;
    $('name-hint').hidden = !r.isDefaultName;
    const w = $('share-warning');
    w.hidden = !r.warning;
    w.textContent = r.warning === 'missing'
      ? 'Your sharing keys file was missing, so this vault has a new vault code and no contacts. If you did not cause this, someone may have changed your vault folder. Give your contacts the new code and compare safety codes again.'
      : r.warning === 'rollback'
        ? 'Your contact list is older than the last one this vault saved: an older copy of it may have been put back, and a contact you removed may be listed again. Check your contacts and delete any you do not trust.'
        : '';
    document.body.dataset.shareWarning = r.warning || '';
    if (r.isDefaultName && document.activeElement !== $('my-name')) $('my-name').focus();
    drawQr($('my-qr'), r.string);
    document.body.dataset.identity = 'ready';
  }

  async function loadContacts() {
    const r = await pv.contacts();
    if (!r.ok) return [];
    const ul = $('contacts');
    ul.replaceChildren(...r.contacts.map(c => {
      const li = document.createElement('li');
      li.dataset.id = c.id;
      const who = document.createElement('span');
      who.className = 'who';
      const b = document.createElement('b');
      b.textContent = c.name;
      if (c.codeName && c.codeName !== c.name) b.title = `Name in their vault code: ${c.codeName}`;
      const code = document.createElement('span');
      code.className = 'small-code';
      code.textContent = `Safety code ${c.safetyCode}`;
      who.append(b, code);
      const del = document.createElement('button');
      del.type = 'button';
      del.className = 'danger';
      del.textContent = 'Delete';
      del.addEventListener('click', async () => {
        if (!(await confirmBox(`Delete the contact "${c.name}"? Packages from this vault will be refused until you add it again.`, 'Delete'))) return;
        await pv.removeContact(c.id);
        await loadContacts();
      });
      li.append(who, del);
      return li;
    }));
    $('contacts-empty').hidden = r.contacts.length !== 0;
    document.body.dataset.contacts = String(r.contacts.length);
    return r.contacts;
  }

  async function openShare() {
    $('share').hidden = false;
    shareMsg('');
    resetAdd();
    await loadIdentity();
    await loadContacts();
  }
  function closeShare() {
    $('share').hidden = true;
    resetAdd();
    $('add-text').value = '';
  }
  $('btn-share').addEventListener('click', openShare);
  $('share-close').addEventListener('click', closeShare);

  $('my-name-save').addEventListener('click', async () => {
    const r = await pv.setName($('my-name').value);
    shareMsg(r.ok ? 'Name saved. Your vault code changed: give contacts the new one only if you want them to see the new name.' : (r.message || 'Could not save the name.'));
    await loadIdentity();
  });
  $('my-save').addEventListener('click', async () => {
    const r = await pv.saveIdentity();
    if (r.ok) shareMsg('Vault code saved.');
    else if (r.code !== 'CANCELLED') shareMsg(r.message || 'Could not save.');
  });

  // The code that was checked and shown (with its one-time token from the main process). Editing the text
  // invalidates it: the contact that gets stored is always the one whose safety code is on screen.
  let pendingAdd = null;
  function resetAdd() {
    pendingAdd = null;
    delete document.body.dataset.addCode;
    $('add-label').value = '';
    $('add-confirm').hidden = true;
    $('add-error').textContent = '';
    $('add-code').textContent = '';
    $('add-name').textContent = '';
  }
  async function checkCode() {
    resetAdd();
    const text = $('add-text').value.trim();
    if (!text) return;
    const r = await pv.previewContact(text);
    if (!r.ok) { $('add-error').textContent = r.message || 'This is not a valid vault code.'; return; }
    if (r.known) { $('add-error').textContent = 'This vault is already one of your contacts.'; return; }
    pendingAdd = { token: r.token, safetyCode: r.safetyCode };
    $('add-name').textContent = r.name || '(no name)';
    $('add-code').textContent = r.safetyCode;
    $('add-label').value = [...(r.name || '')].slice(0, 64).join('');
    $('add-confirm').hidden = false;
    document.body.dataset.addCode = r.safetyCode;
  }
  $('add-check').addEventListener('click', checkCode);
  for (const ev of ['input', 'paste', 'cut', 'drop']) $('add-text').addEventListener(ev, () => resetAdd());
  $('add-scan').addEventListener('click', () => { resetAdd(); startCamera('scan'); });
  $('add-file').addEventListener('click', async () => {
    resetAdd();
    const r = await pv.openIdentity();
    if (!r.ok) { if (r.code !== 'CANCELLED') $('add-error').textContent = r.message || 'Could not open the file.'; return; }
    $('add-text').value = r.string;
    await checkCode();
  });
  $('add-no').addEventListener('click', () => { resetAdd(); $('add-text').value = ''; });
  $('add-yes').addEventListener('click', async () => {
    const p = pendingAdd;
    if (!p) { resetAdd(); return; }
    const label = $('add-label').value.trim();
    const r = await withPassword('Enter your vault password to allow adding contacts and sending until the vault locks.',
      pw => pv.addContact(p.token, label, pw));
    if (!r.ok && (r.code === 'LABEL_USED' || r.code === 'BAD_NAME')) { $('add-error').textContent = r.message; return; }
    if (!r.ok && r.code === 'CANCELLED' && pendingAdd === p && !r.message) return; // password prompt cancelled: keep the code on screen
    resetAdd();
    if (!r.ok) { $('add-error').textContent = r.message || 'Could not add the contact.'; return; }
    $('add-text').value = '';
    shareMsg(`Added contact "${r.contact.name}".`);
    await loadContacts();
  });

  $('share-receive').addEventListener('click', async () => {
    $('share-receive').disabled = true;
    shareMsg('Choose a .pvshare package…');
    shareBusy = true;
    const r = await pv.receive().finally(() => { shareBusy = false; });
    $('share-receive').disabled = false;
    if (!r.ok) {
      shareMsg(r.code === 'CANCELLED' ? '' : `Not received: ${r.message || 'the package could not be opened.'}`);
      if (r.code === 'LOCKED') await start();
      return;
    }
    shareMsg(`Received "${r.name || 'item'}" from ${r.from}. It is now in your vault.`);
    document.body.dataset.received = String(Number(document.body.dataset.received || 0) + 1);
    await refresh();
  });

  /** Calls fn(null); if the main process asks for the vault password (once per unlock), asks and retries. */
  async function withPassword(text, fn) {
    let r = await fn(null);
    let msg = '';
    while (!r.ok && (r.code === 'NEED_PASSWORD' || r.code === 'WRONG_PASSWORD')) {
      if (r.code === 'WRONG_PASSWORD') msg = r.message || 'Wrong password.';
      const pw = await askPassword(text, msg);
      if (!pw) return { ok: false, code: 'CANCELLED' };
      r = await fn(pw);
    }
    return r;
  }
  function askPassword(text, error) {
    return new Promise(resolve => {
      const input = $('pw-input');
      $('pw-text').textContent = text;
      $('pw-error').textContent = error || '';
      input.value = '';
      const done = v => { $('pwmodal').hidden = true; input.value = ''; $('pw-form').onsubmit = null; resolve(v); };
      $('pw-form').onsubmit = e => { e.preventDefault(); if (input.value) done(input.value); };
      $('pw-cancel').onclick = () => done(null);
      $('pwmodal').hidden = false;
      input.focus();
    });
  }

  function pickContact(contacts) {
    return new Promise(resolve => {
      const done = v => { $('picker').hidden = true; resolve(v); };
      $('picker-list').replaceChildren(...contacts.map(c => {
        const b = document.createElement('button');
        b.type = 'button';
        b.dataset.id = c.id;
        const n = document.createElement('b');
        n.textContent = c.name;
        const code = document.createElement('span');
        code.className = 'small-code';
        code.textContent = ` · safety code ${c.safetyCode.split(' ')[0]}…`;
        b.append(n, code);
        b.addEventListener('click', () => done(c));
        return b;
      }));
      $('picker-cancel').onclick = () => done(null);
      $('picker').hidden = false;
    });
  }
  $('viewer-send').addEventListener('click', async () => {
    const item = current;
    if (!item) return;
    const r = await pv.contacts();
    if (!r.ok) return;
    if (!r.contacts.length) { await confirmBox('You have no contacts yet. Open Sharing to add one (compare the safety code first).', 'OK'); return; }
    const c = await pickContact(r.contacts);
    if (!c) return;
    setStatus(`Encrypting for ${c.name}…`);
    shareBusy = true;
    const s = await withPassword('Enter your vault password to allow sending and adding contacts until the vault locks.',
      pw => pv.send(item.id, c.id, pw)).finally(() => { shareBusy = false; });
    if (s.ok) setStatus(`Saved an encrypted package for ${c.name}. Only that vault can open it. You cannot take it back once it is sent.`);
    else setStatus(s.code === 'CANCELLED' ? '' : `Not sent: ${s.message || 'error'}`);
    document.body.dataset.sent = s.ok ? 'ok' : (s.code || 'error');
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
