# Validation — JFET Analyzer

การตรวจสอบนี้เทียบผลจากโปรแกรมกับการคำนวณด้วยสมการ (manual reference) โดยใช้หน่วย **mA, kΩ, V** ตลอด

## คำสั่งที่ใช้รัน

```bash
python main.py demo
python main.py transfer --idss 8 --vp -4
python main.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
python main.py bias --vdd 6  --rd 2 --rs 1 --idss 8 --vp -4
```

## ตารางผลตรวจสอบ (Input → Expected → Observed → PASS/FAIL)

| Case | Input / เงื่อนไข | Expected (จากสมการ) | Observed (จากโปรแกรม) | PASS/FAIL |
|---|---|---|---|---|
| J1 | `IDSS=8 mA, VP=-4 V, VGS=0 V` | `ID = IDSS = 8 mA` | `ID = 8.0 mA` | PASS |
| J2 | `IDSS=8 mA, VP=-4 V, VGS=-4 V (=VP)` | `ID = 0 mA` (cutoff boundary) | `ID = 0.0 mA` | PASS |
| J3 | `IDSS=8 mA, VP=-4 V, VGS=-2 V` | `ID = 8*(1 - (-2)/(-4))^2 = 8*(0.5)^2 = 2 mA` | `ID = 2.0 mA` | PASS |
| J4 | `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` | Physical Q-point: `IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V`; ผ่าน `VDS >= VGS-VP` | `IDQ=2.000000 mA, VGSQ=-2.000000 V, VS=2 V, VD=11 V, VDSQ=9.000000 V`, Status=`OK` | PASS |
| J5 | เปลี่ยนจาก J4 เป็น `VDD=6 V` (ค่าอื่นเท่าเดิม) | สมการให้ `IDQ=2 mA, VGSQ=-2 V` แต่ `VDSQ=0 V` < `VGS-VP=2 V` => ต้องเตือน (model not applicable) | `IDQ=2.000000 mA, VGSQ=-2.000000 V, VDSQ=0.000000 V`, Status=`WARNING_NOT_SAT`, มีข้อความ WARNING | PASS |
| J6 | `VP=+4 V` (ผิด convention) / `VGS=+1 V` (นอก scope) | ต้อง reject พร้อม error ชัดเจน ไม่คำนวณต่อ | `VP=4 V` -> `Status=INVALID_PARAM, Message="VP must be negative..."`; `VGS=1 V` -> `ValueError: VGS=1 V is outside this lab scope...` | PASS |

> เคสขั้นต่ำที่แนะนำในใบงาน: J1, J3, J4, J5 (ครบ 4 เคสและครอบคลุม transfer, self-bias ปกติ, warning)

## Manual Calculation (Transfer) — Case J3

กำหนด `IDSS = 8 mA`, `VP = -4 V`, `VGS = -2 V` (อยู่ในช่วง `VP <= VGS <= 0`)

สูตร Shockley:
`ID = IDSS * (1 - VGS/VP)^2`

แทนค่า:
- `VGS/VP = (-2)/(-4) = 0.5`
- `1 - VGS/VP = 1 - 0.5 = 0.5`
- `(0.5)^2 = 0.25`
- `ID = 8 * 0.25 = 2 mA`

ผลคำนวณมือ = **2 mA** ตรงกับผลโปรแกรม = **2.0 mA** (PASS)

## Manual Calculation (Self-Bias) — Case J4

กำหนด `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` (N-channel self-bias, `IG≈0`)

สมการวงจร:
- `VGS = -ID * RS = -ID * 1 = -ID`
- แทนใน Shockley: `ID = IDSS * (1 - VGS/VP)^2 = 8 * (1 - (-ID)/(-4))^2 = 8 * (1 - ID/4)^2`

แก้สมการ:
- `sqrt(ID/8) = 1 - ID/4` (เลือกเครื่องหมายที่ให้รากอยู่ในช่วงฟิสิกส์)
- ให้ `x = sqrt(ID/2)` ไม่สะดวก จึงใช้การจัดรูปโดยตรง:
  `ID = 8 * (1 - ID/2 + ID^2/16) = 8 - 4ID + ID^2/2`
- คูณ 2 ทั้งสมการ: `2ID = 16 - 8ID + ID^2`
- จัดรูป: `ID^2 - 10ID + 16 = 0`
- แยกตัวประกอบ: `(ID - 2)(ID - 8) = 0`

ได้รากทางคณิตศาสตร์ 2 ค่า: `ID = 2 mA` และ `ID = 8 mA`

### การเลือกรากที่ถูกต้อง (Physical Root)

- ถ้า `ID = 8 mA` แล้ว `VGS = -ID*RS = -8 V` ซึ่ง **อยู่นอกช่วง** `VP <= VGS <= 0` (เพราะ VP = -4 V) -> ไม่ใช่ physical root
- ถ้า `ID = 2 mA` แล้ว `VGS = -2 V` ซึ่งอยู่ในช่วง `[-4, 0]` -> **physical root**

คำนวณต่อด้วย `IDQ=2 mA`:
- `VGSQ = -IDQ*RS = -2*1 = -2 V`
- `VS = IDQ*RS = 2 V`
- `VD = VDD - IDQ*RD = 15 - 2*2 = 11 V`
- `VDSQ = VD - VS = 11 - 2 = 9 V` (หรือ `15 - 2*(2+1)=9 V`)

ตรวจเงื่อนไข Saturation (N-channel): `VDS >= VGS - VP`
- `VGS - VP = -2 - (-4) = 2 V`
- `VDSQ = 9 V >= 2 V` => **ผ่าน**

สรุป Q-point ที่เชื่อถือได้: **IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V (OK)** ตรงกับโปรแกรม

## Manual Check (Warning) — Case J5

ใช้ Q-point เดียวกันทาง DC bias relation (`IDQ=2 mA`, `VGSQ=-2 V`) เพราะ `IDSS, VP, RS` ไม่เปลี่ยน แต่ `VDD` ลดเหลือ 6 V:
- `VDSQ = VDD - IDQ*(RD+RS) = 6 - 2*(2+1) = 0 V`
- เงื่อนไข saturation: ต้องมี `VDSQ >= VGS - VP = 2 V`
- แต่ `0 V < 2 V` => **ไม่ผ่านเงื่อนไข saturation model**

ดังนั้นโปรแกรมต้องแจ้ง WARNING (ไม่ใช่ OK) ซึ่งผลโปรแกรมสอดคล้อง

## สรุป

- กรณี transfer (J1-J3): ผลโปรแกรมตรงกับสมการ Shockley
- กรณี self-bias ปกติ (J4): ได้ physical root ถูกต้องและผ่านเงื่อนไข saturation
- กรณี VDD ต่ำ (J5): โปรแกรมเตือนอย่างถูกต้องว่าโมเดลไม่ครอบคลุม
- กรณี input ผิด (J6): โปรแกรม reject โดยไม่ให้ผลลัพธ์หลอกตา
