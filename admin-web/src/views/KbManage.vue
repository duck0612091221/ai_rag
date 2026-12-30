<template>
  <div>
    <div class="toolbar">
      <el-input v-model="keyword" placeholder="按名称搜索" clearable style="width: 220px" @keyup.enter="load" />
      <el-button @click="load">查询</el-button>
      <el-button type="primary" @click="openCreate">新建知识库</el-button>
    </div>

    <el-table :data="list" v-loading="loading" border>
      <el-table-column prop="name" label="知识库名称" min-width="180" />
      <el-table-column prop="description" label="描述" min-width="240" show-overflow-tooltip />
      <el-table-column prop="document_count" label="文档数" width="90" />
      <el-table-column prop="chunk_count" label="分块数" width="90" />
      <el-table-column label="分块策略(父/子/重叠)" min-width="170">
        <template #default="{ row }">
          {{ policyText(row) }}
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="180" />
      <el-table-column label="操作" width="220" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="primary" @click="enterDocs(row)">文档管理</el-button>
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination
      class="pager"
      layout="total, prev, next"
      :total="total"
      :page-size="pageSize"
      :current-page="page"
      @current-change="onPage"
    />

    <el-dialog v-model="dialogVisible" :title="form.kb_id ? '编辑知识库' : '新建知识库'" width="480px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="名称">
          <el-input v-model="form.name" maxlength="128" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" rows="3" />
        </el-form-item>
        <el-divider content-position="left">分块策略（留空使用全局默认）</el-divider>
        <el-form-item label="父块 Token">
          <el-input-number v-model="form.chunk_parent_tokens" :min="64" :max="4096" :step="32" placeholder="默认 800" />
        </el-form-item>
        <el-form-item label="子块 Token">
          <el-input-number v-model="form.chunk_child_tokens" :min="32" :max="2048" :step="16" placeholder="默认 300" />
        </el-form-item>
        <el-form-item label="重叠 Token">
          <el-input-number v-model="form.chunk_overlap_tokens" :min="0" :max="512" :step="10" placeholder="默认 60" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="onSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue"
import { useRouter } from "vue-router"
import { ElMessage, ElMessageBox } from "element-plus"
import { listKb, createKb, updateKb, deleteKb } from "../api/kb"

const router = useRouter()
const list = ref([])
const loading = ref(false)
const keyword = ref("")
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const dialogVisible = ref(false)
const form = reactive({
  kb_id: "",
  name: "",
  description: "",
  chunk_parent_tokens: null,
  chunk_child_tokens: null,
  chunk_overlap_tokens: null,
})

function policyText(row) {
  if (row.chunk_parent_tokens == null) return "全局默认"
  return `${row.chunk_parent_tokens} / ${row.chunk_child_tokens} / ${row.chunk_overlap_tokens}`
}

function normalizePolicy() {
  const clean = (v) => (v === "" || v == null ? null : v)
  return {
    chunk_parent_tokens: clean(form.chunk_parent_tokens),
    chunk_child_tokens: clean(form.chunk_child_tokens),
    chunk_overlap_tokens: clean(form.chunk_overlap_tokens),
  }
}

async function load() {
  loading.value = true
  try {
    const data = await listKb({ page: page.value, page_size: pageSize.value, keyword: keyword.value })
    list.value = data.list
    total.value = data.total
  } finally {
    loading.value = false
  }
}

function openCreate() {
  Object.assign(form, {
    kb_id: "",
    name: "",
    description: "",
    chunk_parent_tokens: null,
    chunk_child_tokens: null,
    chunk_overlap_tokens: null,
  })
  dialogVisible.value = true
}

function openEdit(row) {
  Object.assign(form, row)
  dialogVisible.value = true
}

async function onSave() {
  if (!form.name) return ElMessage.warning("请输入名称")
  const policy = normalizePolicy()
  if (form.kb_id) {
    await updateKb(form.kb_id, { name: form.name, description: form.description, ...policy })
  } else {
    await createKb({ name: form.name, description: form.description, ...policy })
  }
  ElMessage.success("保存成功")
  dialogVisible.value = false
  load()
}

async function onDelete(row) {
  await ElMessageBox.confirm(`确认删除知识库「${row.name}」及其全部文档？`, "提示", { type: "warning" })
  await deleteKb(row.kb_id)
  ElMessage.success("已删除")
  load()
}

function enterDocs(row) {
  router.push(`/kb/${row.kb_id}/documents`)
}

function onPage(p) {
  page.value = p
  load()
}

onMounted(load)
</script>

<style scoped>
.toolbar { margin-bottom: 16px; display: flex; gap: 10px }
.pager { margin-top: 16px; justify-content: flex-end }
</style>
