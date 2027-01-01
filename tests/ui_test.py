"""Prueba de la interfaz en un REAPER propio, con mouse simulado (desde un worktree) o, con --mouse, el real (cliclick / CGEvent): cada accion se verifica leyendo los
sliders. Cada seccion prepara su estado sin clics (ui.set), asi un clic perdido no arrastra a los demas casos.
Con --mouse, no tocar el mouse ni el teclado mientras corre. Capturas en tests/out/ui_*.png. Uso: python tests/ui_test.py"""
import sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ui
B = lambda b, k: 11 + 13 * b + k
fails = 0; lost = 0
def check(name, cond, got=""):
    global fails
    fails += not cond; print(f"{'OK ' if cond else 'MAL'} {name}  {got}")
def act(name, fn, sl, want, tol=0.01, tries=3):
    """hace la accion y verifica el slider; si no cambio nada la repite (REAPER a veces pierde un clic inyectado)"""
    global lost
    before = ui.param(sl); v = before
    for i in range(tries):
        fn(); v = ui.param(sl)
        if abs(v - want) <= tol or abs(v - before) > 1e-9: break
        lost += 1
    check(name, abs(v - want) <= tol, f"slider {sl} = {v:g} (esperado {want:g})")
    return v
def dragchk(name, args, sl, ok, reset=None, tries=3):
    """arrastra y verifica ok(antes, despues); si el slider no se movio, repite (REAPER a veces pierde el apreton
    inyectado). reset() vuelve al estado inicial antes de cada intento."""
    global lost
    for i in range(tries):
        if reset: reset()
        v0 = ui.param(sl); ui.drag(*args); v1 = ui.param(sl)
        if v1 != v0: break
        lost += 1
    check(name, ok(v0, v1), f"{v0:g} -> {v1:g}")
    return v1
def state(nb, sel=0):
    ui.set(1, nb); ui.set(10, sel)

