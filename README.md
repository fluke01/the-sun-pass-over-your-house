# Sun path house

เว็บแอปและ REST API ให้วาดรูปทรงหลังคา ใส่พิกัด (หรือใช้ตำแหน่งปัจจุบัน) แล้วดูเส้นทางดวงอาทิตย์ แดดที่ตกบนหลังคาแต่ละด้าน และสรุปว่าด้านไหนได้แดดมาก/น้อยตลอดปี

- เว็บ: https://the-sun-pass-over-your-house.onrender.com
- API: https://the-sun-pass-over-your-house.onrender.com/api/v1/analyze
- เอกสาร API แบบทดลองยิงได้: https://the-sun-pass-over-your-house.onrender.com/docs

หน้าเว็บคำนวณ (สูตร NOAA + โมเดลท้องฟ้าโปร่ง) ในเบราว์เซอร์ทั้งหมด ส่วน REST API (`/api/v1/...`) คำนวณฝั่งเซิร์ฟเวอร์ด้วยอัลกอริทึมเดียวกัน ไม่มีฐานข้อมูล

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

### ตัวอย่างการเรียกใช้

ทุกตัวอย่างส่งข้อมูลชุดเดียวกัน (บ้านที่มีหลังคา 3 ด้าน) ถ้า API เปิดใช้ `API_KEY` ให้เพิ่ม header `X-API-Key` ตามที่มีคอมเมนต์ไว้ในแต่ละตัวอย่าง

**curl**

```bash
curl -X POST https://the-sun-pass-over-your-house.onrender.com/api/v1/analyze \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_KEY" \
  -d '{
    "latitude": 14.5888243, "longitude": 100.451768,
    "facets": [
      {"name": "SE", "azimuth": 135, "tilt": 20, "area_m2": 15},
      {"name": "SW", "azimuth": 225, "tilt": 20, "area_m2": 15},
      {"name": "NW", "azimuth": 315, "tilt": 20, "area_m2": 15}
    ]
  }'
```

(ไม่ใช้ API key ให้ตัดบรรทัด `-H "X-API-Key: ..."` ออก)

**Python** (`pip install requests`)

```python
import requests

URL = "https://the-sun-pass-over-your-house.onrender.com/api/v1/analyze"

payload = {
    "latitude": 14.5888243,
    "longitude": 100.451768,
    "facets": [
        {"name": "SE", "azimuth": 135, "tilt": 20, "area_m2": 15},
        {"name": "SW", "azimuth": 225, "tilt": 20, "area_m2": 15},
        {"name": "NW", "azimuth": 315, "tilt": 20, "area_m2": 15},
    ],
}

resp = requests.post(
    URL,
    json=payload,
    # headers={"X-API-Key": "YOUR_KEY"},  # ถ้า API เปิดใช้ API key
    timeout=60,  # ครั้งแรกหลังเซิร์ฟเวอร์หลับอาจช้า
)
resp.raise_for_status()
data = resp.json()

print(data["summary_th"])
for f in sorted(data["facets"], key=lambda f: f["rank"]):
    print(f'#{f["rank"]} {f["name"]}: {f["percent_of_best"]}% ({f["rating_th"]})')
```

**JavaScript** (เบราว์เซอร์ หรือ Node.js 18+)

```javascript
const URL = "https://the-sun-pass-over-your-house.onrender.com/api/v1/analyze";

const res = await fetch(URL, {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    // "X-API-Key": "YOUR_KEY", // ถ้า API เปิดใช้ API key
  },
  body: JSON.stringify({
    latitude: 14.5888243,
    longitude: 100.451768,
    facets: [
      { name: "SE", azimuth: 135, tilt: 20, area_m2: 15 },
      { name: "SW", azimuth: 225, tilt: 20, area_m2: 15 },
      { name: "NW", azimuth: 315, tilt: 20, area_m2: 15 },
    ],
  }),
});
if (!res.ok) throw new Error(`HTTP ${res.status}: ${await res.text()}`);
const data = await res.json();

console.log(data.summary_th);
data.facets
  .sort((a, b) => a.rank - b.rank)
  .forEach((f) => console.log(`#${f.rank} ${f.name}: ${f.percent_of_best}% (${f.rating_th})`));
```

เรียกจากเบราว์เซอร์ของเว็บอื่นได้เมื่อโดเมนนั้นอยู่ใน `CORS_ORIGINS` (ดูหัวข้อด้านล่าง)

**PHP**

```php
<?php
$url = "https://the-sun-pass-over-your-house.onrender.com/api/v1/analyze";

$payload = [
    "latitude" => 14.5888243,
    "longitude" => 100.451768,
    "facets" => [
        ["name" => "SE", "azimuth" => 135, "tilt" => 20, "area_m2" => 15],
        ["name" => "SW", "azimuth" => 225, "tilt" => 20, "area_m2" => 15],
        ["name" => "NW", "azimuth" => 315, "tilt" => 20, "area_m2" => 15],
    ],
];

