<template>
  <section class="page">
    <div ref="root" class="toolbar">
      <button type="button" class="list-btn" @click.stop="open = !open">
        因子列表（已选 {{ checkedCount }} / {{ store.factors.length }}）
      </button>
      <label class="field">
        当前因子
        <select :value="store.active || ''" @change="store.active = $event.target.value || null">
          <option value="" disabled>回测后在这里切换</option>
          <option v-for="item in resultList" :key="item.name" :value="item.name">{{ item.name }}</option>
        </select>
      </label>
      <span class="hint">点一行看这只因子的图。列表收起后，页面留给图表。</span>
      <div v-if="open" class="drop" @click.stop>
        <div class="tabs">
          <button
            v-for="name in families"
            :key="name"
            type="button"
            :class="{ on: store.family === name }"
            @click="store.family = name"
          >{{ name }}</button>
          <button type="button" @click="checkVisible(true)">勾选当前分类</button>
          <button type="button" @click="checkVisible(false)">取消当前分类</button>
        </div>
        <input v-model="query" class="search" type="search" placeholder="按因子名筛选" />
        <p v-if="store.factorError" class="err drop-note">{{ store.factorError }}</p>
        <p v-else class="hint drop-note">共 {{ filtered.length }} 个，勾选后点右上角回测。</p>
        <div class="table-wrap drop-table">
          <table>
            <thead>
              <tr>
                <th></th>
                <th class="left">因子</th>
                <th class="left">频率</th>
                <th>IC均值</th>
                <th>ICIR</th>
                <th>年化</th>
                <th>夏普</th>
                <th>回撤</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="item in filtered"
                :key="item.name"
                :class="{ active: store.active === item.name }"
                @click="store.active = item.name"
              >
                <td @click.stop>
                  <input v-model="store.checked[item.name]" type="checkbox" />
                </td>
                <td class="left">{{ item.name }}</td>
                <td class="left">{{ item.family }}</td>
                <template v-if="resultOf(item.name).error">
                  <td class="err" colspan="5">{{ resultOf(item.name).error }}</td>
                </template>
                <template v-else>
                  <td :class="tone(resultOf(item.name).ic_mean)">{{ num(resultOf(item.name).ic_mean) }}</td>
                  <td>{{ num(resultOf(item.name).ic_ir) }}</td>
                  <td :class="tone(resultOf(item.name).ann_return)">{{ pct(resultOf(item.name).ann_return) }}</td>
                  <td>{{ num(resultOf(item.name).sharpe) }}</td>
                  <td :class="tone(resultOf(item.name).max_dd)">{{ pct(resultOf(item.name).max_dd) }}</td>
                </template>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div v-if="active.error" class="banner">{{ active.error }}</div>
    <div v-else-if="store.active" class="hero">
      <article class="hero-main">
        <div class="eyebrow">ACTIVE FACTOR</div>
        <h2>{{ store.active }}</h2>
        <p>{{ active.family || "因子" }} · {{ active.start || store.start }} ~ {{ active.end || store.end }}</p>
        <div class="hero-num" :class="tone(active.ic_mean)">{{ num(active.ic_mean) }}</div>
        <div class="eyebrow">MEAN IC · NW t {{ num(active.t_stat) }}</div>
      </article>
      <div class="kpis">
        <article class="kpi">
          <span>ICIR</span><strong>{{ num(active.ic_ir) }}</strong><em>IC / STD</em>
        </article>
        <article class="kpi">
          <span>IC&gt;0</span><strong>{{ pct(active.ic_pos) }}</strong><em>POSITIVE</em>
        </article>
        <article class="kpi">
          <span>年化</span><strong :class="tone(active.ann_return)">{{ pct(active.ann_return) }}</strong><em>ANN. RETURN</em>
        </article>
        <article class="kpi">
          <span>夏普</span><strong>{{ num(active.sharpe) }}</strong><em>SHARPE</em>
        </article>
        <article class="kpi">
          <span>回撤</span><strong :class="tone(active.max_dd)">{{ pct(active.max_dd) }}</strong><em>MAX DD</em>
        </article>
        <article class="kpi">
          <span>换手</span><strong>{{ pct(active.turnover) }}</strong><em>TURNOVER</em>
        </article>
        <article class="kpi">
          <span>IC半衰期</span><strong>{{ active.ic_half_life || "—" }}</strong><em>IC HALF-LIFE</em>
        </article>
        <article class="kpi">
          <span>自相关半衰期</span><strong>{{ active.ac_half_life || "—" }}</strong><em>AC HALF-LIFE</em>
        </article>
      </div>
    </div>
    <p v-else class="empty">先打开因子列表，勾选要测的因子，再点右上角回测。跑完后点列表里的名字，或用上面的下拉切换。</p>

    <div v-if="store.active && !active.error" class="chart-grid">
      <article class="chart-card">
        <header class="panel-head">
          <div>
            <div class="eyebrow">GROUP CURVE</div>
            <h3>分组累积收益</h3>
          </div>
          <span>{{ store.active }}</span>
        </header>
        <p class="chart-note">G1 是因子值最低的一组。曲线是累计收益率，起点为 0。</p>
        <LineChart :lines="activeLines" :colors="groupColors" :height="300" />
      </article>
      <article class="chart-card">
        <header class="panel-head">
          <div>
            <div class="eyebrow">ANNUAL</div>
            <h3>分组年度收益</h3>
          </div>
          <span>G1 → G10</span>
        </header>
        <p class="chart-note">每年各组 (1+日收益) 连乘后再减 1。</p>
        <AnnualBars :years="annual.years || []" :lines="annual.lines || {}" />
      </article>
      <article class="chart-card">
        <header class="panel-head">
          <div>
            <div class="eyebrow">INFORMATION</div>
            <h3>IC 累积曲线</h3>
          </div>
          <span>日频截面</span>
        </header>
        <p class="chart-note">上图是累积 IC，下图是每日截面 IC。</p>
        <SplitChart
          :dates="icPath.dates || []"
          :lines="icLines"
          :bars="icPath.values || []"
          :colors="{ '累积IC': '#3ee0ff' }"
        />
      </article>
      <article class="chart-card">
        <header class="panel-head">
          <div>
            <div class="eyebrow">SEASONALITY</div>
            <h3>月度 IC 均值</h3>
          </div>
          <span>-0.10 ~ 0.10</span>
        </header>
        <p class="chart-note">红为负，绿为正。</p>
        <Heatmap :years="monthly.years || []" :grid="monthly.grid || []" />
      </article>
      <article class="chart-card">
        <header class="panel-head">
          <div>
            <div class="eyebrow">LONG SHORT</div>
            <h3>多空收益净值</h3>
          </div>
          <span>起点 1</span>
        </header>
        <p class="chart-note">上图是多头、空头、多空净值，下图是每日多空收益。</p>
        <SplitChart
          :dates="ls.dates || []"
          :lines="lsLines"
          :bars="ls.daily || []"
          :colors="{ '多头': '#3ee0ff', '空头': '#ff5d73', '多空': '#3ee0c5' }"
        />
      </article>
      <article class="chart-card">
        <header class="panel-head">
          <div>
            <div class="eyebrow">DECAY</div>
            <h3>IC 衰减</h3>
          </div>
          <span>K = 1…20</span>
        </header>
        <p class="chart-note">
          未来第 K 个交易日的单日收益。橙线是 |IC(1)|/2，红线是半衰期 {{ active.ic_half_life || "—" }}。
        </p>
        <MarkerLine :points="decayPoints" :hlines="decayGuides" :vline="decayVline" :vline-label="'half-life K=' + (active.ic_half_life || '')" color="#3ee0ff" />
      </article>
      <article class="chart-card">
        <header class="panel-head">
          <div>
            <div class="eyebrow">PERSISTENCE</div>
            <h3>因子自相关</h3>
          </div>
          <span>lag = 1…20</span>
        </header>
        <p class="chart-note">
          截面 Spearman 的交易日平均。橙线是 0.5，红线是半衰期 {{ active.ac_half_life || "—" }}。
        </p>
        <MarkerLine :points="acPoints" :hlines="acGuides" :vline="acVline" :vline-label="'half-life lag=' + (active.ac_half_life || '')" color="#f0c14d" />
      </article>
    </div>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import AnnualBars from "../components/AnnualBars.vue";
