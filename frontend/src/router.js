import { createRouter, createWebHistory } from "vue-router";
import Board from "./views/Board.vue";
import Compare from "./views/Compare.vue";

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "board", component: Board },
    { path: "/compare", name: "compare", component: Compare },
  ],
});
