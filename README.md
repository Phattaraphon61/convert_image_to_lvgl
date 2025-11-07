# LVGL Image Converter Web App

เว็บแอปพลิเคชันสำหรับแปลงรูปภาพ (PNG, JPG, BMP, GIF) เป็นรูปแบบ LVGL Binary (RGB565) ที่สามารถใช้งานได้กับ ESP32 และอุปกรณ์ embedded อื่นๆ

## ฟีเจอร์

- 🖼️ อัปโหลดรูปภาพจากคอมพิวเตอร์หรือลากเพื่อวาง
- 📐 ปรับขนาดรูปภาพโดยอัตโนมัติเป็น 320x480 พิกเซล
- 🎨 แปลงเป็นรูปแบบ RGB565 (16-bit)
- 💾 ดาวน์โหลดไฟล์ .bin พร้อมใช้งาน
- ⚡ แปลงอย่างรวดเร็วในเบราว์เซอร์

## ความต้องการ

- Python 3.7+
- Flask
- Pillow (PIL)

## การติดตั้ง

1. ติดตั้ง Python dependencies:
```bash
pip install -r requirements.txt
```

## วิธีใช้งาน

1. เรียกใช้ Flask server:
```bash
python app.py
```

2. เปิดเบราว์เซอร์และไปที่:
```
http://localhost:5000
```

3. ทำตามขั้นตอน:
   - คลิกหรือลากรูปภาพไปที่กล่องอัปโหลด
   - ตรวจสอบตัวอย่างภาพ
   - คลิกปุ่ม "แปลง & ดาวน์โหลด"
   - ไฟล์ `image.bin` จะถูกดาวน์โหลดลงเครื่องของคุณ

## โครงสร้างไฟล์

```
.
├── app.py                 # Flask application
├── requirements.txt       # Python dependencies
├── templates/
│   └── index.html        # Web interface
└── uploads/              # Temporary upload folder (auto-created)
```

## รูปแบบไฟล์ LVGL

ไฟล์ output จะมีรูปแบบดังนี้:
- Header (16 bytes):
  - Color format (4 bytes): 4 = LV_IMG_CF_TRUE_COLOR (RGB565)
  - Width (4 bytes): 320
  - Height (4 bytes): 480
  - Reserved (4 bytes): 0
- Pixel data (RGB565, 2 bytes per pixel)
  - Total size: 320 × 480 × 2 = 307,200 bytes

## API Endpoint

### POST /api/convert
แปลงรูปภาพที่อัปโหลด

**Request:**
- Form data: `file` (image file)

**Response:**
- Success: Binary file (image.bin)
- Error: JSON with error message

## หมายเหตุ

- ไฟล์ที่อัปโหลดจะถูกลบทันทีหลังจากแปลงเสร็จ
- รองรับไฟล์ขนาดสูงสุด 50MB
- ไม่จำเป็นต้องใช้ `sips` เนื่องจากใช้ Pillow แทน

## Troubleshooting

### ImportError: No module named 'PIL'
```bash
pip install Pillow
```

### Address already in use
```bash
# เปลี่ยนพอร์ตใน app.py หรือใช้พอร์ตอื่น:
python app.py --port 5001
```

## ลิขสิทธิ์

MIT License
