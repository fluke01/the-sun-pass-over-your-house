"""Sun path house: เว็บแอป + REST API วิเคราะห์แดดทั้งปีของหลังคาแต่ละด้าน.

- หน้าเว็บ (static/index.html) คำนวณในเบราว์เซอร์
- API (/api/v1/...) คำนวณฝั่งเซิร์ฟเวอร์ด้วย solar.py อัลกอริทึมเดียวกัน
เอกสาร API อัตโนมัติ: /docs
"""
import os
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field

import solar

BASE = Path(__file__).parent
INDEX = BASE / "static" / "index.html"

API_KEY = os.environ.get("API_KEY")  # ถ้าตั้งค่า จะบังคับใช้ header X-API-Key
CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()]

app = FastAPI(
    title="Sun path house API",
    version="1.0.0",
    description="ส่งพิกัดและหลังคาแต่ละด้าน (ทิศที่ลาดหัน + ความชัน) "
                "แล้วได้สรุปแดดทั้งปีของแต่ละด้านพร้อมจัดอันดับ",
    redoc_url=None,
)
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["GET", "POST", "OPTIONS"],
                   allow_headers=["*"], allow_credentials=False)

HTML_HEADERS = {
    # ปุ่ม "ใช้ตำแหน่งปัจจุบัน" ต้องใช้ geolocation
    "Permissions-Policy": "geolocation=(self), camera=(), microphone=()",
    # หน้าเป็นไฟล์เดียว มี script/style ฝังในตัว
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
        "img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
    "X-Frame-Options": "DENY",
}


@app.middleware("http")
async def add_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    if request.url.path == "/":  # CSP เข้มเฉพาะหน้าเว็บ (หน้า /docs ต้องโหลด Swagger UI)
        for k, v in HTML_HEADERS.items():
            response.headers.setdefault(k, v)
    return response


def check_key(x_api_key: str | None = Header(default=None)):
    if API_KEY and not (x_api_key and secrets.compare_digest(x_api_key, API_KEY)):
        raise HTTPException(status_code=401, detail="Invalid or missing API key (header X-API-Key)")


class FacetIn(BaseModel):
    name: str | None = Field(default=None, max_length=60, description="ชื่อด้าน (ไม่บังคับ)")
    azimuth: float = Field(ge=0, le=360, description="ทิศที่ลาดหันไป (องศาจากทิศเหนือตามเข็มนาฬิกา: 0=เหนือ 90=ตะวันออก 180=ใต้ 270=ตะวันตก)")
    tilt: float = Field(ge=0, le=90, description="ความชันหลังคา (องศาจากแนวราบ)")
    area_m2: float | None = Field(default=None, gt=0, le=100000, description="พื้นที่ผิวหลังคา ตร.ม. (ไม่บังคับ ใช้คิดสัดส่วนพลังงาน)")


class AnalyzeIn(BaseModel):
    latitude: float = Field(ge=-66, le=66)
    longitude: float = Field(ge=-180, le=180)
    timezone: float | None = Field(default=None, ge=-12, le=14, description="UTC offset ชั่วโมง ไม่ใส่จะประมาณจากลองจิจูด (ผลรายปีแทบไม่เปลี่ยน)")
    facets: list[FacetIn] = Field(min_length=1, max_length=50)

    model_config = {"json_schema_extra": {"example": {
        "latitude": 14.5888243, "longitude": 100.451768, "timezone": 7,
        "facets": [{"name": "SE", "azimuth": 135, "tilt": 20, "area_m2": 15},
                   {"name": "SW", "azimuth": 225, "tilt": 20, "area_m2": 15},
                   {"name": "NW", "azimuth": 315, "tilt": 20, "area_m2": 15}]}}}


api = APIRouter(prefix="/api/v1", tags=["analysis"], dependencies=[Depends(check_key)])


@api.post("/analyze", summary="วิเคราะห์แดดทั้งปีของหลังคาแต่ละด้าน")
def analyze(body: AnalyzeIn):
    tz = body.timezone if body.timezone is not None else round(body.longitude / 15)
    return solar.analyze(body.latitude, body.longitude, tz, [f.model_dump() for f in body.facets])


@api.get("/best-orientation", summary="ทิศและมุมเอียงที่ดีที่สุดของพิกัด")
def best_orientation(latitude: float = Query(ge=-66, le=66), longitude: float = Query(ge=-180, le=180)):
    _, best = solar._context(round(latitude, 3), round(longitude, 3), float(round(longitude / 15)))
    return {"latitude": latitude, "longitude": longitude,
            "best_orientation": {k: round(v, 1) for k, v in best.items()}}


app.include_router(api)


@app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
async def index():
    return FileResponse(INDEX, media_type="text/html; charset=utf-8",
                        headers={"Cache-Control": "public, max-age=300"})


@app.api_route("/healthz", methods=["GET", "HEAD"], include_in_schema=False)
async def healthz():
    return PlainTextResponse("ok")
