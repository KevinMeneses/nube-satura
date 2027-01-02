-- Carga Nube Satura en una pestaña nueva, renderiza cada caso y cierra la pestaña.
-- Uso: tests/run.sh (abre un REAPER propio con -newinst; escribe tests/out/*.wav y tests/out/log.txt)
local ROOT = debug.getinfo(1, "S").source:match("^@(.*)/[^/]*$")
local OUT = ROOT .. "/out"
local ff = io.open(OUT .. "/fx.txt"); local FX = ff and ff:read("l") or "JS:Nube Satura/nube_satura.jsfx"; if ff then ff:close() end
local PRESET = 9
os.execute('mkdir -p "' .. OUT .. '"')
local logf = io.open(OUT .. "/log.txt", "w")
local function log(...) local t = {} for _, v in ipairs({...}) do t[#t+1] = tostring(v) end logf:write(table.concat(t, " "), "\n") logf:flush() end
local function B(b, k) return 11 + 13 * b + k end
local function S(b, k) return 65 + 13 * b + k end   -- los del side

local function Q(p, k) return 122 + 4 * p + k end   -- los del punto p
local function PB(p, k) return 138 + 13 * p + k end local function PS(p, k) return 190 + 13 * p + k end

-- {nombre, señal, parámetros (número de slider = valor), segundos}
local CASES = {
  -- contra el modelo en numpy
  {"m1_off_t3", "music.wav", {[5] = 0, [B(0, 0)] = 18, [B(0, 1)] = 3}, 8},
  {"m8_fold", "music.wav", {[5] = 2, [B(0, 0)] = 24, [B(0, 1)] = 6}, 8},
  {"m_stages", "music.wav", {[B(0, 0)] = 24, [B(0, 1)] = 4, [B(0, 2)] = 0.2, [B(0, 3)] = 3}, 8},
  {"m_foco", "music.wav", {[B(0, 0)] = 18, [B(0, 1)] = 5, [B(0, 4)] = 1200, [B(0, 5)] = 9}, 8},
  {"m_noauto", "music.wav", {[8] = 0, [B(0, 0)] = 30, [B(0, 1)] = 1, [B(0, 6)] = 60}, 8},
  {"m_b2", "music.wav", {[1] = 2, [2] = 200, [B(0, 0)] = 12, [B(0, 1)] = 2, [B(1, 0)] = 18, [B(1, 1)] = 3, [B(1, 6)] = 60, [B(1, 7)] = -3}, 8},
  {"m_b3", "music.wav", {[1] = 3, [2] = 2500, [3] = 150, [B(0, 0)] = 9, [B(0, 1)] = 1, [B(1, 0)] = 20, [B(1, 1)] = 4,
                         [B(2, 0)] = 12, [B(2, 1)] = 0, [B(2, 2)] = 0.3}, 8},
  {"m_b4", "music.wav", {[1] = 4, [2] = 120, [3] = 1000, [4] = 6000, [5] = 2, [B(0, 0)] = 12, [B(0, 1)] = 1,
                         [B(1, 0)] = 24, [B(1, 1)] = 5, [B(1, 3)] = 2, [B(2, 12)] = 1, [B(3, 0)] = 15, [B(3, 1)] = 6}, 8},
  {"m_solo", "music.wav", {[1] = 3, [2] = 200, [3] = 3000, [B(1, 0)] = 18, [B(1, 1)] = 4, [B(1, 11)] = 1}, 8},
  {"m_delta", "music.wav", {[1] = 2, [2] = 300, [6] = 1, [B(0, 0)] = 12, [B(1, 0)] = 12, [B(1, 1)] = 3}, 8},
  {"m_harm12", "808.wav", {[1] = 2, [2] = 150, [B(0, 0)] = 12, [B(0, 1)] = 2, [B(0, 8)] = 1, [B(0, 9)] = 90, [B(0, 10)] = 3, [B(1, 12)] = 1}, 8},
  {"m_harm24", "808.wav", {[1] = 2, [2] = 120, [5] = 0, [B(0, 0)] = 12, [B(0, 1)] = 3, [B(0, 2)] = 0.2, [B(0, 8)] = 2, [B(0, 9)] = 100, [B(1, 12)] = 1}, 8},
  -- Mid/Side contra el modelo: curvas distintas por canal, foco, armonicos, bypass y solo cruzados
  {"ms_1", "music.wav", {[63] = 1, [B(0, 0)] = 12, [B(0, 1)] = 1, [S(0, 12)] = 0, [S(0, 0)] = 20, [S(0, 1)] = 5, [S(0, 3)] = 2}, 8},
  {"ms_off_os", "music.wav", {[63] = 1, [5] = 0, [B(0, 0)] = 18, [B(0, 1)] = 3, [S(0, 12)] = 0, [S(0, 0)] = 12, [S(0, 1)] = 2, [S(0, 2)] = 0.3}, 8},
  {"ms_foco8", "music.wav", {[63] = 1, [5] = 2, [B(0, 0)] = 18, [B(0, 1)] = 4, [B(0, 4)] = 900, [B(0, 5)] = 6, [S(0, 12)] = 0, [S(0, 0)] = 15,
                             [S(0, 1)] = 6, [S(0, 4)] = 3000, [S(0, 5)] = -6, [S(0, 6)] = 50, [S(0, 7)] = 3}, 8},
  {"ms_b4", "music.wav", {[63] = 1, [1] = 4, [2] = 120, [3] = 1000, [4] = 6000, [7] = -2, [B(0, 8)] = 2, [B(0, 0)] = 12, [B(1, 12)] = 1, [B(2, 0)] = 9,
                          [B(3, 1)] = 1, [S(1, 12)] = 0, [S(1, 0)] = 18, [S(1, 1)] = 4, [S(2, 12)] = 0, [S(2, 8)] = 1, [S(2, 0)] = 12, [S(2, 9)] = 1500, [S(2, 10)] = 4,
                          [S(3, 12)] = 0, [S(3, 0)] = 24, [S(3, 1)] = 1, [S(3, 6)] = 60}, 8},
  {"ms_solo", "music.wav", {[63] = 1, [1] = 2, [2] = 800, [B(0, 0)] = 12, [S(1, 12)] = 0, [S(1, 0)] = 18, [S(1, 11)] = 1}, 8},
  {"ms_delta", "music.wav", {[63] = 1, [6] = 1, [1] = 2, [2] = 300, [B(0, 0)] = 12, [S(1, 12)] = 0, [S(1, 0)] = 18}, 8},
  -- cada banda con su modo (117 + banda: 1 = L/R, 2 = Mid/Side)
  {"mb_b4", "music.wav", {[1] = 4, [2] = 120, [3] = 1000, [4] = 6000, [7] = -2, [118] = 2, [119] = 1, [120] = 2, [B(0, 0)] = 12, [B(0, 1)] = 1, [B(1, 0)] = 9, [B(1, 4)] = 900, [B(1, 5)] = 6,
                          [S(1, 12)] = 0, [S(1, 0)] = 20, [S(1, 1)] = 5, [B(2, 0)] = 15, [B(2, 1)] = 4, [S(2, 12)] = 0, [S(2, 0)] = 40, [B(3, 12)] = 1, [S(3, 12)] = 0, [S(3, 0)] = 24, [S(3, 1)] = 2, [S(3, 6)] = 60}, 8},
  {"mb_gral", "music.wav", {[63] = 1, [1] = 3, [2] = 200, [3] = 3000, [5] = 0, [117] = 1, [B(0, 0)] = 12, [B(0, 1)] = 2, [S(1, 12)] = 0, [S(1, 8)] = 1, [S(1, 0)] = 12, [S(1, 9)] = 900, [S(2, 12)] = 0, [S(2, 0)] = 18}, 8},
  {"mb_solo", "music.wav", {[1] = 3, [2] = 200, [3] = 3000, [5] = 2, [118] = 2, [B(0, 11)] = 1, [B(0, 0)] = 12, [S(0, 11)] = 1, [S(1, 12)] = 0, [S(1, 0)] = 18, [S(1, 11)] = 1, [S(2, 11)] = 1}, 8},
  {"mb_delta", "music.wav", {[1] = 2, [2] = 500, [6] = 1, [117] = 2, [B(0, 0)] = 12, [S(0, 12)] = 0, [S(0, 0)] = 15, [B(1, 0)] = 12, [B(1, 1)] = 3}, 8},
  {"mb_null", "music.wav", {[1] = 1, [117] = 2, [B(0, 12)] = 1}, 8},
  {"mb_todas", "music.wav", {[1] = 4, [2] = 120, [3] = 1000, [4] = 6000, [7] = -2, [117] = 2, [118] = 2, [119] = 2, [120] = 2, [B(0, 8)] = 2, [B(0, 0)] = 12, [B(1, 12)] = 1, [B(2, 0)] = 9,
                          [B(3, 1)] = 1, [S(1, 12)] = 0, [S(1, 0)] = 18, [S(1, 1)] = 4, [S(2, 12)] = 0, [S(2, 8)] = 1, [S(2, 0)] = 12, [S(2, 9)] = 1500, [S(2, 10)] = 4,
                          [S(3, 12)] = 0, [S(3, 0)] = 24, [S(3, 1)] = 1, [S(3, 6)] = 60}, 8},
  -- modo Parametrico (121); punto p: Q(p, 0 activo, 1 frecuencia, 2 ancho, 3 forma)
  {"pq_uno", "music.wav", {[121] = 1, [Q(0, 0)] = 1, [Q(0, 1)] = 800, [Q(0, 2)] = 1, [PB(0, 0)] = 24, [PB(0, 1)] = 4, [PB(0, 5)] = 9}, 8},
  {"pq_cuatro", "music.wav", {[121] = 1, [1] = 2, [5] = 2, [7] = -2, [Q(0, 0)] = 1, [Q(0, 1)] = 120, [Q(0, 3)] = 1, [PB(0, 0)] = 12, [PB(0, 1)] = 1, [Q(1, 0)] = 1, [Q(1, 1)] = 900, [Q(1, 2)] = 2, [PB(1, 0)] = 18, [PB(1, 1)] = 5,
                              [Q(2, 0)] = 1, [Q(2, 1)] = 1400, [Q(2, 2)] = 0.5, [243] = 1, [244] = 1, [PS(1, 12)] = 0, [PS(1, 0)] = 24, [PS(1, 1)] = 2, [PB(2, 12)] = 1, [PS(2, 12)] = 0, [PS(2, 0)] = 30, [PS(2, 7)] = 3,
                              [Q(3, 0)] = 1, [Q(3, 1)] = 5000, [Q(3, 3)] = 2, [PB(3, 0)] = 15, [PB(3, 1)] = 2, [PB(3, 6)] = 50}, 8},
  {"pq_sin_os", "music.wav", {[121] = 1, [5] = 0, [Q(3, 0)] = 1, [Q(3, 1)] = 15000, [Q(3, 2)] = 3, [PB(3, 0)] = 20, [PB(3, 8)] = 1, [PB(3, 9)] = 1000, [Q(1, 0)] = 1, [PB(1, 0)] = 12}, 8},
  {"pq_solo", "music.wav", {[121] = 1, [Q(0, 0)] = 1, [PB(0, 0)] = 12, [Q(1, 0)] = 1, [PB(1, 0)] = 18, [PB(1, 11)] = 1, [PB(2, 11)] = 1}, 8},
  {"pq_delta", "music.wav", {[121] = 1, [6] = 1, [Q(1, 0)] = 1, [PB(1, 0)] = 18, [PB(1, 1)] = 1}, 8},
  {"pq_null", "music.wav", {[121] = 1, [1] = 4, [B(0, 0)] = 30, [B(1, 11)] = 1, [63] = 1, [117] = 2}, 8},
  {"pq_null_byp", "music.wav", {[121] = 1, [Q(0, 0)] = 1, [Q(1, 0)] = 1, [PB(0, 12)] = 1, [PB(1, 6)] = 0, [PB(1, 0)] = 30}, 8},
  {"pq_bandas", "music.wav", {[Q(0, 0)] = 1, [PB(0, 0)] = 40, [PB(0, 11)] = 1, [242] = 1, [B(0, 0)] = 12}, 8},
  {"alias_pq", "s7019_m6.wav", {[121] = 1, [8] = 0, [Q(0, 0)] = 1, [Q(0, 1)] = 7019, [PB(0, 0)] = 9, [PB(0, 1)] = 3}},
  {"pq_latency", "burst.wav", {[121] = 1, [Q(1, 0)] = 1}},
  -- Mid/Side, teoria
  {"ms_null", "music.wav", {[63] = 1, [B(0, 12)] = 1}, 8},
  {"ms_mono_ms", "808.wav", {[63] = 1, [B(0, 0)] = 18, [B(0, 1)] = 5, [S(0, 12)] = 0, [S(0, 0)] = 36, [S(0, 1)] = 5, [S(0, 2)] = 0.4}, 8},
  {"ms_mono_lr", "808.wav", {[B(0, 0)] = 18, [B(0, 1)] = 5}, 8},
  {"ms_latency", "burst.wav", {[63] = 1, [5] = 2, [1] = 4, [S(0, 12)] = 0, [S(1, 12)] = 0, [S(2, 12)] = 0, [S(3, 12)] = 0}},
  -- teoria
  {"null_bypass4", "music.wav", {[1] = 4, [2] = 120, [3] = 1000, [4] = 6000, [B(0, 12)] = 1, [B(1, 12)] = 1, [B(2, 12)] = 1, [B(3, 12)] = 1}, 8},
  {"null_mix0", "music.wav", {[B(0, 0)] = 36, [B(0, 1)] = 5, [B(0, 6)] = 0}, 8},
  {"fund_24", "s50_m6.wav", {[1] = 2, [2] = 120, [B(0, 0)] = 12, [B(0, 2)] = 0.3, [B(0, 8)] = 2, [B(0, 9)] = 100, [B(1, 12)] = 1}},
  {"latency_os", "burst.wav", {[B(0, 0)] = 6}},
  {"latency_off", "burst.wav", {[B(0, 0)] = 6, [5] = 0}},
  {"latency_b4", "burst.wav", {[1] = 4, [B(0, 0)] = 6, [B(1, 0)] = 6, [B(2, 0)] = 6, [B(3, 0)] = 6, [5] = 2}},
  {"phone808", "808.wav", {[PRESET] = 2}},
  {"alias_music_off", "music.wav", {[5] = 0, [8] = 0, [B(0, 0)] = 12, [B(0, 1)] = 3}, 8},
  {"alias_music_os", "music.wav", {[5] = 1, [8] = 0, [B(0, 0)] = 12, [B(0, 1)] = 3}, 8},
}
for t = 0, 6 do
  CASES[#CASES + 1] = {"m1_t" .. t, "music.wav", {[B(0, 0)] = 12, [B(0, 1)] = t}, 8}
  for o = 0, 1 do
    CASES[#CASES + 1] = {"alias_7019_t" .. t .. "_os" .. o, "s7019_m6.wav", {[8] = 0, [B(0, 0)] = 9, [B(0, 1)] = t, [5] = o}}
  end
  CASES[#CASES + 1] = {"alias18_7019_t" .. t .. "_os2", "s7019_m6.wav", {[8] = 0, [B(0, 0)] = 18, [B(0, 1)] = t, [5] = 2}}
end
for p = 1, 31 do CASES[#CASES + 1] = {"preset" .. p, "music.wav", {[PRESET] = p}, 8} end
-- para escuchar los presets Mid/Side con su fuente (tests/make_fuentes_ms.py); solo con NUBE_CASE=demo. d = lo que agrega
for p, f in pairs({[24] = "f_master", [25] = "f_synth", [26] = "f_bateria", [27] = "f_voces"}) do
  CASES[#CASES + 1] = {"demo" .. p, f .. ".wav", {[PRESET] = p}}
  CASES[#CASES + 1] = {"demo" .. p .. "d", f .. ".wav", {[PRESET] = p, [6] = 1}}
end

reaper.Main_OnCommand(40859, 0) -- nueva pestaña
reaper.GetSetProjectInfo(0, "PROJECT_SRATE", 48000, true)
reaper.GetSetProjectInfo(0, "PROJECT_SRATE_USE", 1, true)
reaper.InsertTrackAtIndex(0, false); local tr = reaper.GetTrack(0, 0)
local item = reaper.AddMediaItemToTrack(tr)
local take = reaper.AddTakeToMediaItem(item)
reaper.SetMediaItemInfo_Value(item, "D_POSITION", 0)
-- solo algunos casos: tests/out/only.txt con patrones separados por comas (REAPER no ve las variables de la terminal)
local of = io.open(OUT .. "/only.txt"); local only = of and of:read("l") or nil; if of then of:close() end
log("fx", FX)

for _, c in ipairs(CASES) do
  local name, src, params, secs = c[1], c[2], c[3], c[4] or 30
  local sel = not only and not name:find("^demo")
  if only then for pat in only:gmatch("[^,]+") do if name:find(pat) then sel = true end end end
  if sel then
    local s = reaper.PCM_Source_CreateFromFile(ROOT .. "/signals/" .. src)
    reaper.SetMediaItemTake_Source(take, s)
    reaper.SetMediaItemInfo_Value(item, "D_LENGTH", math.min(reaper.GetMediaSourceLength(s), secs))
    reaper.SetMediaItemInfo_Value(item, "D_FADEINLEN", 0); reaper.SetMediaItemInfo_Value(item, "D_FADEOUTLEN", 0)
    reaper.UpdateItemInProject(item)
    while reaper.TrackFX_GetCount(tr) > 0 do reaper.TrackFX_Delete(tr, 0) end
    local fx = reaper.TrackFX_AddByName(tr, FX, false, -1)
    if fx < 0 then log("ERROR no cargó el FX", FX) break end
    if params[PRESET] then reaper.TrackFX_SetParam(tr, fx, PRESET - 1, params[PRESET]) end
    for s_, v in pairs(params) do
      if s_ ~= PRESET then reaper.TrackFX_SetParam(tr, fx, s_ - 1, v) end
    end
    local file = OUT .. "/" .. name .. ".wav"
    os.remove(file)
    reaper.GetSetProjectInfo(0, "RENDER_SETTINGS", 0, true)
    reaper.GetSetProjectInfo(0, "RENDER_BOUNDSFLAG", 1, true)
    reaper.GetSetProjectInfo(0, "RENDER_SRATE", 48000, true)
    reaper.GetSetProjectInfo(0, "RENDER_CHANNELS", 2, true)
    reaper.GetSetProjectInfo(0, "RENDER_TAILFLAG", 0, true)
    reaper.GetSetProjectInfo_String(0, "RENDER_FORMAT", "ZXZhdyAAAQ==", true)   -- wav float 32 (sin recorte en 0 dBFS)
    reaper.GetSetProjectInfo_String(0, "RENDER_FILE", OUT, true)
    reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", name, true)
    reaper.Main_OnCommand(42230, 0)
    local vals = {}
    for k = 1, 245 do vals[#vals + 1] = string.format("%d=%g", k, reaper.TrackFX_GetParam(tr, fx, k - 1)) end
    log("caso", name, table.concat(vals, " "))
  end
end
reaper.Main_SaveProjectEx(0, OUT .. "/_tmp_test.rpp", 0)
reaper.Main_openProject("noprompt:" .. OUT .. "/_tmp_test.rpp")
reaper.Main_OnCommand(40860, 0) -- cerrar pestaña
log("done")
logf:close()
