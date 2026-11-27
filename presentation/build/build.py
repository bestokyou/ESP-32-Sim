# Stage 2: turn views + calibration + content into deck.json, then let PowerPoint build the .pptx
import json, os, subprocess, sys
from views import VIEWS

S = os.path.dirname(os.path.abspath(__file__))
PROJ = r'C:\Project\ESP32 simulator'
GLB = PROJ + r'\assets\models\board.glb'
OUT = PROJ + r'\presentation\ESP32-Simulator-3D.pptx'
PNG = os.path.join(S, 'qa')
os.makedirs(PNG, exist_ok=True)
CAL = json.load(open(os.path.join(S, 'calib.json')))

BG, PANEL, PANEL2 = '0A1024', '141D40', '1C2858'
TEXT, MUTED = 'F1F5F9', 'A3B1D1'
CYAN, AMBER, GREEN, VIOLET, CORAL = '38D5F5', 'FBBF24', '4ADE80', 'B9A2FF', 'FB7185'
MONO = 'Consolas'
L = 48  # left margin

def R(t, size=15, color=TEXT, bold=False, font=None):
    r = dict(t=t, size=size, color=color, bold=bold)
    if font: r['font'] = font
    return r

def P(*runs, align='l', after=0, bullet=None, line=None):
    p = dict(runs=list(runs), align=align, after=after)
    if bullet: p['bullet'] = bullet
    if line: p['line'] = line
    return p

def text(l, t, w, h, paras, name=None, anim=None, va='t'):
    d = dict(type='text', l=l, t=t, w=w, h=h, paras=paras, va=va)
    if name: d['name'] = name
    if anim: d['anim'] = anim
    return d

def box(kind, l, t, w, h, fill=None, line=None, lineW=1.25, name=None, anim=None, paras=None, pad=10, va='m', **kw):
    d = dict(type='shape', kind=kind, l=l, t=t, w=w, h=h, lineW=lineW, pad=pad, va=va, **kw)
    if fill: d['fill'] = fill
    if line: d['line'] = line
    if name: d['name'] = name
    if anim: d['anim'] = anim
    if paras: d['paras'] = paras
    return d

def A(delay=0.0, with_=False, dur=0.45):
    return dict(delay=delay, **({'with': True} if with_ else {}), dur=dur)

# ---------------- geometry ----------------
def view(vid):
    v = next(x for x in VIEWS if x['id'] == vid)
    key = lambda g: f"{v['rx']}_{v['ry']}_{v['rz']}_{g}"
    base = CAL[key('esp32')]
    fl, ft, fw, fh, Sz = base['fl'], base['ft'], base['fw'], base['fh'], v['S']
    if v.get('focus'):
        pts = [CAL[key(g)] for g in v['focus']]
        mx = sum((p['x0'] + p['x1']) / 2 for p in pts) / len(pts)
        my = sum((p['y0'] + p['y1']) / 2 for p in pts) / len(pts)
        l = v['tx'] - (mx - fl) * Sz; t = v['ty'] - (my - ft) * Sz
    else:
        l = v['tx'] - fw * Sz / 2; t = v['ty'] - fh * Sz / 2
    parts = {}
    for g in v.get('parts', []):
        c = CAL[key(g)]
        if not c: continue
        X = lambda x: l + (x - fl) * Sz
        Y = lambda y: t + (y - ft) * Sz
        parts[g] = dict(cx=X(c['cx']), cy=Y(c['cy']), x0=X(c['x0']), x1=X(c['x1']), y0=Y(c['y0']), y1=Y(c['y1']))
    model = dict(type='model', rx=v['rx'], ry=v['ry'], rz=v['rz'], l=round(l, 2), t=round(t, 2), w=round(fw * Sz, 2),
                 name='!!Board', alt='โมเดล 3D ของบอร์ด ESP32 (SPU IoT Board)')
    return model, parts

def ring(p, i, label, pad=9, anim=None):
    x0, y0, x1, y1 = p['x0'] - pad, p['y0'] - pad, p['x1'] + pad, p['y1'] + pad
    out = [box('rrect', x0, y0, x1 - x0, y1 - y0, line=AMBER, lineW=2.5, name=f'!!Ring{i}', radius=0.3)]
    lw = 9 + 7.2 * len(label)
    ly = y0 - 26 if y0 - 26 > 8 else y1 + 6
    lx = min(max(x0, 440), 940 - lw)
    out.append(box('rrect', lx, ly, lw, 21, fill=AMBER, name=f'!!RingLabel{i}', radius=0.5, pad=2,
                   paras=[P(R(label, 11, BG, True, font='Leelawadee UI'), align='c')]))
    return out

