<template>
  <el-container class="layout">
    <el-aside width="220px" class="aside">
      <div class="logo">AI RAG 知识库平台</div>
      <el-menu :default-active="activeMenu" router background-color="#1f2937" text-color="#d1d5db" active-text-color="#409eff">
        <el-menu-item index="/kb">
          <el-icon><Folder /></el-icon><span>知识库管理</span>
        </el-menu-item>
        <el-sub-menu index="eval">
          <template #title><el-icon><ChartLine /></el-icon><span>质量卫士</span></template>
          <el-menu-item index="/eval/datasets">评估数据集</el-menu-item>
          <el-menu-item index="/eval/dashboard">评估看板</el-menu-item>
        </el-sub-menu>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header class="header">
        <span class="header-title">企业级智能知识问答平台 · 管理后台</span>
        <div class="header-right">
          <el-tag v-if="user" :type="user.role === 'admin' ? 'danger' : 'info'" size="small">
            {{ user.role === 'admin' ? '管理员' : '用户' }}
          </el-tag>
          <span class="username">{{ user?.username || '' }}</span>
          <el-button size="small" @click="onLogout">退出登录</el-button>
        </div>
      </el-header>
      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from "vue"
import { useRoute, useRouter } from "vue-router"
import { getUser, clearAuth } from "../utils/auth"

const route = useRoute()
const router = useRouter()
const activeMenu = computed(() => route.path)
const user = getUser()

function onLogout() {
  clearAuth()
  router.push("/login")
}
</script>

<style scoped>
.layout { height: 100vh }
.aside { background: #1f2937 }
.logo { color: #fff; font-weight: 700; padding: 18px 16px; font-size: 16px }
.aside :deep(.el-menu) { border-right: none }
.header { display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid #eee; background: #fff }
.header-title { font-weight: 600 }
.header-right { display: flex; align-items: center; gap: 10px }
.username { color: #374151 }
.main { background: #f5f7fa }
</style>
