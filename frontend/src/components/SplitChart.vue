<template>
  <canvas ref="el" class="wide"></canvas>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from "vue";

const props = defineProps({
  dates: { type: Array, default: () => [] },
  lines: { type: Object, default: () => ({}) },
  bars: { type: Array, default: () => [] },
  colors: { type: Object, default: () => ({}) },
  height: { type: Number, default: 340 },
});
const el = ref(null);

function finite(values) {
  return (values || []).filter((v) => v !== null && v !== undefined && Number.isFinite(Number(v))).map(Number);
}

function draw() {
  const canvas = el.value;
  if (!canvas) return;
  const width = canvas.parentElement ? canvas.parentElement.clientWidth : 720;
  const height = props.height;
  const ratio = window.devicePixelRatio || 1;
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  canvas.style.height = height + "px";
  const ctx = canvas.getContext("2d");
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  ctx.clearRect(0, 0, width, height);
  const names = Object.keys(props.lines || {});
  if (!names.length && !(props.bars || []).length) return;
  const left = 52;
  const topH = Math.round(height * 0.68);
  const gap = 16;
  const bottomTop = topH + gap;
  const bottomH = height - bottomTop - 22;
  const plotW = width - left - 12;
  const xOf = (i, n) => left + (i / Math.max(n - 1, 1)) * plotW;

  let min = Infinity;
  let max = -Infinity;
  names.forEach((name) => finite(props.lines[name]).forEach((v) => {
    min = Math.min(min, v);
    max = Math.max(max, v);
  }));
  if (Number.isFinite(min)) {
    const span = max - min || 1;
    ctx.font = "11px Noto Sans SC";
    for (let t = 0; t <= 3; t += 1) {
      const value = min + (span * t) / 3;
      const y = 12 + (1 - t / 3) * (topH - 28);
      ctx.strokeStyle = "#1c2a3d";
      ctx.beginPath();
      ctx.moveTo(left, y);
      ctx.lineTo(width - 8, y);
      ctx.stroke();
      ctx.fillStyle = "#8ea3bb";
      ctx.textAlign = "right";
      ctx.fillText(value.toFixed(2), left - 6, y + 4);
    }
    names.forEach((name, k) => {
      const values = props.lines[name] || [];
      const color = props.colors[name] || ["#3d9dff", "#ff4d6a", "#2fce8b"][k % 3];
      ctx.beginPath();
      let started = false;
      values.forEach((v, i) => {
        if (v === null || v === undefined) return;
        const x = xOf(i, values.length);
        const y = 12 + (1 - (Number(v) - min) / span) * (topH - 28);
        if (!started) {
          ctx.moveTo(x, y);
          started = true;
        } else ctx.lineTo(x, y);
      });
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.6;
      ctx.stroke();
      ctx.fillStyle = color;
      ctx.textAlign = "left";
      ctx.fillText(name, left + k * 64, 12);
    });
  }

  const bars = props.bars || [];
  const barValues = finite(bars);
  if (barValues.length) {
    const bMax = Math.max(...barValues.map((v) => Math.abs(v)), 1e-6);
    const zero = bottomTop + bottomH / 2;
    ctx.strokeStyle = "#24344c";
    ctx.beginPath();
    ctx.moveTo(left, zero);
    ctx.lineTo(width - 8, zero);
    ctx.stroke();
    const barW = Math.max(plotW / Math.max(bars.length, 1), 1);
    bars.forEach((v, i) => {
      if (v === null || v === undefined) return;
      const h = (Math.abs(Number(v)) / bMax) * (bottomH / 2 - 2);
      ctx.fillStyle = Number(v) >= 0 ? "#2fce8b" : "#ff4d6a";
      ctx.fillRect(left + i * barW, Number(v) >= 0 ? zero - h : zero, Math.max(barW - 0.4, 0.6), h);
    });
  }
  const dates = props.dates || [];
  if (dates.length) {
    ctx.fillStyle = "#8ea3bb";
    ctx.font = "11px Noto Sans SC";
    ctx.textAlign = "left";
    ctx.fillText(dates[0], left, height - 4);
    ctx.textAlign = "right";
    ctx.fillText(dates[dates.length - 1], width - 8, height - 4);
    if (dates.length > 2) {
      ctx.textAlign = "center";
      ctx.fillText(dates[Math.floor(dates.length / 2)], left + plotW / 2, height - 4);
    }
  }
}

onMounted(() => {
  draw();
  window.addEventListener("resize", draw);
});
onBeforeUnmount(() => window.removeEventListener("resize", draw));
watch(() => [props.dates, props.lines, props.bars, props.height], draw, { deep: true });
</script>
