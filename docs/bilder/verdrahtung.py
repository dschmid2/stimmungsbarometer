#!/usr/bin/env python3
"""Zeichnet den Verdrahtungsplan des Buzzer-Pults als SVG (und PNG, falls rsvg-convert da ist).

    python3 docs/bilder/verdrahtung.py      # schreibt verdrahtung_5v.* und verdrahtung_12v.*

Pins und Kanäle müssen zu raspi/buzzer.py passen (BUTTON_PINS, LED_PINS, NEXT_PIN, NEXT_LED_PIN).
"""
import os, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1400, 1060
BG, INK, MUTE, BOX = "#ffffff", "#1d1e20", "#6b6d72", "#f4f3ef"
GND, PWR = "#1d1e20", "#b3261e"
BTN = [  # Name, Aufgabe, Farbe, Taster-GPIO, Pin, LED-GPIO, Pin, ULN-Kanal
    ("Rot", "Stimme 1", "#e03131", 17, 11, 5, 29, "A"),
    ("Gelb", "Stimme 2", "#e0a800", 27, 13, 6, 31, "B"),
    ("Grün", "Stimme 3", "#2f9e44", 22, 15, 13, 33, "C"),
    ("Weiss", "Weiter", "#8a9099", 23, 16, 19, 35, "D"),
]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")


