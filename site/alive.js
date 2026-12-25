/* Motion for the site, in plain JavaScript. Without this file the page still shows everything.
   1. The dotted figure in the header (ordered dithering on a canvas)
   2. The before/after slider
   3. The 3D picture (WebGL and a depth map)
   4. The light that follows the pointer on cards
   The exploded view, the reveals and the roadmap line are CSS only (style.css). */
(() => {
  "use strict";
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const smooth = (x) => x * x * (3 - 2 * x);
  const onScreen = (el, change) => new IntersectionObserver((e) => change(e[e.length - 1].isIntersecting)).observe(el);

  /* ---------- 1. Dotted figure ---------- */

  // 8x8 Bayer matrix: the threshold that decides which dots are lit.
  const BAYER = (() => {
    let m = [[0]];
    for (let n = 1; n < 8; n *= 2) {
      const next = Array.from({ length: n * 2 }, () => []);
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
        const v = m[y][x] * 4;
        next[y][x] = v; next[y][x + n] = v + 2; next[y + n][x] = v + 3; next[y + n][x + n] = v + 1;
      }
      m = next;
    }
    return m.flat().map((v) => (v + 0.5) / 64);
  })();

  // Same "random" number for the same dot every time.
  const hash = (i) => { const s = Math.sin(i * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

  // A shape fills lum (0..1, how many dots are lit) and ink (0..1, how strong they are) for an n x n grid.
  const SHAPES = {
    // VESTIGIUM Universe: clusters of stars that form a V.
    galaxy() {
      const centres = [
        [-.87, -.58], [-.57, -.6], [-.43, -.38], [-.67, -.24], [-.24, -.08], [-.5, 0], [-.34, .26], [-.14, .58],
        [.55, -.56], [.85, -.49], [.34, -.27], [.71, -.23], [.21, 0], [.49, .08], [.06, .26], [.35, .34], [.14, .62]];
      const stars = [];
      centres.forEach(([x, y], c) => {
        for (let i = 0; i < 64; i++) {
          const up = 1 - 2 * (i + .5) / 64, r = Math.sqrt(1 - up * up), a = i * 2.39996;
          stars.push([x, y, r * Math.cos(a), up, r * Math.sin(a), c]);
        }
      });
      return (n, t, lum, ink) => {
        const turn = Math.sin(t * .35) * .5, ct = Math.cos(turn), st = Math.sin(turn);
        for (const [cx, cy, x, y, z, c] of stars) {
          const a = t * .35 + c, sx = x * Math.cos(a) + z * Math.sin(a), sz = z * Math.cos(a) - x * Math.sin(a);
          const px = cx + sx * .14, pz = sz * .14 + Math.sin(c * 2.1) * .16;
          const gx = Math.round(((px * ct + pz * st) * .98 + 1) / 2 * n), gy = Math.round(((cy + y * .14) * .98 + 1) / 2 * n);
          if (gx < 0 || gy < 0 || gx >= n || gy >= n) continue;
          const k = gy * n + gx;
          lum[k] = 1; ink[k] = Math.max(ink[k], .35 + .65 * (sz + 1) / 2);
        }
      };
    },

    // Revocamen's raven, with a light that sweeps backwards, like an undo.
    raven() {
      const path = new Path2D("M52 214 C104 160 158 138 206 122 C236 88 274 74 312 78 C408 88 470 170 466 268 C462 372 380 446 268 446 C190 446 120 436 34 448 C130 392 268 372 270 278 C271 236 238 206 196 204 C148 202 100 206 52 214 Z M269 158 a17 17 0 1 0 -34 0 a17 17 0 1 0 34 0 Z");
      let mask, size = 0;
      return (n, t, lum, ink) => {
        if (size !== n) {
          const c = document.createElement("canvas"); c.width = c.height = size = n;
          const g = c.getContext("2d", { willReadFrequently: true });
          g.scale(n / 512, n / 512); g.fill(path, "evenodd");
          mask = g.getImageData(0, 0, n, n).data;
        }
        for (let y = 0, k = 0; y < n; y++) for (let x = 0; x < n; x++, k++) {
          const a = mask[k * 4 + 3] / 255;
          if (a < .3) continue;
          const u = x / n, v = y / n, wave = .5 + .5 * Math.cos((u * .9 + v * .5) * 7 + t * .9);
          lum[k] = a * (.2 + .22 * (1 - v) + .62 * wave * wave); ink[k] = .5 + .5 * wave;
        }
      };
    },

    // Spatium: a turning planet with rings.
    planet() {
      const R = .54, tilt = -.42, ct = Math.cos(tilt), st = Math.sin(tilt);
      return (n, t, lum, ink) => {
        for (let gy = 0, k = 0; gy < n; gy++) for (let gx = 0; gx < n; gx++, k++) {
          const u = (gx + .5) / n * 2 - 1, v = (gy + .5) / n * 2 - 1;
          const x = u * ct + v * st, y = v * ct - u * st;          // in the planet's own tilt
          const rr = Math.hypot(x, y / .3), rs = Math.hypot(x, y);
          const ring = rr > .66 && rr < .99 && !(rr > .84 && rr < .87);
          if (ring && (y > 0 || rs > R)) {
            const shade = x > .1 && y < 0 && Math.abs(y + .1 * x) < .16 && x < .8 ? .15 : 1;   // the planet's shadow
            lum[k] = (.5 + .3 * Math.sin(rr * 46 + 1) + .12 * Math.sin(Math.atan2(y / .3, x) * 3 - t * .8)) * shade;
            ink[k] = .8;
          } else if (rs < R) {
            const nx = x / R, ny = y / R, nz = Math.sqrt(1 - nx * nx - ny * ny);
            const light = clamp((-.62 * nx - .42 * ny + .66 * nz));
            const lon = Math.atan2(nx, nz) + t * .35, lat = Math.asin(clamp(ny, -1, 1));
            const bands = .72 + .2 * Math.sin(lat * 13 + .5 * Math.sin(lon * 2)) + .16 * Math.sin(lon * 3 + lat * 4) * Math.cos(lat);
            lum[k] = light * light * bands * 1.15 + .012; ink[k] = .45 + .55 * light;
          }
        }
      };
    },
  };

  const picker = document.querySelector(".picker");
  if (picker) dottedFigure();

  function dottedFigure() {
    const links = [...picker.querySelectorAll("a")].filter((a) => SHAPES[a.dataset.shape]);
    const canvas = document.createElement("canvas");
    const g = canvas.getContext("2d");
    if (!g || !links.length) return;
    canvas.className = "sky";
    canvas.setAttribute("aria-hidden", "true");
    document.body.prepend(canvas);

    const space = document.querySelector(".figure-space"), button = picker.querySelector(".motion");
    const shapes = links.map((a) => SHAPES[a.dataset.shape]());
    const HOLD = 7, CHANGE = 1.1, INTRO = 1.5;
    let W = 0, H = 0, cx = 0, cy = 0, size = 0, cell = 5, n = 0, lum, ink, lum2, ink2, dust = [];
    let now = 0, from = 0, to = 0, change = 1, held = false, sinceChange = 0;
    let intro = reduced.matches ? 0 : 1, playing = !reduced.matches, visible = true, last = 0, raf = 0;
    const mouse = { x: 0, y: 0, power: 0, target: 0 };

    function measure() {
      const s = space.getBoundingClientRect(), top = s.top + scrollY;
      W = document.documentElement.clientWidth;
      H = Math.round(document.querySelector(".top").getBoundingClientRect().bottom + scrollY + 160);
      size = Math.min(s.width, s.height); cx = s.left + s.width / 2; cy = top + s.height / 2;
      cell = size > 400 ? 5 : 4;
      const m = Math.round(size / cell);
      if (m !== n) {
        n = m;
        [lum, ink, lum2, ink2] = [0, 0, 0, 0].map(() => new Float32Array(n * n));
      }
      const dpr = Math.min(devicePixelRatio || 1, 2);
      canvas.width = W * dpr; canvas.height = H * dpr;
      canvas.style.height = H + "px";
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      dust = Array.from({ length: Math.round(W / 14) }, (_, i) => [hash(i) * W, hash(i + 900) * H, hash(i + 1800)]);
      draw();
    }

    function show(i) {
      if (i === to) return;
      from = change > .5 ? to : from; to = i; change = playing ? 0 : 1; sinceChange = 0;
      mark(); draw(); start();
    }
    const mark = () => links.forEach((a, i) => a.classList.toggle("on", i === to));

    function draw() {
      if (!n) return;
      g.clearRect(0, 0, W, H);
      const scroll = reduced.matches ? 0 : clamp((scrollY - 20) / (H * .62));
      const burst = Math.max(scroll, intro * intro);
      const fade = Math.pow(1 - burst, .7);
      if (fade <= .01) return;
      lum.fill(0); ink.fill(0);
      shapes[to](n, now, lum, ink);
      if (change < 1) { lum2.fill(0); ink2.fill(0); shapes[from](n, now, lum2, ink2); }

      const buckets = [[], [], [], [], []];
      const push = Math.pow(burst, 1.5), stretch = Math.pow(burst, 1.15), reach = size * .22, far = Math.max(W, H) * .55;
      for (let y = 0, k = 0; y < n; y++) for (let x = 0; x < n; x++, k++) {
        const old = change < 1 && hash(k) > change, l = old ? lum2[k] : lum[k];
        if (l <= BAYER[(y & 7) * 8 + (x & 7)]) continue;
        let px = cx + (x + .5) * cell - size / 2, py = cy + (y + .5) * cell - size / 2;
        if (mouse.power > .01) {
          const dx = px - mouse.x, dy = py - mouse.y, d = Math.hypot(dx, dy) || 1;
          if (d < reach) { const f = Math.pow(1 - d / reach, 2) * 34 * mouse.power; px += dx / d * f; py += dy / d * f; }
        }
        const b = buckets[Math.min(4, (old ? ink2[k] : ink[k]) * 5 | 0)];
        if (burst > .004) {
          const dx = px - cx, dy = py - cy, d = Math.hypot(dx, dy) || 1, speed = .25 + hash(k + 7) * 1.2;
          const go = push * speed * far, len = stretch * speed * far * .3 + dot();
          b.push(px + dx / d * go, py + dy / d * go, dx / d * len, dy / d * len);
        } else b.push(px, py, 0, 0);
      }
      const w = dot();
      buckets.forEach((b, i) => {
        g.globalAlpha = (.28 + .18 * i) * fade;
        if (burst > .004) {
          g.beginPath();
          for (let j = 0; j < b.length; j += 4) { g.moveTo(b[j], b[j + 1]); g.lineTo(b[j] + b[j + 2], b[j + 1] + b[j + 3]); }
          g.lineWidth = w * (1 - burst * .45); g.strokeStyle = "#fff"; g.stroke();
        } else {
          g.fillStyle = "#fff";
          for (let j = 0; j < b.length; j += 4) g.fillRect(b[j] - w / 2, b[j + 1] - w / 2, w, w);
        }
      });
      g.fillStyle = "#fff";
      for (const [x, y, r] of dust) { g.globalAlpha = (.08 + .3 * r * r) * fade; g.fillRect(x, y, 1 + r, 1 + r); }
      g.globalAlpha = 1;
    }
    const dot = () => cell * .56;

    function frame(ms) {
      raf = 0;
      const dt = Math.min((ms - last) / 1000, .1);
      const busy = intro > 0 || change < 1 || Math.abs(mouse.target - mouse.power) > .01 || mouse.power > .01;
      if (!busy && dt < .03) { start(); return; }                // calm: about 30 frames a second
      last = ms;
      if (playing) {
        now += dt; sinceChange += dt;
        if (!held && sinceChange > HOLD && links.length > 1) show((to + 1) % links.length);
      }
      intro = Math.max(0, intro - dt / INTRO);
      change = Math.min(1, change + dt / CHANGE);
      mouse.power += (mouse.target - mouse.power) * Math.min(1, dt * 7);
      draw(); start();
    }
    function start() {
      const needed = playing || intro > 0 || change < 1 || mouse.target > 0 || mouse.power > .01;
      if (!raf && needed && visible && !document.hidden) raf = requestAnimationFrame(frame);
    }

    links.forEach((a, i) => {
      a.addEventListener("pointerenter", () => { held = true; show(i); });
      a.addEventListener("focus", () => { held = true; show(i); });
      a.addEventListener("pointerleave", () => { held = false; sinceChange = 0; });
      a.addEventListener("blur", () => { held = false; sinceChange = 0; });
    });
    const label = () => {
      button.setAttribute("aria-label", playing ? "Pause motion" : "Play motion");
      button.classList.toggle("paused", !playing);
    };
    button.addEventListener("click", () => { playing = !playing; label(); start(); });
    addEventListener("pointermove", (e) => {
      if (e.pointerType === "touch" || reduced.matches || !visible) return;
      mouse.x = e.pageX; mouse.y = e.pageY;
      mouse.target = Math.hypot(mouse.x - cx, mouse.y - cy) < size * .8 ? 1 : 0;
      start();
    }, { passive: true });
    document.documentElement.addEventListener("pointerleave", () => { mouse.target = 0; });
    addEventListener("scroll", () => { if (visible) draw(); }, { passive: true });
    document.addEventListener("visibilitychange", start);
    reduced.addEventListener("change", () => { playing = !reduced.matches; label(); draw(); start(); });
    onScreen(canvas, (v) => { visible = v; start(); });
    new ResizeObserver(measure).observe(document.querySelector(".top"));
    label(); mark(); measure(); start();
  }

  /* ---------- 2. Before/after slider ---------- */
  document.querySelectorAll(".compare").forEach((box) => {
    const stage = box.querySelector(".cmp-stage"), range = box.querySelector("input");
    const [before, after] = [...box.querySelectorAll(".mock-tag")].map((e) => e.textContent);
    const set = () => {
      stage.style.setProperty("--x", range.value + "%");
      range.setAttribute("aria-valuetext", range.value > 50 ? before : after);
    };
    range.addEventListener("input", set); set();
  });

  /* ---------- 3. 3D picture ---------- */
  document.querySelectorAll(".pic[data-depth]").forEach((pic) => {
    if (reduced.matches) return;
    const img = pic.querySelector("img"), depth = new Image();
    let begun = false;
    onScreen(pic, (v) => {
      if (!v || begun) return;
      begun = true;
      depth.src = pic.dataset.depth;
      Promise.all([img.decode(), depth.decode()]).then(() => picture3d(pic, img, depth)).catch(() => {});
    });
  });

  function picture3d(pic, img, depth) {
    const canvas = document.createElement("canvas"), gl = canvas.getContext("webgl", { antialias: false });
    if (!gl) return;
    canvas.width = img.naturalWidth; canvas.height = img.naturalHeight;
    gl.viewport(0, 0, canvas.width, canvas.height);
    canvas.setAttribute("aria-hidden", "true");
    const shader = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return s; };
    const prog = gl.createProgram();
    gl.attachShader(prog, shader(gl.VERTEX_SHADER, "attribute vec2 p;varying vec2 uv;void main(){uv=vec2(p.x+1.,1.-p.y)/2.;gl_Position=vec4(p,0.,1.);}"));
    gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, "precision mediump float;varying vec2 uv;uniform sampler2D pic,depth;uniform vec2 move;void main(){float d=texture2D(depth,uv).r;gl_FragColor=texture2D(pic,uv-move*d);}"));
    gl.bindAttribLocation(prog, 0, "p");
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return;
    gl.useProgram(prog);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    [img, depth].forEach((source, i) => {
      gl.activeTexture(gl.TEXTURE0 + i);
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      for (const [k, v] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, source);
      gl.uniform1i(gl.getUniformLocation(prog, i ? "depth" : "pic"), i);
    });
    const move = gl.getUniformLocation(prog, "move");
    let x = 0, y = 0, mx = 0, my = 0, raf = 0, visible = true;
    const target = () => {
      const r = pic.getBoundingClientRect();
      return [mx * .017, my * .016 + clamp((r.top + r.height / 2) / innerHeight - .5, -.6, .6) * .035];   // pointer and scroll
    };
    function frame() {
      raf = 0;
      const [tx, ty] = target();
      x += (tx - x) * .12; y += (ty - y) * .12;
      gl.uniform2f(move, x, y); gl.drawArrays(gl.TRIANGLES, 0, 3);
      if (Math.abs(tx - x) + Math.abs(ty - y) > .0002) wake();
    }
    const wake = () => { if (!raf && visible) raf = requestAnimationFrame(frame); };
    pic.addEventListener("pointermove", (e) => {
      if (e.pointerType === "touch") return;
      const r = pic.getBoundingClientRect();
      mx = ((e.clientX - r.left) / r.width - .5) * 2; my = ((e.clientY - r.top) / r.height - .5) * 2; wake();
    });
    pic.addEventListener("pointerleave", () => { mx = my = 0; wake(); });
    addEventListener("scroll", wake, { passive: true });
    onScreen(pic, (v) => { visible = v; wake(); });
    canvas.addEventListener("webglcontextlost", () => canvas.remove());
    [x, y] = target(); gl.uniform2f(move, x, y); gl.drawArrays(gl.TRIANGLES, 0, 3);
    pic.append(canvas);
  }

  /* ---------- 4. Light on cards ---------- */
  if (matchMedia("(hover: hover)").matches) {
    document.querySelectorAll(".project, .course, .skill").forEach((card) => {
      card.addEventListener("pointermove", (e) => {
        const r = card.getBoundingClientRect();
        card.style.setProperty("--mx", e.clientX - r.left + "px");
        card.style.setProperty("--my", e.clientY - r.top + "px");
      }, { passive: true });
    });
  }
})();
