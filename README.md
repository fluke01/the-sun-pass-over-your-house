# Sun path house

เว็บแอปและ REST API ให้วาดรูปทรงหลังคา ใส่พิกัด (หรือใช้ตำแหน่งปัจจุบัน) แล้วดูเส้นทางดวงอาทิตย์ แดดที่ตกบนหลังคาแต่ละด้าน และสรุปว่าด้านไหนได้แดดมาก/น้อยตลอดปี

การคำนวณ (สูตร NOAA + โมเดลท้องฟ้าโปร่ง) ทำในเบราว์เซอร์ทั้งหมด ไม่มีฐานข้อมูล ไม่มีค่าลับ (secret) ไม่ต้องตั้ง environment variable เพิ่ม
นอกจากหน้าเว็บแล้ว FastAPI ยังเปิด REST API (`/api/v1/...`) ให้ระบบอื่นเรียกใช้ได้ด้วย (ดูหัวข้อ API ด้านล่าง)

## โครงสร้าง

```
main.py            FastAPI: หน้าแรก + /healthz + REST API + security headers
solar.py           คำนวณแดดทั้งปี (NOAA + โมเดลท้องฟ้าโปร่ง) ใช้โดย API
static/index.html  หน้าเว็บทั้งหมด (HTML + CSS + JS ไฟล์เดียว)
requirements.txt   dependency
render.yaml        Render Blueprint
```

## รันในเครื่อง

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

เปิด http://localhost:8000

## API

เอกสารแบบโต้ตอบ (Swagger UI) อยู่ที่ `/docs`

### `POST /api/v1/analyze`

ส่งพิกัดและหลังคาแต่ละด้าน (จะกี่ด้านก็ได้ 1–50 ด้าน) แล้วได้สรุปแดดทั้งปีของแต่ละด้านพร้อมจัดอันดับ

| ฟิลด์ | ความหมาย |
|---|---|
| `latitude`, `longitude` | พิกัด (ละติจูด -66 ถึง 66) |
| `timezone` | ไม่บังคับ UTC offset ไม่ใส่จะประมาณจากลองจิจูด (ผลรายปีแทบไม่เปลี่ยน) |
| `facets[].azimuth` | ทิศที่ลาดหันไป 0–360° จากทิศเหนือตามเข็มนาฬิกา (0=เหนือ, 90=ตะวันออก, 180=ใต้, 270=ตะวันตก) |
| `facets[].tilt` | ความชันหลังคา 0–90° |
| `facets[].name` | ไม่บังคับ ชื่อด้าน |
| `facets[].area_m2` | ไม่บังคับ พื้นที่ผิวหลังคา ใส่แล้วจะได้พลังงานรวมและสัดส่วนของแต่ละด้านด้วย |

```bash
curl -X POST https://YOUR-APP.onrender.com/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "latitude": 14.658529, "longitude": 100.400018,
    "facets": [
      {"name": "SE", "azimuth": 135, "tilt": 20, "area_m2": 15},
      {"name": "SW", "azimuth": 225, "tilt": 20, "area_m2": 15},
      {"name": "NW", "azimuth": 315, "tilt": 20, "area_m2": 15}
    ]
  }'
```

ตัวอย่างผลลัพธ์ (ย่อ):

```json
{
  "best_orientation": {"azimuth_deg": 180.0, "tilt_deg": 13.0, "annual_kwh_per_m2": 2485.8},
  "facets": [
    {"id": 1, "name": "SE", "azimuth_deg": 135.0, "tilt_deg": 20.0,
     "annual_kwh_per_m2": 2431.9, "percent_of_best": 97.8,
     "rating": "excellent", "rating_th": "เหมาะติดแผงมาก", "rank": 1,
     "area_m2": 15.0, "annual_kwh_total": 36478.5, "share_of_total_pct": 34.4}
  ],
  "ranking": [1, 2, 3],
  "best_facet_id": 1,
  "worst_facet_id": 3,
  "summary": "Best facet: ...",
  "summary_th": "ด้านที่ได้แดดมากที่สุด: ..."
}
```

