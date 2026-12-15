/* FX.character: vector people as a pure function of t (sharp at any size). Load after toolbox: <script src="lib/fx-characters.js"></script>.
   FX.character(el, t, {who:'boy'|'girl'|'man'|'woman', colors:{skin,hair,shirt,pants,shoes}, hair:'short'|'long'|'bun',
     at:0, pop:0.4, flip:false, look:0, talk:[[s,e],...], keys:[{t, pose, expr, look}]})
   poses: idle talk explain point wave cheer hips shrug think   exprs: neutral happy surprised sad angry
   el: empty box with a size; the SVG fills it and stands on the bottom edge. */
(() => {
  const made = new WeakMap();
  let uid = 0;
  const PRESETS = {
    boy:   { skin: "#f2c6a0", hair: "#2a2438", hairStyle: "short", shirt: "#1fb6a6", pants: "#33415f", shoes: "#f4f1e8", cheek: "#f29b8b" },
    girl:  { skin: "#e9b48f", hair: "#c24d12", hairStyle: "long",  shirt: "#ff8a3d", pants: "#f7e6c4", shoes: "#ffffff", cheek: "#f08a7a" },
    man:   { skin: "#c98f68", hair: "#1c1c1c", hairStyle: "short", shirt: "#e5484d", pants: "#2d3748", shoes: "#f4f1e8", cheek: "#d9776a" },
    woman: { skin: "#f6d2b8", hair: "#3b2a20", hairStyle: "bun",   shirt: "#6c63ff", pants: "#2d3748", shoes: "#ffffff", cheek: "#f29b8b" },
  };
  // arm angles in degrees [left upper, left fore, right upper, right fore]; 0 = hanging down, + = clockwise
  const POSES = {
    idle:    () => [5, -4, -5, 4],
    talk:    (t) => [5, -4, -55 + Math.sin(t * 3) * 4, -95 + Math.sin(t * 4.2) * 8],
    explain: (t) => [30, 40 + Math.sin(t * 2.6) * 6, -55, -95 + Math.sin(t * 3.4) * 8],
    point:   () => [5, -4, -125, 0],
    wave:    (t) => [5, -4, -150, -20 + Math.sin(t * 9) * 25],
    cheer:   (t) => [155 + Math.sin(t * 8) * 4, 10, -155 - Math.sin(t * 8) * 4, -10],
    hips:    () => [40, -75, -40, 75],
    shrug:   () => [40, 100, -40, -100],
    think:   (t) => [5, -4, 10, 150 + Math.sin(t * 1.8) * 3],
  };
  const EXPRS = { // brow dy, brow tilt (inner end lower = +), mouth type
    neutral:   { dy: 0,   tilt: 0,   mouth: "line" },
    happy:     { dy: -3,  tilt: -2,  mouth: "smile" },
    surprised: { dy: -12, tilt: -3,  mouth: "o" },
    sad:       { dy: 2,   tilt: -7,  mouth: "frown" },
    angry:     { dy: 3,   tilt: 8,   mouth: "frown" },
  };
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const ease = (x) => x * x * (3 - 2 * x);
  const back = (x) => { const c = 1.70158; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };

  function hairBack(style, c) {
    if (style === "long") return `<path d="M132 190 Q118 118 200 110 Q282 118 268 190 L278 335 Q242 348 232 300 L168 300 Q158 348 122 335 Z" fill="${c}"/>`;
    return "";
  }
  function hairFront(style, c) {
    if (style === "long") return `<path d="M136 188 Q146 116 200 118 Q254 116 264 188 Q238 150 200 146 Q160 150 136 188 Z" fill="${c}"/>`;
    if (style === "bun") return `<circle cx="200" cy="98" r="27" fill="${c}"/><path d="M136 184 Q132 112 200 112 Q268 112 264 184 Q244 144 200 142 Q156 144 136 184 Z" fill="${c}"/>`;
    return `<path d="M136 184 Q126 104 200 106 Q274 104 264 184 Q252 138 214 136 Q196 150 178 140 Q148 142 136 184 Z" fill="${c}"/>`;
  }
  function arm(p, side, c) {
    const x = side < 0 ? 140 : 260;
    return `<g id="${p}${side < 0 ? "L" : "R"}u" transform="translate(${x} 305)">
      <rect x="-17" y="0" width="34" height="98" rx="17" fill="${c.skin}"/>
      <g id="${p}${side < 0 ? "L" : "R"}f" transform="translate(0 90)">
        <rect x="-16" y="-6" width="32" height="88" rx="16" fill="${c.skin}"/>
        <circle cx="0" cy="86" r="20" fill="${c.skin}"/>
      </g>
      <rect x="-21" y="-10" width="42" height="58" rx="19" fill="${c.shirt}"/>
      <rect x="-21" y="40" width="42" height="8" rx="4" fill="#000" opacity="0.14"/>
    </g>`;
  }
  function build(p, c) {
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 800" width="100%" height="100%" preserveAspectRatio="xMidYMax meet" style="display:block;overflow:visible">
    <g id="${p}root">
      <ellipse cx="200" cy="782" rx="95" ry="11" fill="#000" opacity="0.18"/>
      <rect x="140" y="500" width="58" height="250" rx="16" fill="${c.pants}"/>
      <rect x="202" y="500" width="58" height="250" rx="16" fill="${c.pants}"/>
      <ellipse cx="163" cy="766" rx="40" ry="17" fill="${c.shoes}"/>
      <ellipse cx="237" cy="766" rx="40" ry="17" fill="${c.shoes}"/>
      <g id="${p}body">
        <rect x="183" y="236" width="34" height="62" rx="12" fill="${c.skin}"/>
        <path d="M135 300 Q135 278 165 276 L235 276 Q265 278 265 300 L270 500 Q270 516 254 516 L146 516 Q130 516 130 500 Z" fill="${c.shirt}"/>
        <path d="M200 276 L235 276 Q265 278 265 300 L270 500 Q270 516 254 516 L200 516 Z" fill="#000" opacity="0.09"/>
        <path d="M180 276 L200 306 L220 276 Z" fill="${c.skin}"/>
        <g id="${p}head">
          ${hairBack(c.hairStyle, c.hair)}
          <circle cx="138" cy="196" r="13" fill="${c.skin}"/><circle cx="262" cy="196" r="13" fill="${c.skin}"/>
          <ellipse cx="200" cy="190" rx="63" ry="72" fill="${c.skin}"/>
          ${hairFront(c.hairStyle, c.hair)}
          <circle cx="158" cy="216" r="11" fill="${c.cheek}" opacity="0.55"/><circle cx="242" cy="216" r="11" fill="${c.cheek}" opacity="0.55"/>
          <g id="${p}eyes">
            <g id="${p}eL"><ellipse cx="173" cy="190" rx="8" ry="10" fill="#1d1b26"/><circle cx="176" cy="186" r="3" fill="#fff"/></g>
            <g id="${p}eR"><ellipse cx="227" cy="190" rx="8" ry="10" fill="#1d1b26"/><circle cx="230" cy="186" r="3" fill="#fff"/></g>
          </g>
          <path id="${p}bL" d="" stroke="${c.hair}" stroke-width="6" stroke-linecap="round" fill="none"/>
          <path id="${p}bR" d="" stroke="${c.hair}" stroke-width="6" stroke-linecap="round" fill="none"/>
          <path id="${p}mf" d="" fill="#4a1722"/>
          <path id="${p}mt" d="" fill="#ef7f8e"/>
          <path id="${p}ml" d="" stroke="#4a1722" stroke-width="5" stroke-linecap="round" fill="none"/>
        </g>
        ${arm(p, -1, c)}
        ${arm(p, 1, c)}
      </g>
    </g></svg>`;
  }

  function characterFx(el, t, o = {}) {
    let m = made.get(el);
    if (!m) {
      const base = PRESETS[o.who || "boy"] || PRESETS.boy;
      const c = Object.assign({}, base, o.colors || {});
      if (o.hair) c.hairStyle = o.hair;
      const p = "c" + ++uid + "_";
      el.innerHTML = build(p, c);
      const g = (id) => el.querySelector("#" + p + id);
      m = { p, root: g("root"), body: g("body"), head: g("head"), eL: g("eL"), eR: g("eR"), eyes: g("eyes"),
        bL: g("bL"), bR: g("bR"), mf: g("mf"), mt: g("mt"), ml: g("ml"),
        Lu: g("Lu"), Lf: g("Lf"), Ru: g("Ru"), Rf: g("Rf") };
      made.set(el, m);
    }
    const at = o.at || 0, pop = o.pop == null ? 0.4 : o.pop;
    const keys = (o.keys && o.keys.length ? o.keys : [{ t: 0, pose: "idle", expr: "neutral" }]).slice().sort((a, b) => a.t - b.t);
    if (t < at) { el.style.visibility = "hidden"; return 0; }
    el.style.visibility = "visible";
    let i = 0;
    for (let k = 0; k < keys.length; k++) if (keys[k].t <= t) i = k;
    const cur = keys[i], prev = keys[i - 1] || cur;
    const w = i === 0 ? 1 : ease(clamp((t - cur.t) / 0.35, 0, 1));
    const aP = (POSES[prev.pose] || POSES.idle)(t), aC = (POSES[cur.pose] || POSES.idle)(t);
    const ang = aP.map((v, k) => v + (aC[k] - v) * w);
    m.Lu.setAttribute("transform", `translate(140 305) rotate(${ang[0].toFixed(2)})`);
    m.Lf.setAttribute("transform", `translate(0 90) rotate(${ang[1].toFixed(2)})`);
    m.Ru.setAttribute("transform", `translate(260 305) rotate(${ang[2].toFixed(2)})`);
    m.Rf.setAttribute("transform", `translate(0 90) rotate(${ang[3].toFixed(2)})`);

    const eP = EXPRS[prev.expr] || EXPRS.neutral, eC = EXPRS[cur.expr] || EXPRS.neutral;
    const dy = eP.dy + (eC.dy - eP.dy) * w, tilt = eP.tilt + (eC.tilt - eP.tilt) * w;
    const look = ((prev.look || 0) + ((cur.look || 0) - (prev.look || 0)) * w) + (o.look || 0);
    // blink every 3.2 s for 0.14 s
    const ph = (t + 0.9) % 3.2, bl = ph < 0.14 ? Math.abs(ph / 0.07 - 1) : 1;
    const sur = cur.expr === "surprised" ? 1.15 : 1;
    for (const [grp, ex] of [[m.eL, 173], [m.eR, 227]]) {
      grp.setAttribute("transform", `translate(${(look * 4).toFixed(2)} 0) translate(${ex} 190) scale(${sur} ${(Math.max(0.08, bl) * sur).toFixed(3)}) translate(${-ex} -190)`);
    }
    const by = 164 + dy;
    m.bL.setAttribute("d", `M156 ${(by - tilt).toFixed(1)} L190 ${(by + tilt).toFixed(1)}`);
    m.bR.setAttribute("d", `M210 ${(by + tilt).toFixed(1)} L244 ${(by - tilt).toFixed(1)}`);

    // mouth
    let a = 0;
    for (const s of o.talk || []) if (t >= s[0] && t <= s[1]) a = Math.abs(Math.sin(t * 15)) * (0.55 + 0.45 * Math.sin(t * 6.7 + 1));
    const type = eC.mouth, cx = 200, cy = 236;
    let mf = "", mt = "", ml = "";
    if (a > 0.02) {
      const h = 4 + 20 * a, wd = type === "smile" ? 24 : 18;
      mf = `M${cx - wd} ${cy - 2} Q${cx} ${cy - 2 + h * 1.6} ${cx + wd} ${cy - 2} Q${cx} ${cy - 6} ${cx - wd} ${cy - 2} Z`;
      mt = `M${cx - wd * 0.55} ${cy - 2 + h * 1.15} Q${cx} ${cy - 2 + h * 0.8} ${cx + wd * 0.55} ${cy - 2 + h * 1.15} Q${cx} ${cy - 2 + h * 1.5} ${cx - wd * 0.55} ${cy - 2 + h * 1.15} Z`;
    } else if (type === "smile") {
      mf = `M${cx - 26} ${cy - 6} Q${cx} ${cy + 30} ${cx + 26} ${cy - 6} Q${cx} ${cy + 2} ${cx - 26} ${cy - 6} Z`;
      mt = `M${cx - 12} ${cy + 12} Q${cx} ${cy + 6} ${cx + 12} ${cy + 12} Q${cx} ${cy + 22} ${cx - 12} ${cy + 12} Z`;
    } else if (type === "o") {
      mf = `M${cx - 11} ${cy + 2} Q${cx - 11} ${cy - 14} ${cx} ${cy - 14} Q${cx + 11} ${cy - 14} ${cx + 11} ${cy + 2} Q${cx + 11} ${cy + 20} ${cx} ${cy + 20} Q${cx - 11} ${cy + 20} ${cx - 11} ${cy + 2} Z`;
    } else if (type === "frown") {
      ml = `M${cx - 18} ${cy + 6} Q${cx} ${cy - 8} ${cx + 18} ${cy + 6}`;
    } else {
      ml = `M${cx - 16} ${cy} Q${cx} ${cy + 6} ${cx + 16} ${cy}`;
    }
    m.mf.setAttribute("d", mf); m.mt.setAttribute("d", mt); m.ml.setAttribute("d", ml);

    // idle life: breathing + head bob
    const br = 1 + 0.008 * Math.sin(t * 2.4);
    m.body.setAttribute("transform", `translate(200 516) scale(${br.toFixed(4)}) translate(-200 -516)`);
    m.head.setAttribute("transform", `translate(0 ${(Math.sin(t * 2.4) * 1.6).toFixed(2)}) rotate(${(Math.sin(t * 1.3) * 1.2).toFixed(2)} 200 260) translate(200 276) scale(1.2) translate(-200 -276)`);

    // pop-in + flip
    const k = pop > 0 ? clamp((t - at) / pop, 0, 1) : 1, sc = pop > 0 ? back(k) : 1;
    const fl = o.flip ? "translate(400 0) scale(-1 1) " : "";
    m.root.setAttribute("transform", `${fl}translate(200 782) scale(${sc.toFixed(4)}) translate(-200 -782)`);
    m.root.setAttribute("opacity", Math.min(1, k * 2.5).toFixed(3));
    return k;
  }
  characterFx.presets = PRESETS;
  characterFx.poses = Object.keys(POSES);
  characterFx.exprs = Object.keys(EXPRS);
  window.FX = window.FX || {};
  window.FX.character = characterFx;
})();
