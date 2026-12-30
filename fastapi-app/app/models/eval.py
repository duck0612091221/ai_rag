from sqlalchemy import ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class EvalDataset(Base, TimestampMixin):
    __tablename__ = "eval_dataset"

    dataset_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    kb_id: Mapped[str] = mapped_column(String(32), index=True)
    sample_count: Mapped[int] = mapped_column(Integer, default=0)

    samples: Mapped[list["EvalSample"]] = relationship(back_populates="dataset", cascade="all, delete-orphan")
    runs: Mapped[list["EvalRun"]] = relationship(back_populates="dataset", cascade="all, delete-orphan")


class EvalSample(Base, TimestampMixin):
    __tablename__ = "eval_sample"

    sample_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    dataset_id: Mapped[str] = mapped_column(String(32), ForeignKey("eval_dataset.dataset_id"), index=True)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    ground_truth: Mapped[str] = mapped_column(Text, nullable=False)
    reference_chunk_ids: Mapped[dict] = mapped_column(JSON, default=list)
    scenario: Mapped[str] = mapped_column(String(16), default="正向问答")

    dataset: Mapped["EvalDataset"] = relationship(back_populates="samples")


class EvalRun(Base, TimestampMixin):
    __tablename__ = "eval_run"

    run_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    dataset_id: Mapped[str] = mapped_column(String(32), ForeignKey("eval_dataset.dataset_id"), index=True)
    kb_id: Mapped[str] = mapped_column(String(32), index=True)
    params: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(16), default="completed")
    summary: Mapped[dict] = mapped_column(JSON, default=dict)
    scenario_breakdown: Mapped[list] = mapped_column(JSON, default=list)
    detail: Mapped[list] = mapped_column(JSON, default=list)

    dataset: Mapped["EvalDataset"] = relationship(back_populates="runs")
