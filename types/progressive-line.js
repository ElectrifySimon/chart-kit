/* types/progressive-line.js: a line or area chart that draws itself left to right.
 *
 * Data: [[x, y], ...] already sorted by x. Densify before mounting (see
 * references/progressive-line.md), or a yearly series will step visibly.
 *
 * Options (all optional):
 *   x:        {min, max, step}            default from the data extent
 *   y:        {min, max, step}            default 0 to data max, rounded up
 *   value:    {prefix, suffix, decimals}  default '$', 'B', 1
 *   color:    line colour                 default ChartKit blue
 *   area:     fill under the line         default true
 *   headLabel: function (x, y) -> string  default "1982  ·  $7.6B"
 *   nudgeAfterX: number                   move the head label left after this x
 */
(function () {
  'use strict';
  var K = window.ChartKit;

  K.register('progressive-line', {
    create: function (ctx) {
      var T = K.TOKENS;
      var data = ctx.data || [];
      var o = ctx.options || {};
      var value = Object.assign({prefix: '$', suffix: 'B', decimals: 1}, o.value || {});
      var color = o.color || T.blue;

      var xs = data.map(function (d) { return d[0]; });
      var ys = data.map(function (d) { return d[1]; });
      var xMin = (o.x && o.x.min != null) ? o.x.min : Math.min.apply(null, xs);
      var xMax = (o.x && o.x.max != null) ? o.x.max : Math.max.apply(null, xs);
      var xStep = (o.x && o.x.step) || 10;
      var yMax = (o.y && o.y.max != null) ? o.y.max : Math.ceil(Math.max.apply(null, ys) / 10) * 10;
      var yStep = (o.y && o.y.step) || (yMax / 8);

      function fmt(y) {
        var n = Number(y).toLocaleString('en-GB', {
          minimumFractionDigits: value.decimals, maximumFractionDigits: value.decimals
        });
        return value.prefix + n + value.suffix;
      }
      function headLabel(x, y) {
        if (o.headLabel) return o.headLabel(x, y);
        return Math.round(x) + '  \u00b7  ' + fmt(y);
      }

      var grid = Object.assign({}, K.base().grid, o.grid || {});

      var option = Object.assign(K.base(), {
        grid: grid,
        xAxis: K.axisX({
          min: xMin, max: xMax, interval: xStep,
          axisLabel: {color: T.muted, fontSize: 11, fontFamily: 'Figtree',
            formatter: function (v) { return String(Math.round(v)); }}
        }),
        yAxis: K.axisY({
          min: 0, max: yMax, interval: yStep,
          axisLabel: {color: T.muted, fontSize: 11, fontFamily: 'Figtree',
            formatter: function (v) { return String(Math.round(v)); }}
        }),
        series: [
          {
            id: 'curve', type: 'line', symbol: 'none', data: [],
            lineStyle: {width: 2, color: color},
            itemStyle: {color: color},
            areaStyle: o.area === false ? null : {color: 'rgba(0,115,167,.10)'},
            emphasis: {focus: 'series'}, z: 2
          },
          {
            id: 'head', type: 'scatter', symbolSize: 8, data: [], z: 4,
            itemStyle: {color: color},
            label: {
              show: true, position: 'top', distance: 10,
              formatter: function (p) { return headLabel(p.value[0], p.value[1]); },
              backgroundColor: color, color: '#fff', fontSize: 11.5, fontWeight: 600,
              padding: [4, 8], borderRadius: 6
            }
          }
        ]
      });

      var total = data.length;

      return {
        option: option,

        frame: function (frac, state) {
          if (!total) return null;
          var n = Math.max(2, Math.min(total, Math.floor(frac * (total - 1)) + 1));
          var slice = data.slice(0, n);
          var last = slice[n - 1];
          state.lastX = last[0];
          state.lastY = last[1];

          var nudge = o.nudgeAfterX != null && last[0] > o.nudgeAfterX;
          var off = o.headOffset || [0, 0];

          if (ctx.shell && ctx.shell.badge) {
            ctx.shell.badge.children[0].textContent = String(Math.round(last[0]));
            ctx.shell.badge.children[1].textContent = fmt(last[1]);
          }

          return {
            animation: false,
            tooltip: {show: false},
            series: [
              {id: 'curve', data: slice},
              {id: 'head', data: [[last[0], last[1]]],
               label: {offset: nudge ? [-46, -2] : off}}
            ]
          };
        },

        done: function (state) {
          var last = data[total - 1];
          return {
            tooltip: K.tip(function (ps) {
              var p = ps.find(function (x) { return x.seriesId === 'curve'; });
              if (!p) return '';
              return '<b>' + Math.round(p.value[0]) + '</b> &nbsp; ' + fmt(p.value[1]);
            })
          };
        }
      };
    }
  });
})();
