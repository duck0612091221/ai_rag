from pydantic import BaseModel


class SampleIn(BaseModel):
    question: str
    ground_truth: str
    reference_chunk_ids: list[str] = []
    scenario: str = "正向问答"


class DatasetCreate(BaseModel):
    name: str
    kb_id: str
    samples: list[SampleIn]


class RunCreate(BaseModel):
    dataset_id: str
    kb_id: str
    params: dict = {}
    metrics: list[str] = ["recall@k", "precision@k", "faithfulness", "relevancy"]
