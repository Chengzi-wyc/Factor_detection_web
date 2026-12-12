<template>
  <div class="shell">
    <header class="top">
      <div class="brand">
        <div class="mark"></div>
        <div>
          <div class="logo">因子检测</div>
          <div class="logo-en">FACTOR LAB</div>
        </div>
      </div>
      <nav class="nav">
        <router-link to="/">检测</router-link>
        <router-link to="/compare">对比</router-link>
      </nav>
      <div class="spacer"></div>
      <label class="field">开始 <input v-model="store.start" type="date" /></label>
      <label class="field">结束 <input v-model="store.end" type="date" /></label>
      <button class="run" type="button" :disabled="store.running" @click="runBacktest">回测已选因子</button>
      <span class="status">{{ store.status }}</span>
    </header>
    <router-view />
  </div>
</template>

<script setup>
import { onMounted } from "vue";
import { loadFactors, loadSaved, runBacktest, store } from "./store";

onMounted(() => {
  loadFactors();
  loadSaved();
});
</script>