def shade():
    return box('rect', 0, 0, 600, 540, fill=BG, grad=[0.0, 0.62, 0.12], name='!!Shade')

def kicker(t):  return text(L, 40, 380, 22, [P(R(t, 12, CYAN, True))], name='!!Kicker')
def title(t, w=400, size=30): return text(L, 62, w, 50, [P(R(t, size, TEXT, True))], name='!!Title')

def badge(l, t, label, color=CYAN, anim=None):
    w = 14 + 7.6 * len(label)
    return box('rrect', l, t, w, 24, line=color, lineW=1.25, radius=0.5, pad=2, anim=anim,
               paras=[P(R(label, 12, color, True, font=MONO), align='c')])

def code_chip(t, lines, anim=None, w=380):
    h = 18 + 19 * len(lines)
    return box('rrect', L, t, w, h, fill='060A18', line='26345F', lineW=1, radius=0.08, pad=12, va='m', anim=anim,
               paras=[P(R(s, 12.5, c, font=MONO)) for s, c in lines])

def bullets(t, items, w=380, size=15, anim=None, color=CYAN, h=None):
    paras = [P(*([R(i, size)] if isinstance(i, str) else [R(i[0], size, TEXT, True), R(i[1], size, MUTED)]),
               after=7, bullet=color) for i in items]
    return text(L, t, w, h or 30 * len(items) + 10, paras, anim=anim)

slides = []
def slide(shapes, notes, tdur=1.6):
    slides.append(dict(bg=BG, shapes=shapes, notes=notes, tdur=tdur))

# ---------------- 1. title ----------------
m, _ = view('title')
slide([m,
    box('rect', 0, 0, 520, 540, fill=BG, grad=[0.0, 0.7, 0.15], name='!!Shade'),
    text(L, 150, 420, 24, [P(R('โครงงาน · SPU IoT Board', 14, CYAN, True))], name='!!Kicker'),
    text(L, 178, 460, 110, [P(R('ESP32 Board', 46, TEXT, True)), P(R('Simulator', 46, AMBER, True))], name='!!Title'),
    text(L, 296, 400, 60, [P(R('ตัวจำลองบอร์ด ESP32 บนเว็บเบราว์เซอร์ เขียนโค้ด Arduino แล้วรันบนบอร์ดจำลองได้ทันที', 16, MUTED), line=1.1)],
         anim=A(0.2)),
    badge(L, 380, 'bestokyou.github.io/ESP-32-Sim', anim=A(0.1)),
], 'แนะนำโครงงาน ESP32 Board Simulator ตัวจำลองบอร์ด ESP32 ที่ทำงานบนเว็บเบราว์เซอร์ '
   'ผู้เรียนเขียนโค้ด Arduino แล้วกดรันบนบอร์ดจำลองได้ทันทีโดยไม่ต้องมีบอร์ดจริง ภาพด้านขวาคือโมเดล 3D ของบอร์ดที่ใช้ในเว็บจริง', tdur=1.0)

# ---------------- 2. goals ----------------
m, _ = view('goal')
goals = [('ไม่ต้องมีบอร์ดจริง', 'ฝึกเขียนโปรแกรม IoT ได้ทุกที่ แม้อุปกรณ์ในห้องไม่พอ'),
         ('ไม่ต้องติดตั้งโปรแกรม', 'ไม่ต้องลง Arduino IDE หรือไดรเวอร์ เปิดเว็บแล้วใช้ได้เลย'),
         ('เห็นผลทันที', 'บอร์ด 2D/3D ตอบสนองตามโค้ดที่รันอยู่จริง')]
sh = [m, kicker('ที่มาและวัตถุประสงค์'), title('ทำไมต้องจำลองบอร์ด ESP32')]
for i, (h, d) in enumerate(goals):
    y = 132 + i * 84
    sh += [box('oval', L, y + 4, 40, 40, fill=PANEL2, line=CYAN, lineW=1.5, anim=A(0.05 if i else 0.15),
               paras=[P(R(str(i + 1), 16, CYAN, True), align='c')], pad=0),
           text(L + 56, y, 340, 64, [P(R(h, 17, TEXT, True), after=2), P(R(d, 14, MUTED))], anim=A(0, True))]
