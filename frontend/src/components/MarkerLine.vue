<template>
  <canvas ref="el" class="wide"></canvas>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from "vue";

const props = defineProps({
  points: { type: Array, default: () => [] },
  hlines: { type: Array, default: () => [] },
  vline: { type: Number, default: null },
  vlineLabel: { type: String, default: "" },
  color: { type: String, default: "#3d9dff" },
  height: { type: Number, default: 300 },
});
const el = ref(null);

function draw() {
  const canvas = el.value;
  if (!canvas) return;
  const width = canvas.parentElement ? canvas.parentElement.clientWidth : 640;
  const height = props.height;
  const ratio = window.devicePixelRatio || 1;
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  canvas.style.height = height + "px";
  const ctx = canvas.getContext("2d");
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  ctx.clearRect(0, 0, width, height);
  const points = (props.points || []).filter((item) => item.y !== null && item.y !== undefined && Number.isFinite(Number(item.x)));
  if (!points.length) return;
  const xs = points.map((item) => Number(item.x));
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  let minY = Math.min(0, ...points.map((item) => Number(item.y)));
  let maxY = Math.max(0, ...points.map((item) => Number(item.y)));
  props.hlines.forEach((line) => {
    if (line.y === null || line.y === undefined) return;
    minY = Math.min(minY, Number(line.y));
    maxY = Math.max(maxY, Number(line.y));
  });
  const spanX = maxX - minX || 1;
  const spanY = maxY - minY || 1;
  const left = 58;
  const top = 18;
  const plotW = width - left - 16;
  const plotH = height - 48;
  const xOf = (x) => left + ((x - minX) / spanX) * plotW;
  const yOf = (y) => top + (1 - (y - minY) / spanY) * plotH;
  ctx.font = "11px Noto Sans SC";
  ctx.textAlign = "right";
  for (let t = 0; t <= 4; t += 1) {
    const value = minY + (spanY * t) / 4;
    const y = yOf(value);
    ctx.strokeStyle = "#1c2a3d";
    ctx.beginPath();
    ctx.moveTo(left, y);
    ctx.lineTo(width - 12, y);
    ctx.stroke();
    ctx.fillStyle = "#8ea3bb";
    ctx.fillText(value.toFixed(3), left - 6, y + 4);
  }
  props.hlines.forEach((line) => {
    if (line.y === null || line.y === undefined) return;
    const y = yOf(Number(line.y));
    ctx.save();
    ctx.setLineDash([5, 4]);
    ctx.strokeStyle = line.color || "#e67e22";
    ctx.beginPath();
    ctx.moveTo(left, y);
    ctx.lineTo(width - 12, y);
    ctx.stroke();
    ctx.restore();
    if (line.label) {
      ctx.fillStyle = line.color || "#e67e22";
      ctx.textAlign = "left";
      ctx.fillText(line.label, left + 6, y - 4);
    }
  });
  if (typeof props.vline === "number" && Number.isFinite(props.vline)) {
    const x = xOf(props.vline);
    ctx.save();
    ctx.setLineDash([2, 3]);
    ctx.strokeStyle = "#ff4d6a";
    ctx.beginPath();
    ctx.moveTo(x, top);
    ctx.lineTo(x, top + plotH);
    ctx.stroke();
    ctx.restore();
    ctx.fillStyle = "#ff4d6a";
    ctx.textAlign = "left";
    ctx.fillText(props.vlineLabel || "", x + 4, top + 12);
  }
  ctx.beginPath();
  points.forEach((item, i) => {
    const x = xOf(Number(item.x));
    const y = yOf(Number(item.y));
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.strokeStyle = props.color;
  ctx.lineWidth = 1.8;
  ctx.stroke();
  points.forEach((item) => {
    const x = xOf(Number(item.x));
    const y = yOf(Number(item.y));
    ctx.beginPath();
    ctx.arc(x, y, 3.2, 0, Math.PI * 2);
    ctx.fillStyle = props.color;
    ctx.fill();
  });
  ctx.fillStyle = "#8ea3bb";
  ctx.textAlign = "center";
  xs.forEach((x) => {
    ctx.fillText(String(x), xOf(x), height - 10);
  });
}

onMounted(() => {
  draw();
  window.addEventListener("resize", draw);
});
onBeforeUnmount(() => window.removeEventListener("resize", draw));
watch(() => [props.points, props.hlines, props.vline, props.height], draw, { deep: true });
</script>
