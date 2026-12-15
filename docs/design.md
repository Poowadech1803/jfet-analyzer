# Design — JFET Analyzer (Lab 05)

> Design reviewed and approved by me (ผู้จัดทำ): ฉันตรวจแล้วว่า scope เป็น N-channel JFET DC เท่านั้น, หน่วยเป็น mA/kΩ/V ทั้งระบบ, มี validation + warning กรณีนอกช่วงโมเดล, และแผนภาพสอดคล้องกับโค้ดที่จะเขียน (แยก transfer model กับ self-bias solver).

## 1) Problem Statement

นักศึกษาวิศวกรรมไฟฟ้าต้องการเครื่องมือเล็ก ๆ สำหรับคำนวณและตรวจสอบพฤติกรรม DC ของ N-channel JFET (Self-Bias) โดยโปรแกรมนี้ช่วยสร้าง Transfer Characteristic (`ID` vs `VGS`) และคำนวณจุดทำงาน Q-point จากพารามิเตอร์วงจร เพื่อให้เปรียบเทียบกับการคำนวณมือได้อย่างรวดเร็ว พร้อมแสดงคำเตือนเมื่อผลลัพธ์อยู่นอกช่วงที่แบบจำลอง Shockley ใช้ได้

## 2) Scope

- **In scope:** N-channel JFET, DC Transfer Characteristic, DC Self-Bias, CLI, กราฟด้วย matplotlib
- **Out of scope:** MOSFET/BJT, AC small-signal/gain, transient, ngspice/SPICE netlist, เว็บ GUI, multi-stage amplifier

## 3) Functional Requirements (FR)

- **FR-01 (Transfer calculation):** โปรแกรมต้องรับ `IDSS (mA)` และ `VP (V, VP<0)` แล้วคำนวณค่า `ID (mA)` จากสมการ Shockley `ID = IDSS*(1-VGS/VP)^2` สำหรับช่วง `VP <= VGS <= 0`
- **FR-02 (Transfer curve output):** โปรแกรมต้องสร้างชุดข้อมูลจุดกราฟ (`VGS`, `ID`) และแสดงกราฟ `ID (mA)` vs `VGS (V)` พร้อมบันทึกไฟล์รูป
- **FR-03 (Self-bias Q-point):** โปรแกรมต้องรับ `VDD (V), RD (kΩ), RS (kΩ), IDSS (mA), VP (V)` แล้วคำนวณ `IDQ, VGSQ, VS, VD, VDSQ` โดยใช้ `VGS = -ID*RS`
- **FR-04 (Validation/Warning):** โปรแกรมต้องตรวจพารามิเตอร์และช่วงโมเดล แล้วแสดง `ERROR` หรือ `WARNING` เมื่ออินพุต/ผลลัพธ์ไม่ถูกต้องหรือนอกช่วง saturation model (เช่น `VP>=0`, `VGS>0`, `VDS < VGS-VP`)

## 4) Non-Functional Requirements (NFR)

- **NFR-01 (Usability/Units):** ทุกอินพุต/เอาต์พุตต้องระบุหน่วยชัดเจน (mA, V, kΩ) และคำสั่งรันมีตัวอย่างใน README
- **NFR-02 (Correctness/Transparency):** สูตรที่ใช้และเงื่อนไขช่วงโมเดลต้องระบุในเอกสาร/เอาต์พุต และโปรแกรมต้องไม่แสดงผลลัพธ์เป็น Q-point ที่เชื่อถือได้เมื่ออยู่นอกช่วงสมมติฐาน
- **NFR-03 (Maintainability):** โค้ดแยกเป็นโมดูล `jfet_model` (transfer) และ `self_bias` (Q-point) เพื่อทดสอบ/แก้ไขแยกกันได้

## 5) Acceptance Criteria (AC)