stats = [('0', 'บาท งบประมาณ'), ('13', 'ชิ้นส่วนในโมเดล 3D'), ('8', 'ตัวอย่างพร้อมใช้')]
for i, (n, lab) in enumerate(stats):
    x = L + i * 132
    sh.append(box('rrect', x, 400, 120, 92, fill=PANEL, radius=0.12, pad=8, anim=A(0.05),
                  paras=[P(R(n, 30, AMBER, True), align='c'), P(R(lab, 12, MUTED), align='c')]))
slide(sh, 'ปัญหาที่พบคืออุปกรณ์ ESP32 ในห้องเรียนมีไม่พอ และการติดตั้ง Arduino IDE กับไดรเวอร์ใช้เวลามาก '
          'โครงงานนี้จึงทำตัวจำลองที่เปิดผ่านเว็บได้ทันที ทำงานได้โดยไม่ใช้งบประมาณ มีโมเดล 3D และโค้ดตัวอย่างพร้อมใช้')

# ---------------- 3. overview ----------------
m, parts = view('overview')
CAT = {'esp32': VIOLET, 'usb': VIOLET, 'gpio': VIOLET,
       'rgb': AMBER, 'oled': AMBER, 'relay1': AMBER, 'relay2': AMBER, 'buzzer': AMBER,
       'btna': CYAN, 'btnb': CYAN, 'rst': CYAN, 'pot': CYAN, 'sht': GREEN}
LAB = {'esp32': 'ESP32', 'rgb': 'RGB LED', 'sht': 'SHT31', 'rst': 'RST', 'gpio': 'Pin Header', 'oled': 'OLED',
       'btna': 'ปุ่ม A', 'btnb': 'ปุ่ม B', 'relay1': 'Relay 1', 'relay2': 'Relay 2', 'pot': 'VR 10K',
       'buzzer': 'Buzzer', 'usb': 'USB'}
sh = [m, kicker('ภาพรวมบอร์ด'), title('SPU IoT Board', 300),
      text(L, 116, 250, 70, [P(R('บอร์ด ESP32 พร้อมอุปกรณ์ติดตั้งมาบนบอร์ด เรียนรู้ได้ครบทั้ง Input, Output และ Sensor', 14, MUTED), line=1.1)])]
legend = [(AMBER, 'Output', 'LED · OLED · รีเลย์ · บัซเซอร์'), (CYAN, 'Input', 'ปุ่มกด · RST · VR'),
          (GREEN, 'Sensor', 'SHT31 อุณหภูมิ/ความชื้น'), (VIOLET, 'แกนหลัก', 'ESP32 · USB · ขา GPIO')]
for i, (c, h, d) in enumerate(legend):
    y = 222 + i * 58
    sh += [box('oval', L, y + 5, 14, 14, fill=c, anim=A(0.05)),
           text(L + 24, y, 230, 50, [P(R(h, 15, c, True), after=1), P(R(d, 12.5, MUTED))], anim=A(0, True))]
order = ['esp32', 'rgb', 'sht', 'rst', 'gpio', 'oled', 'btna', 'btnb', 'relay1', 'relay2', 'pot', 'buzzer', 'usb']
for g in order:
    p = parts[g]; c = CAT[g]; lab = LAB[g]
    w = 18 + 7.4 * len(lab)
    x, y = p['cx'] - w / 2, p['cy'] - 11
    if g == 'oled': y = p['cy'] - 11
    sh.append(box('rrect', x, y, w, 22, fill=BG, line=c, lineW=1.5, radius=0.5, pad=1, anim=A(0.03, dur=0.3),
                  paras=[P(R(lab, 11, c, True), align='c')]))
slide(sh, 'ภาพรวมของบอร์ด SPU IoT Board มองจากด้านบน ป้ายสีแบ่งตามประเภท สีเหลืองคือ Output สีฟ้าคือ Input '
          'สีเขียวคือ Sensor และสีม่วงคือส่วนแกนหลัก สไลด์ถัดไปจะซูมเข้าไปดูทีละจุด')

