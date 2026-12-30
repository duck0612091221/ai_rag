import asyncio
import httpx

BASE = "http://127.0.0.1:8000/api/v1"


async def main():
    async with httpx.AsyncClient(timeout=30) as c:
        ds = (await c.get(f"{BASE}/eval/datasets")).json()["data"]["list"][0]
        kb_id = ds["kb_id"]
        for params in [
            {"top_k": 3, "enable_rerank": False},
            {"top_k": 8, "enable_rerank": True},
        ]:
            run = (await c.post(f"{BASE}/eval/runs", json={
                "dataset_id": ds["dataset_id"], "kb_id": kb_id,
                "params": params,
                "metrics": ["recall@k", "precision@k", "faithfulness", "relevancy"],
            })).json()["data"]
            print(params, "->", run["run_id"], run["summary"])


asyncio.run(main())
