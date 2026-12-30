from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class BizError(Exception):
    def __init__(self, code: int, message: str, status: int = 200):
        self.code = code
        self.message = message
        self.status = status


ERROR_CODES = {
    0: "success",
    40001: "参数校验失败",
    40002: "文件格式不支持",
    40003: "文件超出大小限制",
    40101: "未登录或登录已过期",
    40102: "用户名或密码错误",
    40103: "无权限执行该操作",
    40401: "知识库不存在",
    40402: "文档不存在",
    40403: "分块不存在",
    40901: "文档重复（文件哈希已存在）",
    40902: "文档当前状态不允许该操作",
    50001: "文档解析失败",
    50002: "OCR 识别失败",
    50003: "向量化 / 索引写入失败",
    50004: "检索服务暂不可用",
    50005: "大模型调用失败",
    50000: "服务器内部错误",
}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(BizError)
    async def _biz_error(_: Request, exc: BizError):
        return JSONResponse(
            status_code=exc.status,
            content={"code": exc.code, "message": exc.message, "data": None},
        )

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={"code": 50000, "message": str(exc), "data": None},
        )
