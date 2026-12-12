<template>
  <canvas ref="el" class="wide"></canvas>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from "vue";

const props = defineProps({
  years: { type: Array, default: () => [] },
  lines: { type: Object, default: () => ({}) },
  height: { type: Number, default: 300 },
});
const el = ref(null);

function ramp(i, n) {
  const t = n <= 1 ? 0 : i / (n - 1);
  const stops = [[47, 206, 139], [240, 193, 77], [255, 77, 106]];
  const x = t * (stops.length - 1);
  const a = Math.floor(x);
  const b = Math.min(stops.length - 1, a + 1);
  const f = x - a;
  const c = stops[a].map((v, k) => Math.round(v + (stops[b][k] - v) * f));
  return `rgb(${c[0]}, ${c[1]}, ${c[2]})`;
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
  const years = props.years || [];
  if (!names.length || !years.length) return;
  let min = 0;
  let max = 0;
  names.forEach((name) => (props.lines[name] || []).forEach((v) => {
    if (v === null || v === undefined) return;
    min = Math.min(min, Number(v));
    max = Math.max(max, Number(v));
  }));
  const span = max - min || 1;
  const left = 56;
  const top = 28;
  const plotW = width - left - 12;
  const plotH = height - 58;
  const zeroY = top + (1 - (0 - min) / span) * plotH;
  const slot = plotW / years.length;
  const barW = Math.max((slot * 0.82) / names.length, 2);
  ctx.strokeStyle = "#24344c";
  ctx.beginPath();
  ctx.moveTo(left, zeroY);
  ctx.lineTo(width - 8, zeroY);
  ctx.stroke();
  ctx.font = "11px Noto Sans SC";
  ctx.textAlign = "right";
  ctx.fillStyle = "#8ea3bb";
  for (let t = 0; t <= 4; t += 1) {
    const value = min + (span * t) / 4;
    const y = top + (1 - t / 4) * plotH;
    ctx.fillText((value * 100).toFixed(0) + "%", left - 6, y + 4);
  }
  names.forEach((name, k) => {
    const color = ramp(k, names.length);
    const values = props.lines[name] || [];
    values.forEach((v, i) => {
      if (v === null || v === undefined) return;
      const x = left + slot * i + (slot - barW * names.length) / 2 + k * barW;
      const y = top + (1 - (Number(v) - min) / span) * plotH;
      ctx.fillStyle = color;
      ctx.fillRect(x, Math.min(y, zeroY), barW - 1, Math.max(Math.abs(zeroY - y), 1));
    });
    ctx.fillStyle = color;
    ctx.textAlign = "left";
    ctx.fillText(name, left + (k % 10) * 42, 14);
  });
  ctx.fillStyle = "#8ea3bb";
  ctx.textAlign = "center";
  years.forEach((year, i) => {
    ctx.fillText(String(year), left + slot * i + slot / 2, height - 10);
  });
}

onMounted(() => {
  draw();
  window.addEventListener("resize", draw);
});
onBeforeUnmount(() => window.removeEventListener("resize", draw));
watch(() => [props.years, props.lines, props.height], draw, { deep: true });
</script>
