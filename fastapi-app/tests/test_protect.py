from app.services.chunking.protect import protect_terms, restore_terms


def test_protect_keeps_model_number():
    text = "RTX-4090 配备 24GB 显存，搭配 16Pin 12VHPWR 供电"
    protected, mapping = protect_terms(text)
    assert "RTX-4090" not in protected
    restored = restore_terms(protected, mapping)
    assert restored == text


def test_restore_is_idempotent():
    text = "FastAPI 与 SQLAlchemy 集成"
    protected, mapping = protect_terms(text)
    once = restore_terms(protected, mapping)
    twice = restore_terms(once, mapping)
    assert once == twice == text
