import axios from "axios"
import { ElMessage } from "element-plus"
import { clearAuth, getToken } from "../utils/auth"

const http = axios.create({
  baseURL: "/api/v1",
  timeout: 30000
})

http.interceptors.request.use((config) => {
  const token = getToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

http.interceptors.response.use(
  (resp) => {
    const body = resp.data
    if (body && body.code !== undefined) {
      if (body.code === 0) return body.data
      ElMessage.error(body.message || "请求失败")
      return Promise.reject(new Error(body.message))
    }
    return body
  },
  (err) => {
    const status = err.response?.status
    if (status === 401) {
      clearAuth()
      if (window.location.pathname !== "/login") {
        window.location.href = "/login"
      }
      return Promise.reject(err)
    }
    ElMessage.error(err.response?.data?.message || err.message || "网络错误")
    return Promise.reject(err)
  }
)

export default http