def text(x, y, s, size=15, weight=400, fill=INK, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{esc(s)}</text>'


def wire(pts, color, width=3.2, dash=None):
    d = " ".join(f"{x},{y}" for x, y in pts)
    da = f' stroke-dasharray="{dash}"' if dash else ""
    # weisser Saum darunter: Kreuzungen ohne Verbindungspunkt sehen so wie Überführungen aus
    return (f'<polyline points="{d}" fill="none" stroke="{BG}" stroke-width="{width + 6}" stroke-linejoin="round"/>'
            f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"{da}/>')


def dot(x, y, c):
    return f'<circle cx="{x}" cy="{y}" r="5" fill="{c}"/>'


def term(x, y):
    return f'<circle cx="{x}" cy="{y}" r="5.5" fill="{BG}" stroke="{INK}" stroke-width="2"/>'


def tag(x, y, s, c):
    w = 9 * len(s) + 12
    return (f'<rect x="{x - w / 2}" y="{y - 12}" width="{w}" height="22" rx="11" fill="{BG}" stroke="{c}" stroke-width="2"/>'
            + text(x, y + 4, s, 13, 600, c, "middle"))


def plan(volt):
    v12 = volt == 12
    plus = f"+{volt} V"
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Inter, DejaVu Sans, Arial, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="{BG}"/>',
         text(60, 48, f"Verdrahtung Buzzer-Pult · Buttons mit {volt}-V-LEDs", 26, 700),
         text(60, 76, "Taster direkt an den Pi (interne Pull-ups), LEDs über die ULN2003-Platine. Pin-Nummern = physische Nummern der 40-poligen Leiste.", 15, 400, MUTE)]

    # ---------- Raspberry Pi ----------
    rows_top = [(14, "GND", 150)] + [(b[4], f"GPIO {b[3]}", 190 + 34 * i) for i, b in enumerate(BTN)]
    rows_bot = [(b[6], f"GPIO {b[5]}", 430 + 30 * i) for i, b in enumerate(BTN)] + [(2, "5 V", 580), (6, "GND", 620)]
    o += [f'<rect x="60" y="96" width="260" height="560" rx="14" fill="{BOX}" stroke="{INK}" stroke-width="2"/>',
          text(80, 124, "Raspberry Pi 3", 18, 700), text(80, 400, "LED-Steuerung", 13, 600, MUTE)]
    for pin, lab, y in rows_top + rows_bot:
        o += [text(80, y + 5, f"Pin {pin}", 15, 700), text(300, y + 5, lab, 15, 400, INK, "end")]

    # ---------- ULN2003 ----------
    ux0, ux1 = 580, 820
    o += [f'<rect x="{ux0}" y="370" width="{ux1 - ux0}" height="280" rx="14" fill="{BOX}" stroke="{INK}" stroke-width="2"/>',
          text(700, 396, "ULN2003-Platine", 18, 700, INK, "middle")]
    for i, b in enumerate(BTN):
        o.append(text(ux0 + 16, 435 + 30 * i, f"IN{i + 1}", 15, 700))
    o += [text(ux0 + 16, 585, "+", 17, 700), text(ux0 + 16, 625, "−", 17, 700),
          text(ux0 + 40, 585, f"Strom {volt} V", 13, 400, MUTE), text(ux0 + 40, 625, "Masse", 13, 400, MUTE),
          f'<rect x="{ux0 + 140}" y="596" width="48" height="20" rx="4" fill="{INK}"/>',
          text(ux0 + 164, 611, "Jumper", 11, 600, BG, "middle"),
          text(ux0 + 164, 638, "stecken", 12, 400, MUTE, "middle"),
          text(ux1 - 16, 425, "+", 17, 700, INK, "end")]
    for i, b in enumerate(BTN):
        o.append(text(ux1 - 16, 450 + 30 * i, b[7], 15, 700, INK, "end"))
    o += [text(ux1 - 40, 425, "Motorstecker", 13, 400, MUTE, "end")]

    # ---------- Step-up (nur 12 V) ----------
    if v12:
        o += [f'<rect x="385" y="548" width="140" height="100" rx="12" fill="#fff4e6" stroke="{INK}" stroke-width="2"/>',
              text(455, 670, "Step-up 5 → 12 V", 14, 700, INK, "middle"),
              text(455, 687, "TRU COMPONENTS TC-9927160", 12, 400, MUTE, "middle"),
              text(398, 585, "IN+", 13, 700), text(398, 625, "IN−", 13, 700),
              text(512, 585, "OUT+", 13, 700, INK, "end"), text(512, 625, "OUT−", 13, 700, INK, "end"),
              text(455, 703, "zuerst auf 12 V einstellen", 12, 400, MUTE, "middle"),
              text(455, 719, "Reihenfolge am Modul: IN+ IN− OUT− OUT+", 12, 400, MUTE, "middle")]

    # ---------- Buttons ----------
    bx = 1100
    for i, b in enumerate(BTN):
        y0 = 120 + 190 * i
        o += [f'<rect x="{bx}" y="{y0}" width="240" height="165" rx="14" fill="{BOX}" stroke="{b[2]}" stroke-width="3"/>',
              f'<circle cx="{bx + 196}" cy="{y0 + 48}" r="26" fill="{b[2] if b[0] != "Weiss" else "#fbfbf8"}" stroke="{INK}" stroke-width="1.5"/>',
              text(bx + 196, y0 + 100, b[0], 16, 700, INK, "middle"), text(bx + 196, y0 + 120, b[1], 13, 400, MUTE, "middle"),
              text(bx + 18, y0 + 35, "COM", 14, 700), text(bx + 18, y0 + 65, "NO", 14, 700),
              text(bx + 62, y0 + 65, "(NC frei)", 12, 400, MUTE),
              text(bx + 18, y0 + 115, "LED +", 14, 700), text(bx + 18, y0 + 145, "LED −", 14, 700),
              f'<line x1="{bx + 14}" y1="{y0 + 82}" x2="{bx + 140}" y2="{y0 + 82}" stroke="#d6d3cc"/>']
        o.append(text(bx + 70, y0 + 35, "Mikroschalter", 12, 400, MUTE))

    # ---------- Leitungen ----------
    COM = [150 + 190 * i for i in range(4)]
    NO = [180 + 190 * i for i in range(4)]
    LP = [230 + 190 * i for i in range(4)]
    LM = [260 + 190 * i for i in range(4)]
    w = []
    # Masse der Taster: Pin 14 -> Sammelleitung -> COM
    w.append(wire([(320, 150), (bx, 150)], GND))
    w.append(wire([(1060, 150), (1060, COM[3]), (bx, COM[3])], GND))
    for y in COM[1:3]:
        w.append(wire([(1060, y), (bx, y)], GND))
    # Tastersignale
    for i, b in enumerate(BTN):
        xc = 1030 - 20 * i
        w.append(wire([(320, 190 + 34 * i), (xc, 190 + 34 * i), (xc, NO[i]), (bx, NO[i])], b[2]))
    # LED-Steuerung Pi -> IN1..4
    for i, b in enumerate(BTN):
        y = 430 + 30 * i
        w.append(wire([(320, y), (ux0, y)], b[2], 2.6))
    # Strom der ULN2003
    if v12:
        w += [wire([(320, 580), (385, 580)], PWR, 4), wire([(320, 620), (385, 620)], GND, 4),
              wire([(525, 580), (ux0, 580)], PWR, 4), wire([(525, 620), (ux0, 620)], GND, 4)]
    else:
        w += [wire([(320, 580), (ux0, 580)], PWR, 4), wire([(320, 620), (ux0, 620)], GND, 4)]
    # LED +: Motorstecker + -> Sammelleitung -> LED +
    w.append(wire([(ux1, 420), (940, 420)], PWR, 4))
    w.append(wire([(940, LP[0]), (940, LP[3]), (bx, LP[3])], PWR, 4))
    for y in LP[:3]:
        w.append(wire([(940, y), (bx, y)], PWR, 4))
    # LED −: Ausgänge A..D -> LED −
    for i, b in enumerate(BTN):
        xc = (900, 920, 860, 840)[i]   # so, dass keine zwei Leitungen auf derselben Höhe nebeneinander laufen
        y = 445 + 30 * i
        w.append(wire([(ux1, y), (xc, y), (xc, LM[i]), (bx, LM[i])], b[2], 3.2, "9 6"))
    o += w
    o += [dot(1060, 150, GND), dot(1060, COM[1], GND), dot(1060, COM[2], GND),
          dot(940, 420, PWR), dot(940, LP[1], PWR), dot(940, LP[2], PWR)]
    o += [term(320, y) for _, _, y in rows_top + rows_bot]
    o += [term(ux0, 430 + 30 * i) for i in range(4)] + [term(ux0, 580), term(ux0, 620), term(ux1, 420)]
    o += [term(ux1, 445 + 30 * i) for i in range(4)]
    for i in range(4):
        o += [term(bx, COM[i]), term(bx, NO[i]), term(bx, LP[i]), term(bx, LM[i])]
    if v12:
        o += [term(385, 580), term(385, 620), term(525, 580), term(525, 620)]
    o += [tag(450 if not v12 else 352, 580 if not v12 else 562, "+5 V", PWR), tag(940, 318, plus, PWR),
          tag(700, 160 - 22, "GND", GND)]
    if v12:
        o.append(tag(552, 562, "+12 V", PWR))

    # ---------- Leiste in Draufsicht ----------
    used = {2: PWR, 4: None, 6: GND, 14: GND}
    for b in BTN:
        used[b[4]] = b[2]
        used[b[6]] = b[2]
    gx, gy = 80, 806
    o += [text(60, 730, "GPIO-Leiste von oben", 16, 700),
          text(60, 752, "Pin 1 liegt an der Ecke zur SD-Karte. Ungerade Pins innen, gerade Pins am Platinenrand.", 13, 400, MUTE),
          f'<rect x="{gx - 18}" y="{gy - 18}" width="{20 * 24 + 12}" height="60" rx="8" fill="#20232a"/>']
    for k in range(20):
        for r, pin in ((1, 2 * k + 1), (0, 2 * k + 2)):
            cx, cy = gx + k * 24, gy + r * 24
            c = used.get(pin)
            o.append(f'<circle cx="{cx}" cy="{cy}" r="8" fill="{c or "#5c616b"}" stroke="{"#fff" if c else "none"}" stroke-width="1.5"/>')
            if c:
                o.append(text(cx, cy - 22 if r == 0 else cy + 32, str(pin), 12, 700, INK, "middle"))
    o += [text(gx - 26, gy + 5, "Rand", 11, 400, MUTE, "end"), text(gx - 26, gy + 29, "innen", 11, 400, MUTE, "end")]

    # ---------- Legende ----------
    lx, ly = 60, 905
    o.append(text(lx, ly - 8, "Legende", 16, 700))
    items = [(GND, None, 3.2, "Masse (GND)"), (PWR, None, 4, f"Plus {volt} V"),
             ("#e03131", None, 3.2, "Tastersignal und LED-Steuerung, in der Farbe des Buttons"),
             ("#e03131", "9 6", 3.2, "LED − zum Ausgang der ULN2003 (geschaltete Masse)")]
    for k, (c, da, wd, s) in enumerate(items):
        y = ly + 22 + 30 * (k % 2)
        lx2 = lx + 640 * (k // 2)
        o += [f'<line x1="{lx2}" y1="{y}" x2="{lx2 + 56}" y2="{y}" stroke="{c}" stroke-width="{wd}"'
              + (f' stroke-dasharray="{da}"' if da else "") + ' stroke-linecap="round"/>',
              text(lx2 + 70, y + 5, s, 14)]
    y = ly + 22 + 30 * 2
    o += [dot(lx + 28, y, INK), text(lx + 70, y + 5, "Verbindung (Kabel zusammengeführt); Kreuzung ohne Punkt = keine Verbindung", 14)]
    o.append(text(60, H - 24, "Stimmungsbarometer · Kulturarchitekt · erzeugt mit docs/bilder/verdrahtung.py", 12, 400, MUTE))
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    for v in (5, 12):
        svg = os.path.join(HERE, f"verdrahtung_{v}v.svg")
        with open(svg, "w") as f:
            f.write(plan(v))
        if shutil.which("rsvg-convert"):
            subprocess.run(["rsvg-convert", "-w", str(W), "-o", svg[:-4] + ".png", svg], check=True)
        print("geschrieben:", svg)
