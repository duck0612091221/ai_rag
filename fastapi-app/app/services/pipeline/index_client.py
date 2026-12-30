import httpx

from app.core.config import settings


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=5, trust_env=False)


async def submit_chunks(kb_id: str, document_id: str, chunks: list[dict]) -> dict:
    async with _client() as client:
        resp = await client.post(
            f"{settings.retrieval_service_url}/api/v1/index/chunks:upsert",
            json={"kb_id": kb_id, "document_id": document_id, "chunks": chunks},
        )
        resp.raise_for_status()
        return resp.json().get("data", {})


async def delete_document_index(document_id: str) -> dict:
    async with _client() as client:
        resp = await client.delete(
            f"{settings.retrieval_service_url}/api/v1/index/documents/{document_id}"
        )
        resp.raise_for_status()
        return resp.json().get("data", {})


async def get_index_status(document_id: str) -> dict:
    async with _client() as client:
        resp = await client.get(
            f"{settings.retrieval_service_url}/api/v1/index/documents/{document_id}/status"
        )
        resp.raise_for_status()
        return resp.json().get("data", {})