# ---------------- detail slides ----------------
def detail(vid, kick, ttl, blocks, code, notes, rings):
    m, parts = view(vid)
    sh = [m, shade()]
    for i, (g, lab) in enumerate(rings):
        sh += ring(parts[g], i + 1, lab)
    sh += [kicker(kick), title(ttl)]
    y = 122
    for b in blocks:
        hdr, pin, items = b
        if hdr:
            sh.append(text(L, y, 220, 26, [P(R(hdr, 17, AMBER, True))], anim=A(0.1)))
            sh.append(badge(L + 230 if hdr else L, y + 1, pin, anim=A(0, True)) if hdr else None)
            y += 34
        else:
            sh.append(badge(L, y, pin, anim=A(0.1))); y += 36
        h = 27 * len(items) + 6
        sh.append(bullets(y, items, anim=A(0.05), h=h)); y += h + 8
    if code:
        sh.append(code_chip(max(y + 4, 400) if y < 430 else y, code, anim=A(0.1)))
    slide([s for s in sh if s], notes)

C = lambda s: (s, '9CDCFE')
CM = lambda s: (s, '6A9955')
detail('esp32', 'จุดที่ 1 · แกนหลัก', 'ESP32-WROOM-32',
       [(None, 'ESP32-D0WDQ6', ['สมองของบอร์ด ซีพียู dual-core 240 MHz',
                                'มี WiFi 2.4 GHz และ Bluetooth ในตัว',
                                'โค้ดที่กด Run จะทำงานที่ชิปนี้',
                                'ในตัวจำลอง ทำงานด้วย interpreter ที่เขียนเอง'])],
       [C('void setup() { /* ทำครั้งเดียว */ }'), C('void loop()  { /* ทำซ้ำตลอด */ }')],
       'จุดแรกคือโมดูล ESP32-WROOM-32 ซึ่งเป็นสมองของบอร์ด มี CPU สองคอร์ ความเร็ว 240 MHz และมี WiFi กับ Bluetooth ในตัว '
       'ในตัวจำลอง โค้ด setup และ loop ของผู้เรียนจะถูกแปลและรันด้วย interpreter ที่เขียนขึ้นเอง',
       [('esp32', 'ESP32')])

detail('rgbsht', 'จุดที่ 2 · Output และ Sensor', 'RGB LED และ SHT31',
       [('RGB LED', 'GPIO 25/26/27', ['Common Anode: LOW = ติด, HIGH = ดับ', 'ใช้ PWM ผสมสีได้']),
        ('SHT31', 'I2C 0x44', ['วัดอุณหภูมิและความชื้น', 'ปรับค่าได้จากแผง Sensors'])],
       [C('digitalWrite(25, LOW);   // สีแดงติด'), C('float t = sht31.readTemperature();')],
       'มุมกล้องเลื่อนขึ้นไปที่ขอบบนของบอร์ด ไฟ RGB LED ต่อกับขา 25 26 27 เป็นแบบ Common Anode สั่ง LOW แล้วไฟจะติด '
       'ส่วน SHT31 เป็นเซนเซอร์อุณหภูมิและความชื้นแบบ I2C ที่แอดเดรส 0x44 ในเว็บปรับค่าที่อ่านได้จากแผง Sensors',
       [('rgb', 'RGB LED'), ('sht', 'SHT31')])

detail('oled', 'จุดที่ 3 · Output', 'จอ OLED 128×64',
       [(None, 'I2C 0x3C · SSD1306', ['ใช้ไลบรารี Adafruit_SSD1306',
                                      'วาดข้อความ เส้น และกราฟิกได้',
                                      'ต้องเรียก display.display() หลังวาด',
                                      'ในมุมมอง 3D ภาพบนจอแสดงผลสดตามโค้ด'])],
       [C('display.println("Hello ESP32");'), C('display.display();')],
       'จอ OLED ขนาด 128 คูณ 64 พิกเซล ใช้ชิป SSD1306 สื่อสารแบบ I2C ที่แอดเดรส 0x3C '
       'ข้อผิดพลาดที่พบบ่อยคือลืมเรียก display.display ทำให้ภาพไม่ขึ้น ในโหมด 3D ภาพบนจอจะแสดงผลสดตามโค้ด',
       [('oled', 'OLED')])

