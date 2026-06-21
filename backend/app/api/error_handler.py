import traceback
from fastapi import Request
from fastapi.responses import JSONResponse

async def global_exception_handler(request: Request, exc: Exception):
    print(f"[ERROR] {traceback.format_exc()}", flush=True)
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_ERROR", "message": "服务器内部错误", "detail": str(exc), "recoverable": False}},
    )
