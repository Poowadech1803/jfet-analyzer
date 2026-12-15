# JFET Analyzer (Lab 05)

โปรเจกต์ Python สำหรับวิเคราะห์ **N-channel JFET (DC)** แบบรายบุคคล (Lab 05) ครอบคลุม:
- Transfer Characteristic (`ID` vs `VGS`) ด้วยสมการ Shockley
- Self-Bias Q-point (`IDQ, VGSQ, VDSQ`) พร้อมตรวจเงื่อนไขช่วงโมเดล

> ขอบเขต: N-channel JFET, DC only, หน่วย `mA, kΩ, V` (สอดคล้องกันทั้งระบบ)

## โครงสร้างโปรเจกต์

```text
jfet-analyzer/
├── README.md
├── requirements.txt
├── main.py
├── src/
│   ├── __init__.py
│   ├── jfet_model.py      # Transfer model (Shockley) + validation
│   └── self_bias.py       # Self-bias solver (bisection) + region check
├── docs/
│   ├── ideas.md           # Before AI + AI Review
│   ├── design.md          # Requirements, I/O contract, architecture
│   └── validation.md      # Manual-vs-program verification cases
└── outputs/
    └── transfer_curve.png # กราฟที่สร้างจากโปรแกรม
```

## Requirements

- Python 3.10+ (ทดสอบด้วย Python 3.12)
- `matplotlib` (สำหรับพล็อตกราฟ)

ติดตั้ง dependency:

```bash
python -m pip install -r requirements.txt
```

## วิธีรัน

### 0) ไฟล์ `.exe` (รันบน Windows)

ดับเบิลคลิก `JFETAnalyzer.exe` ได้เลย — โปรแกรมจะเปิดกราฟ Transfer พร้อมจุด Q-point ค่าเริ่มต้นโดยอัตโนมัติโดยไม่ต้องพิมพ์คำสั่ง

หรือรันผ่าน PowerShell พร้อมคำสั่งได้เหมือน `python` (ดูด้านล่าง)

### 1) Transfer Curve (สร้างตาราง + กราฟ)

```bash
python main.py transfer --idss 8 --vp -4
```

ถ้าต้องการให้มาร์กจุด Q-point บนกราฟด้วย ให้ใส่พารามิเตอร์ bias เพิ่ม:

```bash
python main.py transfer --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1
```

ผลลัพธ์:
- แสดงตาราง `VGS (V)` และ `ID (mA)`
- บันทึกกราฟที่ `outputs/transfer_curve.png` (และเปิดกราฟขึ้นหน้าจออัตโนมัติ)

### 2) Self-Bias Q-point

```bash
python main.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
```

### 3) รัน Demo (เคสที่ใช้ตรวจสอบ)

```bash
python main.py demo
```

## ตัวอย่าง Input / Output

### ตัวอย่าง Transfer (`IDSS=8 mA, VP=-4 V`)

Input:
```bash
python main.py transfer --idss 8 --vp -4
```

Output (ย่อ):
```text
=== JFET Transfer Characteristic (N-channel, Shockley) ===
Input: IDSS = 8.0 mA, VP = -4.0 V
Model: ID = IDSS * (1 - VGS/VP)^2 for VP <= VGS <= 0; ID=0 for VGS <= VP

   VGS (V)      ID (mA)
------------------------
     -4.00       0.0000
     -3.50       0.1250
     -2.00       2.0000
      0.00       8.0000

Plot saved to: .../outputs/transfer_curve.png
```

### ตัวอย่าง Self-Bias ปกติ (J4)

Input:
```bash
python main.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
```

Output:
```text
IDQ  = 2.000000 mA
VGSQ = -2.000000 V
VS   = 2.000000 V
VD   = 11.000000 V
VDSQ = 9.000000 V
Check (VGS - VP) = 2.000000 V
Status: OK
Message: Q-point is within the Shockley self-bias model assumptions.
```

### ตัวอย่างกรณี Warning (J5, VDD ต่ำ)

Input:
```bash
python main.py bias --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4
```

Output:
```text
IDQ  = 2.000000 mA
VGSQ = -2.000000 V
VDSQ = 0.000000 V
Status: WARNING_NOT_SAT
Message: WARNING: VDSQ is below the saturation-model requirement (VDSQ=0 V < VGSQ-VP=2 V). ...
```

## สมการที่ใช้ (สรุป)

- Shockley: `ID = IDSS * (1 - VGS/VP)^2`, ช่วง `VP <= VGS <= 0`
- Self-bias: `VGS = -ID*RS`, `VDS = VDD - ID*(RD+RS)`
- เงื่อนไข saturation (N-channel): `VDS >= VGS - VP`

ถ้าไม่ผ่านเงื่อนไขโมเดล โปรแกรมจะแสดง `WARNING`/`ERROR` แทนการรายงานผลผิดว่าเป็น Q-point ที่เชื่อถือได้

## หมายเหตุการส่งงาน

- Repo นี้เป็นโปรเจกต์ใหม่แยกจาก BJT Simulator เดิม
- ส่ง GitHub URL + Commit SHA ใน Moodle ตามที่อาจารย์กำหนด
