"""Sun path house: เว็บแอปแสดงเส้นทางดวงอาทิตย์เหนือหลังคาบ้าน.

คำนวณและแสดงผลทั้งหมดในเบราว์เซอร์ (static/index.html)
เซิร์ฟเวอร์นี้ทำหน้าที่ส่งไฟล์และตอบ health check ให้ Render เท่านั้น
"""
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, PlainTextResponse

BASE = Path(__file__).parent
INDEX = BASE / "static" / "index.html"

app = FastAPI(title="Sun path house", docs_url=None, redoc_url=None, openapi_url=None)

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    # ปุ่ม "ใช้ตำแหน่งปัจจุบัน" ต้องใช้ geolocation
    "Permissions-Policy": "geolocation=(self), camera=(), microphone=()",
    # หน้าเป็นไฟล์เดียว มี script/style ฝังในตัว
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
        "img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
}


@app.middleware("http")
async def add_headers(request: Request, call_next):
    response = await call_next(request)
    for key, value in SECURITY_HEADERS.items():
        response.headers.setdefault(key, value)
    return response


@app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
async def index():
    return FileResponse(INDEX, media_type="text/html; charset=utf-8",
                        headers={"Cache-Control": "public, max-age=300"})


@app.api_route("/healthz", methods=["GET", "HEAD"], include_in_schema=False)
async def healthz():
    return PlainTextResponse("ok")
