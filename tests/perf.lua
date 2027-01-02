-- CPU: 4 instancias en cada configuracion, render de 20 s del premaster de Nube baja. Escribe tests/out/perf.txt
local OUT = debug.getinfo(1, "S").source:match("^@(.*)/[^/]*$") .. "/out"
local AUDIO = os.getenv("HOME") .. "/Music/ClaudeBeats/Mezcla/nube_baja_mezcla_premaster_X20.wav"
os.execute('mkdir -p "' .. OUT .. '"')
local ff = io.open(OUT .. "/fx.txt"); local FX = ff and ff:read("l") or "JS:Nube Satura/nube_satura.jsfx"; if ff then ff:close() end
local f = io.open(OUT .. "/perf.txt", "w")
reaper.Main_OnCommand(40859, 0)
reaper.InsertTrackAtIndex(0, false); local tr = reaper.GetTrack(0, 0)
local item = reaper.AddMediaItemToTrack(tr); local take = reaper.AddTakeToMediaItem(item)
reaper.SetMediaItemTake_Source(take, reaper.PCM_Source_CreateFromFile(AUDIO))
reaper.SetMediaItemInfo_Value(item, "D_LENGTH", 20)
local function render(name, nfx, params)
  while reaper.TrackFX_GetCount(tr) > 0 do reaper.TrackFX_Delete(tr, 0) end
  for k = 1, nfx do
    local fx = reaper.TrackFX_AddByName(tr, FX, false, -1)
    for p, v in pairs(params) do reaper.TrackFX_SetParam(tr, fx, p - 1, v) end
  end
  os.remove(OUT .. "/" .. name .. ".wav")
  reaper.GetSetProjectInfo(0, "RENDER_SETTINGS", 0, true); reaper.GetSetProjectInfo(0, "RENDER_BOUNDSFLAG", 1, true)
  reaper.GetSetProjectInfo_String(0, "RENDER_FILE", OUT, true); reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", name, true)
  local t0 = reaper.time_precise(); reaper.Main_OnCommand(42230, 0); return reaper.time_precise() - t0
end
local t0 = render("perf_vacio", 0, {})
local function B(b, k) return 11 + 13 * b + k end
local function S(b, k) return 65 + 13 * b + k end
local cfg = {
  {"1 banda, cinta, 4x", {[B(0, 1)] = 1}},
  {"1 banda, duro, 3 etapas, 8x", {[5] = 2, [B(0, 1)] = 3, [B(0, 3)] = 3}},
  {"4 bandas, 4x", {[1] = 4}},
  {"M/S 1 banda, cinta, 4x", {[63] = 1, [B(0, 1)] = 1, [S(0, 1)] = 1, [S(0, 12)] = 0}},
  {"M/S 4 bandas, 4x", {[63] = 1, [1] = 4, [S(0, 12)] = 0, [S(1, 12)] = 0, [S(2, 12)] = 0, [S(3, 12)] = 0}},
  {"2 L/R + 2 M/S, 4x", {[1] = 4, [118] = 2, [120] = 2, [S(1, 12)] = 0, [S(3, 12)] = 0}},
  {"Parametrico 1 punto, 4x", {[121] = 1, [122] = 1}},
  {"Parametrico 4 puntos, 4x", {[121] = 1, [122] = 1, [126] = 1, [130] = 1, [134] = 1}},
  {"4 bandas, 8x", {[1] = 4, [5] = 2}},
  {"4 bandas, fuzz, 3 etapas, foco, 8x", {[1] = 4, [5] = 2, [B(0, 1)] = 5, [B(1, 1)] = 5, [B(2, 1)] = 5, [B(3, 1)] = 5,
    [B(0, 3)] = 3, [B(1, 3)] = 3, [B(2, 3)] = 3, [B(3, 3)] = 3, [B(0, 5)] = 6, [B(1, 5)] = 6, [B(2, 5)] = 6, [B(3, 5)] = 6}},
}
f:write(string.format("sin plugin %.2f s\n", t0))
for i, c in ipairs(cfg) do
  local t = render("perf_" .. i, 4, c[2])
  f:write(string.format("%-32s %.2f %% de un nucleo por instancia\n", c[1], (t - t0) / 20 / 4 * 100))
end
reaper.Main_SaveProjectEx(0, OUT .. "/_tmp_perf.rpp", 0); reaper.Main_openProject("noprompt:" .. OUT .. "/_tmp_perf.rpp"); reaper.Main_OnCommand(40860, 0)
f:write("done\n"); f:close()