detail('buttons', 'จุดที่ 4 · Input', 'ปุ่มกด A · B · RST',
       [('ปุ่ม A / B', 'GPIO 0 / 4', ['กดแล้วอ่านค่าได้ LOW', 'คีย์ลัดบนคีย์บอร์ด: A และ B']),
        ('RST', 'EN', ['รีเซ็ตบอร์ด เริ่ม setup() ใหม่'])],
       [C('if (digitalRead(0) == LOW) {'), C('  // ปุ่ม A ถูกกด'), C('}')],
       'ปุ่ม A ต่อกับขา 0 และปุ่ม B ต่อกับขา 4 เมื่อกดจะอ่านค่าได้ LOW ในเว็บกดปุ่มได้ทั้งคลิกบนบอร์ดและกดคีย์ A หรือ B '
       'ส่วนปุ่ม RST ใช้รีเซ็ตบอร์ดให้โปรแกรมเริ่มจาก setup ใหม่',
       [('btna', 'ปุ่ม A'), ('btnb', 'ปุ่ม B'), ('rst', 'RST')])

detail('relays', 'จุดที่ 5 · Output', 'รีเลย์ 2 ช่อง',
       [('Relay 1 (K1)', 'GPIO 32', ['Active LOW: สั่ง LOW = ON']),
        ('Relay 2 (K2)', 'GPIO 14', ['ใช้ตัดต่อวงจรไฟภายนอก', 'มีขั้วต่อสายแบบขันสกรู'])],
       [C('digitalWrite(32, LOW);   // Relay 1 ON'), C('digitalWrite(32, HIGH);  // Relay 1 OFF')],
       'กล้องหมุนไปทางขวาของบอร์ดเพื่อดูรีเลย์ทั้งสองตัว Relay 1 ต่อขา 32 และ Relay 2 ต่อขา 14 '
       'ทั้งคู่เป็นแบบ Active LOW คือสั่ง LOW แล้วรีเลย์จะทำงาน ใช้สำหรับตัดต่อวงจรไฟภายนอก',
       [('relay1', 'Relay 1'), ('relay2', 'Relay 2')])

detail('potbuz', 'จุดที่ 6 · Input และ Output', 'VR 10K และ Buzzer',
       [('VR 10K', 'GPIO 36 (ADC)', ['อ่านค่า 0–4095 (ADC 12 บิต)', 'ลากหมุนบนบอร์ดหรือใช้สไลเดอร์']),
        ('Buzzer', 'GPIO 33', ['มีเสียงจริงผ่าน Web Audio'])],
       [C('int v = analogRead(36);'), C('tone(33, 1000, 200);')],
       'มุมกล้องลดต่ำลงมาที่ขอบล่างของบอร์ด ตัวต้านทานปรับค่า VR 10K ต่อขา 36 อ่านค่าได้ 0 ถึง 4095 '
       'และบัซเซอร์ต่อขา 33 สั่งด้วย tone หรือ ledcWriteTone ในเว็บจะได้ยินเสียงจริง',
       [('pot', 'VR 10K'), ('buzzer', 'Buzzer')])

detail('usb', 'จุดที่ 7 · การสื่อสาร', 'พอร์ต USB',
       [(None, 'UART0', ['อัปโหลดโค้ดและจ่ายไฟให้บอร์ด',
                         'สื่อสาร Serial กับคอมพิวเตอร์',
                         'ดูผลที่ Serial Monitor ในหน้าเว็บ',
                         'ปรับ baud rate และแสดงเวลาได้'])],
       [C('Serial.begin(115200);'), C('Serial.println("Hello ESP32 Board!");')],
       'กล้องลดลงมามองจากด้านหน้าเพื่อให้เห็นพอร์ต USB ซึ่งใช้อัปโหลดโค้ดและสื่อสาร Serial ผ่าน UART0 '
       'ในตัวจำลองผลจาก Serial.print จะแสดงที่ Serial Monitor ปรับ baud rate ได้เหมือนของจริง',
       [('usb', 'USB')])

detail('gpio', 'จุดที่ 8 · ขยายระบบ', 'Pin Header และคอนเนกเตอร์',
       [('Pin Header', 'GPIO', ['ขา I/O สำหรับต่ออุปกรณ์ภายนอก']),
        ('คอนเนกเตอร์', 'I2C · UART2', ['ต่อโมดูลเซนเซอร์หรือสื่อสารเพิ่มเติม'])],
       None,
       'ด้านซ้ายของบอร์ดมี Pin Header สำหรับต่ออุปกรณ์ภายนอกเพิ่ม และคอนเนกเตอร์ I2C กับ UART2 '
       'สำหรับต่อโมดูลอื่น ๆ ทำให้บอร์ดขยายต่อยอดไปทำโครงงานที่ใหญ่ขึ้นได้',
       [('gpio', 'Pin Header'), ('conn', 'I2C / UART2')])

