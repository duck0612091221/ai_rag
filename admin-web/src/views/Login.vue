<template>
  <div class="login-wrap">
    <el-card class="login-card">
      <div class="brand">AI RAG 知识库平台</div>
      <div class="subtitle">企业级智能知识问答 · 管理后台登录</div>

      <el-form :model="form" :rules="rules" ref="formRef" @submit.prevent="onSubmit">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="用户名" :prefix-icon="User" size="large" />
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="form.password" type="password" placeholder="密码" :prefix-icon="Lock" size="large" show-password @keyup.enter="onSubmit" />
        </el-form-item>
        <el-button type="primary" size="large" class="login-btn" :loading="loading" @click="onSubmit">
          登 录
        </el-button>
      </el-form>

      <div class="tip">默认管理员：admin / admin123</div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from "vue"
import { useRouter } from "vue-router"
import { User, Lock } from "@element-plus/icons-vue"
import { ElMessage } from "element-plus"
import { login } from "../api/auth"
import { setToken, setUser } from "../utils/auth"

const router = useRouter()
const formRef = ref()
const loading = ref(false)
const form = reactive({ username: "", password: "" })

const rules = {
  username: [{ required: true, message: "请输入用户名", trigger: "blur" }],
  password: [{ required: true, message: "请输入密码", trigger: "blur" }]
}

async function onSubmit() {
  await formRef.value.validate()
  loading.value = true
  try {
    const data = await login(form)
    setToken(data.access_token)
    setUser(data.user)
    ElMessage.success("登录成功")
    router.push("/")
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-wrap {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #1f2937 0%, #374151 100%);
}
.login-card {
  width: 380px;
  padding: 12px 8px;
}
.brand {
  font-size: 22px;
  font-weight: 700;
  text-align: center;
  color: #1f2937;
}
.subtitle {
  text-align: center;
  color: #6b7280;
  margin: 8px 0 24px;
  font-size: 13px;
}
.login-btn {
  width: 100%;
}
.tip {
  margin-top: 16px;
  text-align: center;
  color: #9ca3af;
  font-size: 12px;
}
</style>
