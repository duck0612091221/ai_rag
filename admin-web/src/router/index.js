import { createRouter, createWebHistory } from "vue-router"
import { getToken } from "../utils/auth"

const routes = [
  { path: "/login", component: () => import("../views/Login.vue"), meta: { public: true } },
  {
    path: "/",
    component: () => import("../layouts/MainLayout.vue"),
    children: [
      { path: "", redirect: "/kb" },
      { path: "kb", component: () => import("../views/KbManage.vue") },
      { path: "kb/:kbId/documents", component: () => import("../views/DocManage.vue") },
      { path: "eval/datasets", component: () => import("../views/EvalDataset.vue") },
      { path: "eval/dashboard", component: () => import("../views/EvalDashboard.vue") }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to) => {
  const isPublic = to.meta.public
  const token = getToken()
  if (!isPublic && !token) return "/login"
  if (to.path === "/login" && token) return "/"
  return true
})

export default router
