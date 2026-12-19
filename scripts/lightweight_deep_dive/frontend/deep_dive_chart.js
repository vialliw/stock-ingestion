/*
 * Deep Dive chart frontend (LC-T2).
 *
 * Plain static component: no build step, no framework, no CDN and no
 * network calls.  Lightweight Charts v5.0.8 is vendored under vendor/.
 * Communicates with the Streamlit host through the standard component
 * postMessage protocol (componentReady / streamlit:render /
 * setFrameHeight) implemented inline so no external script is needed.
 * Every host-bound envelope carries isStreamlitMessage:true — the
 * Streamlit host silently drops unflagged component messages, which is
 * what kept this iframe display:none/0x0 in the LC-T3 deployment smoke
 * until a compliant componentReady was posted (LC-T2R).
 *
 * Payload contract (src.deep_dive.build_chart_payload):
 *   series.candles           [{time, open, high, low, close}]
 *   series.volume            [{time, value}]
 *   series.wma_fast|wma_slow [{time, value}]        (overlay toggles)
 *   series.bollinger_upper|bollinger_central|bollinger_lower
 *   series.ppo|ppo_signal|ppo_histogram             (PPO pane toggle)
 *   series.atr                                      (ATR pane toggle)
 *   series.willr                                    (%R pane toggle)
 *   series.stoch_k|stoch_d                          (Stoch pane toggle)
 *   toggles: wma_fast, wma_slow, ppo, bollinger, atr, volume_profile,
 *            willr, stoch
 *
 * No series is created with a `title` option (LC-T5): the vendored v5
 * renderer draws `title` as an in-pane chip at the last bar's value
 * coordinate — independent of lastValueVisible/priceLineVisible — and
 * those chips overlap the newest candles.  The top-left DOM legend
 * (buildLookup legendRows) names every enabled indicator instead.
 */
