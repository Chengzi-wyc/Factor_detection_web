<template>
  <canvas ref="el" class="spark" width="128" height="32"></canvas>
</template>

<script setup>
import { onMounted, ref, watch } from "vue";

const props = defineProps({ values: { type: Array, default: () => [] } });
const el = ref(null);

function draw() {
  const canvas = el.value;
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);
  const values = props.values || [];
  if (values.length < 2) return;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  ctx.beginPath();
  values.forEach((v, i) => {
    const x = (i / (values.length - 1)) * (w - 2) + 1;
    const y = h - ((v - min) / span) * (h - 4) - 2;
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.strokeStyle = values[values.length - 1] >= values[0] ? "#2fce8b" : "#ff4d6a";
  ctx.lineWidth = 1.5;
  ctx.stroke();
}

onMounted(draw);
watch(() => props.values, draw);
</script>
