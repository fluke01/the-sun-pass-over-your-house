# Sun path house

เว็บแอปให้วาดรูปทรงหลังคา ใส่พิกัด (หรือใช้ตำแหน่งปัจจุบัน) แล้วดูเส้นทางดวงอาทิตย์ แดดที่ตกบนหลังคาแต่ละด้าน และสรุปว่าด้านไหนได้แดดมาก/น้อยตลอดปี

การคำนวณ (สูตร NOAA + โมเดลท้องฟ้าโปร่ง) ทำในเบราว์เซอร์ทั้งหมด ไม่มีฐานข้อมูล ไม่มีค่าลับ (secret) ไม่ต้องตั้ง environment variable เพิ่ม
FastAPI ใช้ส่งไฟล์ `static/index.html` และตอบ `/healthz` เท่านั้น

## โครงสร้าง

```
main.py            FastAPI: หน้าแรก + /healthz + security headers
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
- รูปทรงหลังคาและพิกัดที่ผู้ใช้ตั้งไว้เก็บใน `localStorage` ของเบราว์เซอร์แต่ละเครื่อง ไม่ถูกส่งไปเซิร์ฟเวอร์
- เพราะแอปเป็นไฟล์ static ล้วน ถ้าไม่ต้องการให้หลับ สามารถ deploy เป็น Render **Static Site** แทนได้ (Publish Directory = `static`, ไม่มี build command)
- ค่าพลังงานเป็นโมเดลท้องฟ้าโปร่ง ไม่รวมเมฆและเงาบัง เหมาะเปรียบเทียบแต่ละด้านของหลังคา ไม่ใช่ค่าผลิตไฟจริง
