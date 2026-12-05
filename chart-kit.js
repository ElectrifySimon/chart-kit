/* chart-kit.js: shared infrastructure for custom chart types.
 *
 * What it owns, so a new chart type does not re-implement any of it:
 *   tokens and palette      the electrify-planning / IRENA house values
 *   axis and tooltip        one set of defaults, one look
 *   figure shell            card, title, unit line, source, replay button
 *   the clock               requestAnimationFrame, duration, fps telemetry
 *   lifecycle               resize, reduced motion, replay, destroy
 *   the registry            name -> factory, so types are pluggable
 *
 * A type supplies three things:
 *   option                  the initial ECharts option
 *   frame(frac, state)      a partial option merged on every tick
 *   done(state)             a partial option merged once the sweep ends (optional)
 *
 * Usage:
 *   ChartKit.register('my-type', {create: function (ctx) { ... }});
 *   var h = ChartKit.mount(document.getElementById('host'), {
 *     type: 'my-type', data: rows, title: '...', unit: '...', source: '...'
 *   });
 */
(function (global) {
  'use strict';

  var TOKENS = {
    bg: '#f5f7fa', surface: '#ffffff', ink: '#0f172a', ink2: '#334155',
    muted: '#64748b', line: '#e2e8f0', line2: '#cbd5e1',
    blue: '#0073AB', blueInk: '#006191', green: '#2f7d4f', tint: '#eef4f8'
  };

  var PALETTE = ['#0073a7', '#f3913a', '#fdc428', '#90d7c8', '#d35079', '#95c11f',
                 '#976e46', '#64748b', '#0ea5e9', '#8b5cf6', '#ef4444', '#14b8a6'];

  var FONT = 'Figtree, "Helvetica Neue", Arial, sans-serif';

  /* ---------------------------------------------------------------- axes */

  function axisCommon(extra) {
    var a = {
      axisLine: {lineStyle: {color: TOKENS.line2}},
      axisTick: {show: false},
      axisLabel: {color: TOKENS.muted, fontSize: 11, fontFamily: 'Figtree'},
      splitLine: {show: true, lineStyle: {color: TOKENS.line}}
    };
    return Object.assign(a, extra || {});
  }

  function axisX(extra) {
    return axisCommon(Object.assign({type: 'value', splitLine: {show: false}}, extra || {}));
  }

  function axisY(extra) {
    return axisCommon(Object.assign({type: 'value'}, extra || {}));
  }

  /* ------------------------------------------------------------- tooltip */

  function tip(formatter, extra) {
    return Object.assign({
      trigger: 'axis',
      backgroundColor: '#fff',
      borderColor: TOKENS.line,
      borderWidth: 1,
      padding: [10, 12],
      textStyle: {color: TOKENS.ink, fontSize: 12.5, fontFamily: FONT},
      axisPointer: {type: 'line', lineStyle: {color: TOKENS.line2, width: 1}},
      extraCssText: 'box-shadow:0 8px 24px -12px rgba(15,23,42,.3);border-radius:8px;'
    }, formatter ? {formatter: formatter} : {}, extra || {});
  }

  function base(extra) {
    return Object.assign({
      color: PALETTE,
      textStyle: {fontFamily: FONT, color: TOKENS.ink},
      animation: true,
      animationDuration: 900,
      animationDurationUpdate: 400,
      animationEasing: 'cubicOut',
      grid: {left: 4, right: 18, top: 26, bottom: 34, containLabel: true}
    }, extra || {});
  }

  /* ------------------------------------------------------------ registry */

  var TYPES = {};

  function register(name, factory) {
    if (!name || !factory || typeof factory.create !== 'function') {
      throw new Error('ChartKit.register needs a name and a factory with create()');
    }
    TYPES[name] = factory;
    return factory;
  }

  function get(name) { return TYPES[name] || null; }
  function types() { return Object.keys(TYPES); }

  /* --------------------------------------------------------------- shell */

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  function shell(host, spec) {
    host.innerHTML = '';
    var fig = el('figure', 'ck-figure');
    if (spec.title) fig.appendChild(el('p', 'ck-title', spec.title));
    if (spec.unit) fig.appendChild(el('p', 'ck-unit', spec.unit));

    var badge = null;
    if (spec.readout) {
      badge = el('div', 'ck-badge');
      var y = el('span', 'ck-year', '');
      var v = el('span', 'ck-value', '');
      badge.appendChild(y);
      badge.appendChild(v);
      fig.appendChild(badge);
    }

    var plot = el('div', 'ck-plot');
    if (spec.height) plot.style.height = spec.height + 'px';
    fig.appendChild(plot);

    var foot = el('div', 'ck-foot');
    var source = el('p', 'ck-source', spec.source || '');
    var btn = el('button', 'ck-btn', spec.replayLabel || 'Replay');
    btn.type = 'button';
    var ctl = el('div', 'ck-ctl');
    ctl.appendChild(btn);
    foot.appendChild(source);
    foot.appendChild(ctl);
    fig.appendChild(foot);

    host.appendChild(fig);
    if (spec.note) host.appendChild(el('p', 'ck-note', spec.note));
    return {root: fig, plot: plot, source: source, button: btn, badge: badge};
  }

  /* --------------------------------------------------------------- mount */

  function mount(host, spec) {
    if (!global.echarts) throw new Error('ChartKit.mount needs echarts on the page');
    var factory = get(spec.type);
    if (!factory) throw new Error('Unknown chart type: ' + spec.type);

    var s = shell(host, spec);
    var chart = global.echarts.init(s.plot, null, {renderer: 'canvas'});
    var options = spec.options || {};
    var duration = spec.duration || options.duration || 7000;

    var state = {
      type: spec.type, frames: 0, progress: 0, fps: 0,
      done: false, lastX: null, lastY: null, startedAt: 0
    };

    var ctx = {
      chart: chart, data: spec.data || [], options: options,
      tokens: TOKENS, palette: PALETTE, shell: s, state: state
    };

    var impl = factory.create(ctx);
    chart.setOption(impl.option || base());

    function draw(frac) {
      var f = Math.max(0, Math.min(1, frac));
      var patch = impl.frame ? impl.frame(f, state) : null;
      if (patch) chart.setOption(patch, {lazyUpdate: false});
      state.progress = f;
      state.frames++;
      return state;
    }

    function finish() {
      if (state.done) return;
      state.done = true;
      var patch = impl.done ? impl.done(state) : null;
      if (patch) chart.setOption(patch);
      if (s.button) s.button.disabled = false;
    }

    var raf = null, running = false;

    function play() {
      if (running) return;
      running = true;
      state.frames = 0;
      var t0 = performance.now(), tPrev = t0;
      state.startedAt = t0;
      (function step(t) {
        var p = Math.min(1, (t - t0) / duration);
        var dt = t - tPrev; tPrev = t;
        if (dt > 0) state.fps = Math.round(1000 / dt);
        draw(p);
        if (p < 1) { raf = requestAnimationFrame(step); }
        else { running = false; finish(); }
      })(t0);
      if (!raf) raf = requestAnimationFrame(function () {});
    }

    function finishNow() {
      if (raf) cancelAnimationFrame(raf);
      raf = null;
      draw(1);
      finish();
      running = false;
    }

    function replay() {
      if (raf) cancelAnimationFrame(raf);
      raf = null;
      running = false;
      state.done = false;
      state.frames = 0;
      draw(0);
      play();
    }

    if (s.button) s.button.addEventListener('click', replay);

    function resize() {
      chart.resize();
      if (impl.resize) impl.resize(state);
    }
    window.addEventListener('resize', resize);

    var ticking = false;
    if (global.ResizeObserver) {
      var ro = new ResizeObserver(function () {
        if (ticking) return;
        ticking = true;
        requestAnimationFrame(function () { ticking = false; resize(); });
      });
      ro.observe(s.plot);
    }

    var reduced = global.matchMedia && global.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (spec.autoplay === false) { draw(0); }
    else if (reduced) { finishNow(); }
    else { draw(0); play(); }

    if (global.document.fonts && global.document.fonts.ready) {
      global.document.fonts.ready.then(function () { requestAnimationFrame(resize); });
    }

    var handle = {
      chart: chart, state: state, shell: s,
      draw: draw, play: play, replay: replay, finish: finishNow, resize: resize,
      destroy: function () {
        if (raf) cancelAnimationFrame(raf);
        window.removeEventListener('resize', resize);
        chart.dispose();
        host.innerHTML = '';
      }
    };
    return handle;
  }

  global.ChartKit = {
    version: '0.1.0',
    TOKENS: TOKENS, PALETTE: PALETTE, FONT: FONT,
    register: register, types: types, get: get,
    mount: mount, shell: shell,
    axisX: axisX, axisY: axisY, axisCommon: axisCommon, tip: tip, base: base
  };
})(window);
