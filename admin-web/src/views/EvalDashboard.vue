<template>
  <div>
    <div class="toolbar">
      <span>选择评估任务对比：</span>
      <el-select v-model="selectedRuns" multiple collapse-tags style="width: 420px" @change="renderAll">
        <el-option v-for="r in runs" :key="r.run_id" :label="`${r.run_id}（top_k=${r.params?.top_k ?? 5}）`" :value="r.run_id" />
      </el-select>
      <el-button @click="load">刷新</el-button>
    </div>

    <el-row :gutter="16" v-loading="loading">
      <el-col v-for="card in metricCards" :key="card.key" :span="6">
        <el-card shadow="never" class="metric-card">
          <div class="metric-label">{{ card.label }}</div>
          <div class="metric-value">{{ latestSummary[card.key] ?? "—" }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="chart-row">
      <el-col :span="12">
        <el-card shadow="never">
          <template #header>四大指标雷达图</template>
          <div ref="radarRef" class="chart" />
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="never">
          <template #header>分场景指标对比</template>
          <div ref="barRef" class="chart" />
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="table-card">
      <template #header>历史任务指标趋势</template>
      <div ref="trendRef" class="chart trend-chart" />
    </el-card>

    <el-card shadow="never" class="table-card">
      <template #header>历史评估任务</template>
      <el-table :data="runs" border size="small">
        <el-table-column prop="run_id" label="任务 ID" width="180" />
        <el-table-column prop="dataset_id" label="数据集" width="180" />
        <el-table-column label="参数" width="180">
          <template #default="{ row }">{{ JSON.stringify(row.params) }}</template>
        </el-table-column>
        <el-table-column label="Recall@k" width="100">
          <template #default="{ row }">{{ row.summary?.["recall@k"] ?? "—" }}</template>
        </el-table-column>
        <el-table-column label="Precision@k" width="100">
          <template #default="{ row }">{{ row.summary?.["precision@k"] ?? "—" }}</template>
        </el-table-column>
        <el-table-column label="忠实度" width="100">
          <template #default="{ row }">{{ row.summary?.faithfulness ?? "—" }}</template>
        </el-table-column>
        <el-table-column label="相关性" width="100">
          <template #default="{ row }">{{ row.summary?.relevancy ?? "—" }}</template>
        </el-table-column>
        <el-table-column prop="created_at" label="时间" width="180" />
        <el-table-column label="操作" width="110">
          <template #default="{ row }">
            <el-button size="small" type="primary" link @click="openDetail(row)">样本明细</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-drawer v-model="detailVisible" title="评估样本明细" size="64%">
      <el-table :data="detailSamples" border size="small" row-key="sample_id">
        <el-table-column type="expand">
          <template #default="{ row }">
            <div class="expand-box">
              <div><b>系统答案：</b>{{ row.answer || "—" }}</div>
              <div class="mt"><b>裁判评语：</b>{{ row.judge_note || "—" }}</div>
              <div class="mt"><b>命中分块：</b></div>
              <div v-for="c in row.retrieved_chunks || []" :key="c.chunk_id" class="chunk-snippet">
                {{ c.child_content }}
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="question" label="问题" min-width="220" show-overflow-tooltip />
        <el-table-column label="召回" width="80">
          <template #default="{ row }">{{ row["recall@k"] ?? "—" }}</template>
        </el-table-column>
        <el-table-column label="精确" width="80">
          <template #default="{ row }">{{ row["precision@k"] ?? "—" }}</template>
        </el-table-column>
        <el-table-column label="忠实度" width="80">
          <template #default="{ row }">{{ row.faithfulness ?? "—" }}</template>
        </el-table-column>
        <el-table-column label="相关性" width="80">
          <template #default="{ row }">{{ row.relevancy ?? "—" }}</template>
        </el-table-column>
      </el-table>
    </el-drawer>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, onBeforeUnmount, ref } from "vue"
import * as echarts from "echarts"
import { listRuns, getRun } from "../api/eval"

const runs = ref([])
const selectedRuns = ref([])
const loading = ref(false)
const detailVisible = ref(false)
const detailSamples = ref([])
const radarRef = ref(null)
const barRef = ref(null)
const trendRef = ref(null)
let radarChart = null
let barChart = null
let trendChart = null

