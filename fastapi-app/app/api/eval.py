import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import new_id
from app.common.response import ok, page
from app.core.errors import BizError
from app.db.session import get_db
from app.models.eval import EvalDataset, EvalRun, EvalSample
from app.schemas.eval import DatasetCreate, RunCreate
from app.services.eval.engine import run_evaluation

router = APIRouter(prefix="/eval", tags=["质量卫士"])


@router.post("/datasets")
async def create_dataset(body: DatasetCreate, db: AsyncSession = Depends(get_db)):
    ds = EvalDataset(
        dataset_id=new_id("ds"),
        name=body.name,
        kb_id=body.kb_id,
        sample_count=len(body.samples),
    )
    db.add(ds)
    for s in body.samples:
        db.add(EvalSample(
            sample_id=new_id("samp"),
            dataset_id=ds.dataset_id,
            question=s.question,
            ground_truth=s.ground_truth,
            reference_chunk_ids=s.reference_chunk_ids,
            scenario=s.scenario,
        ))
    await db.commit()
    return ok({"dataset_id": ds.dataset_id, "sample_count": len(body.samples)})


@router.get("/datasets")
async def list_datasets(db: AsyncSession = Depends(get_db)):
    items = (await db.execute(select(EvalDataset).order_by(EvalDataset.created_at.desc()))).scalars().all()
    return ok([
        {
            "dataset_id": d.dataset_id,
            "name": d.name,
            "kb_id": d.kb_id,
            "sample_count": d.sample_count,
            "created_at": d.created_at.isoformat(),
        }
        for d in items
    ])


@router.get("/datasets/{dataset_id}/samples")
async def list_samples(
    dataset_id: str,
    page_no: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    scenario: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(EvalSample).where(EvalSample.dataset_id == dataset_id)
    if scenario:
        stmt = stmt.where(EvalSample.scenario == scenario)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar()
    stmt = stmt.offset((page_no - 1) * page_size).limit(page_size)
    items = (await db.execute(stmt)).scalars().all()
    return ok(page([
        {
            "sample_id": s.sample_id,
            "question": s.question,
            "ground_truth": s.ground_truth,
            "reference_chunk_ids": s.reference_chunk_ids,
            "scenario": s.scenario,
        }
        for s in items
    ], total, page_no, page_size))


@router.post("/runs")
async def create_run(body: RunCreate, db: AsyncSession = Depends(get_db)):
    ds = (await db.execute(select(EvalDataset).where(EvalDataset.dataset_id == body.dataset_id))).scalar_one_or_none()
    if ds is None:
        raise BizError(40401, "评估数据集不存在")

    result = await run_evaluation(db, body.dataset_id, body.kb_id, body.params)
    run = EvalRun(
        run_id=new_id("run"),
        dataset_id=body.dataset_id,
        kb_id=body.kb_id,
        params=body.params,
        status="completed",
        summary=result["summary"],
        scenario_breakdown=result["scenario_breakdown"],
        detail=result["rows"],
    )
    db.add(run)
    await db.commit()
    return ok({"run_id": run.run_id, "status": "completed", "summary": run.summary})


@router.get("/runs")
async def list_runs(dataset_id: str | None = None, db: AsyncSession = Depends(get_db)):
    stmt = select(EvalRun).order_by(EvalRun.created_at.desc())
    if dataset_id:
        stmt = stmt.where(EvalRun.dataset_id == dataset_id)
    items = (await db.execute(stmt)).scalars().all()
    return ok([
        {
            "run_id": r.run_id,
            "dataset_id": r.dataset_id,
            "kb_id": r.kb_id,
            "params": r.params,
            "summary": r.summary,
            "scenario_breakdown": r.scenario_breakdown,
            "created_at": r.created_at.isoformat(),
        }
        for r in items
    ])


@router.get("/runs/{run_id}/samples/{sample_id}")
async def get_run_sample(run_id: str, sample_id: str, db: AsyncSession = Depends(get_db)):
    run = (await db.execute(select(EvalRun).where(EvalRun.run_id == run_id))).scalar_one_or_none()
    if run is None:
        raise BizError(40403, "评估任务不存在")
    sample = (await db.execute(select(EvalSample).where(EvalSample.sample_id == sample_id))).scalar_one_or_none()
    if sample is None:
        raise BizError(40403, "评估样本不存在")
    row = next((r for r in run.detail if r.get("sample_id") == sample_id), {})
    return ok({
        "sample_id": sample.sample_id,
        "question": sample.question,
        "ground_truth": sample.ground_truth,
        "reference_chunk_ids": sample.reference_chunk_ids,
        "scenario": sample.scenario,
        "scores": {
            "recall@k": row.get("recall@k"),
            "precision@k": row.get("precision@k"),
            "faithfulness": row.get("faithfulness"),
            "relevancy": row.get("relevancy"),
        },
    })


@router.get("/runs/{run_id}")
async def get_run(run_id: str, db: AsyncSession = Depends(get_db)):
    run = (await db.execute(select(EvalRun).where(EvalRun.run_id == run_id))).scalar_one_or_none()
    if run is None:
        raise BizError(40403, "评估任务不存在")
    return ok({
        "run_id": run.run_id,
        "dataset_id": run.dataset_id,
        "params": run.params,
        "status": run.status,
        "summary": run.summary,
        "scenario_breakdown": run.scenario_breakdown,
    })


@router.get("/runs:compare")
async def compare_runs(run_ids: str = Query(""), db: AsyncSession = Depends(get_db)):
    ids = [x.strip() for x in run_ids.split(",") if x.strip()]
    if not ids:
        raise BizError(40001, "缺少 run_ids")
    runs = (await db.execute(select(EvalRun).where(EvalRun.run_id.in_(ids)))).scalars().all()
    return ok({
        "runs": [
            {
                "run_id": r.run_id,
                "params": r.params,
                "summary": r.summary,
            }
            for r in runs
        ],
        "metric_names": ["recall@k", "precision@k", "faithfulness", "relevancy"],
    })
