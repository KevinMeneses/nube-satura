"""Modo Parametrico con el mouse (simulado; --mouse = el de verdad) en un REAPER propio. Capturas en tests/out/ui_p*.png."""
import sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ui
B = lambda b, k: 138 + 13 * b + k; SD = lambda b, k: 190 + 13 * b + k; Q = lambda p, k: 122 + 4 * p + k
fails = 0
def ck(n, c, got=""):
    global fails
    fails += not c; print("OK " if c else "MAL", n, got)
P = ui.param; wid = ui.start(preset=0)
try:
    L = ui.layout(4); W, H = ui.GW, ui.GH; py = H - 196 - 26; dh = py - 10 - 54; fx = L["f2x"]
    ey = lambda e: 54 + dh - 24 - (dh - 56) * e / 48
    r1 = py + 19; hx, hw = fx(20), fx(20000) - fx(20)
    hz = lambda x: 20 * 1000 ** ((x - hx) / hw)
    near = lambda a, b, t=.03: abs(a / b - 1) < t
    ui.click(828, 22); ck("Boton Parametrico", P(121) == 1); ck("empieza sin puntos", not any(P(Q(p, 0)) for p in range(4))); d0b = ui.dump(); time.sleep(1); ui.shot(ui.OUT / "ui_p0_vacio.png", wid)
    ui.click(fx(800), ey(20)); ck("un clic solo no pone nada", P(Q(0, 0)) == 0); time.sleep(.5)
    ui.dclick(fx(800), ey(20)); d = ui.dump(); ck("doble clic: punto 1 en 800 Hz, +20", d[Q(0, 0)] == 1 and near(d[Q(0, 1)], 800) and abs(d[B(0, 0)] - 20) < .5, (d[Q(0, 1)], d[B(0, 0)])); time.sleep(.5)
    ui.drag(fx(800), ey(20), fx(2000), ey(30)); d = ui.dump(); ck("arrastrar: 2 kHz, +30", near(d[Q(0, 1)], 2000) and abs(d[B(0, 0)] - 30) < .5, (d[Q(0, 1)], d[B(0, 0)]))
    ui.move(fx(2000), ey(30)); ui.wheel(3); ck("rueda: mas ancho", P(Q(0, 2)) > 1.6, P(Q(0, 2)))
    ui.dclick(fx(120), ey(10)); time.sleep(.5); ui.dclick(fx(7000), ey(16)); d = ui.dump(); ck("puntos 2 y 3", d[Q(1, 0)] == 1 and d[Q(2, 0)] == 1 and d[10] == 2, (d[Q(1, 1)], d[Q(2, 1)]))
    ui.click(222 + 168 + 40, r1); ck("forma Agudos al punto 3", P(Q(2, 3)) == 2 and P(Q(0, 3)) == 0)
    ui.click(fx(120), ey(10)); ck("clic elige el punto 2", P(10) == 1); ui.click(222 + 84 + 40, r1); ck("forma Graves al punto 2", P(Q(1, 3)) == 1)
    ui.click(*L["type"](1)); ck("tipo Cinta solo al punto 2", P(B(1, 1)) == 1 and P(B(0, 1)) == 0 and P(B(2, 1)) == 0)
    ui.click(*L["tab"](0)[:0] or (68 + 15, r1)); ck("boton 1 elige el punto 1", P(10) == 0); ui.click(*L["type"](4))
    time.sleep(2); ui.move(500, 5); time.sleep(.3); ui.shot(ui.OUT / "ui_p1_tres.png", wid)
    x, y = L["knob"](0, 8); f0 = P(Q(0, 1)); ui.drag(x, y, x, y - 30); f1 = P(Q(0, 1)); ui.dclick(x, y); ck("perilla Frecuencia y doble clic", f1 > f0 and P(Q(0, 1)) == 100, (f0, f1)); ui.set(Q(0, 1), 1200)
    x, y = L["knob"](1, 8); a0 = P(Q(0, 2)); ui.drag(x, y, x, y + 30); a1 = P(Q(0, 2)); ui.dclick(x, y); ck("perilla Ancho y doble clic", a1 < a0 and P(Q(0, 2)) == 1.5, (a0, a1))
    x, y = L["knob"](2, 8); e0 = P(B(0, 0)); ui.drag(x, y, x, y + 30); ck("perilla Empuje", P(B(0, 0)) < e0)
    ui.click(*L["ms"]); ck("Mid / Side solo al punto 1", [P(242 + b) for b in range(3)] == [1, 0, 0]); ui.click(*L["side"]); ui.click(*L["bypass"]); ui.set(SD(0, 0), 26)
    ui.drag(fx(1200), ey(26), fx(1200), ey(36)); ck("con Side en pantalla, arrastrar mueve el empuje del side", abs(P(SD(0, 0)) - 36) < .6, P(SD(0, 0)))
    time.sleep(2); ui.shot(ui.OUT / "ui_p2_side.png", wid)
    ui.click(*L["solo"]); ck("solo del side", P(SD(0, 11)) == 1); ui.click(*L["solo"])
    ui.click(484 + 45, r1); ck("Quitar punto", P(Q(0, 0)) == 0 and P(Q(1, 0)) == 1)
    time.sleep(.5); ui.dclick(fx(120), ey(10)); ck("doble clic en un punto lo quita", P(Q(1, 0)) == 0 and P(Q(2, 0)) == 1)
    time.sleep(.5); ui.click(68 + 15, r1); ck("boton + pone el punto 1", P(Q(0, 0)) == 1)
    [ui.set(Q(p, 0), 1) for p in range(4)]; d0 = ui.dump(); ui.dclick(fx(40), ey(40)); d1 = ui.dump(); ck("con 4 puntos no entra otro", all(d0[k] == d1[k] for k in d0 if k != 9))
    d = ui.dump(); ck("los ajustes de las bandas siguen intactos", all(d[11 + k] == d0b[11 + k] for k in range(110) if k != 53), [k for k in range(11, 121) if d[k] != d0b[k]])
    ui.click(753, 22); ck("vuelve a Bandas", P(121) == 0); ui.click(*ui.layout(1)["nbands"](2)); ck("los botones de bandas siguen", P(1) == 3); time.sleep(1); ui.shot(ui.OUT / "ui_p3_bandas.png", wid)
    ui.click(828, 22); ck("al volver, los puntos siguen ahi", all(P(Q(p, 0)) == 1 for p in range(4)) and P(SD(0, 0)) != 36);
    ui.set(9, 30); ck("preset Parametrico: un punto en los lados", P(121) == 1 and [P(Q(p, 0)) for p in range(4)] == [1, 0, 0, 0] and P(242) == 1 and P(SD(0, 12)) == 0); time.sleep(1.5); ui.shot(ui.OUT / "ui_p4_preset.png", wid)
    ui.set(9, 22); ck("un preset vuelve a Bandas y quita los puntos", P(121) == 0 and not any(P(Q(p, 0)) for p in range(4)))
finally: ui.stop()
print("FALLAS:", fails); sys.exit(fails > 0)