- `annual_kwh_per_m2` คือพลังงานแสงที่ตกบนผิวหลังคา 1 ตร.ม. ต่อปี (โมเดลท้องฟ้าโปร่ง ไม่รวมเมฆและเงาบัง)
- `percent_of_best` เทียบกับทิศและมุมเอียงที่ดีที่สุดของพิกัดนั้น (`best_orientation`)
- `rating`: `excellent` (≥95%), `good` (85–95%), `poor` (<85%)
- `rank` 1 = ได้แดดมากที่สุด `id` คือลำดับของด้านตามที่ส่งมา (เริ่มที่ 1)
- ค่าเป็นพลังงานแสงที่ตกกระทบ ใช้เปรียบเทียบด้านต่อด้าน ไม่ใช่ไฟฟ้าที่ผลิตได้จริง

### `GET /api/v1/best-orientation?latitude=..&longitude=..`

ได้ทิศและมุมเอียงที่ดีที่สุดของพิกัดนั้น

### ความปลอดภัยและการตั้งค่า (Environment ใน Render)

| ตัวแปร | ผล |
|---|---|
| `API_KEY` | ถ้าตั้งค่า API ทุกตัวจะต้องส่ง header `X-API-Key: <ค่านี้>` (หน้าเว็บ `/` ไม่ต้องใช้) ถ้าไม่ตั้ง API เปิดสาธารณะ |
| `CORS_ORIGINS` | โดเมนที่เรียกจากเบราว์เซอร์ได้ คั่นด้วย comma เช่น `https://example.com` ค่าเริ่มต้น `*` |

ถ้าเปิดให้คนทั่วไปใช้ ควรตั้ง `API_KEY` และจำกัด `CORS_ORIGINS` ไว้ เพราะ API คำนวณหนักกว่าการส่งไฟล์ (ราว 0.1 วินาทีต่อคำขอ) และยังไม่มี rate limit ในตัว ถ้าต้องการให้ผมเพิ่ม rate limit ต่อ IP หรือ API key บอกได้

## Deploy บน Render (Web Service)

**วิธี A: Blueprint (ง่ายสุด)**
1. อัปโหลดโฟลเดอร์นี้ขึ้น GitHub/GitLab (ไฟล์ `render.yaml` ต้องอยู่ที่ root ของ repo)
2. Render Dashboard → New → Blueprint → เลือก repo → Apply
3. รอ build เสร็จ จะได้ URL `https://sun-path-house.onrender.com` (หรือชื่อที่ Render ปรับให้ถ้าซ้ำ)

**วิธี B: สร้างเอง**
New → Web Service → เลือก repo แล้วตั้งค่า

| ช่อง | ค่า |
|---|---|
| Language / Runtime | Python 3 |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/healthz` |
| Instance Type | Free (หรือรุ่นที่ต้องการ) |
| Environment | `PYTHON_VERSION` = `3.12.8` |

## ข้อควรรู้

- ต้องฟังที่ `0.0.0.0` และใช้พอร์ตจากตัวแปร `$PORT` (ตั้งไว้แล้วในคำสั่ง start)
- Free instance จะหลับเมื่อไม่มีคนเข้า 15 นาที และใช้เวลาปลุกตอนเข้าครั้งแรก ถ้าต้องการให้เปิดตลอดให้เลือก instance แบบเสียเงิน
- ปุ่ม "ใช้ตำแหน่งปัจจุบัน" ต้องใช้ HTTPS ซึ่ง Render ให้ให้อัตโนมัติบนโดเมน `onrender.com` และผู้ใช้ต้องกดอนุญาตตำแหน่งในเบราว์เซอร์
- รูปทรงหลังคาและพิกัดที่ผู้ใช้ตั้งไว้ในหน้าเว็บเก็บใน `localStorage` ของเบราว์เซอร์แต่ละเครื่อง ไม่ถูกส่งไปเซิร์ฟเวอร์ (ส่วน API รับเฉพาะข้อมูลที่ผู้เรียกส่งมาและไม่เก็บอะไรไว้)
- ถ้าใช้เฉพาะหน้าเว็บ (ไม่ใช้ API) สามารถ deploy เป็น Render **Static Site** ได้ (Publish Directory = `static`) แต่ถ้าต้องการ API ต้องใช้ Web Service ตามนี้
- ค่าพลังงานเป็นโมเดลท้องฟ้าโปร่ง ไม่รวมเมฆและเงาบัง เหมาะเปรียบเทียบแต่ละด้านของหลังคา ไม่ใช่ค่าผลิตไฟจริง
