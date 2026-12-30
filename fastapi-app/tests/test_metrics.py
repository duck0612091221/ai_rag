import pytest

from app.services.eval import metrics


def test_recall_hit_all():
    assert metrics.recall_at_k(["a", "b"], ["a", "b", "c"]) == 1.0


def test_recall_partial():
    assert metrics.recall_at_k(["a", "b"], ["a"]) == 0.5


def test_precision():
    assert metrics.precision_at_k(["a", "b"], ["a", "c", "d"]) == pytest.approx(1 / 3, abs=1e-3)


def test_faithfulness_partial():
    answer = "RTX-4090 有 24GB 显存"
    truth = "RTX-4090 配备 24GB GDDR6X 显存"
    score = metrics.faithfulness(answer, truth, answer)
    assert 0 < score <= 1


def test_relevancy_empty_answer():
    assert metrics.relevancy("显存规格", "") == 0.0