| AC | Input / เงื่อนไข | Expected Behavior |
|---|---|---|
| AC-01 | `IDSS=8 mA, VP=-4 V, VGS=0 V` | ได้ `ID = 8 mA` |
| AC-02 | `IDSS=8 mA, VP=-4 V, VGS=-4 V` | ได้ `ID = 0 mA` (cutoff) |
| AC-03 | `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` | ได้ Q-point ที่สอดคล้องกับ `VGS=-ID*RS` และผ่านเงื่อนไข `VDS >= VGS-VP` (Status OK) |
| AC-04 | `VDD=6 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` | โปรแกรมต้องไม่รายงานว่าเป็น Q-point ที่เชื่อถือได้แบบเงียบ ๆ แต่ต้องแสดง `WARNING` เพราะไม่ผ่านเงื่อนไข saturation model |
| AC-05 | `VP=4 V` (ผิด convention) หรือ `VGS=1 V` | โปรแกรมแสดง error ชัดเจนและไม่คำนวณต่อแบบผิดโมเดล |

## 6) Input / Output Contract

### Input

| ชื่อ | ความหมาย | หน่วย | ช่วง/เงื่อนไข |
|---|---|---:|---|
| `IDSS` | Drain current at `VGS=0` | mA | `IDSS > 0` |
| `VP` | Pinch-off / `VGS(off)` (N-channel convention) | V | `VP < 0` |
| `VGS` | Gate-source voltage (transfer mode) | V | `VP <= VGS <= 0` (ถ้า `VGS <= VP` เป็น cutoff; `VGS>0` error) |
| `VDD` | Drain supply voltage | V | `VDD > 0` |
| `RD` | Drain resistor | kΩ | `RD >= 0` |
| `RS` | Source resistor (self-bias) | kΩ | `RS > 0` |

**หน่วยที่ใช้ทั้งระบบ:** mA, kΩ, V เท่านั้น (ไม่ผสม SI โดยไม่แปลง)

### Output

- Transfer mode: ตารางค่า (`VGS`, `ID`) และไฟล์กราฟ `outputs/transfer_curve.png`
- Self-bias mode: `IDQ (mA), VGSQ (V), VS (V), VD (V), VDSQ (V), Status, Message`
- กรณีคำนวณไม่ได้/นอกโมเดล: `ERROR` หรือ `WARNING` พร้อมข้อความอธิบาย

## 7) Architecture / Data Flow

```mermaid
flowchart LR
    A[User Input\nCLI args] --> B[Validate Input\nunits/ranges]
    B -->|valid| C[Transfer Model\nShockley ID-VGS]
    B -->|valid| D[Self-Bias Solver\nBisection + checks]
    B -->|invalid| E[Error Message\nno fake result]
    C --> F[Table + Plot\nID(mA) vs VGS(V)]
    D --> G{Saturation check\nVDS >= VGS-VP?}
    G -->|yes| H[Q-point Result\nIDQ,VGSQ,VDSQ Status OK]
    G -->|no| I[WARNING\nModel not applicable]
    F --> J[Student Verify\nmanual equations/cases]
    H --> J
    I --> J
```

### Module responsibilities

| Module | Responsibility | Input | Output |
|---|---|---|---|
| `src/jfet_model.py` | ตรวจพารามิเตอร์ JFET, คำนวณ Shockley, สร้างจุดกราฟ | `IDSS, VP, VGS/ช่วง` | `ID` หรือ list ของจุด (`vgs_v,id_ma`) |
| `src/self_bias.py` | แก้สมการ self-bias หา physical root และตรวจ saturation | `VDD,RD,RS,IDSS,VP` | `BiasResult` (Q-point + status/message) |
| `main.py` | รับ CLI args, เรียกโมดูล, พิมพ์ผล, สร้างกราฟ | args จากผู้ใช้ | ตาราง/ข้อความ/ไฟล์ PNG |
| `docs/validation.md` | บันทึกการตรวจสอบด้วยมือเทียบผลโปรแกรม | test cases | ตาราง PASS/FAIL + คำนวณอ้างอิง |

## 8) Design Decisions / Notes

- ใช้วิธี **bisection** หารากในช่วง physical range `ID in [0, min(IDSS, -VP/RS)]` เพราะควบคุมช่วงได้ง่ายและหลีกเลี่ยงการเลือกรากผิดจากสมการกำลังสอง
- เลือก **CLI + matplotlib** เพราะเรียบง่าย รันได้เร็ว และตรงกับข้อกำหนด Lab 5
- ถ้าผลไม่ผ่านเงื่อนไข saturation จะรายงาน `WARNING_NOT_SAT` แทน `OK` เพื่อไม่ให้สรุปผิดทางวิศวกรรม
