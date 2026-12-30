import asyncio
import httpx

BASE = "http://127.0.0.1:8000/api/v1"


async def main():
    async with httpx.AsyncClient(timeout=30) as c:
        kbs = (await c.get(f"{BASE}/kb")).json()["data"]["list"]
        kb_id = kbs[0]["kb_id"]
        docs = (await c.get(f"{BASE}/kb/{kb_id}/documents")).json()["data"]["list"]
        doc_id = docs[0]["document_id"]
        chunks = (await c.get(f"{BASE}/documents/{doc_id}/chunks?level=child")).json()["data"]["list"]
        refs = [x["chunk_id"] for x in chunks]

        samples = [
            {
                "question": "RTX-4090 的显存规格是什么",
                "ground_truth": "RTX-4090 配备 24GB GDDR6X 显存，Boost 频率 2.52GHz",
                "reference_chunk_ids": [refs[0]],
                "scenario": "正向问答",
            },
            {
                "question": "RTX-4090 需要多大的电源",
                "ground_truth": "建议搭配 750W 以上电源，供电接口为 16Pin 12VHPWR",
                "reference_chunk_ids": [refs[1]],
                "scenario": "正向问答",
            },
            {
                "question": "RTX-4090 的接口兼容性如何",
                "ground_truth": "支持 PCIe 4.0 x16 接口，兼容 FastAPI 后端服务器部署环境",
                "reference_chunk_ids": [refs[2]],
                "scenario": "多跳推理",
            },
        ]

        ds = (await c.post(f"{BASE}/eval/datasets", json={
            "name": "首发评估集", "kb_id": kb_id, "samples": samples
        })).json()["data"]
        print("dataset:", ds)

        run = (await c.post(f"{BASE}/eval/runs", json={
            "dataset_id": ds["dataset_id"],
            "kb_id": kb_id,
            "params": {"top_k": 5, "enable_rerank": True},
            "metrics": ["recall@k", "precision@k", "faithfulness", "relevancy"],
        })).json()["data"]
        print("run:", run)

        runs = (await c.get(f"{BASE}/eval/runs")).json()["data"]
        print("runs count:", len(runs))

        cmp = (await c.get(f"{BASE}/eval/runs:compare", params={"run_ids": run["run_id"]})).json()["data"]
        print("compare metric_names:", cmp["metric_names"])


asyncio.run(main())
