<template>
  <canvas ref="el" class="wide"></canvas>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from "vue";

const props = defineProps({
  lines: { type: Object, default: () => ({}) },
  labels: { type: Boolean, default: true },
  height: { type: Number, default: 300 },
  colors: { type: Array, default: () => [] },
});
const el = ref(null);
const palette = ["#8ea3bb", "#3d9dff", "#2fce8b", "#f0c14d", "#ff9f43", "#ff4d6a", "#c084fc", "#22d3ee", "#fb7185", "#a3e635"];

function draw() {
  const canvas = el.value;
  if (!canvas) return;
  const parent = canvas.parentElement;
  const width = parent ? parent.clientWidth : 800;
  const height = props.height;
  const ratio = window.devicePixelRatio || 1;
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  canvas.style.height = height + "px";
  const ctx = canvas.getContext("2d");
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  ctx.clearRect(0, 0, width, height);
  const names = Object.keys(props.lines || {});
  if (!names.length) return;
  let min = Infinity;
  let max = -Infinity;
  names.forEach((name) => {
    (props.lines[name] || []).forEach((v) => {
      if (v === null || v === undefined) return;
      min = Math.min(min, v);
      max = Math.max(max, v);
    });
  });
  if (!Number.isFinite(min)) return;
  const span = max - min || 1;
  const left = 52;
  const top = 16;
  const plotH = height - 46;
  ctx.font = "11px Noto Sans SC";
  ctx.textAlign = "right";
  for (let t = 0; t <= 4; t += 1) {
    const value = min + (span * t) / 4;
    const y = top + (1 - t / 4) * plotH;
    ctx.strokeStyle = "#1c2a3d";
    ctx.beginPath();
    ctx.moveTo(left, y);
    ctx.lineTo(width - 12, y);
    ctx.stroke();
    ctx.fillStyle = "#8ea3bb";
    ctx.fillText(value.toFixed(2), left - 6, y + 4);
  }
  names.forEach((name, k) => {
    const values = props.lines[name] || [];
    const color = props.colors[k] || palette[k % palette.length];
    ctx.beginPath();
    let started = false;
    values.forEach((v, i) => {
      if (v === null || v === undefined) return;
      const x = left + (i / Math.max(values.length - 1, 1)) * (width - left - 12);
      const y = top + (1 - (v - min) / span) * plotH;
      if (!started) {
        ctx.moveTo(x, y);
        started = true;
      } else ctx.lineTo(x, y);
    });
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.6;
    ctx.stroke();
    if (props.labels) {
      const slot = (width - left - 12) / Math.min(names.length, 10);
      ctx.fillStyle = color;
      ctx.font = "12px Noto Sans SC";
      ctx.textAlign = "left";
      ctx.fillText(name, left + (k % 10) * slot, height - 8);
    }
  });
}

onMounted(() => {
  draw();
  window.addEventListener("resize", draw);
});
onBeforeUnmount(() => window.removeEventListener("resize", draw));
watch(() => [props.lines, props.height, props.colors], draw, { deep: true });
</script>
