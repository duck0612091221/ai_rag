<template>
  <div>
    <div class="toolbar">
      <el-button @click="router.back()">返回</el-button>
      <el-upload
        ref="uploadRef"
        :show-file-list="false"
        :auto-upload="false"
        accept=".pdf,.docx,.doc,.pptx,.md,.html,.txt,.jpg,.jpeg,.png"
        :on-change="onFileChange"
      >
        <el-button type="primary">选择文档上传</el-button>
      </el-upload>
      <el-button @click="load" :icon="Refresh">刷新</el-button>
      <span class="tip">支持 PDF / Word / PPT / Markdown / HTML / TXT / 图片</span>
    </div>

    <el-table :data="list" v-loading="loading" border>
      <el-table-column prop="filename" label="文件名" min-width="200" show-overflow-tooltip />
      <el-table-column prop="file_type" label="类型" width="90" />
      <el-table-column label="大小" width="100">
        <template #default="{ row }">{{ formatSize(row.file_size) }}</template>
      </el-table-column>
      <el-table-column label="状态" width="110">
        <template #default="{ row }">
          <el-tag :type="statusTag(row.status)">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="chunk_count" label="分块数" width="90" />
      <el-table-column prop="error_msg" label="备注" min-width="180" show-overflow-tooltip />
      <el-table-column prop="created_at" label="上传时间" width="180" />
      <el-table-column label="操作" width="260" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="primary" @click="openChunks(row)">分块预览</el-button>
          <el-button size="small" @click="onReparse(row)">重试解析</el-button>
          <el-button size="small" type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-drawer v-model="drawerVisible" title="分块预览（父子层级）" size="56%">
      <div class="chunk-layout">
        <el-tree
          :data="tree"
          node-key="chunk_id"
          default-expand-all
          :props="treeProps"
          highlight-current
          @node-click="onChunkClick"
        />
        <div class="chunk-detail">
          <el-descriptions v-if="current" :column="1" border>
            <el-descriptions-item label="层级">{{ current.level === "parent" ? "父块" : "子块" }}</el-descriptions-item>
            <el-descriptions-item label="标题路径">{{ (current.meta?.heading_path || []).join(" / ") }}</el-descriptions-item>
            <el-descriptions-item label="页码">{{ current.meta?.page ?? "—" }}</el-descriptions-item>
            <el-descriptions-item label="Token 数">{{ current.token_count }}</el-descriptions-item>
            <el-descriptions-item label="内容">
              <div class="chunk-content">{{ current.content }}</div>
            </el-descriptions-item>
          </el-descriptions>
          <el-empty v-else description="选择左侧分块查看详情" />
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue"
import { useRoute, useRouter } from "vue-router"
import { ElMessage, ElMessageBox } from "element-plus"
import { Refresh } from "@element-plus/icons-vue"
import { listDocuments, uploadDocument, reparseDocument, deleteDocument } from "../api/document"
import { getChunkTree } from "../api/chunk"

const route = useRoute()
const router = useRouter()
const kbId = route.params.kbId
const list = ref([])
const loading = ref(false)
const drawerVisible = ref(false)
const tree = ref([])
const current = ref(null)
const treeProps = {
  label: (n) => `[${n.level === "parent" ? "父块" : "子块"}] ${n.content.slice(0, 24)}`,
}

async function load() {
  loading.value = true
  try {
    const data = await listDocuments(kbId, { page: 1, page_size: 100 })
    list.value = data.list
  } finally {
    loading.value = false
  }
}

function onFileChange(file) {
  uploadFile(file.raw)
}

async function uploadFile(raw) {
  const fd = new FormData()
  fd.append("file", raw)
  await uploadDocument(kbId, fd)
  ElMessage.success("已上传，后台解析中")
  load()
  setTimeout(load, 2000)
}

async function openChunks(row) {
  drawerVisible.value = true
  current.value = null
  const data = await getChunkTree(row.document_id)
  tree.value = data.tree
}

function onChunkClick(node) {
  current.value = node
}

async function onReparse(row) {
  await reparseDocument(row.document_id)
  ElMessage.success("已重新提交解析")
  setTimeout(load, 2000)
}

async function onDelete(row) {
  await ElMessageBox.confirm(`确认删除文档「${row.filename}」？`, "提示", { type: "warning" })
  await deleteDocument(row.document_id)
  ElMessage.success("已删除")
  load()
}

function statusText(s) {
  return { pending: "待解析", parsing: "解析中", completed: "已完成", failed: "失败" }[s] || s
}
function statusTag(s) {
  return { pending: "info", parsing: "warning", completed: "success", failed: "danger" }[s] || "info"
}
function formatSize(bytes) {
  if (!bytes) return "0 B"
  if (bytes < 1024) return bytes + " B"
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB"
  return (bytes / 1024 / 1024).toFixed(1) + " MB"
}

onMounted(load)
</script>

<style scoped>
.toolbar { margin-bottom: 16px; display: flex; align-items: center; gap: 10px }
.tip { color: #999; font-size: 12px }
.chunk-layout { display: flex; gap: 16px; height: 100% }
.chunk-layout .el-tree { width: 42%; }
.chunk-detail { flex: 1; overflow: auto }
.chunk-content { white-space: pre-wrap; line-height: 1.7 }
</style>