$ch = curl_init($url);
curl_setopt_array($ch, [
    CURLOPT_POST => true,
    CURLOPT_RETURNTRANSFER => true,
    CURLOPT_TIMEOUT => 60,
    CURLOPT_HTTPHEADER => [
        "Content-Type: application/json",
        // "X-API-Key: YOUR_KEY", // ถ้า API เปิดใช้ API key
    ],
    CURLOPT_POSTFIELDS => json_encode($payload),
]);
$body = curl_exec($ch);
if ($body === false || curl_getinfo($ch, CURLINFO_HTTP_CODE) >= 400) {
    die("Request failed: " . ($body ?: curl_error($ch)));
}
curl_close($ch);

$data = json_decode($body, true);
echo $data["summary_th"] . PHP_EOL;
foreach ($data["facets"] as $f) {
    echo "#{$f['rank']} {$f['name']}: {$f['percent_of_best']}% ({$f['rating_th']})" . PHP_EOL;
}
```

**C#** (.NET 6+)

```csharp
using System.Net.Http.Json;
using System.Text.Json;

var client = new HttpClient { Timeout = TimeSpan.FromSeconds(60) };
// client.DefaultRequestHeaders.Add("X-API-Key", "YOUR_KEY"); // ถ้า API เปิดใช้ API key

var payload = new
{
    latitude = 14.5888243,
    longitude = 100.451768,
    facets = new[]
    {
        new { name = "SE", azimuth = 135, tilt = 20, area_m2 = 15 },
        new { name = "SW", azimuth = 225, tilt = 20, area_m2 = 15 },
        new { name = "NW", azimuth = 315, tilt = 20, area_m2 = 15 },
    },
};

var res = await client.PostAsJsonAsync(
    "https://the-sun-pass-over-your-house.onrender.com/api/v1/analyze", payload);
res.EnsureSuccessStatusCode();

using var doc = JsonDocument.Parse(await res.Content.ReadAsStringAsync());
Console.WriteLine(doc.RootElement.GetProperty("summary_th").GetString());
foreach (var f in doc.RootElement.GetProperty("facets").EnumerateArray())
{
    Console.WriteLine($"#{f.GetProperty("rank")} {f.GetProperty("name")}: " +
                      $"{f.GetProperty("percent_of_best")}% ({f.GetProperty("rating_th")})");
}
```

### ตัวอย่างผลลัพธ์ (ย่อ)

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

### ข้อผิดพลาดที่พบบ่อย

| HTTP | สาเหตุ |
|---|---|
| 401 | API เปิดใช้ API key แต่ไม่ได้ส่ง `X-API-Key` หรือส่งผิด |
| 422 | ข้อมูลที่ส่งไม่ถูกต้อง เช่น ละติจูดเกิน ±66, `azimuth` นอก 0–360, `tilt` นอก 0–90 หรือไม่มี `facets` รายละเอียดอยู่ใน `detail` |

### `GET /api/v1/best-orientation?latitude=..&longitude=..`

ได้ทิศและมุมเอียงที่ดีที่สุดของพิกัดนั้น

```bash
curl "https://the-sun-pass-over-your-house.onrender.com/api/v1/best-orientation?latitude=14.5888243&longitude=100.451768"
```

### การตั้งค่า (Environment variables)

| ตัวแปร | ผล |
|---|---|
| `API_KEY` | ถ้าตั้งค่า API ทุกตัวจะต้องส่ง header `X-API-Key: <ค่านี้>` (หน้าเว็บ `/` ไม่ต้องใช้) ถ้าไม่ตั้ง API เปิดสาธารณะ |
| `CORS_ORIGINS` | โดเมนที่เรียกจากเบราว์เซอร์ได้ คั่นด้วย comma เช่น `https://example.com` ค่าเริ่มต้น `*` |

ถ้าเปิดให้คนทั่วไปใช้ ควรตั้ง `API_KEY` และจำกัด `CORS_ORIGINS` ไว้ เพราะ API คำนวณหนักกว่าการส่งไฟล์ (ราว 0.1 วินาทีต่อคำขอ) และยังไม่มี rate limit ในตัว

## ข้อควรรู้

- บริการอาจหลับเมื่อไม่มีคนเรียกใช้ ครั้งแรกหลังหลับจะตอบช้ากว่าปกติ ควรตั้ง timeout ฝั่งผู้เรียกให้เผื่อไว้
- ปุ่ม "ใช้ตำแหน่งปัจจุบัน" ในหน้าเว็บต้องใช้ HTTPS และผู้ใช้ต้องกดอนุญาตตำแหน่งในเบราว์เซอร์
- รูปทรงหลังคาและพิกัดที่ผู้ใช้ตั้งไว้ในหน้าเว็บเก็บใน `localStorage` ของเบราว์เซอร์แต่ละเครื่อง ไม่ถูกส่งไปเซิร์ฟเวอร์ (ส่วน API รับเฉพาะข้อมูลที่ผู้เรียกส่งมาและไม่เก็บอะไรไว้)
- ค่าพลังงานเป็นโมเดลท้องฟ้าโปร่ง ไม่รวมเมฆและเงาบัง เหมาะเปรียบเทียบแต่ละด้านของหลังคา ไม่ใช่ค่าผลิตไฟจริง
