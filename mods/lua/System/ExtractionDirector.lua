local M = {}
local PVE_FLAG_PATH = "/data/data/com.square_enix.android_googleplay.ff7fsww/files/ff7fs/pve_mode.flag"
function M.isEnabled() local f = io.open(PVE_FLAG_PATH, "r"); if f then f:close(); return true end; return false end
local function logPve(msg) if ff7fsLog then ff7fsLog("[PVE_EXTRACT] " .. tostring(msg)) end end
local DIRS = {"E","SE","S","SW","W","NW","N","NE"}
local function compassDir(dx, dy) local idx = (math.floor((math.atan(dy, dx) + math.pi/8) / (math.pi/4)) % 8) + 1; return DIRS[idx] or "N" end
local function turnHint(dx, dy, yawDeg)
	if yawDeg == nil then return "" end
	local targetDeg = math.deg(math.atan(dy, dx))
	local diff = ((targetDeg - yawDeg + 540.0) % 360.0) - 180.0
	local ad = math.floor(math.abs(diff) + 0.5)
	if ad <= 15 then return "  [ ^ STRAIGHT AHEAD ^ ]"
	elseif diff > 0 then return string.format("  [ TURN RIGHT >> %d deg ]", ad)
	else return string.format("  [ << TURN LEFT %d deg ]", ad) end
end
function M.registerHud(t1, t2, bdr) M._hudLine1, M._hudLine2, M._hudBorder = t1, t2, bdr end
local function setHud(l1, l2, col)
	pcall(function()
		if isValid(M._hudLine1) then M._hudLine1:SetText(tostring(l1)) end
		if isValid(M._hudLine2) then M._hudLine2:SetText(tostring(l2)) end
		if col and isValid(M._hudBorder) then M._hudBorder:SetColorAndOpacity(col) end
	end)