/* global LightweightCharts */
(function () {
  'use strict';

  var LIGHTWEIGHT_CHARTS_VERSION = '5.0.8';

  // The contract toggle keys (src.deep_dive.TOGGLE_KEYS).
  var TOGGLE_KEYS = [
    'wma_fast',
    'wma_slow',
    'ppo',
    'bollinger',
    'atr',
    'volume_profile',
    'willr',
    'stoch',
  ];

  // Fixed light theme.
  var COLORS = {
    background: '#ffffff',
    text: '#374151',
    grid: '#f1f3f6',
    border: '#d1d5db',
    up: '#26a69a',
    down: '#ef5350',
    wmaFast: '#1e88e5',
    wmaSlow: '#fb8c00',
    bollingerUpper: '#8e24aa',
    bollingerCentral: '#8e24aa',
    bollingerLower: '#8e24aa',
    ppo: '#5e35b1',
    ppoSignal: '#ef5350',
    ppoHistogram: '#90a4ae',
    atr: '#00897b',
    willr: '#6d4c41',
    stochK: '#212121',
    stochD: '#e53935',
    willrOverboughtFill1: 'rgba(46, 125, 50, 0.35)',
    willrOverboughtFill2: 'rgba(46, 125, 50, 0.05)',
    willrOversoldFill1: 'rgba(183, 28, 28, 0.35)',
    willrOversoldFill2: 'rgba(183, 28, 28, 0.05)',
    transparent: 'rgba(0, 0, 0, 0)',
    guideLine: 'rgba(55, 71, 79, 0.4)',
    profileFill: 'rgba(33, 150, 243, 0.25)',
    profilePoc: 'rgba(33, 150, 243, 0.55)',
    crosshairLabel: '#4b5563',
  };

  // The volume profile is anchored at the LEFT edge of the main pane.
  var PROFILE_ANCHOR_X = 0;
  // The largest visible bin normalizes to ~70% of the main-pane width so
  // the reference-style broad translucent bars read at a glance.  There
  // is deliberately NO fixed pixel cap (LC-T4).
  var PROFILE_MAX_FRACTION = 0.7; // of pane width
  var PROFILE_MIN_BINS = 24;
  var PROFILE_MAX_BINS = 80;
  var PROFILE_PX_PER_BIN = 8;

  var state = {
    chart: null,
    candles: [],
    byTime: null, // Map<time, {candle, indicators...}>
    profilePrimitive: null,
    profileEnabled: false,
    rafPending: false,
    resizeObserver: null,
    legendRows: [], // [{label, key, map}]
  };

  // ------------------------------------------------------------------
  // Streamlit component protocol shim (host <-> iframe postMessage).
  // ------------------------------------------------------------------
  function postToHost(message) {
    try {
      if (window.parent) {
        // Streamlit host compliance: the component host drops every
        // iframe->host message that is not flagged isStreamlitMessage:true
        // (proven in the LC-T3 deployment smoke — without the flag the
        // iframe stayed display:none at a 0x0 rect even though
        // componentReady was posted).  Stamp it centrally, after the
        // caller's fields so it can never be unset, so componentReady,
        // setFrameHeight and any future setComponentValue all comply.
        window.parent.postMessage(
          Object.assign({}, message, { isStreamlitMessage: true }),
          '*'
        );
      }
    } catch (err) {
      /* host unreachable — ignore */
    }
  }

  function setFrameHeight(px) {
    postToHost({ type: 'streamlit:setFrameHeight', height: Math.ceil(px) });
  }

  // ------------------------------------------------------------------
  // Volume profile model — pure functions (no chart dependency).
  // ------------------------------------------------------------------
  // Bin count rule (contract): clamp(24, 80, floor(paneHeightPx / 8)).
  function volumeProfileBinCount(paneHeightPx) {
    var requested = Math.floor(paneHeightPx / PROFILE_PX_PER_BIN);
    return Math.max(
      PROFILE_MIN_BINS,
      Math.min(PROFILE_MAX_BINS, requested)
    );
  }

  // Typical-price binning: tp = (high + low + close) / 3 exactly.
  function typicalPrice(bar) {
    return (bar.high + bar.low + bar.close) / 3;
  }

  // bars: visible candles only.  Returns bins ascending by priceLow and
  // the max bin volume for width normalization.
  function computeVolumeProfile(bars, paneHeightPx) {
    var empty = { bins: [], maxVolume: 0, binCount: 0 };
    if (!bars || !bars.length || !(paneHeightPx > 0)) {
      return empty;
    }
    var binCount = volumeProfileBinCount(paneHeightPx);
    var i;
    var minTp = Infinity;
    var maxTp = -Infinity;
    var tps = new Array(bars.length);
    for (i = 0; i < bars.length; i++) {
      var tp = typicalPrice(bars[i]);
      tps[i] = tp;
      if (tp < minTp) {
        minTp = tp;
      }
      if (tp > maxTp) {
        maxTp = tp;
      }
    }
    var span = maxTp - minTp;
    var binWidth = span > 0 ? span / binCount : 1;
    var volumes = new Array(binCount);
    for (i = 0; i < binCount; i++) {
      volumes[i] = 0;
    }
    var maxVolume = 0;
    for (i = 0; i < bars.length; i++) {
      var idx = span > 0 ? Math.floor((tps[i] - minTp) / binWidth) : 0;
      if (idx < 0) {
        idx = 0;
      }
      if (idx >= binCount) {
        idx = binCount - 1;
      }
      var vol = Number(bars[i].volume);
      if (isFinite(vol) && vol > 0) {
        volumes[idx] += vol;
      }
    }
    var bins = new Array(binCount);
    for (i = 0; i < binCount; i++) {
      if (volumes[i] > maxVolume) {
        maxVolume = volumes[i];
      }
      bins[i] = {
        priceLow: minTp + i * binWidth,
        priceHigh: minTp + (i + 1) * binWidth,
        volume: volumes[i],
      };
    }
    return { bins: bins, maxVolume: maxVolume, binCount: binCount };
  }

  // ------------------------------------------------------------------
  // Volume profile primitive — custom overlay drawn inside the main
  // price pane, anchored at its LEFT edge and layered BEHIND the
  // candlesticks via the v5 pane-view zOrder()='bottom' mechanism.
  // autoscaleInfo returns null so the profile NEVER contributes to
  // price autoscaling.
  // ------------------------------------------------------------------
  function VolumeProfilePrimitive() {
    this._chart = null;
    this._series = null;
    this._requestUpdate = null;
    this._profile = { bins: [], maxVolume: 0, binCount: 0 };
    var self = this;
    this._paneView = {
      // Draw the profile bars BEHIND the candlesticks — the vendored v5
      // pane-view API honors an optional zOrder() returning
      // 'bottom' | 'normal' | 'top' (defaults to 'normal').
      zOrder: function () {
        return 'bottom';
      },
      renderer: function () {
        return {
          draw: function (target) {
            self._draw(target);
          },
        };
      },
    };
  }

  VolumeProfilePrimitive.prototype.attached = function (param) {
    this._chart = param.chart;
    this._series = param.series;
    this._requestUpdate = param.requestUpdate;
  };

  VolumeProfilePrimitive.prototype.detached = function () {
    this._chart = null;
    this._series = null;
    this._requestUpdate = null;
    this._profile = { bins: [], maxVolume: 0, binCount: 0 };
  };

  VolumeProfilePrimitive.prototype.updateAllViews = function () {};

  VolumeProfilePrimitive.prototype.paneViews = function () {
    return [this._paneView];
  };

  // Explicitly no autoscale contribution — the left-edge overlay must
  // not affect price autoscaling.
  VolumeProfilePrimitive.prototype.autoscaleInfo = function () {
    return null;
  };

  VolumeProfilePrimitive.prototype.setProfile = function (profile) {
    this._profile = profile || { bins: [], maxVolume: 0, binCount: 0 };
    if (this._requestUpdate) {
      this._requestUpdate();
    }
  };

  VolumeProfilePrimitive.prototype._draw = function (target) {
    var profile = this._profile;
    var series = this._series;
    if (
      !series ||
      !profile ||
      !profile.bins ||
      !profile.bins.length ||
      !(profile.maxVolume > 0)
    ) {
      return;
    }
    target.useMediaCoordinateSpace(function (scope) {
      var ctx = scope.context;
      var paneWidth = scope.mediaSize.width;
      var maxWidth = paneWidth * PROFILE_MAX_FRACTION;
      if (!(maxWidth > 0)) {
        return;
      }
      var bins = profile.bins;
      var pocIndex = -1;
      var pocVolume = 0;
      var i;
      for (i = 0; i < bins.length; i++) {
        if (bins[i].volume > pocVolume) {
          pocVolume = bins[i].volume;
          pocIndex = i;
        }
      }
      ctx.save();
      for (i = 0; i < bins.length; i++) {
        var bin = bins[i];
        if (!(bin.volume > 0)) {
          continue;
        }
        var yHigh = series.priceToCoordinate(bin.priceHigh);
        var yLow = series.priceToCoordinate(bin.priceLow);
        if (yHigh === null || yLow === null) {
          continue;
        }
        var y = Math.min(yHigh, yLow);
        var h = Math.max(1, Math.abs(yLow - yHigh));
        // Widths normalized to the max visible bin volume.
        var w = (bin.volume / profile.maxVolume) * maxWidth;
        ctx.fillStyle = i === pocIndex ? COLORS.profilePoc : COLORS.profileFill;
        ctx.fillRect(PROFILE_ANCHOR_X, y, w, h);
      }
      ctx.restore();
    });
  };

  // ------------------------------------------------------------------
  // Visible-range volume profile — continuous recalculation.
  // Subscribes to visible logical range changes and schedules at most
  // one recalculation per requestAnimationFrame frame (per-frame
  // throttling — NOT a debounce; recalculation keeps up during pan/zoom).
  // ------------------------------------------------------------------
  function visibleBars() {
    if (!state.chart || !state.candles.length) {
      return [];
    }
    var range = state.chart.timeScale().getVisibleLogicalRange();
    if (!range) {
      return state.candles;
    }
    var from = Math.max(0, Math.floor(range.from));
    var to = Math.min(state.candles.length - 1, Math.ceil(range.to));
    if (to < from) {
      return [];
    }
    return state.candles.slice(from, to + 1);
  }

  function mainPaneHeightPx() {
    if (!state.chart) {
      return 0;
    }
    var panes = state.chart.panes();
    if (!panes || !panes.length || !panes[0]) {
      return 0;
    }
    return panes[0].getHeight();
  }

  function scheduleVolumeProfileRecalc() {
    if (!state.profileEnabled || !state.chart || state.rafPending) {
      return;
    }
    state.rafPending = true;
    requestAnimationFrame(function () {
      state.rafPending = false;
      if (!state.profileEnabled || !state.chart || !state.profilePrimitive) {
        return;
      }
      state.profilePrimitive.setProfile(
        computeVolumeProfile(visibleBars(), mainPaneHeightPx())
      );
    });
  }

  // ------------------------------------------------------------------
  // Helpers.
  // ------------------------------------------------------------------
  function indexByTime(points) {
    var map = new Map();
    if (Array.isArray(points)) {
      for (var i = 0; i < points.length; i++) {
        var p = points[i];
        if (p && p.time !== undefined) {
          map.set(p.time, p);
        }
      }
    }
    return map;
  }

  function fmtPrice(v) {
    if (v === null || v === undefined || !isFinite(v)) {
      return '—';
    }
    var av = Math.abs(v);
    if (av >= 10000) {
      return v.toFixed(0);
    }
    if (av >= 100) {
      return v.toFixed(2);
    }
    if (av >= 1) {
      return v.toFixed(3);
    }
    return v.toFixed(4);
  }

  function fmtVolume(v) {
    if (v === null || v === undefined || !isFinite(v)) {
      return '—';
    }
    var av = Math.abs(v);
    if (av >= 1e9) {
      return (v / 1e9).toFixed(2) + 'B';
    }
    if (av >= 1e6) {
      return (v / 1e6).toFixed(2) + 'M';
    }
    if (av >= 1e3) {
      return (v / 1e3).toFixed(1) + 'K';
    }
    return String(Math.round(v));
  }

  // ------------------------------------------------------------------
  // Legend / crosshair readout.
  // ------------------------------------------------------------------
  function buildLookup(payload) {
    var series = (payload && payload.series) || {};
    var byTime = new Map();
    var candles = Array.isArray(series.candles) ? series.candles : [];
    var volumeMap = indexByTime(series.volume);
    var i;
    for (i = 0; i < candles.length; i++) {
      var c = candles[i];
      var vol = volumeMap.get(c.time);
      byTime.set(c.time, {
        candle: c,
        volume: vol ? vol.value : null,
      });
    }
    var rows = [];
    var toggles = (payload && payload.toggles) || {};
    var lineSpecs = [
      { toggle: 'wma_fast', key: 'wma_fast', label: 'WMA fast' },
      { toggle: 'wma_slow', key: 'wma_slow', label: 'WMA slow' },
      { toggle: 'ppo', key: 'ppo', label: 'PPO' },
      { toggle: 'ppo', key: 'ppo_signal', label: 'PPO sig' },
      { toggle: 'ppo', key: 'ppo_histogram', label: 'PPO hist' },
      { toggle: 'bollinger', key: 'bollinger_upper', label: 'BB up' },
      { toggle: 'bollinger', key: 'bollinger_central', label: 'BB mid' },
      { toggle: 'bollinger', key: 'bollinger_lower', label: 'BB low' },
      { toggle: 'atr', key: 'atr', label: 'ATR' },
      { toggle: 'willr', key: 'willr', label: 'Williams %R' },
      { toggle: 'stoch', key: 'stoch_k', label: 'Slow STO %K' },
      { toggle: 'stoch', key: 'stoch_d', label: 'Slow STO %D' },
    ];
    for (i = 0; i < lineSpecs.length; i++) {
      var spec = lineSpecs[i];
      if (toggles[spec.toggle]) {
        rows.push({
          label: spec.label,
          map: indexByTime(series[spec.key]),
        });
      }
    }
    return { byTime: byTime, rows: rows, candles: candles };
  }

  function updateLegend(param) {
    var el = document.getElementById('legend');
    if (!el || !state.byTime) {
      return;
    }
    var time = param && param.time !== undefined ? param.time : null;
    if (time === null && state.candles.length) {
      time = state.candles[state.candles.length - 1].time;
    }
    var entry = time !== null ? state.byTime.get(time) : null;
    var lines = [];
    var meta = state.meta || {};
    var header = [meta.symbol || '', meta.timeframe || '', meta.price_basis || '']
      .filter(function (s) {
        return s;
      })
      .join(' · ');
    if (header) {
      lines.push(header);
    }
    if (entry && entry.candle) {
      var c = entry.candle;
      lines.push(
        String(time) +
          '   O ' + fmtPrice(c.open) +
          '  H ' + fmtPrice(c.high) +
          '  L ' + fmtPrice(c.low) +
          '  C ' + fmtPrice(c.close) +
          '  Vol ' + fmtVolume(entry.volume)
      );
    } else {
      lines.push('Move over the chart for bar values');
    }
    if (entry) {
      var parts = [];
      for (var i = 0; i < state.legendRows.length; i++) {
        var row = state.legendRows[i];
        var pt = row.map.get(time);
        parts.push(row.label + ' ' + (pt ? fmtPrice(pt.value) : '—'));
      }
      if (parts.length) {
        lines.push(parts.join('   '));
      }
    }
    el.textContent = lines.join('\n');
  }

  // ------------------------------------------------------------------
  // Chart construction.
  // ------------------------------------------------------------------
  function destroyChart() {
    if (state.resizeObserver) {
      try {
        state.resizeObserver.disconnect();
      } catch (err) {
        /* ignore */
      }
      state.resizeObserver = null;
    }
    if (state.chart) {
      try {
        state.chart.remove();
      } catch (err) {
        /* ignore */
      }
    }
    state.chart = null;
    state.candles = [];
    state.byTime = null;
    state.meta = null;
    state.legendRows = [];
    state.profilePrimitive = null;
    state.profileEnabled = false;
    state.rafPending = false;
    var legend = document.getElementById('legend');
    if (legend) {
      legend.textContent = '';
    }
  }

  // NOTE: no `title` option anywhere — v5 renders it as an in-pane chip
  // at the last bar's value coordinate which overlaps the newest
  // candles (LC-T5).  Series are identified by the DOM legend instead.
  function addOverlayLine(chart, points, color, paneIndex) {
    var s = chart.addSeries(
      LightweightCharts.LineSeries,
      {
        color: color,
        lineWidth: 1,
        priceLineVisible: false,
        lastValueVisible: false,
        crosshairMarkerVisible: false,
      },
      paneIndex === undefined ? 0 : paneIndex
    );
    s.setData(Array.isArray(points) ? points : []);
    return s;
  }

  function renderPayload(payload) {
    destroyChart();

    var container = document.getElementById('chart-container');
    var emptyEl = document.getElementById('empty-state');
    if (!container) {
      return;
    }

    var series = (payload && payload.series) || {};
    var toggles = (payload && payload.toggles) || {};
    var candles = Array.isArray(series.candles) ? series.candles : [];

    if (!candles.length) {
      if (emptyEl) {
        emptyEl.hidden = false;
      }
      setFrameHeight(document.body ? document.body.scrollHeight : 60);
      return;
    }
    if (emptyEl) {
      emptyEl.hidden = true;
    }

    var chart = LightweightCharts.createChart(container, {
      layout: {
        background: { type: LightweightCharts.ColorType.Solid, color: COLORS.background },
        textColor: COLORS.text,
      },
      grid: {
        vertLines: { color: COLORS.grid },
        horzLines: { color: COLORS.grid },
      },
      crosshair: {
        mode: LightweightCharts.CrosshairMode.Normal,
        vertLine: { labelBackgroundColor: COLORS.crosshairLabel },
        horzLine: { labelBackgroundColor: COLORS.crosshairLabel },
      },
      rightPriceScale: { borderColor: COLORS.border },
      timeScale: {
        borderColor: COLORS.border,
        timeVisible: false,
        rightOffset: 4,
      },
      width: container.clientWidth || 800,
      height: container.clientHeight || 600,
    });
    state.chart = chart;

    // Main pane (index 0): candlesticks only — no OHLC-bar toggle.
    var candleSeries = chart.addSeries(
      LightweightCharts.CandlestickSeries,
      {
        upColor: COLORS.up,
        downColor: COLORS.down,
        borderVisible: false,
        wickUpColor: COLORS.up,
        wickDownColor: COLORS.down,
      },
      0
    );
    candleSeries.setData(candles);

    // Lower pane (index 1): volume histogram, colored by bar direction.
    var volumeMap = indexByTime(series.volume);

    // Root-cause fix (LC-T4): the raw candle bars carry NO .volume field —
    // volume arrives as a separate series.volume array keyed by time.
    // Feeding raw candles to computeVolumeProfile made every bin zero
    // (Number(undefined) -> NaN -> skipped), so maxVolume stayed 0 and
    // the primitive drew nothing.  Merge each bar's volume onto the
    // candle copy stored in state.candles so the visible-range profile
    // sees real volumes.
    state.candles = candles.map(function (c) {
      var v = volumeMap.get(c.time);
      var vol = v && isFinite(Number(v.value)) ? Number(v.value) : 0;
      return {
        time: c.time,
        open: c.open,
        high: c.high,
        low: c.low,
        close: c.close,
        volume: vol,
      };
    });

    var volumeData = [];
    for (var i = 0; i < candles.length; i++) {
      var c = candles[i];
      var v = volumeMap.get(c.time);
      volumeData.push({
        time: c.time,
        value: v ? v.value : 0,
        color:
          c.close >= c.open
            ? 'rgba(38, 166, 154, 0.5)'
            : 'rgba(239, 83, 80, 0.5)',
      });
    }
    var volumeSeries = chart.addSeries(
      LightweightCharts.HistogramSeries,
      { priceFormat: { type: 'volume' }, priceLineVisible: false, lastValueVisible: false },
      1
    );
    volumeSeries.setData(volumeData);

    var nextPane = 2;

    // Overlay toggles on the main pane.
    if (toggles.wma_fast) {
      addOverlayLine(chart, series.wma_fast, COLORS.wmaFast, 0);
    }
    if (toggles.wma_slow) {
      addOverlayLine(chart, series.wma_slow, COLORS.wmaSlow, 0);
    }
    if (toggles.bollinger) {
      addOverlayLine(chart, series.bollinger_upper, COLORS.bollingerUpper, 0);
      addOverlayLine(chart, series.bollinger_central, COLORS.bollingerCentral, 0);
      addOverlayLine(chart, series.bollinger_lower, COLORS.bollingerLower, 0);
    }

    // Dynamic lower panes, created only when toggled.
    if (toggles.ppo) {
      var ppoPane = nextPane;
      nextPane += 1;
      var ppoHist = chart.addSeries(
        LightweightCharts.HistogramSeries,
        { color: COLORS.ppoHistogram, priceLineVisible: false, lastValueVisible: false },
        ppoPane
      );
      ppoHist.setData(Array.isArray(series.ppo_histogram) ? series.ppo_histogram : []);
      var ppoLine = chart.addSeries(
        LightweightCharts.LineSeries,
        { color: COLORS.ppo, lineWidth: 1, priceLineVisible: false, lastValueVisible: false },
        ppoPane
      );
      ppoLine.setData(Array.isArray(series.ppo) ? series.ppo : []);
      var ppoSignal = chart.addSeries(
        LightweightCharts.LineSeries,
        { color: COLORS.ppoSignal, lineWidth: 1, priceLineVisible: false, lastValueVisible: false },
        ppoPane
      );
      ppoSignal.setData(Array.isArray(series.ppo_signal) ? series.ppo_signal : []);
    }
    if (toggles.atr) {
      var atrPane = nextPane;
      nextPane += 1;
      var atrLine = chart.addSeries(
        LightweightCharts.LineSeries,
        { color: COLORS.atr, lineWidth: 1, priceLineVisible: false, lastValueVisible: false },
        atrPane
      );
      atrLine.setData(Array.isArray(series.atr) ? series.atr : []);
    }
    if (toggles.willr) {
      var willrPane = nextPane;
      nextPane += 1;
      // Zone fills per the stockcharts.com reference: two BaselineSeries
      // on the same %R data shade between the line and its base value.
      // Green above -20 (overbought), red below -80 (oversold); the
      // baseline line itself stays invisible.
      var willrData = Array.isArray(series.willr) ? series.willr : [];
      var willrOverbought = chart.addSeries(
        LightweightCharts.BaselineSeries,
        {
          baseValue: { type: 'price', price: -20 },
          lineVisible: false,
          topFillColor1: COLORS.willrOverboughtFill1,
          topFillColor2: COLORS.willrOverboughtFill2,
          bottomFillColor1: COLORS.transparent,
          bottomFillColor2: COLORS.transparent,
          priceLineVisible: false,
          lastValueVisible: false,
          crosshairMarkerVisible: false,
        },
        willrPane
      );
      willrOverbought.setData(willrData);
      var willrOversold = chart.addSeries(
        LightweightCharts.BaselineSeries,
        {
          baseValue: { type: 'price', price: -80 },
          lineVisible: false,
          topFillColor1: COLORS.transparent,
          topFillColor2: COLORS.transparent,
          bottomFillColor1: COLORS.willrOversoldFill1,
          bottomFillColor2: COLORS.willrOversoldFill2,
          priceLineVisible: false,
          lastValueVisible: false,
          crosshairMarkerVisible: false,
        },
        willrPane
      );
      willrOversold.setData(willrData);
      // The %R line draws ON TOP of the fills (added last).
      var willrLine = chart.addSeries(
        LightweightCharts.LineSeries,
        { color: COLORS.willr, lineWidth: 1, priceLineVisible: false, lastValueVisible: false },
        willrPane
      );
      willrLine.setData(willrData);
      // %R is bounded [-100, 0] — dashed guides at the -80/-20 zones;
      // createPriceLine is given no `title` so no label chip renders.
      willrLine.createPriceLine({
        price: -80,
        color: COLORS.guideLine,
        lineWidth: 1,
        lineStyle: LightweightCharts.LineStyle.Dashed,
        axisLabelVisible: true,
      });
      willrLine.createPriceLine({
        price: -20,
        color: COLORS.guideLine,
        lineWidth: 1,
        lineStyle: LightweightCharts.LineStyle.Dashed,
        axisLabelVisible: true,
      });
    }
    if (toggles.stoch) {
      var stochPane = nextPane;
      nextPane += 1;
      var stochK = chart.addSeries(
        LightweightCharts.LineSeries,
        { color: COLORS.stochK, lineWidth: 1, priceLineVisible: false, lastValueVisible: false },
        stochPane
      );
      stochK.setData(Array.isArray(series.stoch_k) ? series.stoch_k : []);
      var stochD = chart.addSeries(
        LightweightCharts.LineSeries,
        { color: COLORS.stochD, lineWidth: 1, priceLineVisible: false, lastValueVisible: false },
        stochPane
      );
      stochD.setData(Array.isArray(series.stoch_d) ? series.stoch_d : []);
      // Stochastic is bounded [0, 100] — dashed guides at 80/20.
      stochK.createPriceLine({
        price: 80,
        color: COLORS.guideLine,
        lineWidth: 1,
        lineStyle: LightweightCharts.LineStyle.Dashed,
        axisLabelVisible: true,
      });
      stochK.createPriceLine({
        price: 20,
        color: COLORS.guideLine,
        lineWidth: 1,
        lineStyle: LightweightCharts.LineStyle.Dashed,
        axisLabelVisible: true,
      });
    }

    // Pane proportions: price pane dominant, auxiliary panes compact.
    var panes = chart.panes();
    for (var p = 0; p < panes.length; p++) {
      if (panes[p] && typeof panes[p].setStretchFactor === 'function') {
        panes[p].setStretchFactor(p === 0 ? 4 : 1);
      }
    }

    // Volume profile primitive on the main pane (toggle-able).
    if (toggles.volume_profile) {
      state.profileEnabled = true;
      state.profilePrimitive = new VolumeProfilePrimitive();
      try {
        candleSeries.attachPrimitive(state.profilePrimitive);
      } catch (err) {
        state.profileEnabled = false;
        state.profilePrimitive = null;
      }
      if (state.profileEnabled) {
        chart.timeScale().subscribeVisibleLogicalRangeChange(
          scheduleVolumeProfileRecalc
        );
        scheduleVolumeProfileRecalc();
      }
    }

    // Crosshair readout.
    var lookup = buildLookup(payload);
    state.byTime = lookup.byTime;
    state.legendRows = lookup.rows;
    state.meta = (payload && payload.meta) || {};
    chart.subscribeCrosshairMove(updateLegend);
    updateLegend(null);

    // Defensive resize handling.
    if (typeof ResizeObserver === 'function') {
      state.resizeObserver = new ResizeObserver(function (entries) {
        if (!state.chart) {
          return;
        }
        for (var r = 0; r < entries.length; r++) {
          var rect = entries[r].contentRect;
          if (rect.width > 0 && rect.height > 0) {
            state.chart.resize(Math.floor(rect.width), Math.floor(rect.height));
          }
        }
        scheduleVolumeProfileRecalc();
      });
      state.resizeObserver.observe(container);
    }

    chart.timeScale().fitContent();
    setFrameHeight(document.body ? document.body.scrollHeight : container.clientHeight);
  }

  // ------------------------------------------------------------------
  // Host wiring.
  // ------------------------------------------------------------------
  function onHostMessage(event) {
    var data = event && event.data;
    if (!data || data.type !== 'streamlit:render') {
      return;
    }
    var args = data.args || {};
    var payload =
      args && args.payload !== undefined ? args.payload : args;
    renderPayload(payload);
  }

  window.addEventListener('message', onHostMessage);
  // Also tolerate a DOM-level render event dispatch (component-lib
  // convention) so the frontend works under either transport.
  document.addEventListener('streamlit:render', function (e) {
    var detail = (e && e.detail) || {};
    var args = detail.args || detail;
    var payload =
      args && args.payload !== undefined ? args.payload : args;
    renderPayload(payload);
  });

  postToHost({ type: 'streamlit:componentReady', apiVersion: 1 });

  // Exposed for static inspection and potential reuse by tests/tools.
  window.DeepDiveChart = {
    LIGHTWEIGHT_CHARTS_VERSION: LIGHTWEIGHT_CHARTS_VERSION,
    TOGGLE_KEYS: TOGGLE_KEYS,
    computeVolumeProfile: computeVolumeProfile,
    volumeProfileBinCount: volumeProfileBinCount,
    typicalPrice: typicalPrice,
    renderPayload: renderPayload,
  };
})();
