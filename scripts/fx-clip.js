/* FX.clip: video footage inside a page, seek-exact. A plain <video src> stays frozen on its first frame in the renderer
(it cannot seek there), so use this. Load: <script src="lib/fx-clip.js"></script>
  const clip = FX.clip('assets/shot.mp4'); window.READY = clip.ready;
  window.seek = async (t) => { await clip.draw(canvas, t, {at: 1, from: 2, rate: 0.5}); };   // seek MUST await or return it
o: at = video time when the clip starts (before it: the first frame), from/to = part of the footage in seconds,
   rate = speed, loop, fit: 'cover' (default) | 'contain' | 'stretch', x, y, w, h = box on the canvas (default whole canvas).
The canvas is yours: blend, mask, filter or use it as a texture. Footage sound is NOT mixed into the video.
clip.width/height/duration/video are set after ready. FX.clip.time(t, o, duration) returns the footage time. */
(() => {
  const FX = (window.FX = window.FX || {});
  const num = (v, d) => (typeof v === 'number' && isFinite(v) ? v : d);

  function time(t, o = {}, duration = Infinity) {
    const from = Math.max(0, num(o.from, 0)), to = Math.min(duration, num(o.to, duration));
    let s = from + Math.max(0, t - num(o.at, 0)) * num(o.rate, 1);
    const len = to - from;
    if (o.loop && len > 0 && isFinite(len)) s = from + (((s - from) % len) + len) % len;
    /* +0.5 ms: a frame time like 7/30 must not fall into the frame before it */
    return Math.max(0, Math.min(s + 0.0005, to - 0.001));
  }

  FX.clip = function (url) {
    const video = document.createElement('video');
    video.muted = true;
    video.preload = 'auto';
    video.playsInline = true;
    const api = { video, width: 0, height: 0, duration: 0 };
    api.ready = fetch(url)
      .then((r) => { if (!r.ok) throw new Error('FX.clip: ' + url + ' answered ' + r.status); return r.blob(); })
      .then((blob) => new Promise((ok, no) => {
        video.onloadeddata = () => {
          Object.assign(api, { width: video.videoWidth, height: video.videoHeight, duration: video.duration });
          ok(api);
        };
        video.onerror = () => no(new Error('FX.clip: cannot decode ' + url));
        video.src = URL.createObjectURL(blob);
      }));

    const seekTo = (s) => new Promise((ok, no) => {
      if (Math.abs(video.currentTime - s) < 1e-4 && !video.seeking) return ok();
      /* 'seeked' can fire before the new picture is in the element (seen with h264): wait for the presented frame too.
         The timeout covers a seek that presents no new frame. */
      let left = video.requestVideoFrameCallback ? 2 : 1, timer = 0;
      const done = () => { if (--left === 0) { clearTimeout(timer); ok(); } };
      if (left === 2) video.requestVideoFrameCallback(done);
      video.onseeked = () => { done(); if (left > 0) timer = setTimeout(ok, 500); };
      video.onerror = () => no(new Error('FX.clip: seek failed in ' + url));
      video.currentTime = s;
    });

    /* one seek at a time, so two draws of the same clip cannot steal each other's 'seeked' event */
    let queue = Promise.resolve();
    api.draw = (canvas, t, o = {}) => {
      const job = queue.then(() => api.ready).then(() => seekTo(time(t, o, api.duration))).then(() => {
        const g = canvas.getContext('2d');
        const x = num(o.x, 0), y = num(o.y, 0), w = num(o.w, canvas.width), h = num(o.h, canvas.height);
        const vw = api.width, vh = api.height, fit = o.fit || 'cover';
        g.clearRect(x, y, w, h);
        if (fit === 'stretch') g.drawImage(video, x, y, w, h);
        else if (fit === 'contain') {
          const k = Math.min(w / vw, h / vh);
          g.drawImage(video, x + (w - vw * k) / 2, y + (h - vh * k) / 2, vw * k, vh * k);
        } else {
          const k = Math.max(w / vw, h / vh), sw = w / k, sh = h / k;
          g.drawImage(video, (vw - sw) / 2, (vh - sh) / 2, sw, sh, x, y, w, h);
        }
      });
      queue = job.catch(() => {});
      return job;
    };
    return api;
  };
  FX.clip.time = time;
})();