const metricCards = [
  { key: "recall@k", label: "Recall@k 召回率" },
  { key: "precision@k", label: "Precision@k 精确率" },
  { key: "faithfulness", label: "Faithfulness 忠实度" },
  { key: "relevancy", label: "Relevancy 相关性" },
]

const latestSummary = computed(() => {
  if (!runs.value.length) return {}
  return runs.value[0].summary || {}
})

async function load() {
  loading.value = true
  try {
    const data = await listRuns()
    runs.value = data.list || []
    if (!selectedRuns.value.length && runs.value.length) {
      selectedRuns.value = runs.value.slice(0, 2).map((r) => r.run_id)
    }
    await nextTick()
    renderAll()
  } finally {
    loading.value = false
  }
}

function selectedRunObjects() {
  return runs.value.filter((r) => selectedRuns.value.includes(r.run_id))
}

async function openDetail(row) {
  const data = await getRun(row.run_id)
  detailSamples.value = data.samples || []
  detailVisible.value = true
}

function renderRadar() {
  if (!radarRef.value) return
  radarChart = radarChart || echarts.init(radarRef.value)
  const selected = selectedRunObjects()
  const indicator = metricCards.map((m) => ({ name: m.label, max: 1 }))
  const series = selected.map((r) => ({
    name: r.run_id,
    value: metricCards.map((m) => r.summary?.[m.key] ?? 0),
  }))
  radarChart.setOption({
    tooltip: {},
    legend: { bottom: 0 },
    radar: { indicator, radius: "62%" },
    series: [{ type: "radar", data: series }],
  })
}

function renderBar() {
  if (!barRef.value) return
  barChart = barChart || echarts.init(barRef.value)
  const latest = runs.value[0]
  const breakdown = latest?.scenario_breakdown || []
  const scenarios = breakdown.map((b) => b.scenario)
  const keys = ["recall@k", "precision@k", "faithfulness", "relevancy"]
  const series = keys.map((k) => ({
    name: k,
    type: "bar",
    data: breakdown.map((b) => b[k] ?? 0),
  }))
  barChart.setOption({
    tooltip: {},
    legend: { bottom: 0 },
    xAxis: { type: "category", data: scenarios },
    yAxis: { type: "value", max: 1 },
    series,
  })
}

function renderTrend() {
  if (!trendRef.value) return
  trendChart = trendChart || echarts.init(trendRef.value)
  const asc = [...runs.value].reverse()
  const labels = asc.map((_, i) => `#${i + 1}`)
  const keys = ["recall@k", "precision@k", "faithfulness", "relevancy"]
  const names = { "recall@k": "Recall@k", "precision@k": "Precision@k", faithfulness: "忠实度", relevancy: "相关性" }
  const series = keys.map((k) => ({
    name: names[k],
    type: "line",
    smooth: true,
    data: asc.map((r) => r.summary?.[k] ?? 0),
  }))
  trendChart.setOption({
    tooltip: {},
    legend: { bottom: 0 },
    xAxis: { type: "category", data: labels },
    yAxis: { type: "value", max: 1 },
    series,
  })
}

function renderAll() {
  renderRadar()
  renderBar()
  renderTrend()
}

function onResize() {
  radarChart?.resize()
  barChart?.resize()
  trendChart?.resize()
}

onMounted(() => {
  load()
  window.addEventListener("resize", onResize)
})

onBeforeUnmount(() => {
  window.removeEventListener("resize", onResize)
  radarChart?.dispose()
  barChart?.dispose()
  trendChart?.dispose()
})
</script>

<style scoped>
.toolbar { margin-bottom: 16px; display: flex; align-items: center; gap: 10px }
.metric-card { text-align: center }
.metric-label { color: #666; font-size: 13px }
.metric-value { font-size: 28px; font-weight: 700; color: #409eff; margin-top: 8px }
.chart-row { margin: 16px 0 }
.chart { height: 320px }
.trend-chart { height: 300px }
.table-card { margin-top: 16px }
.expand-box { padding: 8px 12px; line-height: 1.7 }
.expand-box .mt { margin-top: 6px }
.chunk-snippet { margin-top: 4px; padding: 6px 8px; background: #f5f7fa; border-radius: 4px; white-space: pre-wrap }
</style>