wid = ui.start(preset=0)
try:
    ui.shot(ui.OUT / "ui_1_inicio.png", wid)
    # ---- cantidad de bandas
    state(1); L = ui.layout(1)
    act("Bandas: 4", lambda: ui.click(*L["nbands"](3)), 1, 4)
    act("Bandas: 2", lambda: ui.click(*L["nbands"](1)), 1, 2)
    act("Bandas: 3", lambda: ui.click(*L["nbands"](2)), 1, 3)
    act("Bandas: 4 otra vez", lambda: ui.click(*L["nbands"](3)), 1, 4)
    # ---- elegir banda (boton y mapa)
    state(4, 0); L = ui.layout(4)
    act("Pestaña Banda 3", lambda: ui.click(*L["tab"](2)), 10, 2)
    act("Mapa: clic en la zona de la banda 1 (60 Hz)", lambda: ui.click(L["f2x"](60), L["map_y"]), 10, 0)
    act("Mapa: clic en la zona de la banda 4 (10 kHz)", lambda: ui.click(L["f2x"](10000), L["map_y"]), 10, 3)
    act("Pestaña Banda 2", lambda: ui.click(*L["tab"](1)), 10, 1)
    # ---- tipo, solo, bypass, armonicos (banda 3)
    state(4, 2)
    for k, n in ((5, "Fuzz"), (6, "Foldback"), (4, "Overdrive"), (0, "Suave")):
        act(f"Tipo {n} (banda 3)", lambda k=k: ui.click(*L["type"](k)), B(2, 1), k)
    act("Solo banda 3", lambda: ui.click(*L["solo"]), B(2, 11), 1)
    act("Solo banda 3: apagar", lambda: ui.click(*L["solo"]), B(2, 11), 0)
    act("Bypass banda 3", lambda: ui.click(*L["bypass"]), B(2, 12), 1)
    ui.shot(ui.OUT / "ui_2_bypass.png", wid)
    act("Bypass banda 3: apagar", lambda: ui.click(*L["bypass"]), B(2, 12), 0)
    act("Armonicos: 12 dB", lambda: ui.click(*L["harm"]), B(2, 8), 1)
    ui.shot(ui.OUT / "ui_3_armonicos.png", wid)
    act("Armonicos: 24 dB", lambda: ui.click(*L["harm"]), B(2, 8), 2)
    act("Armonicos: no", lambda: ui.click(*L["harm"]), B(2, 8), 0)
    check("Las demas bandas no cambiaron de tipo", [ui.param(B(b, 1)) for b in (0, 1, 3)] == [0, 0, 0])
    # ---- perillas de la banda 3 (8: empuje, asimetria, etapas, foco, foco dB, mezcla, volumen, salida)
    state(4, 2); ui.set(B(2, 0), 6)
    kx, ky = L["knob"](0, 8)
    dragchk("Empuje: arrastrar arriba lo sube", (kx, ky, kx, ky - 60), B(2, 0), lambda a, b: b > a + 5, lambda: ui.set(B(2, 0), 6))
    act("Empuje: doble clic = +6 dB", lambda: ui.dclick(kx, ky), B(2, 0), 6)
    kx, ky = L["knob"](2, 8)
    dragchk("Etapas: arrastrar arriba = 3", (kx, ky, kx, ky - 180), B(2, 3), lambda a, b: b == 3, lambda: ui.set(B(2, 3), 1))
    kx, ky = L["knob"](4, 8)
    v0 = ui.param(B(2, 5)); ui.move(kx, ky); ui.wheel(5); v1 = ui.param(B(2, 5))
    check("Foco (dB): rueda arriba lo sube", v1 > v0, f"{v0:g} -> {v1:g}")
    kx, ky = L["knob"](5, 8)
    dragchk("Mezcla: arrastrar abajo la baja", (kx, ky, kx, ky + 80), B(2, 6), lambda a, b: b < 100, lambda: ui.set(B(2, 6), 100))
    kx, ky = L["knob"](7, 8)
    dragchk("Salida: arrastrar abajo la baja", (kx, ky, kx, ky + 40), 7, lambda a, b: b < 0, lambda: ui.set(7, 0))
    act("Salida: doble clic = 0 dB", lambda: ui.dclick(kx, ky), 7, 0)
    check("Las perillas no tocaron la banda 1", ui.param(B(0, 0)) == 6 and ui.param(B(0, 3)) == 1)
    # ---- grafica: arrastrar = empuje de la banda en pantalla
    ui.set(B(2, 0), 6)
    gx, gy = L["graph"]
    dragchk("Grafica: arrastrar arriba sube el empuje de la banda 3", (gx, gy, gx, gy - 60), B(2, 0), lambda a, b: b > a + 5,
            lambda: ui.set(B(2, 0), 6))
    # ---- cruces (4 bandas: 150 / 1500 / 6000)
    state(4, 0); ui.set(2, 150); ui.set(3, 1500); ui.set(4, 6000)
    hy_ = L["handle_y"]
    dragchk("Cruce 1: arrastrar a 300 Hz", (L["f2x"](150), hy_, L["f2x"](300), hy_), 2, lambda a, b: 260 < b < 345,
            lambda: ui.set(2, 150))
    dragchk("Cruce 1: no pasa al cruce 2 (tope = 1500 / 1.2 = 1250)", (L["f2x"](300), hy_, L["f2x"](5000), hy_), 2,
            lambda a, b: abs(b - 1250) < 2, lambda: ui.set(2, 300))
    act("Cruce 1: doble clic = 150 Hz", lambda: ui.dclick(L["f2x"](ui.param(2)), L["handle_y"]), 2, 150, 1)
    dragchk("Cruce 3: arrastrar a 12 kHz", (L["f2x"](6000), hy_, L["f2x"](12000), hy_), 4, lambda a, b: 10500 < b < 13500,
            lambda: ui.set(4, 6000))
    ui.shot(ui.OUT / "ui_4_cruces.png", wid)
    # ---- botones de arriba
    ui.set(5, 1); ui.set(6, 0); ui.set(8, 1)
    act("Oversampling: 4x -> 8x", lambda: ui.click(*L["os"]), 5, 2)
    act("Oversampling: 8x -> sin", lambda: ui.click(*L["os"]), 5, 0)
    act("Oversampling: sin -> 4x", lambda: ui.click(*L["os"]), 5, 1)
    act("Escuchar cambios", lambda: ui.click(*L["delta"]), 6, 1)
    act("Escuchar cambios: apagar", lambda: ui.click(*L["delta"]), 6, 0)
    act("Compensar volumen: apagar", lambda: ui.click(*L["comp"]), 8, 0)
    act("Compensar volumen: prender", lambda: ui.click(*L["comp"]), 8, 1)
    # ---- Mid/Side
    SD = lambda b, k: 65 + 13 * b + k
    state(4, 1); ui.set(64, 0); L = ui.layout(4)
    def modos(g, *m):
        ui.set(63, g); [ui.set(117 + b, v) for b, v in enumerate(m)]
    def ve(): d = ui.dump(); return [d[63]] + [d[117 + b] for b in range(4)]
    modos(0, 0, 0, 0, 0)
    for b in range(4):
        for k, v in enumerate((6, 0, 0, 1, 1000, 0, 100, 0, 0, 90, 0, 0, 0)): ui.set(B(b, k), v); ui.set(SD(b, k), 1 if k == 12 else v)
    act("Mid / Side: prender", lambda: ui.click(*L["ms"]), 118, 2)
    check("Mid / Side: solo cambia la banda 2", ve() == [0, 0, 2, 0, 0], ve())
    act("Side: elegir", lambda: ui.click(*L["side"]), 64, 1)
    act("Side: bypass de la banda 2 se apaga", lambda: ui.click(*L["bypass"]), SD(1, 12), 0)
    act("Side: tipo Fuzz (banda 2)", lambda: ui.click(*L["type"](5)), SD(1, 1), 5)
    act("Side: solo (banda 2)", lambda: ui.click(*L["solo"]), SD(1, 11), 1)
    act("Side: solo, apagar", lambda: ui.click(*L["solo"]), SD(1, 11), 0)
    act("Side: armonicos 12 dB", lambda: ui.click(*L["harm"]), SD(1, 8), 1)
    ui.set(SD(1, 8), 0)
    kx, ky = L["knob"](0, 8)
    v = dragchk("Side: arrastrar Empuje lo sube", (kx, ky, kx, ky - 60), SD(1, 0), lambda a, b: b > a + 5, lambda: ui.set(SD(1, 0), 6))
    modos(0, 2, 2, 2, 2)
    # perillas cuyos sliders (70 a 116) eran antes numeros de botones
    for b in range(4):
        ui.set(10, b)
        for i, k in ((3, 4), (5, 6), (6, 7)):
            x_, y_ = L["knob"](i, 8); d = (1000, 0, 0, 0, 1000, 0, 100, 0)[k] if k != 7 else 0
            dragchk(f"Side banda {b + 1}: perilla {('Foco', 'Mezcla', 'Volumen')[(3, 5, 6).index(i)]}", (x_, y_, x_, y_ + 50), SD(b, k),
                    lambda a, c: c < a, lambda k=k, b=b, d=d: ui.set(SD(b, k), d))
    ui.set(10, 1); gx, gy = L["graph"]
    dragchk("Side: arrastrar la grafica sube su empuje", (gx, gy, gx, gy - 50), SD(1, 0), lambda a, b: b > a + 5, lambda: ui.set(SD(1, 0), 6))
    check("El mid de la banda 2 no cambio", [ui.param(B(1, k)) for k in (0, 1, 4, 6, 7, 8, 11, 12)] == [6, 0, 1000, 100, 0, 0, 0, 0])
    ui.shot(ui.OUT / "ui_5_side.png", wid)
    ui.click(*L["copy"]); d = ui.dump()
    check("Copiar a Mid: los 13 ajustes iguales", all(d[B(1, k)] == d[SD(1, k)] for k in range(13)) and d[B(1, 1)] == 5)
    act("Mid: elegir", lambda: ui.click(*L["mid"]), 64, 0)
    act("Mid: tipo Cinta", lambda: ui.click(*L["type"](1)), B(1, 1), 1)
    check("El side sigue en Fuzz", ui.param(SD(1, 1)) == 5)
    ui.click(*L["copy"]); d = ui.dump()
    check("Copiar a Side: los 13 ajustes iguales", all(d[B(1, k)] == d[SD(1, k)] for k in range(13)) and d[SD(1, 1)] == 1)
    ui.set(64, 1)
    act("L / R: vuelve", lambda: ui.click(*L["lr"]), 118, 1)
    check("L / R: la pantalla vuelve a los ajustes de siempre", ui.param(64) == 0)
    # ---- cada banda con su modo
    modos(0, 0, 0, 0, 0); ui.set(64, 0); ui.set(10, 0); act("Banda 1: Mid / Side", lambda: ui.click(*L["ms"]), 117, 2)
    ui.set(10, 2); act("Banda 3: L / R", lambda: ui.click(*L["lr"]), 119, 1)
    check("El caso reportado: la banda 1 sigue en Mid / Side", ve() == [0, 2, 0, 1, 0], ve())
    ui.set(10, 3); ui.click(*L["ms"]); [ui.set(n, v) for n, v in ((SD(0, 12), 0), (SD(3, 12), 0), (B(3, 12), 1), (SD(3, 0), 18), (B(1, 12), 0), (64, 1))]
    time.sleep(1); ui.shot(ui.OUT / "ui_7_mezcla.png", wid); ui.set(10, 1); time.sleep(1); ui.shot(ui.OUT / "ui_8_mezcla_lr.png", wid)
    act("En una banda L / R las perillas son las normales aunque la pantalla este en Side", lambda: ui.click(*L["type"](3)), B(1, 1), 3)
    modos(1, 0, 0, 0, 0); ui.set(10, 1); ui.click(*L["lr"]); check("Proyecto de la 2.1 en Mid / Side: pasar la banda 2 a L / R no toca las demas", ve() == [1, 0, 1, 0, 0], ve())
    ui.click(*L["ms"], shift=True); check("Shift+clic: las 4 en Mid / Side", ve() == [1, 2, 2, 2, 2], ve())
    ui.click(*L["lr"], shift=True); check("Shift+clic: las 4 en L / R", ve() == [1, 1, 1, 1, 1], ve())
    ui.set(9, 24); check("Un preset vuelve a Como el general", ve() == [1, 0, 0, 0, 0], ve()); ui.set(9, 23); check("Por defecto: todo L / R", ve() == [0, 0, 0, 0, 0], ve())
    # ---- presets: abrir el menu y elegir la fila 1 (la 0 es el titulo) con un clic
    state(1, 0); ui.set(B(0, 8), 0); ui.set(B(1, 12), 0)
    if ui.SIM: ui.set(9, 1); print("    menu de presets: solo con --mouse (aqui se carga por el slider)")
    else: check("Presets: se abre el menu", ui.menu_pick(*L["presets"], 1))
    v = ui.param(1); check("Presets: 'Pies en la arena' pone 2 bandas", v == 2, f"{v:g}")
    check("Preset: banda 1 en solo armonicos 12 dB", ui.param(B(0, 8)) == 1, f"{ui.param(B(0, 8)):g}")
    check("Preset: banda 2 en bypass", ui.param(B(1, 12)) == 1, f"{ui.param(B(1, 12)):g}")
    check("Preset: cruce 150 Hz, asimetria 0.4", ui.param(2) == 150 and abs(ui.param(B(0, 2)) - 0.4) < 1e-6)
    ui.shot(ui.OUT / "ui_5_preset.png", wid)
    # ---- con armonicos la banda muestra 9 perillas: pasa-altos y nivel de armonicos
    L = ui.layout(2)
    kx, ky = L["knob"](5, 9)
    dragchk("Pasa-altos de los armonicos: arrastrar arriba lo sube", (kx, ky, kx, ky - 30), B(0, 9), lambda a, b: b > a)
    # ---- bajar a 1 banda con la banda 2 en pantalla: queda la 1
    state(2, 1)
    act("Bandas: 1 (con la banda 2 en pantalla)", lambda: ui.click(*L["nbands"](0)), 1, 1)
    L = ui.layout(1)
    kx, ky = L["knob"](0, 9)
    dragchk("Con 1 banda la perilla Empuje mueve la banda 1", (kx, ky, kx, ky - 40), B(0, 0), lambda a, b: b > a)
    ui.shot(ui.OUT / "ui_6_fin.png", wid)
finally:
    ui.stop()
print(f"\nclics perdidos y repetidos: {lost}\nFALLAS: {fails}")
sys.exit(1 if fails else 0)
