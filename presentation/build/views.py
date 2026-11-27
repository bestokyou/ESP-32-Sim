# Camera angle for every slide. rx/ry/rz = PowerPoint 3D model rotation.
# focus = parts whose midpoint is placed at (tx, ty); S = zoom relative to the fitted frame.
# With no focus, the board's fitted frame centre is placed at (tx, ty).
VIEWS = [
    dict(id='title',    rx=58, ry=-28, rz=0,  S=1.02, tx=650, ty=285),
    dict(id='goal',     rx=72, ry=38,  rz=0,  S=0.78, tx=735, ty=290),
    dict(id='overview', rx=90, ry=0,   rz=0,  S=0.96, tx=625, ty=272,
         parts=['esp32', 'rgb', 'sht', 'rst', 'gpio', 'oled', 'btna', 'btnb', 'relay1', 'relay2', 'pot', 'buzzer', 'usb']),
    dict(id='esp32',    rx=70, ry=0,   rz=0,  S=2.5,  tx=665, ty=300, focus=['esp32'], parts=['esp32']),
    dict(id='rgbsht',   rx=60, ry=-22, rz=0,  S=2.3,  tx=670, ty=300, focus=['rgb', 'sht'], parts=['rgb', 'sht']),
    dict(id='oled',     rx=84, ry=0,   rz=-8, S=1.65, tx=670, ty=285, focus=['oled'], parts=['oled']),
    dict(id='buttons',  rx=68, ry=14,  rz=0,  S=1.4,  tx=680, ty=300, focus=['btna', 'btnb'], parts=['btna', 'btnb', 'rst']),
    dict(id='relays',   rx=62, ry=36,  rz=0,  S=1.9,  tx=680, ty=285, focus=['relay1', 'relay2'], parts=['relay1', 'relay2']),
    dict(id='potbuz',   rx=48, ry=-12, rz=0,  S=2.0,  tx=680, ty=285, focus=['pot', 'buzzer'], parts=['pot', 'buzzer']),
    dict(id='usb',      rx=24, ry=0,   rz=0,  S=2.4,  tx=680, ty=300, focus=['usb'], parts=['usb']),
    dict(id='gpio',     rx=60, ry=-48, rz=0,  S=1.8,  tx=680, ty=290, focus=['gpio', 'conn'], parts=['gpio', 'conn']),
    dict(id='arch',     rx=78, ry=0,   rz=90, S=0.36, tx=868, ty=92),
    dict(id='howto',    rx=62, ry=150, rz=0,  S=0.72, tx=790, ty=300),
    dict(id='code',     rx=72, ry=-30, rz=0,  S=0.9,  tx=760, ty=290, focus=['btna', 'rgb', 'relay1'], parts=['btna', 'rgb', 'relay1']),
    dict(id='learn',    rx=86, ry=0,   rz=180, S=0.5, tx=840, ty=300),
    dict(id='end',      rx=55, ry=28,  rz=0,  S=1.0,  tx=650, ty=300),
]
