<!-- en -->
# Nube Satura

A free multiband saturator for [REAPER](https://www.reaper.fm), written as a JSFX (macOS / Windows / Linux), part of
the [Nube plugins](https://github.com/KevinMeneses/nube-plugins).

![Nube Satura](docs/captura.png)

Splits the signal into **1 to 4 bands** (Linkwitz-Riley 24 dB/oct crossovers, draggable on the band map; unsaturated,
the bands add back to a flat response) and saturates each one on its own. Seven curves: soft (tanh), tape, tube,
hard, **overdrive** (asymmetric pedal clipping), **fuzz** (near-square clipping plus rectification) and **foldback**
(the wave folds over itself). Per band: drive up to **+48 dB**, asymmetry (even harmonics), **1 to 3 stages** in
series, a **focus** EQ that boosts a frequency before the curve and removes it after (so that zone breaks up first
without changing the clean tone), mix, level, solo, bypass and a **harmonics only** option (adds just what the
saturation creates, without the fundamental: an 808 is heard on a phone while the sub stays untouched). Optional
automatic gain compensation, 4x or 8x internal oversampling (33 samples of latency). 31 presets for 808s, bass, vocals,
drums, master, multiband, overdrive, mid/side and parametric.

**Parametric mode** (2.3): instead of adjacent bands, place up to 4 points on a live spectrum, like in an EQ. Each point
saturates only its zone (bell, lows or highs) and everything else passes untouched. Height is how much it saturates, not gain.

**Mid/Side**, per band (2.2: each band can be L/R or Mid/Side on its own): a Mid/Side band gets a second full set of settings for the sides, so the
center can stay clean while the sides go through tape, or the other way around. The same knobs show the mid or the side,
and one button copies a band's settings to the other channel. Whatever you do to the sides never changes the mono sum.
Projects saved with 2.0, 2.1 or 2.2 sound the same.

Version 2.0 replaces the three modes of 1.x: *sub harmonics* is now a preset (two bands, the low one in harmonics
only), and *old radio / lo-fi* will move to its own plugin (Nube Lofi). Projects saved with 1.x do not load their
settings into 2.0.

**Install** — with [ReaPack](https://reapack.com): *Extensions → ReaPack → Import repositories*, paste
`https://github.com/KevinMeneses/nube-plugins/raw/main/index.xml`, then install **Nube Satura**. Or copy
`nube_satura.jsfx` into `REAPER/Effects/Nube Satura/` (on macOS `./install.sh` links it). It shows up as
**JS: Nube Satura**. The interface is in Spanish.

**How it was made** — designed and built with [Claude Code](https://claude.com/claude-code). Since an AI can't
listen, every feature is verified by rendering test cases inside REAPER and comparing them sample by sample with a
numpy model of the same algorithm and with theory, and the aliasing is measured (`tests/run.sh`).

**License** — GPL-3.0-or-later (see `LICENSE`).

---

## Español
Saturador multibanda para REAPER (JSFX, macOS/Windows/Linux), hermano de [Nube Clip](https://github.com/KevinMeneses/nube-clip)
y los demás Nube.

### Bandas
De 1 a 4. Con 1, toda la señal pasa junta. Con más, cruces Linkwitz-Riley de 4º orden (SVF trapezoidal, como Nube
Transient) en árbol, con pasa-todos que alinean la fase de las otras bandas: sin saturar, la suma es la señal original
con la fase girada y la magnitud plana. Los cortes se arrastran en el mapa de bandas (arriba de la gráfica). Cada banda
tiene su empuje, tipo, asimetría, etapas, foco, mezcla, volumen, solo, bypass y "solo armónicos".

### Curvas (pendiente 1 en el centro: el nivel bajo no cambia)
| Tipo | Curva | Carácter |
|---|---|---|
| Suave | tanh | impares; la *Asimetría* agrega pares |
| Cinta | x / √(1 + x²) | comprime antes y redondea más suave |
| Válvula | la de cinta corrida 0.35 | asimétrica de por sí: 2º armónico desde poco empuje |
| Duro | x / (1 + x⁶)^(1/6) | recorte casi duro, sin esquina |
| Overdrive | arriba x / (1 + x⁴)^(1/4) hasta 1, abajo 0.6·tanh(x / 0.6) | recorte asimétrico de pedal |
| Fuzz | recorte de orden 8 + 0.35 × rectificado suave | casi cuadrado, con octava arriba |
| Foldback | sin(x) | la onda se dobla: armónicos metálicos; con mucho empuje pliega a propósito |

Ninguna tiene esquinas: un recorte duro de verdad genera armónicos que bajan tan lento que aunque se sature a 4x u 8x
vuelven plegados. El rectificado del fuzz usa √(x² + 0.09) − 0.3 en vez de |x| por lo mismo.

### Empuje, etapas, foco y compensación de volumen
- **Empuje** hasta +48 dB. La salida se divide por el empuje (el nivel bajo queda igual y los picos se aplastan), así
  que sin compensación, mucho empuje baja el volumen.
- **Compensar volumen** (arriba, prendido por defecto): para cada banda calcula cuánto baja un seno de −18 dBFS al
  pasar por la curva (con su empuje, asimetría y etapas) y lo devuelve. Es fija (no sigue a la señal), así que no
  bombea. No se aplica en "solo armónicos", donde el nivel lo pone *Armónicos*.
- **Etapas**: la señal pasa 1 a 3 veces por la curva, como pedales en cadena.
- **Foco**: un realce (campana) antes de la curva y el mismo en negativo después. La parte limpia sale igual; lo que
  cambia es dónde satura primero (un overdrive con foco en 800–1500 Hz suena a pedal de guitarra).

### Solo armónicos
Satura la banda, le quita la fundamental con un pasa-altos (12 dB/oct, o 24 dB/oct Butterworth de 4º orden) y suma
solo esos armónicos a la banda original con el volumen de *Armónicos*. Es lo que hacía el modo "Armónicos del sub":
con la banda grave así y la de arriba en bypass, el sub queda igual y se le agrega lo que un parlante chico sí suena.

### Modo Paramétrico

![Modo Paramétrico](docs/captura_parametrico.png)

Con el botón **Parametrico** de arriba, en vez de bandas pegadas pones hasta 4 puntos sobre el espectro en vivo, como en un EQ.
Cada punto toma su zona, la satura y suma solo la diferencia: salida = entrada + Σ (zona saturada − zona). Lo que no toca ningún
punto pasa intacto, sin el giro de fase de los cortes, y los puntos se pueden cruzar.
- **Doble clic** = punto nuevo; doble clic en un punto = quitarlo. **Arrastrar** a los lados = frecuencia; arriba = empuje (Shift =
  solo el empuje). **Rueda** = ancho. La altura es cuánto satura, no cuánto volumen sube.
- **Formas**: Campana, Graves (todo lo de abajo) y Agudos (todo lo de arriba). El ancho solo cuenta en Campana.
- Cada punto tiene su tipo, empuje, asimetría, etapas, mezcla, volumen, solo armónicos, solo, bypass y su L/R o Mid/Side (centro y
  lados comparten frecuencia, ancho y forma). No usa *Foco*: el punto ya elige la zona.
- **Solo** deja oír únicamente la zona del punto, ya saturada. Para oír solo lo que cambia está *Escuchar cambios*.
- Bandas y Paramétrico guardan ajustes separados: pasar de uno a otro no borra nada.

### Mid/Side
El botón **L / R | Mid / Side** (a la derecha de los tipos) cambia qué se satura **en la banda en pantalla**; cada banda tiene su
propio modo (2.2) y **Shift+clic** lo pone en todas. En L/R los dos canales pasan por los
mismos ajustes. En Mid/Side el plugin separa el centro, M = (L + R) / 2, y los lados, S = (L − R) / 2, satura cada uno con
sus ajustes y al final vuelve a L = M + S, R = M − S.
- Cada banda tiene los 13 ajustes repetidos para el side: tipo, empuje, asimetría, etapas, foco, mezcla, volumen, solo
  armónicos (con su pasa-altos y su nivel), solo y bypass. Las bandas, los cortes, el oversampling, *Compensar volumen* y
  *Salida* son comunes.
- **Mid | Side** elige qué canal muestran las perillas. **Copiar a Side / Copiar a Mid** pasa los ajustes de la banda en
  pantalla al otro canal.
- El side arranca en bypass: al cambiar a Mid/Side primero solo se satura el centro.
- En el mapa, la banda elegida muestra el canal en pantalla; las demás dicen qué canales saturan (MID, SIDE, MID + SIDE, o
  BYPASS si ninguno) o L/R si alguna otra está en Mid/Side.
- En los sliders de REAPER, *Banda N: estereo* en "Como el general" sigue a *Estereo general* (el ajuste único de la 2.1): así
  los proyectos viejos suenan igual. Los botones siempre ponen el modo de la banda.
- Lo que se le haga al side no cambia la suma mono: en un parlante mono solo se oye el mid.

### Oversampling
4x u 8x propio, por banda, en etapas de 2x con filtros de medio-banda de fase lineal (51 coeficientes a 96 kHz: plano
hasta 20 kHz, −64 dB desde 28 kHz; 23 y 15 coeficientes a 192 y 384 kHz). La parte lineal pasa intacta y solo el
residuo de la curva se filtra y se baja. Latencia 33 muestras (0.7 ms a 48 kHz) con los dos; REAPER la compensa.

## Instalar

```sh
./install.sh
```

Crea un enlace en `~/Library/Application Support/REAPER/Effects/Nube Satura/`. En REAPER aparece como **JS: Nube Satura**.

## Cómo se usa

Elige cuántas bandas, mueve los cortes en el mapa, elige una banda (en el mapa o con sus botones), su tipo, y sube el
**Empuje**. **Escuchar cambios** deja sonar solo lo que el plugin agrega; **Solo** escucha una banda.
En un 808: preset "808 - que se oiga en el celular", y ajusta el corte y el pasa-altos un poco arriba de la nota más
grave.

| Acción | Cómo |
|---|---|
| Empuje de la banda | Perilla o **arrastra arriba/abajo en la gráfica** |
| Cortes entre bandas | Arrastra las líneas del mapa de bandas; doble clic = valor por defecto |
| Elegir banda | Clic en su zona del mapa o en su botón |
| Perillas | Arrastra arriba/abajo o usa la rueda; **Shift** = fino; **doble clic** = valor por defecto |
| Mid/Side (por banda) | Botones a la derecha de los tipos: *L / R* o *Mid / Side* (Shift+clic = todas las bandas); luego *Mid*, *Side* y *Copiar* |
| Puntos (Paramétrico) | Doble clic = poner o quitar; arrastrar = frecuencia y empuje; rueda = ancho |
| Oversampling | Botón de arriba: sin / 4x / 8x |
| Presets | Botón *Presets* o clic derecho en la gráfica |
| Reiniciar máximos | Clic en los medidores |

## Presets

| Preset | Qué hace |
|---|---|
| Pies en la arena - kick largo | 2 bandas, corte 150: la grave suave +6, asimetría 0.4, solo armónicos 12 dB/oct desde 90 Hz (lo de `claude_sub_sat`) |
| 808 - que se oiga en el celular | Corte 140, válvula +12, pasa-altos 100 Hz 24 dB/oct, armónicos +7 |
| 808 drill - armonicos fuertes | Corte 150, duro +12, pasa-altos 110, armónicos +6 |
| 808 reggaeton / dembow - calido | Corte 140, válvula +9, pasa-altos 90, armónicos −2 |
| Bajo / reese - presencia | Corte 250, cinta +9, pasa-altos 150 |
| Bus de bajos (kick + 808) | Corte 130, cinta +8, pasa-altos 100, armónicos −1 |
| Master - cinta suave | 1 banda, cinta +3 |
| Master lo-fi / chill | Cinta +8, mezcla 60 % |
| Voz rap - valvula | Válvula +6, mezcla 40 % |
| Voz drill - agresiva | Duro +12, mezcla 30 % |
| Bus de bateria - cinta | Cinta +6, mezcla 70 % |
| Snare / clap - crunch | Duro +9, mezcla 50 % |
| Melodia - calidez | Válvula +4 |
| 808 - grave limpio / medios rotos | 2 bandas, corte 100: grave intacto; arriba overdrive +24 con foco en 800 Hz |
| 808 rage - distorsion total | 2 bandas, corte 120: grave cinta +6; arriba fuzz +30, 2 etapas, foco 1.2 kHz |
| 808 rage - foldback | 2 bandas, corte 120: grave cinta +3; arriba foldback +18, mezcla 80 % |
| Voz - cuerpo limpio / presencia saturada | 2 bandas, corte 2 kHz: abajo intacto; arriba válvula +12, mezcla 50 % |
| Voz distorsionada | Overdrive +30, 2 etapas, foco 1.5 kHz +9 |
| Guitarra / synth sucio | Fuzz +24, foco 800 Hz +6 |
| Overdrive - pedal | Overdrive +24, asimetría 0.1, foco 900 Hz +6 |
| Fuzz - total | Fuzz +36, 2 etapas |
| Master multibanda - pegamento | 4 bandas (120 / 1000 / 6000): cinta y válvula suaves, mezclas de 60 a 100 % |
| Master - centro limpio / lados cinta | Mid/Side, corte 250: mid intacto; side cinta +20 con foco en 2.5 kHz |
| Synth ancho - lados sucios | Mid/Side, corte 250: mid válvula +4; side overdrive +28, foco 1.8 kHz, mezcla 65 % |
| Bus de bateria - centro pegado / aire a los lados | Mid/Side, corte 3 kHz: mid cinta +6 / +3; side solo arriba, válvula +24, mezcla 70 % |
| Voces dobladas - lados valvula | Mid/Side, corte 300: mid intacto; side válvula +24, foco 2.5 kHz, mezcla 70 % |
| Parametrico: voz - presencia | Campana 3.2 kHz válvula +20 al 60 %; agudos desde 9 kHz, cinta +14 al 50 % |
| Parametrico: 808 - medios que se oyen | Graves hasta 100 Hz en solo armónicos (válvula +12); campana 700 Hz overdrive +18 al 70 % |
| Parametrico: master - brillo en los lados | Agudos desde 5 kHz, solo en los lados: cinta +26 al 80 % |
| Parametrico: bateria - cuerpo y aire | Campana 200 Hz cinta +12 al 80 %; agudos desde 7 kHz: centro cinta +6, lados válvula +20 |
| Por defecto | 1 banda, suave +6, 4x, volumen compensado |

## Pruebas

`tests/run.sh` (REAPER + Python con numpy, scipy y soundfile). Abre un REAPER **propio** (`-newinst`), así que no toca
el que está abierto; desde un worktree prueba un enlace aparte (`Effects/Nube Satura Dev`) y lo borra al terminar.
`tests/run.sh perf` mide el CPU; `tests/run.sh var` compara variantes rápido (`tests/perf_var.lua`).

- **Contra un modelo en numpy** del mismo algoritmo (`tests/proto.py`), muestra a muestra: las 7 curvas, sin OS / 4x /
  8x, 2, 3 y 4 bandas (con los cortes desordenados), etapas, foco, sin compensación, solo, escuchar cambios, solo
  armónicos 12 y 24 dB/oct y los presets: peor diferencia −150 dB.
- **Mid/Side**: contra el modelo con ajustes distintos en cada canal (sin OS, 4x, 8x, 4 bandas, foco, armónicos, solo y
  escuchar cambios). Todo en bypass = entrada (−300 dB); un 808 mono sale igual que en L/R aunque el side sature a +36 dB;
  saturar el side no cambia la suma mono (−163 dB). El estado guardado con la 2.0 carga sin diferencias.
- **Modo por banda**: bandas L/R y Mid/Side mezcladas contra el modelo (con solo, escuchar cambios, foco y armónicos): −157 dB
  o menos. `tests/compat.sh` pasa 9 estados guardados de la 2.1 a esta versión: la diferencia no llega a −160 dB.
- **Paramétrico**: contra el modelo con 1 a 4 puntos cruzados, Mid/Side, solo y escuchar cambios: −156 dB o menos; sin puntos =
  entrada (−300 dB). `tests/ui_param.py` prueba los puntos con un mouse simulado.
- **Cruces**: 4 bandas en bypass = entrada con la misma energía (±0.01 dB) y respuesta plana (el modelo con un impulso:
  0.000 dB de desvío).
- **La fundamental no se toca**: seno de 50 Hz, solo armónicos 24 dB/oct con +12 dB: la fundamental cambia +0.07 dB;
  armónicos 2º −28, 3º −22 dB. Con 808 reales (F#1 y A1) y el preset "808 - que se oiga en el celular": +5.6 dB por
  encima de 150 Hz (lo que suena en un celular), +0.09 dB bajo 80 Hz.
- **Aliasing** (tono de 7019 Hz a −6 dBFS, energía que no es armónico entre 20 Hz y 20 kHz, bajo la fundamental):

  | Tipo | +9 dB sin OS | +9 dB 4x | +18 dB 8x |
  |---|---|---|---|
  | Suave | −35.8 | −112.0 | −96.0 |
  | Cinta | −32.0 | −109.0 | −95.9 |
  | Válvula | −27.2 | −95.2 | −91.5 |
  | Duro | −39.3 | −112.5 | −91.2 |
  | Overdrive | −28.0 | −87.9 | −84.4 |
  | Fuzz | −26.2 | −92.2 | −83.3 |
  | Foldback | −52.1 | −122.5 | −69.3 |

  El rectificado del fuzz con una curva de 0.1 de ancho plegaba a −69 dB aun a 8x; con 0.3 baja a −92 / −83 dB y el
  carácter casi no cambia (2º armónico −27 → −28 dB). El foldback con +18 dB pliega a propósito. En música (premaster
  de Nube baja, duro +12 dB) contra los mismos filtros con la curva evaluada a 32x: aliasing −81 dB bajo la señal sin
  oversampling, −115 dB con 4x.
- **Presets** con música: picos de −20 a −11 dBFS y volumen entre −1.7 y +2 LUFS de la entrada (con la compensación).
- Latencia compensada con y sin oversampling y con 4 bandas a 8x (la ráfaga empieza en la muestra 48000 exacta); mezcla
  0 = entrada exacta (−300 dB).
- CPU (% de un núcleo por instancia; `tests/run.sh var`, 2 instancias, 30 s): 1 banda 4x 2.5 %, 1 banda duro con 3
  etapas 8x 14 %, 4 bandas 4x 15 %, 4 bandas 8x 26 %, 4 bandas fuzz con 3 etapas y foco 8x 63 %. Paramétrico a 4x: 1 punto 3.6 %, 4 puntos 14.5 %. Cada banda tiene su
  propio oversampling: con muchas bandas, mejor 4x. Mid/Side cuesta lo mismo que L/R
  (4 bandas 4x: 15.7 % contra 15.5 %). (Con un solo filtro Kaiser y bucles eran 5.5 / 22 / 26 / 53 / 90 %.)
- `tests/ui_test.py`: la interfaz en un REAPER propio, con un mouse simulado que no mueve el tuyo (`--mouse` usa el de verdad y
  además prueba el menú de presets): cantidad de bandas, pestañas y mapa, los 7 tipos, solo / bypass / armónicos, perillas
  (arrastrar, doble clic, rueda), la gráfica y los cruces (con tope), oversampling, escuchar cambios, compensar volumen, Mid/Side
  (perillas del side en las 4 bandas, copiar) y el modo de cada banda; cada acción se verifica leyendo los sliders.

Los casos con música usan grabaciones propias que no están en el repo (`tests/signals/`, las crea
`tests/make_signals.py` desde el premaster de Nube baja y la librería de 808); sin ellas esos casos no se pueden correr.

## Detalles técnicos

- Cadena por banda: [foco +] → empuje → curva × etapas (directa o a 4x/8x) → ÷ empuje × compensación → [foco −] →
  [solo armónicos: pasa-altos → suma a la banda] / [mezcla, con quita-continua de 10 Hz si la curva es asimétrica] →
  volumen. Cada banda Mid/Side se codifica después de los cruces y se decodifica al sumarla. Las bandas se suman (las que están en solo, si hay alguna) → salida.
- Cruces de 4 bandas: corte del medio primero; los graves pasan por el pasa-todo del corte alto y los agudos por el del
  corte bajo antes de partirse, así las cuatro quedan con la misma fase.
- Oversampling: r = u − curva(u) con u = la señal subida a L x en etapas de 2x (medio-banda: la mitad de los
  coeficientes es cero y una de cada dos muestras subidas es la entrada misma); r se retrasa (10 muestras a 192 kHz con
  4x, 6 a 384 kHz con 8x, para que la latencia sea 33 en los dos), se filtra y se baja, y la salida es la señal
  retrasada 33 muestras menos r. Cada banda tiene su historial; una banda en bypass no gasta CPU (solo su retraso). Los
  filtros van escritos enteros (sin `loop()`, que en EEL2 cuesta mucho más) con los coeficientes de `tests/proto.py`:
  lo genera `tests/gen_os.py`.
- REAPER vuelve a correr `@init` al dar play o renderizar sin borrar las variables: el estado del audio se pone a cero
  ahí.
- EEL2 no distingue mayúsculas de minúsculas en los nombres (`_B` y `_b` son la misma variable) y la gráfica corre en
  otro hilo con las mismas globales: las temporales del audio llevan el prefijo `a_` y las de la interfaz `_`.
