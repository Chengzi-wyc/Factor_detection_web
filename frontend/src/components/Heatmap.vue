<template>
  <canvas ref="el" class="wide"></canvas>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from "vue";

const props = defineProps({
  years: { type: Array, default: () => [] },
  grid: { type: Array, default: () => [] },
});
const el = ref(null);

function mix(a, b, t) {
  const c = a.map((v, i) => Math.round(v + (b[i] - v) * t));
  return `rgb(${c[0]}, ${c[1]}, ${c[2]})`;
}

function colorOf(value) {
  const t = Math.max(-1, Math.min(1, Number(value) / 0.1));
  if (t >= 0) return mix([244, 227, 138], [47, 206, 139], t);
  return mix([244, 227, 138], [255, 77, 106], -t);
}

function draw() {
  const canvas = el.value;
  if (!canvas) return;
  const years = props.years || [];
  const grid = props.grid || [];
  const width = canvas.parentElement ? canvas.parentElement.clientWidth : 720;
  const rowH = 26;
  const height = Math.max(80, 32 + years.length * rowH + 8);
  const ratio = window.devicePixelRatio || 1;
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  canvas.style.height = height + "px";
  const ctx = canvas.getContext("2d");
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  ctx.clearRect(0, 0, width, height);
  if (!years.length) return;
  const left = 52;
  const top = 24;
  const cellW = (width - left - 8) / 12;
  ctx.font = "11px Noto Sans SC";
  ctx.textAlign = "center";
  ctx.fillStyle = "#8ea3bb";
  for (let m = 1; m <= 12; m += 1) {
    ctx.fillText(m + "月", left + cellW * (m - 0.5), 16);
  }
  years.forEach((year, r) => {
    ctx.fillStyle = "#8ea3bb";
    ctx.textAlign = "right";
    ctx.fillText(String(year), left - 8, top + r * rowH + 17);
    const row = grid[r] || [];
    for (let c = 0; c < 12; c += 1) {
      const value = row[c];
      const x = left + c * cellW;
      const y = top + r * rowH;
      if (value === null || value === undefined) {
        ctx.strokeStyle = "#24344c";
        ctx.strokeRect(x + 1, y + 1, cellW - 2, rowH - 3);
        continue;
      }
      ctx.fillStyle = colorOf(value);
      ctx.fillRect(x + 1, y + 1, cellW - 2, rowH - 3);
      ctx.fillStyle = Math.abs(Number(value)) > 0.05 ? "#ffffff" : "#0b1220";
      ctx.textAlign = "center";
      ctx.fillText(Number(value).toFixed(3), x + cellW / 2, y + 16);
    }
  });
}

onMounted(() => {
  draw();
  window.addEventListener("resize", draw);
});
onBeforeUnmount(() => window.removeEventListener("resize", draw));
watch(() => [props.years, props.grid], draw, { deep: true });
</script>
