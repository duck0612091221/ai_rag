from typing import Any


def ok(data: Any = None, message: str = "success") -> dict:
    return {"code": 0, "message": message, "data": data}


def page(data: list, total: int, page: int, page_size: int) -> dict:
    return {
        "list": data,
        "total": total,
        "page": page,
        "page_size": page_size,
    }
