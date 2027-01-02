-- Estados guardados con la 2.1 cargados en esta version. Lo corre tests/compat.sh
local ROOT = debug.getinfo(1, "S").source:match("^@(.*)/[^/]*$"); local OUT = ROOT .. "/out"
local logf = io.open(OUT .. "/compat.txt", "w"); local function log(s) logf:write(s, "\n"); logf:flush() end
local OLD, NEW = "Nube Satura Dev/satura_21.jsfx", "Nube Satura Dev/nube_satura.jsfx"; local tr
local function render(n)
  os.remove(OUT .. "/" .. n .. ".wav")   -- si ya existe, REAPER pregunta y se queda esperando
  for k, v in pairs({RENDER_SETTINGS = 0, RENDER_BOUNDSFLAG = 1, RENDER_SRATE = 48000, RENDER_CHANNELS = 2, RENDER_TAILFLAG = 0}) do reaper.GetSetProjectInfo(0, k, v, true) end
  reaper.GetSetProjectInfo_String(0, "RENDER_FORMAT", "ZXZhdyAAAQ==", true); reaper.GetSetProjectInfo_String(0, "RENDER_FILE", OUT, true); reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", n, true); reaper.Main_OnCommand(42230, 0)
end
local function caso(n, params)
  while reaper.TrackFX_GetCount(tr) > 0 do reaper.TrackFX_Delete(tr, 0) end
  local fx = reaper.TrackFX_AddByName(tr, "JS:" .. OLD, false, -1); if fx < 0 then error("no cargo la 2.1") end
  if params[9] then reaper.TrackFX_SetParam(tr, fx, 8, params[9]) end
  for s, v in pairs(params) do if s ~= 9 then reaper.TrackFX_SetParam(tr, fx, s - 1, v) end end
  render("_c_" .. n .. "_21")
  local _, c = reaper.GetTrackStateChunk(tr, "", false); local d, k = c:gsub("satura_21%.jsfx", "nube_satura.jsfx"); if k < 1 then error("chunk") end
  reaper.SetTrackStateChunk(tr, d, false); local _, nom = reaper.TrackFX_GetNamedConfigParm(tr, 0, "fx_ident"); render("_c_" .. n .. "_nueva")
  log("caso " .. n .. " " .. tostring(nom) .. " params " .. reaper.TrackFX_GetNumParams(tr, 0) .. " modos " .. reaper.TrackFX_GetParam(tr, 0, 62) .. " " .. reaper.TrackFX_GetParam(tr, 0, 116))
end
local ok, e = xpcall(function()
  reaper.Main_OnCommand(40859, 0); reaper.GetSetProjectInfo(0, "PROJECT_SRATE", 48000, true); reaper.GetSetProjectInfo(0, "PROJECT_SRATE_USE", 1, true)
  reaper.InsertTrackAtIndex(0, false); tr = reaper.GetTrack(0, 0); local it = reaper.AddMediaItemToTrack(tr)
  reaper.SetMediaItemTake_Source(reaper.AddTakeToMediaItem(it), reaper.PCM_Source_CreateFromFile(ROOT .. "/signals/music.wav")); reaper.SetMediaItemInfo_Value(it, "D_LENGTH", 5)
  for _, p in ipairs({2, 8, 15, 22, 24, 25, 26, 27}) do caso("p" .. p, {[9] = p}) end
  caso("ms4", {[1] = 4, [2] = 120, [3] = 1000, [4] = 6000, [63] = 1, [64] = 1, [11] = 12, [24] = 18, [25] = 5, [77] = 0, [65] = 20, [103] = 0, [91] = 24, [92] = 4, [102] = 1, [22] = 1})
  if reaper.TrackFX_GetNumParams(tr, 0) > 0 then   -- modos por banda: solo existen desde la 2.2
    while reaper.TrackFX_GetCount(tr) > 0 do reaper.TrackFX_Delete(tr, 0) end
    local fx = reaper.TrackFX_AddByName(tr, "JS:" .. OLD, false, -1); local _, n = reaper.TrackFX_GetParamName(tr, fx, 117, "")
    if n:find("estereo") then caso("mezcla", {[1] = 4, [2] = 120, [3] = 1000, [4] = 6000, [118] = 2, [119] = 1, [120] = 2, [24] = 15, [90] = 0, [78] = 20, [79] = 5, [116] = 0, [104] = 18}) end
  end
  reaper.Main_SaveProjectEx(0, OUT .. "/_tmp_compat.rpp", 0)
end, debug.traceback); if not ok then log("ERROR " .. tostring(e)) end; log("done"); logf:close()
