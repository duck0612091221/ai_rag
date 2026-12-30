from pydantic import BaseModel, model_validator


class SampleIn(BaseModel):
    question: str
    ground_truth: str
    reference_chunk_ids: list[str] = []
    scenario: str = "正向问答"


class DatasetCreate(BaseModel):
    dataset_name: str | None = None
    name: str | None = None
    kb_id: str
    samples: list[SampleIn]

    @model_validator(mode="after")
    def _resolve_name(self):
        if not self.dataset_name:
            self.dataset_name = self.name
        return self


class RunCreate(BaseModel):
    dataset_id: str
    kb_id: str
    params: dict = {}
    metrics: list[str] = ["recall@k", "precision@k", "faithfulness", "relevancy"]