# ---------------- 12. architecture ----------------
m, _ = view('arch')
sh = [m, kicker('การทำงานภายใน'), title('สถาปัตยกรรมของระบบ', 560)]
flow = [('ตัวแก้ไขโค้ด', 'ไฟล์ .ino', CYAN), ('ตัวแปลภาษา', 'Preprocessor · Lexer · Parser', CYAN),
        ('Interpreter', 'sim-engine.js', AMBER), ('สถานะฮาร์ดแวร์', 'HW · snapshot()', AMBER)]
bw, gap, y0 = 196, 26, 160
for i, (h, d, c) in enumerate(flow):
    x = L + i * (bw + gap)
    sh.append(box('rrect', x, y0, bw, 84, fill=PANEL, line=c, lineW=1.25, radius=0.12, pad=8, anim=A(0.05 if i else 0.2),
                  paras=[P(R(h, 16, TEXT, True), align='c', after=3), P(R(d, 12, MUTED, font=MONO if '.' in d or '(' in d else None), align='c')]))
    if i < 3:
        sh.append(dict(type='line', x1=x + bw + 3, y1=y0 + 42, x2=x + bw + gap - 3, y2=y0 + 42, color=MUTED, w=1.75, arrow=1))
outs = [('บอร์ด 2D', 'SVG'), ('บอร์ด 3D', 'Three.js + board.glb'), ('Serial Monitor', 'ข้อความ · baud rate'),
        ('OLED · Buzzer', 'Canvas · Web Audio')]
sx = L + 3 * (bw + gap) + bw / 2
sh.append(dict(type='line', x1=sx, y1=y0 + 84, x2=sx, y2=282, color=MUTED, w=1.75))
sh.append(dict(type='line', x1=L + bw / 2, y1=282, x2=sx, y2=282, color=MUTED, w=1.75))
for i, (h, d) in enumerate(outs):
    x = L + i * (bw + gap)
    sh.append(dict(type='line', x1=x + bw / 2, y1=282, x2=x + bw / 2, y2=300, color=MUTED, w=1.75, arrow=1))
    sh.append(box('rrect', x, 304, bw, 70, fill=PANEL2, radius=0.12, pad=8, anim=A(0.05),
                  paras=[P(R(h, 15, GREEN, True), align='c', after=2), P(R(d, 12, MUTED), align='c')]))
sh.append(text(L, 400, 860, 24, [P(R('อ่านสถานะด้วย requestAnimationFrame ทุกเฟรม — ทุกมุมมองใช้ข้อมูลชุดเดียวกัน', 14, MUTED))], anim=A(0.1)))
techs = ['HTML/CSS/JS ล้วน', 'Three.js', 'Blender → GLB', 'Docker + nginx', 'GitHub Pages']
x = L
for i, tname in enumerate(techs):
    w = 26 + 8.4 * len(tname)
    sh.append(box('rrect', x, 446, w, 30, fill=PANEL, radius=0.5, pad=2, anim=A(0.02 if i else 0.1, dur=0.3),
                  paras=[P(R(tname, 13, CYAN, True), align='c')]))
    x += w + 12
slide(sh, 'โค้ดที่ผู้เรียนพิมพ์จะผ่านตัวแปลภาษาที่เขียนขึ้นเอง ได้แก่ preprocessor lexer และ parser แล้วรันด้วย interpreter ใน sim-engine.js '
          'ผลลัพธ์ถูกเก็บเป็นสถานะฮาร์ดแวร์ชุดเดียว ทั้งบอร์ด 2D บอร์ด 3D Serial Monitor จอ OLED และเสียงบัซเซอร์อ่านจากสถานะนี้ทุกเฟรม '
          'ระบบเป็นไฟล์ static ล้วน ไม่มี build step จึง deploy ด้วย Docker หรือ GitHub Pages ได้ง่าย')