end
function M.resetState() M._elapsed, M._sawAirborne, M._landed, M._r1BossStarted, M._r2BossStarted, M._ambushTriggered, M._primaryDone, M._hvtSeenAlive, M._hvtEliminated, M._extracted = 0, false, false, false, false, false, false, false, false, false; M._baseKills, M._monsterKills, M._prevMobCount, M._samples, M._extractTimer, M._extractDuration, M._nextHudTick, M._ezX, M._ezY, M._ezRadius = nil, 0, nil, 0, 0, 45.0, 0, 0.0, 0.0, 3500.0 end
local function pickZone(loc) local px, py = (loc and loc.X) or 0, (loc and loc.Y) or 0; local seed = math.floor(math.abs(px)+math.abs(py)+os.clock()*1000); local ang, dist = ((seed%360)/180)*math.pi, 25000+(seed%7000); M._ezX = math.max(-45000, math.min(45000, px+math.cos(ang)*dist)); M._ezY = math.max(-45000, math.min(45000, py+math.sin(ang)*dist)) end
local function triggerBoss(id, lbl) local w = UEDataStore.getWorldContext(); local gm = GameplayStatics and GameplayStatics.GetGameMode and GameplayStatics.GetGameMode(w) or nil; local rule = (isValid(gm) and gm.GetBattleRule) and gm:GetBattleRule() or nil; if not isValid(rule) or not rule.DebugForceStartExtraMission then return false end; local ok = pcall(function() rule:DebugForceStartExtraMission(id, 0.0) end); logPve("ExtraMission "..lbl.." ok="..tostring(ok)); return ok end
local function scanMobs(ps, loc) local nm, nd, cnt = nil, "N", 0; pcall(function() local ml = ps.MonstersInBattle; if not ml then return end; for i=0, (ml.Num and ml:Num() or 0)-1 do local m = ml:Get(i); if isValid(m) and not m.bHidden then local l = m:K2_GetActorLocation(); if l then cnt=cnt+1; local dx, dy = (l.X or 0)-(loc.X or 0), (l.Y or 0)-(loc.Y or 0); local d = math.floor(math.sqrt(dx*dx+dy*dy)/100); if not nm or d<nm then nm, nd = d, compassDir(dx, dy) end end end end end); return cnt, nm, nd end
local function syncRun(bs) if not bs then return end; bs._ff7fsPveSamples = M._samples or 0; bs._ff7fsPveHvtCleared = M._hvtEliminated and 1 or 0; bs._ff7fsActiveMatchEvent = M._primaryDone and string.format("pve_m2_s%d_hvt%d", M._samples or 0, M._hvtEliminated and 1 or 0) or "pve_m2_incomplete" end
function M.tickBattle(bs, dt)
	if not M.isEnabled() then return end; if M._elapsed == nil then M.resetState() end; M._elapsed = M._elapsed + (dt or 0)
	local ps = UEDataStore and UEDataStore.getPlayerState and UEDataStore.getPlayerState() or nil; if not isValid(ps) then return end
	local st = ps:GetPlayerBattleState(); local gs = UEDataStore and UEDataStore.getGameState and UEDataStore.getGameState() or nil; local okR, rnd = pcall(function() return gs:GetBattleRound() end); rnd = (okR and tonumber(rnd)) or 0
	if st == EStPlayerBattleState.Dead then if M._landed and not M._extracted and not bs._ff7fsResultSaved and rnd >= 2 then M._extracted = true; M._samples = 0; syncRun(bs); setHud("EXTRACTION FAILED (KIA)", "All unbanked Mako Samples forfeited!", FLinearColor(0.95,0.22,0.22,0.95)); pcall(bs.ff7fsSaveBattleResultSnapshot, bs, "pve_wipe", 2) end; return end
	if EStPlayerBattleState ~= nil and st ~= EStPlayerBattleState.Battle then setHud("PVE EXTRACTION MODE", "Deploy to Sector - Contract activates on landing"); return end
	local pl = ps:GetCurrentCharacter(); if not isValid(pl) then return end; local loc = pl:K2_GetActorLocation(); if not loc then return end
	if not M._landed then local mv = pl.CharacterMovement; if isValid(mv) and mv.IsMovingOnGround then if not mv:IsMovingOnGround() then M._sawAirborne = true; setHud("AIRBORNE - INFILTRATING SECTOR", "Land to lock Sector Extraction Beacon & Contract") elseif M._sawAirborne or M._elapsed > 15 then M._landed = true; pickZone(loc) end elseif M._elapsed > 15 then M._landed = true; pickZone(loc) end; if not M._landed then return end end
	if not M._r1BossStarted and rnd >= 1 then if triggerBoss(2, "CLOUD SHADOW") then M._r1BossStarted = true end elseif not M._r2BossStarted and rnd >= 2 then if triggerBoss(1, "GUARD SCORPION") then M._r2BossStarted = true end end
	local mc, nm, nd = scanMobs(ps, loc); if mc > 0 then M._hvtSeenAlive = true elseif M._hvtSeenAlive and not M._hvtEliminated and (M._r1BossStarted or M._r2BossStarted) then M._hvtEliminated = true end
	if M._prevMobCount and mc < M._prevMobCount then M._monsterKills = M._monsterKills + (M._prevMobCount - mc) end; M._prevMobCount = mc
	local pk = 0; pcall(function() if bs and bs._battlePlayerDataStore then pk = tonumber(bs._battlePlayerDataStore._killCount) or 0 end end); if M._baseKills == nil then M._baseKills = pk end
	local rk = math.max(0, pk - M._baseKills) + M._monsterKills; M._samples = 1 + (M._hvtEliminated and 2 or 0) + math.floor(rk / 2)
	if not M._primaryDone and (M._hvtEliminated or rk >= 4) then M._primaryDone = true end; syncRun(bs)
	local dx, dy = M._ezX-(loc.X or 0), M._ezY-(loc.Y or 0); local dCm = math.sqrt(dx*dx+dy*dy); local dM, dir = math.floor(dCm/100), compassDir(dx, dy)
	local yaw = nil; pcall(function() local pc = UEDataStore.getPlayerController(); if isValid(pc) then local r = pc:GetControlRotation(); yaw = r and r.Yaw or nil end; if yaw == nil then local r = pl:K2_GetActorRotation(); yaw = r and r.Yaw or nil end end)
	local th = turnHint(dx, dy, yaw)
	if not M._primaryDone then
		if M._elapsed >= M._nextHudTick then M._nextHudTick = M._elapsed + 0.2; local mi = nm and string.format(" | HVT %dm %s", nm, nd) or ""; setHud(string.format("CONTRACT: HVT OR %d/4 HOSTILES  |  %d SAMPLES", math.min(4, rk), M._samples), string.format("BEACON LOCKED: %dm %s%s%s", dM, dir, th, mi), FLinearColor(0.95,0.68,0.18,0.92)) end; return
	end
	if dCm <= M._ezRadius and not M._extracted then
		M._extractTimer = M._extractTimer + (dt or 0); local rem = math.max(0, math.ceil(M._extractDuration - M._extractTimer))
		if not M._ambushTriggered and rem <= 25 then M._ambushTriggered = true; triggerBoss(2, "EXTRACTION AMBUSH") end
		if M._elapsed >= M._nextHudTick then M._nextHudTick = M._elapsed + 0.2; setHud(string.format("%sEXTRACTING: %ds  |  %d SAMPLES", M._ambushTriggered and "AMBUSH! " or "", rem, M._samples), "HOLD INSIDE THE 35m EXTRACTION ZONE!", M._ambushTriggered and FLinearColor(0.96,0.28,0.22,0.95) or FLinearColor(0.16,0.92,0.72,0.95)) end
		if M._extractTimer >= M._extractDuration then M._extracted = true; syncRun(bs); setHud(string.format("EXTRACTION COMPLETE! (+%d SAMPLES)", M._samples), "Returning to Shinra HQ with recovered rewards...", FLinearColor(0.20,0.98,0.55,1.0)); pcall(bs.ff7fsSaveBattleResultSnapshot, bs, "pve_extracted", 1); pcall(function() if bs._scene and bs._scene.requestReturnLobby then bs._scene:requestReturnLobby() end end) end
	else
		if M._extractTimer > 0 and not M._extracted then M._extractTimer = 0 end
		if M._elapsed >= M._nextHudTick then M._nextHudTick = M._elapsed + 0.2; setHud(string.format("BEACON UNLOCKED  |  %d SAMPLES (MOVE TO ZONE)", M._samples), string.format("EXTRACT BEACON: %dm %s%s", dM, dir, th), FLinearColor(0.18,0.88,0.96,0.95)) end
	end
end
function M.disposeBattle() M._elapsed, M._hudLine1, M._hudLine2, M._hudBorder = nil, nil, nil, nil end
Global.ExtractionDirector = M
return M
