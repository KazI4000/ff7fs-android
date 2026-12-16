local M = {}
local PVE_FLAG_PATH = "/data/data/com.square_enix.android_googleplay.ff7fsww/files/ff7fs/pve_mode.flag"
function M.isEnabled() local f = io.open(PVE_FLAG_PATH, "r"); if f then f:close(); return true end; return false end
local function logPve(msg) if ff7fsLog then ff7fsLog("[PVE_EXTRACT] " .. tostring(msg)) end end
local function showBanner(t, s) pcall(function() if CommonUtility and CommonUtility.showAnnounce then CommonUtility.showAnnounce(tostring(t), tostring(s or "")) end end) end
local DIRS = {"E","SE","S","SW","W","NW","N","NE"}
local function compassDir(dx, dy) local idx = (math.floor((math.atan(dy, dx) + math.pi/8) / (math.pi/4)) % 8) + 1; return DIRS[idx] or "N" end
function M.resetState() M._elapsed, M._sawAirborne, M._landed, M._r1BossStarted, M._r2BossStarted, M._ambushTriggered, M._primaryDone, M._hvtSeenAlive, M._hvtEliminated, M._extracted = 0, false, false, false, false, false, false, false, false, false; M._baseKills, M._monsterKills, M._prevMobCount, M._samples, M._extractTimer, M._extractDuration, M._nextAnnounce, M._ezX, M._ezY, M._ezRadius = nil, 0, nil, 0, 0, 45.0, 0, 0.0, 0.0, 3500.0 end
local function pickZone(loc) local px, py = (loc and loc.X) or 0, (loc and loc.Y) or 0; local seed = math.floor(math.abs(px)+math.abs(py)+os.clock()*1000); local ang, dist = ((seed%360)/180)*math.pi, 25000+(seed%7000); M._ezX = math.max(-45000, math.min(45000, px+math.cos(ang)*dist)); M._ezY = math.max(-45000, math.min(45000, py+math.sin(ang)*dist)) end
local function triggerBoss(id, lbl, r, sub) local w = UEDataStore.getWorldContext(); local gm = GameplayStatics and GameplayStatics.GetGameMode and GameplayStatics.GetGameMode(w) or nil; local rule = (isValid(gm) and gm.GetBattleRule) and gm:GetBattleRule() or nil; if not isValid(rule) or not rule.DebugForceStartExtraMission then return false end; local ok = pcall(function() rule:DebugForceStartExtraMission(id, 0.0) end); logPve("ExtraMission "..lbl.." ok="..tostring(ok)); if ok and sub ~= "" then showBanner("HVT DETECTED: "..lbl, sub) end; return ok end
local function scanMobs(ps, loc) local nm, nd, cnt = nil, "N", 0; pcall(function() local ml = ps.MonstersInBattle; if not ml then return end; for i=0, (ml.Num and ml:Num() or 0)-1 do local m = ml:Get(i); if isValid(m) and not m.bHidden then local l = m:K2_GetActorLocation(); if l then cnt=cnt+1; local dx, dy = (l.X or 0)-(loc.X or 0), (l.Y or 0)-(loc.Y or 0); local d = math.floor(math.sqrt(dx*dx+dy*dy)/100); if not nm or d<nm then nm, nd = d, compassDir(dx, dy) end end end end end); return cnt, nm, nd end
local function syncRun(bs) if not bs then return end; bs._ff7fsPveSamples = M._samples or 0; bs._ff7fsPveHvtCleared = M._hvtEliminated and 1 or 0; bs._ff7fsActiveMatchEvent = M._primaryDone and string.format("pve_m2_s%d_hvt%d", M._samples or 0, M._hvtEliminated and 1 or 0) or "pve_m2_incomplete" end
function M.tickBattle(bs, dt)
	if not M.isEnabled() then return end; if M._elapsed == nil then M.resetState() end; M._elapsed = M._elapsed + (dt or 0)
	local ps = UEDataStore and UEDataStore.getPlayerState and UEDataStore.getPlayerState() or nil; if not isValid(ps) then return end
	local st = ps:GetPlayerBattleState(); local gs = UEDataStore and UEDataStore.getGameState and UEDataStore.getGameState() or nil; local okR, rnd = pcall(function() return gs:GetBattleRound() end); rnd = (okR and tonumber(rnd)) or 0
	if st == EStPlayerBattleState.Dead then if M._landed and not M._extracted and not bs._ff7fsResultSaved and rnd >= 2 then M._extracted = true; M._samples = 0; syncRun(bs); logPve("KIA — Extraction failed!"); showBanner("EXTRACTION FAILED (KIA)", "All unbanked Mako Samples forfeited!"); pcall(bs.ff7fsSaveBattleResultSnapshot, bs, "pve_wipe", 2) end; return end
	if EStPlayerBattleState ~= nil and st ~= EStPlayerBattleState.Battle then return end
	local pl = ps:GetCurrentCharacter(); if not isValid(pl) then return end; local loc = pl:K2_GetActorLocation(); if not loc then return end
	if not M._landed then local mv = pl.CharacterMovement; if isValid(mv) and mv.IsMovingOnGround then if not mv:IsMovingOnGround() then M._sawAirborne = true elseif M._sawAirborne or M._elapsed > 15 then M._landed = true; pickZone(loc); local dx, dy = M._ezX-(loc.X or 0), M._ezY-(loc.Y or 0); showBanner("CONTRACT: ELIMINATE HVT OR 4 HOSTILES", string.format("Beacon locked (%dm %s) until contract complete!", math.floor(math.sqrt(dx*dx+dy*dy)/100), compassDir(dx, dy))) end elseif M._elapsed > 15 then M._landed = true; pickZone(loc) end; if not M._landed then return end end
	if not M._r1BossStarted and rnd >= 1 then if triggerBoss(2, "CLOUD SHADOW", rnd, "Eliminate Cloud Shadow or 4 hostiles to unlock Extraction!") then M._r1BossStarted = true end elseif not M._r2BossStarted and rnd >= 2 then if triggerBoss(1, "GUARD SCORPION", rnd, "Heavy HVT Guard Scorpion deployed in sector!") then M._r2BossStarted = true end end
	local mc, nm, nd = scanMobs(ps, loc); if mc > 0 then M._hvtSeenAlive = true elseif M._hvtSeenAlive and not M._hvtEliminated and (M._r1BossStarted or M._r2BossStarted) then M._hvtEliminated = true; showBanner("HVT ELIMINATED (+2 SAMPLES)", "Primary objective satisfied — move to Extraction Beacon!") end
	if M._prevMobCount and mc < M._prevMobCount then M._monsterKills = M._monsterKills + (M._prevMobCount - mc) end; M._prevMobCount = mc
	local pk = 0; pcall(function() if bs and bs._battlePlayerDataStore then pk = tonumber(bs._battlePlayerDataStore._killCount) or 0 end end); if M._baseKills == nil then M._baseKills = pk end
	local rk = math.max(0, pk - M._baseKills) + M._monsterKills; M._samples = 1 + (M._hvtEliminated and 2 or 0) + math.floor(rk / 2)
	local dx, dy = M._ezX-(loc.X or 0), M._ezY-(loc.Y or 0); local dCm = math.sqrt(dx*dx+dy*dy); local dM, dir = math.floor(dCm/100), compassDir(dx, dy)
	if not M._primaryDone and (M._hvtEliminated or rk >= 4) then M._primaryDone = true; showBanner("EXTRACTION BEACON UNLOCKED!", string.format("Head %dm %s with %d Mako Samples!", dM, dir, M._samples)) end
	syncRun(bs)
	if not M._primaryDone then if M._elapsed >= M._nextAnnounce then M._nextAnnounce = M._elapsed + 14; local mi = nm and string.format(" | Hostile %dm %s", nm, nd) or ""; showBanner(string.format("CONTRACT: %d/4 HOSTILES • %d SAMPLES", math.min(4, rk), M._samples), string.format("Beacon (%dm %s) locked%s", dM, dir, mi)) end; return end
	if dCm <= M._ezRadius and not M._extracted then
		M._extractTimer = M._extractTimer + (dt or 0); local rem = math.max(0, math.ceil(M._extractDuration - M._extractTimer))
		if not M._ambushTriggered and rem <= 25 then M._ambushTriggered = true; triggerBoss(2, "EXTRACTION AMBUSH", rnd, ""); showBanner("AMBUSH INCOMING! ("..rem.."s)", "Defend the Extraction Zone until evac arrives!") elseif M._elapsed >= M._nextAnnounce then M._nextAnnounce = M._elapsed + 5; showBanner(string.format("EXTRACTING: %ds • %d SAMPLES", rem, M._samples), "Hold inside the 35m Extraction Zone!") end
		if M._extractTimer >= M._extractDuration then M._extracted = true; syncRun(bs); showBanner(string.format("EXTRACTION COMPLETE! (+%d SAMPLES)", M._samples), "Returning to Shinra HQ with recovered rewards..."); pcall(bs.ff7fsSaveBattleResultSnapshot, bs, "pve_extracted", 1); pcall(function() if bs._scene and bs._scene.requestReturnLobby then bs._scene:requestReturnLobby() end end) end
	else
		if M._extractTimer > 0 and not M._extracted then M._extractTimer = 0; showBanner("EXTRACTION PAUSED", string.format("Return to Beacon: %dm %s", dM, dir)) elseif M._elapsed >= M._nextAnnounce then M._nextAnnounce = M._elapsed + 12; showBanner(string.format("EXTRACT BEACON: %dm %s", dM, dir), string.format("Carrying %d Mako Samples — reach zone to extract!", M._samples)) end
	end
end
function M.disposeBattle() M._elapsed = nil end
Global.ExtractionDirector = M
return M
