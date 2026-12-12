import { reactive } from "vue";

function today() {
  const d = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

export const store = reactive({
  factors: [],
  factorError: "",
  family: "全部",
  results: {},
  active: null,
  status: "勾选因子后开始回测",
  start: "2024-01-01",
  end: today(),
  checked: {},
  running: false,
});

async function readJson(res) {
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.detail || `接口返回 ${res.status}`);
  return body;
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

export async function loadSaved() {
  try {
    const rows = await readJson(await fetch("/api/saved"));
    if (!Array.isArray(rows) || !rows.length) return;
    rows.forEach((item) => {
      if (item && item.name) store.results[item.name] = item;
    });
    const last = rows[rows.length - 1];
    store.active = last.name;
    if (last.start) store.start = last.start;
    if (last.end) store.end = last.end;
    store.status = `已读回 ${rows.length} 个历史结果`;
  } catch {
    store.status = "没有读到历史结果";
  }
}

export async function loadFactors() {
  try {
    const rows = await readJson(await fetch("/api/factors"));
    store.factors = Array.isArray(rows) ? rows : [];
    store.factorError = store.factors.length ? "" : "因子表里没有可用的列";
  } catch (err) {
    store.factorError = err.message;
  }
}

export function checkedNames() {
  return store.factors.map((item) => item.name).filter((name) => store.checked[name]);
}

export async function runBacktest() {
  const names = checkedNames();
  if (!names.length) {
    store.status = "还没有勾选因子";
    return;
  }
  store.running = true;
  store.status = "提交中";
  try {
    const { id } = await readJson(await fetch("/api/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ factors: names, start: store.start, end: store.end }),
    }));
    for (;;) {
      const job = await readJson(await fetch("/api/jobs/" + id));
      store.status = `${job.message || ""} ${job.done || 0}/${job.total || 0}`;
      (job.results || []).forEach((item) => {
        store.results[item.name] = item;
      });
      if (!store.active && job.results && job.results.length) {
        store.active = job.results[0].name;
      }
      if (job.status === "error") {
        store.status = job.message || "回测失败";
        return;
      }
      if (job.status === "done") {
        if (job.warning) store.status += `（${job.warning}）`;
        return;
      }
      await sleep(1500);
    }
  } catch (err) {
    store.status = err.message;
  } finally {
    store.running = false;
  }
}