# ---------------- 13. how to ----------------
m, _ = view('howto')
steps = [('เปิดเว็บ', 'bestokyou.github.io/ESP-32-Sim ไม่ต้องติดตั้งอะไร'),
         ('เลือกตัวอย่าง', 'จากเมนูตัวอย่างโค้ด หรือลิงก์ #ex1 – #ex6'),
         ('เขียนโค้ด', 'แก้โค้ด Arduino (.ino) ในตัวแก้ไขบนหน้าเว็บ'),
         ('กด Verify & Run', 'Ctrl+R ดูผลคอมไพล์และ error แบบ arduino-cli'),
         ('โต้ตอบกับบอร์ด', 'กดปุ่ม A/B หมุน VR ปรับ Sensors/WiFi ดู Serial Monitor'),
         ('สลับมุมมอง 3D', 'กด 3D View หมุนดูบอร์ด กด L เพื่อแสดงชื่อชิ้นส่วน')]
sh = [m, kicker('วิธีใช้งาน'), title('เริ่มใช้งานใน 6 ขั้นตอน')]
for i, (h, d) in enumerate(steps):
    y = 124 + i * 64
    sh += [box('oval', L, y + 4, 36, 36, fill=AMBER, anim=A(0.08 if i else 0.2), pad=0,
               paras=[P(R(str(i + 1), 15, BG, True), align='c')])]
    if i < len(steps) - 1:
        sh.append(dict(type='line', x1=L + 18, y1=y + 42, x2=L + 18, y2=y + 66, color='34436F', w=1.5))
    sh.append(text(L + 52, y, 500, 56, [P(R(h, 16, TEXT, True), after=1), P(R(d, 13.5, MUTED))], anim=A(0, True)))
slide(sh, 'การใช้งานมี 6 ขั้นตอน เปิดเว็บ เลือกตัวอย่าง เขียนโค้ด แล้วกด Verify and Run หรือ Ctrl+R '
          'ถ้าโค้ดผิดจะแจ้ง error คล้าย arduino-cli จากนั้นโต้ตอบกับบอร์ดได้ เช่น กดปุ่ม หมุน VR ปรับค่าเซนเซอร์ '
          'และสลับไปมุมมอง 3D เพื่อหมุนดูบอร์ดรอบทิศทาง')

# ---------------- 14. code example ----------------
m, parts = view('code')
code = [CM('// กดปุ่ม A → ไฟแดงติด + รีเลย์ 1 ทำงาน'),
        C('#define LED_R   25'), C('#define BTN_A    0'), C('#define RELAY1  32'), ('', TEXT),
        C('void setup() {'), C('  Serial.begin(115200);'), C('  pinMode(LED_R, OUTPUT);'), C('  pinMode(BTN_A, INPUT);'),
        C('  pinMode(RELAY1, OUTPUT);'), C('}'), ('', TEXT),
        C('void loop() {'), C('  bool on = digitalRead(BTN_A) == LOW;'), C('  digitalWrite(LED_R,  on ? LOW : HIGH);'),
        C('  digitalWrite(RELAY1, on ? LOW : HIGH);'), C('  Serial.println(on ? "ON" : "OFF");'), C('  delay(100);'), C('}')]
sh = [m]
for i, (g, lab) in enumerate([('btna', 'ปุ่ม A'), ('rgb', 'RGB LED'), ('relay1', 'Relay 1')]):
    sh += ring(parts[g], i + 1, lab, pad=6)
sh += [kicker('ตัวอย่างการใช้งาน'), title('ลองเขียนโค้ดแรก', 460),
       box('rrect', L, 118, 400, 392, fill='060A18', line='26345F', lineW=1, radius=0.04, pad=14, va='t', anim=A(0.2),
           paras=[P(R(s if s else ' ', 12, c, font=MONO)) for s, c in code])]
slide(sh, 'ตัวอย่างโค้ดแรก อ่านค่าปุ่ม A ที่ขา 0 ถ้ากดอยู่จะได้ LOW แล้วสั่งให้ไฟแดงที่ขา 25 ติด และรีเลย์ 1 ที่ขา 32 ทำงาน '
          'พร้อมพิมพ์สถานะออก Serial Monitor สังเกตว่าทั้ง LED และรีเลย์ใช้ลอจิก LOW เป็นการเปิด')

