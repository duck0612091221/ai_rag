import asyncio
import httpx

BASE = "http://127.0.0.1:8000/api/v1"
SAMPLE = r"D:\ai_rag_agentic\fastapi-app\scripts\sample.md"

# (question, ground_truth, scenario, match_keywords)
SPEC = [
    ("RTX-4090 的显存容量是多少？", "RTX-4090 配备 24GB GDDR6X 显存", "正向问答", ["24GB"]),
    ("RTX-4090 的 Boost 频率是多少？", "Boost 频率为 2.52GHz", "正向问答", ["2.52GHz"]),
    ("这张显卡建议搭配多大功率的电源？", "建议搭配 750W 以上电源", "正向问答", ["750W"]),
    ("供电接口是什么型号？", "供电接口为 16Pin 12VHPWR", "正向问答", ["12VHPWR"]),
    ("官方保修是多长时间？", "提供三年官方保修，自签收之日起计算", "正向问答", ["三年"]),
    ("运行时驱动崩溃一般怎么处理？", "更换最新版本驱动并清理机箱风道", "正向问答", ["驱动崩溃"]),
    ("显卡运行在什么 PCIe 接口上？", "支持 PCIe 4.0 x16 接口", "正向问答", ["PCIe 4.0"]),

    ("从安装条件看，这张卡上机前要确认哪两项硬件条件？", "需确认电源预留 12VHPWR 接口，且机箱显卡长度不小于 336mm", "多跳推理", ["12VHPWR", "336mm"]),
    ("同时提到架构和帧生成技术的是哪项特性？", "采用 Ada 架构，支持 DLSS 3 帧生成技术", "多跳推理", ["Ada", "DLSS"]),
    ("温度持续高于 85 摄氏度时应排查哪两处？", "检查硅脂与风扇积灰情况", "多跳推理", ["85", "积灰"]),

    ("它的显存位宽是多少？", "显存位宽 384bit", "指代消解", ["384bit"]),
    ("这个型号在 PCIe 3.0 插槽下表现如何？", "可以运行，但带宽略有下降", "指代消解", ["PCIe 3.0"]),
    ("保修期内出现什么情况可以申请换新？", "出现花屏、掉卡等硬件故障可申请换新", "指代消解", ["花屏"]),

    ("RTX-4090 的官方零售价是多少？", "知识库未覆盖该信息，应据实说明无法回答", "边界拒答", []),
    ("这款显卡支持 DLSS 4 吗？", "知识库仅记录 DLSS 3，未提及 DLSS 4，不应臆测", "边界拒答", []),
    ("这款显卡是哪一年上市的？", "知识库未覆盖上市时间，应据实说明无法回答", "边界拒答", []),
]


async def main():
    async with httpx.AsyncClient(timeout=30) as c:
        kb = (await c.post(f"{BASE}/kb", json={"name": "企业产品手册库", "description": "硬件规格与售后文档"})).json()["data"]
        kb_id = kb["kb_id"]

        with open(SAMPLE, "rb") as f:
            up = (await c.post(f"{BASE}/kb/{kb_id}/documents", files={"file": ("sample.md", f, "text/markdown")})).json()["data"]
        doc_id = up["document_id"]
        await asyncio.sleep(3)

        chunks = (await c.get(f"{BASE}/documents/{doc_id}/chunks?level=child&page_size=100")).json()["data"]["list"]

        samples = []
        for question, truth, scenario, keywords in SPEC:
            refs = [c["chunk_id"] for c in chunks if any(k in c["content"] for k in keywords)] if keywords else []
            samples.append({
                "question": question,
                "ground_truth": truth,
                "reference_chunk_ids": refs,
                "scenario": scenario,
            })

        ds = (await c.post(f"{BASE}/eval/datasets", json={"name": "首发评估集", "kb_id": kb_id, "samples": samples})).json()["data"]
        run = (await c.post(f"{BASE}/eval/runs", json={
            "dataset_id": ds["dataset_id"], "kb_id": kb_id,
            "params": {"top_k": 5, "enable_rerank": True},
            "metrics": ["recall@k", "precision@k", "faithfulness", "relevancy"],
        })).json()["data"]
        print("kb_id:", kb_id)
        print("dataset:", ds["dataset_id"], "samples:", ds["sample_count"])
        print("run:", run["run_id"], run["summary"])


asyncio.run(main())
