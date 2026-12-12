<template>
  <section class="compare">
    <aside class="side">
      <h2>放入对比</h2>
      <p class="hint">勾选已经回测过的因子。曲线是各自的多空累计净值，起点都是 1。</p>
      <label v-for="item in finished" :key="item.name" class="pick">
        <input v-model="picked[item.name]" type="checkbox" />
        <span>{{ item.name }}</span>
      </label>
      <p v-if="!finished.length" class="hint">检测页先跑完回测，这里才能并排看。</p>
    </aside>
    <div class="stage">
      <article class="chart-card">
        <header class="panel-head">
          <div>
            <div class="eyebrow">OVERLAY</div>
            <h3>多空累计对比</h3>
          </div>
          <span>起点 1</span>
        </header>
        <LineChart :lines="overlay" :height="240" />
      </article>
      <article class="chart-card">
        <header class="panel-head">
          <div>
            <div class="eyebrow">DECAY</div>
            <h3>IC 衰减对比</h3>
          </div>
          <span>K = 1…20</span>
        </header>
        <LineChart :lines="decayOverlay" :height="200" />
      </article>
      <article class="chart-card">
        <header class="panel-head">
          <div>
            <div class="eyebrow">PERSISTENCE</div>
            <h3>自相关对比</h3>
          </div>
          <span>lag = 1…20</span>
        </header>
        <LineChart :lines="acOverlay" :height="200" />
      </article>
      <div class="cards">
        <article v-for="item in shown" :key="item.name" class="card">
          <header>
            <strong>{{ item.name }}</strong>
            <span>{{ item.family }}</span>
          </header>
          <Sparkline :values="item.spark || []" />
          <div class="metrics">
            <span>IC均值</span><b :class="tone(item.ic_mean)">{{ num(item.ic_mean) }}</b>
            <span>ICIR</span><b>{{ num(item.ic_ir) }}</b>
            <span>年化</span><b :class="tone(item.ann_return)">{{ pct(item.ann_return) }}</b>
            <span>夏普</span><b>{{ num(item.sharpe) }}</b>
            <span>回撤</span><b :class="tone(item.max_dd)">{{ pct(item.max_dd) }}</b>
            <span>换手</span><b>{{ pct(item.turnover) }}</b>
            <span>IC半衰期</span><b>{{ item.ic_half_life || "—" }}</b>
            <span>自相关半衰期</span><b>{{ item.ac_half_life || "—" }}</b>
          </div>
        </article>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, reactive, watch } from "vue";
import LineChart from "../components/LineChart.vue";
import Sparkline from "../components/Sparkline.vue";
import { store } from "../store";

const picked = reactive({});

const finished = computed(() => Object.values(store.results).filter((item) => !item.error && item.spark && item.spark.length));
const shown = computed(() => finished.value.filter((item) => picked[item.name]));
const overlay = computed(() => {
  const lines = {};
  shown.value.forEach((item) => { lines[item.name] = item.spark; });
  return lines;
});
const decayOverlay = computed(() => {
  const lines = {};
  shown.value.forEach((item) => {
    lines[item.name] = (item.decay || []).map((point) => point.ic);
  });
  return lines;
});
const acOverlay = computed(() => {
  const lines = {};
  shown.value.forEach((item) => {
    lines[item.name] = (item.autocorr || []).map((point) => point.value);
  });
  return lines;
});

watch(finished, (rows) => {
  rows.forEach((item) => {
    if (picked[item.name] === undefined) picked[item.name] = true;
  });
}, { immediate: true });

function num(value) {
  if (value === null || value === undefined) return "—";
  return Number(value).toFixed(3);
}
function pct(value) {
  if (value === null || value === undefined) return "—";
  return (Number(value) * 100).toFixed(2) + "%";
}
function tone(value) {
  if (value === null || value === undefined) return "";
  return value >= 0 ? "up" : "down";
}
</script>