# ---------------- 15. learnings ----------------
m, _ = view('learn')
learn = [('ภาษาและคอมไพเลอร์', 'เขียน lexer, parser และ interpreter เอง เข้าใจว่าโค้ด C/C++ ถูกแปลและรันอย่างไร', CYAN),
         ('ฮาร์ดแวร์ ESP32', 'Active LOW, PWM, ADC 12 บิต, I2C และ UART ก่อนต่อวงจรจริง', AMBER),
         ('โมเดล 3D', 'ปั้นบอร์ดใน Blender ส่งออก GLB แล้วแสดงผลด้วย Three.js', GREEN),
         ('ออกแบบเพื่อผู้เรียน', 'error แบบ arduino-cli, ลิงก์ตัวอย่างแจกนักเรียน, ธีมสว่าง/มืด', VIOLET),
         ('เครื่องมือพัฒนา', 'Git และ GitHub, Docker + nginx, เผยแพร่บน GitHub Pages', CYAN),
         ('ลดต้นทุนการเรียน', 'ฝึก IoT ได้โดยไม่ต้องซื้อบอร์ดหรือลงโปรแกรม', AMBER)]
sh = [m, kicker('สิ่งที่ได้รับจากโครงงาน'), title('ความรู้และทักษะที่ได้')]
cw, ch = 316, 112
for i, (h, d, c) in enumerate(learn):
    x = L + (i % 2) * (cw + 16); y = 124 + (i // 2) * (ch + 14)
    sh += [box('rrect', x, y, cw, ch, fill=PANEL, radius=0.1, anim=A(0.06 if i else 0.2)),
           box('oval', x + 16, y + 18, 12, 12, fill=c, anim=A(0, True)),
           text(x + 38, y + 10, cw - 54, ch - 20, [P(R(h, 16, TEXT, True), after=3), P(R(d, 13.5, MUTED), line=1.05)], anim=A(0, True))]
slide(sh, 'สิ่งที่ได้รับจากโครงงานนี้ ด้านซอฟต์แวร์ได้เข้าใจการทำงานของตัวแปลภาษา ด้านฮาร์ดแวร์ได้เข้าใจลอจิกของขา ESP32 '
          'ด้านกราฟิกได้ฝึกทำโมเดล 3D ตั้งแต่ Blender จนแสดงในเว็บ รวมถึงการออกแบบเพื่อผู้เรียนและเครื่องมือพัฒนาอย่าง Git และ Docker '
          'และที่สำคัญคือช่วยลดต้นทุนการเรียน IoT')

# ---------------- 16. end ----------------
m, _ = view('end')
slide([m,
    box('rect', 0, 0, 520, 540, fill=BG, grad=[0.0, 0.7, 0.15], name='!!Shade'),
    text(L, 120, 420, 24, [P(R('สรุป', 14, CYAN, True))], name='!!Kicker'),
    text(L, 148, 460, 60, [P(R('ขอบคุณ', 44, TEXT, True))], name='!!Title'),
    bullets(226, ['จำลองบอร์ด ESP32 ครบทั้ง 2D และ 3D', 'เขียนโค้ด Arduino แล้วรันได้ทันทีบนเว็บ',
                  'ใช้สอน IoT ได้โดยไม่ต้องมีบอร์ดจริง'], w=400, anim=A(0.2)),
    text(L, 352, 400, 22, [P(R('ลองใช้งานจริง', 13, MUTED))], anim=A(0.1)),
    badge(L, 378, 'bestokyou.github.io/ESP-32-Sim', color=AMBER, anim=A(0, True)),
], 'สรุป ตัวจำลองนี้ช่วยให้เรียนเขียนโปรแกรม ESP32 ได้ทันทีบนเว็บ เห็นผลทั้งแบบ 2D และ 3D และใช้สอนได้โดยไม่ต้องมีบอร์ดจริง '
   'ลองใช้งานได้ที่ลิงก์ด้านล่าง ขอบคุณ')

deck = dict(glb=GLB, slides=slides)
json.dump(deck, open(os.path.join(S, 'deck.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print(len(slides), 'slides spec written')
if '--spec-only' in sys.argv: sys.exit()
for f in os.listdir(PNG): os.remove(os.path.join(PNG, f))
if os.path.exists(OUT): os.remove(OUT)
r = subprocess.run(['pwsh.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(S, 'build.ps1'),
                    '-spec', os.path.join(S, 'deck.json'), '-out', OUT, '-pngdir', PNG], capture_output=True, text=True)
print(r.stdout[-3000:], r.stderr[-3000:])
