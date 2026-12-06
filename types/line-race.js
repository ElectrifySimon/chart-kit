/* types/line-race.js: several lines drawing left to right at the same time, each
 * carrying its name and its current value at the head, with one year counter.
 *
 * The comparison is the point: the viewer watches the gaps between lines open or
 * close, rather than reading a finished chart with a legend.
 *
 * Data: [{name, color?, points: [[x, y], ...]}, ...] on a shared x grid, sorted.
 * Options (all optional):
 *   x:        {min, max, step}            default from the data extent
 *   y:        {min, max, step}            default 0 to data max, rounded up
 *   value:    {prefix, suffix, decimals}  default '', '', 2
 *   emphasis: series name to draw heavier
 *   endAt:    'head' | 'end'              where the name labels ride, default head
 *   labelGap: number                      px between dot and label, default 9
 *   badge:    'year' | 'year-value'       default 'year'
 */
(function () {
  'use strict';
  var K = window.ChartKit;

  K.register('line-race', {
    create: function (ctx) {
      var T = K.TOKENS;
      var races = (ctx.data || []).filter(function (s) { return s && s.points && s.points.length; });
      var o = ctx.options || {};
      var value = Object.assign({prefix: '', suffix: '', decimals: 2}, o.value || {});
      var gap = o.labelGap != null ? o.labelGap : 9;
      // every series shares the annual grid; the shortest one sets the clock
      var n = Math.min.apply(null, races.map(function (s) { return s.points.length; }));

      var xs = [], ys = [];
      races.forEach(function (s) {
        s.points.forEach(function (p) { xs.push(p[0]); ys.push(p[1]); });
      });
      var xMin = (o.x && o.x.min != null) ? o.x.min : Math.min.apply(null, xs);
      var xMax = (o.x && o.x.max != null) ? o.x.max : Math.max.apply(null, xs);
      var xStep = (o.x && o.x.step) || 10;
      var yMax = (o.y && o.y.max != null) ? o.y.max : Math.ceil(Math.max.apply(null, ys));
      var yStep = (o.y && o.y.step) || (yMax / 7);

      races.forEach(function (s, i) {
        s.color = s.color || ctx.palette[i % ctx.palette.length];
      });

      function fmt(v) {
        var num = Number(v).toLocaleString('en-GB', {
          minimumFractionDigits: value.decimals, maximumFractionDigits: value.decimals
        });
        return value.prefix + num + value.suffix;
      }
      function label(s, x, y) {
        return s.name + (o.labelGap === 0 ? '' : '   ' + fmt(y));
      }

      var option = Object.assign(K.base(), {
        // the labels ride at the head, so the plot keeps a right band for them and
        // the stroke never runs under its own name
        grid: {left: 4, right: o.labelGutter != null ? o.labelGutter : '21%', top: 26, bottom: 34, containLabel: true},
        xAxis: K.axisX({
          min: xMin, max: xMax + (xMax - xMin) * 0.012, interval: xStep,
          axisLabel: {color: T.muted, fontSize: 11, fontFamily: 'Figtree',
            formatter: function (v) { return String(Math.min(Math.round(v), xMax)); }}
        }),
        yAxis: K.axisY({
          min: 0, max: yMax, interval: yStep,
          axisLabel: {color: T.muted, fontSize: 11, fontFamily: 'Figtree',
            formatter: function (v) { return String(v); }}
        }),
        series: races.map(function (s) {
          return {
            id: 'race-' + s.name, name: s.name, type: 'line', symbol: 'none', data: [],
            lineStyle: {width: o.emphasis === s.name ? 3 : 2, color: s.color, cap: 'round'},
            itemStyle: {color: s.color},
            emphasis: {focus: 'series'}, z: o.emphasis === s.name ? 3 : 2
          };
        }).concat(races.map(function (s, i) {
          // the dot and its name are drawn by hand: a label engine re-flows text
          // every frame, and six labels on a falling pack need a fixed anchor
          return {
            id: 'head-' + s.name, name: s.name, type: 'custom', data: [], z: 5,
            clip: false, silent: true,
            renderItem: function (params, api) {
              var pt = api.coord([api.value(0), api.value(1)]);
              var dy = api.value(2);
              var t = label(s, api.value(0), api.value(1));
              return {
                type: 'group',
                children: [
                  {type: 'circle', shape: {cx: pt[0], cy: pt[1], r: 3.4},
                   style: {fill: s.color, stroke: '#fff', lineWidth: 1.6}},
                  {type: 'text',
                   style: {
                     x: pt[0] + gap, y: pt[1] + dy, text: t,
                     fill: s.color, font: '600 11.5px Figtree', textAlign: 'left',
                     textVerticalAlign: 'middle'
                   }}
                ]
              };
            }
          };
        }))
      });

      var total = n;
      var years = races[0].points.map(function (p) { return p[0]; });

      return {
        option: option,

        frame: function (frac, state) {
          if (!total) return null;
          // a fractional head, so an annual series crawls instead of stepping
          var pos = Math.max(1, Math.min(total - 0.0001, frac * (total - 1) + 1));
          var i0 = Math.floor(pos) - 1;
          var f = pos - 1 - i0;
          var st = Math.max(0, Math.min(1, f));
          var shown = races.map(function (s) {
            var slice = s.points.slice(0, i0 + 1);
            var a = s.points[i0], b = s.points[Math.min(total - 1, i0 + 1)];
            if (a && b && st > 0) slice.push([a[0] + (b[0] - a[0]) * st, a[1] + (b[1] - a[1]) * st]);
            return slice;
          });

          var year = years[i0] + (years[Math.min(total - 1, i0 + 1)] - years[i0]) * st;
          state.lastX = year;
          state.year = Math.round(year);

          if (ctx.shell && ctx.shell.badge) {
            var b = ctx.shell.badge;
            b.children[0].textContent = String(Math.round(year));
            b.children[0].style.fontSize = '20px';
            b.children[1].textContent = o.badge === 'year-value' ? fmt(shown[0][shown[0].length - 1][1]) : '';
            b.style.display = 'inline-flex';
            b.style.margin = '-4px 0 6px';
          }

          // two series with the same value stack their labels on one pixel: nudge
          // each head label apart vertically, in pixel space, before drawing it
          var gapPx = 14.5;
          var offs = races.map(function () { return 0; });
          var heads = shown.map(function (pts) { return pts[pts.length - 1]; });
          var px = heads.map(function (p) {
            var v = ctx.chart.convertToPixel({gridIndex: 0}, [p[0], p[1]]);
            return Array.isArray(v) ? v[1] : null;
          });
          if (px.every(function (v) { return v != null; })) {
            var order = px.map(function (_, i) { return i; })
              .sort(function (a, b) { return px[a] - px[b]; });
            var want = order.map(function (i) { return px[i]; });
            for (var j = 1; j < want.length; j++) {
              if (want[j] - want[j - 1] < gapPx) want[j] = want[j - 1] + gapPx;
            }
            var lo = px[order[0]], hi = px[order[order.length - 1]];
            if (hi - lo < gapPx * (order.length - 1)) {
              // more labels than the plot has room for: centre the block on the
              // original span and let the excess spread evenly
              var mid = (lo + hi) / 2, span = gapPx * (order.length - 1);
              want = order.map(function (_, k) { return mid - span / 2 + k * gapPx; });
            }
            order.forEach(function (i, k) { offs[i] = want[k] - px[i]; });
          }

          return {
            animation: false,
            tooltip: {show: false},
            series: races.map(function (s, i) {
              return {id: 'race-' + s.name, data: shown[i]};
            }).concat(races.map(function (s, i) {
              var pts = shown[i];
              var last = pts[pts.length - 1];
              // x, y, and the vertical nudge the name needs to clear its neighbours
              return {id: 'head-' + s.name, data: [[last[0], last[1], Math.round(offs[i])]]};
            }))
          };
        },

        done: function (state) {
          return {
            tooltip: K.tip(function (ps) {
              var rows = ps.filter(function (p) { return p.seriesId.indexOf('race-') === 0 && p.value; })
                .sort(function (a, b) { return b.value[1] - a.value[1]; })
                .map(function (p) {
                  return '<div style="display:flex;gap:8px;align-items:center;line-height:1.6">' +
                    '<span style="width:8px;height:8px;border-radius:50%;background:' + p.color + '"></span>' +
                    '<span style="flex:1">' + p.seriesName + '</span>' +
                    '<b>' + fmt(p.value[1]) + '</b></div>';
                }).join('');
              return '<div style="font-weight:700;margin-bottom:4px">' + Math.round(state.lastX) + '</div>' + rows;
            })
          };
        }
      };
    }
  });
})();
