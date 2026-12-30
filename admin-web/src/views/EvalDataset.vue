<template>
  <div>
    <div class="toolbar">
      <el-button type="primary" @click="openCreate">新建评估数据集</el-button>
      <el-button @click="load">刷新</el-button>
    </div>

    <el-table :data="datasets" v-loading="loading" border>
      <el-table-column prop="dataset_name" label="数据集名称" min-width="200" />
      <el-table-column prop="kb_id" label="关联知识库" min-width="180" />
      <el-table-column prop="sample_count" label="样本数" width="90" />
      <el-table-column prop="created_at" label="创建时间" width="180" />
      <el-table-column label="操作" width="220">
        <template #default="{ row }">
          <el-button size="small" @click="viewSamples(row)">查看样本</el-button>
          <el-button size="small" type="success" @click="startRun(row)">发起评估</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="createVisible" title="新建评估数据集" width="720px">
      <el-form label-width="90px">
        <el-form-item label="名称">
          <el-input v-model="form.dataset_name" placeholder="如：首发评估集" />
        </el-form-item>
        <el-form-item label="知识库 ID">
          <el-input v-model="form.kb_id" placeholder="关联知识库 kb_id" />
        </el-form-item>
      </el-form>
      <div class="sample-head">
        <span>评估样本（question / ground_truth / 场景）</span>
        <el-button size="small" @click="addRow">添加样本</el-button>
      </div>
      <el-table :data="form.samples" border size="small">
        <el-table-column label="问题" min-width="260">
          <template #default="{ row }">
            <el-input v-model="row.question" type="textarea" :rows="2" />
          </template>
        </el-table-column>
        <el-table-column label="标准答案" min-width="260">
          <template #default="{ row }">
            <el-input v-model="row.ground_truth" type="textarea" :rows="2" />
          </template>
        </el-table-column>
        <el-table-column label="场景" width="150">
          <template #default="{ row }">
            <el-select v-model="row.scenario">
              <el-option label="正向问答" value="正向问答" />
              <el-option label="多跳推理" value="多跳推理" />
              <el-option label="边界拒答" value="边界拒答" />
              <el-option label="指代消解" value="指代消解" />
            </el-select>
          </template>
        </el-table-column>
        <el-table-column width="70">
          <template #default="{ $index }">
            <el-button size="small" type="danger" link @click="form.samples.splice($index, 1)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" @click="onSave">保存数据集</el-button>
      </template>
    </el-dialog>

    <el-drawer v-model="sampleVisible" title="评估样本" size="60%">
      <el-table :data="samples" border size="small">
        <el-table-column type="index" width="50" />
        <el-table-column prop="question" label="问题" min-width="220" />
        <el-table-column prop="ground_truth" label="标准答案" min-width="220" show-overflow-tooltip />
        <el-table-column prop="scenario" label="场景" width="120" />
      </el-table>
    </el-drawer>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue"
import { useRouter } from "vue-router"
import { ElMessage } from "element-plus"
import { listDatasets, createDataset, listSamples, createRun } from "../api/eval"

const router = useRouter()
const datasets = ref([])
const samples = ref([])
const loading = ref(false)
const createVisible = ref(false)
const sampleVisible = ref(false)
const form = reactive({ dataset_name: "", kb_id: "", samples: [] })

async function load() {
  loading.value = true
  try {
    const data = await listDatasets()
    datasets.value = data.list || []
  } finally {
    loading.value = false
  }
}

function openCreate() {
  form.dataset_name = ""
  form.kb_id = ""
  form.samples = [blankSample()]
  createVisible.value = true
}

function blankSample() {
  return { question: "", ground_truth: "", scenario: "正向问答", reference_chunk_ids: [] }
}

function addRow() {
  form.samples.push(blankSample())
}

async function onSave() {
  if (!form.dataset_name || !form.kb_id) return ElMessage.warning("请填写名称和知识库 ID")
  if (!form.samples.length) return ElMessage.warning("至少添加一个样本")
  await createDataset({
    dataset_name: form.dataset_name,
    kb_id: form.kb_id,
    samples: form.samples.map((s) => ({
      question: s.question,
      ground_truth: s.ground_truth,
      scenario: s.scenario,
      reference_chunk_ids: s.reference_chunk_ids,
    })),
  })
  ElMessage.success("数据集已保存")
  createVisible.value = false
  load()
}

async function viewSamples(row) {
  const data = await listSamples(row.dataset_id)
  samples.value = data.list
  sampleVisible.value = true
}

async function startRun(row) {
  const res = await createRun({
    dataset_id: row.dataset_id,
    kb_id: row.kb_id,
    params: { top_k: 5, child_chunk_tokens: 300, overlap_tokens: 60, enable_rerank: true },
    metrics: ["recall@k", "precision@k", "faithfulness", "relevancy"],
  })
  ElMessage.success(`评估完成：${res.run_id}`)
  router.push("/eval/dashboard")
}

onMounted(load)
</script>

<style scoped>
.toolbar { margin-bottom: 16px; display: flex; gap: 10px }
.sample-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px }
</style>
