-- CPU rapido para comparar variantes: lee tests/out/perf_cfg.txt, una linea por medicion:
--   nombre|FX|instancias|segundos|param=valor,param=valor
-- y escribe tests/out/perf_var.txt con el % de un nucleo por instancia. Corre en un REAPER propio (tests/run.sh var).
local OUT = debug.getinfo(1, "S").source:match("^@(.*)/[^/]*$") .. "/out"
local AUDIO = os.getenv("HOME") .. "/Music/ClaudeBeats/Mezcla/nube_baja_mezcla_premaster_X20.wav"
local f = io.open(OUT .. "/perf_var.txt", "w")
reaper.Main_OnCommand(40859, 0)
reaper.InsertTrackAtIndex(0, false); local tr = reaper.GetTrack(0, 0)
local item = reaper.AddMediaItemToTrack(tr); local take = reaper.AddTakeToMediaItem(item)
reaper.SetMediaItemTake_Source(take, reaper.PCM_Source_CreateFromFile(AUDIO))
local function render(name, fxname, nfx, secs, params)
  reaper.SetMediaItemInfo_Value(item, "D_LENGTH", secs)
  while reaper.TrackFX_GetCount(tr) > 0 do reaper.TrackFX_Delete(tr, 0) end
  for k = 1, nfx do
    local fx = reaper.TrackFX_AddByName(tr, fxname, false, -1)
    if fx < 0 then return -1 end
    for p, v in pairs(params) do reaper.TrackFX_SetParam(tr, fx, p - 1, v) end
  end
  os.remove(OUT .. "/" .. name .. ".wav")
  reaper.GetSetProjectInfo(0, "RENDER_SETTINGS", 0, true); reaper.GetSetProjectInfo(0, "RENDER_BOUNDSFLAG", 1, true)
  reaper.GetSetProjectInfo_String(0, "RENDER_FILE", OUT, true); reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", name, true)
  local t0 = reaper.time_precise(); reaper.Main_OnCommand(42230, 0); local t = reaper.time_precise() - t0
  os.remove(OUT .. "/" .. name .. ".wav"); return t
end
local base = {}
for line in io.lines(OUT .. "/perf_cfg.txt") do
  local name, fxname, nfx, secs, ps = line:match("^([^|]+)|([^|]+)|(%d+)|(%d+)|?(.*)$")
  if name then
    nfx, secs = tonumber(nfx), tonumber(secs)
    if not base[secs] then base[secs] = render("perf_vacio", "", 0, secs, {}) end
    local params = {}
    for p, v in ps:gmatch("(%d+)=([%-%d%.]+)") do params[tonumber(p)] = tonumber(v) end
    local t = render("perf_v", fxname, nfx, secs, params)
    if t < 0 then f:write(name, " NO CARGO ", fxname, "\n")
    else f:write(string.format("%-40s %6.2f %%\n", name, (t - base[secs]) / secs / nfx * 100)) end
    f:flush()
  end
end
reaper.Main_SaveProjectEx(0, OUT .. "/_tmp_perf.rpp", 0); reaper.Main_openProject("noprompt:" .. OUT .. "/_tmp_perf.rpp"); reaper.Main_OnCommand(40860, 0)
f:write("done\n"); f:close()