import Heatmap from "../components/Heatmap.vue";
import LineChart from "../components/LineChart.vue";
import MarkerLine from "../components/MarkerLine.vue";
import SplitChart from "../components/SplitChart.vue";
import { store } from "../store";

const families = ["全部", "日频", "60min", "30min", "15min", "5min"];
const open = ref(false);
const query = ref("");
const root = ref(null);

const visible = computed(() => store.factors.filter((item) => store.family === "全部" || item.family === store.family));
const filtered = computed(() => {
  const text = query.value.trim().toLowerCase();
  if (!text) return visible.value;
  return visible.value.filter((item) => item.name.toLowerCase().includes(text));
});
const checkedCount = computed(() => store.factors.filter((item) => store.checked[item.name]).length);
const resultList = computed(() => Object.values(store.results));
const active = computed(() => store.results[store.active] || {});
const activeLines = computed(() => active.value.detail?.lines || {});
const annual = computed(() => active.value.annual || {});
const icPath = computed(() => active.value.ic_path || {});
const monthly = computed(() => active.value.monthly || {});
const ls = computed(() => active.value.long_short || {});
const icLines = computed(() => ({ 累积IC: icPath.value.cumulative || [] }));
const lsLines = computed(() => ({
  多头: ls.value.long || [],
  空头: ls.value.short || [],
  多空: ls.value.long_short || [],
}));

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
const groupColors = computed(() => {
  const names = Object.keys(activeLines.value);
  return names.map((_, i) => ramp(i, names.length));
});
const decayPoints = computed(() => (active.value.decay || []).map((item) => ({ x: item.k, y: item.ic })));
const acPoints = computed(() => (active.value.autocorr || []).map((item) => ({ x: item.lag, y: item.value })));
const decayGuides = computed(() => {
  const level = active.value.ic_threshold;
  if (level === null || level === undefined) return [];
  return [
    { y: level, color: "#e67e22", label: "|IC(1)|/2" },
    { y: -level, color: "#e67e22", label: "" },
  ];
});
const acGuides = [{ y: 0.5, color: "#e67e22", label: "0.5" }];
const decayVline = computed(() => (/^\d+$/.test(String(active.value.ic_half_life || "")) ? Number(active.value.ic_half_life) : null));
const acVline = computed(() => (/^\d+$/.test(String(active.value.ac_half_life || "")) ? Number(active.value.ac_half_life) : null));

function resultOf(name) {
  return store.results[name] || {};
}
function num(value) {
  if (value === null || value === undefined || value === "") return "—";
  return Number(value).toFixed(3);
}
function pct(value) {
  if (value === null || value === undefined || value === "") return "—";
  return (Number(value) * 100).toFixed(2) + "%";
}
function tone(value) {
  if (value === null || value === undefined || value === "") return "";
  return value >= 0 ? "up" : "down";
}
function checkVisible(on) {
  filtered.value.forEach((item) => { store.checked[item.name] = on; });
}
function onDoc(event) {
  if (!root.value || root.value.contains(event.target)) return;
  open.value = false;
}
onMounted(() => document.addEventListener("click", onDoc));
onBeforeUnmount(() => document.removeEventListener("click", onDoc));
</script>
