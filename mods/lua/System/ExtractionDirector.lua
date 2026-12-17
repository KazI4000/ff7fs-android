local M = {}
function M.isEnabled() local f = io.open("/data/data/com.square_enix.android_googleplay.ff7fsww/files/ff7fs/pve_mode.flag", "r"); if f then f:close(); return true end; return false end
local function dir8(dx, dy) return ({"E","NE","N","NW","W","SW","S","SE"})[math.floor((((math.deg(math.atan(dy,dx))+360)%360+22.5)%360)/45)+1] or "N" end
local function turn(dx, dy, y) if not y then return "" end; local d = ((math.deg(math.atan(dy,dx))-y+540)%360)-180; local a = math.floor(math.abs(d)+0.5); return a<=15 and " [^]" or (d>0 and string.format(" [>>%d]",a) or string.format(" [<<%d]",a)) end
function M.registerHud(t1, t2, bdr) M._l1, M._l2, M._bdr = t1, t2, bdr end
local function hud(a, b, c) pcall(function() if isValid(M._l1) then M._l1:SetText(a) end; if isValid(M._l2) then M._l2:SetText(b) end; if c and isValid(M._bdr) then M._bdr:SetColorAndOpacity(c) end end) end
function M.resetState() M._t, M._air, M._land, M._bTry, M._bNext, M._amb, M._ambTry, M._ambNext, M._ambHvt, M._ambSquad, M._done, M._hvt, M._boss, M._killHvt, M._ext, M._bk, M._mk, M._pm, M._smp, M._et, M._nh, M._zx, M._zy = 0, false, false, 0, 0, false, 0, 0, nil, {}, false, nil, false, false, false, nil, 0, nil, 0, 0, 0, 0, 0 end
local function alive(a) if not isValid(a) or a.bHidden then return false end; local d = false; pcall(function() if (a.IsDead and a:IsDead()) or (a.GetHp and a:GetHp()<=0) then d = true end end); return not d end
local function boss(id) local ok = false; pcall(function() local gm = GameplayStatics.GetGameMode(UEDataStore.getWorldContext()); gm:GetBattleRule():DebugForceStartExtraMission(id, 0.0); ok = true end); return ok end
local function collectHostiles(ps, pl, loc, minDist)
	local mobs, botsOut = {}, {}
	pcall(function() local ml = ps.MonstersInBattle; for i = 0, (ml and ml:Num() or 0) - 1 do local m = ml:Get(i); if alive(m) then local l = m:K2_GetActorLocation(); if l then local d = math.sqrt((l.X - loc.X)^2 + (l.Y - loc.Y)^2); if d >= (minDist or 0) then table.insert(mobs, { actor = m, dist = d }) end end end end end)
	pcall(function() local w = UEDataStore.getWorldContext(); local mgr = StBattleLibrary and StBattleLibrary.GetBotManager and StBattleLibrary.GetBotManager(w) or nil; local bots = mgr and mgr.BotBalancer and mgr.BotBalancer.BotControllerList or nil; if not bots then return end; for i = 0, bots:Num() - 1 do local ctrl = bots:Get(i); local bs = ctrl ~= nil and ctrl.PlayerState or nil; local c = bs ~= nil and bs:GetCurrentCharacter() or nil; if c ~= nil and c ~= pl and alive(c) then local l = c:K2_GetActorLocation(); if l then local d = math.sqrt((l.X - loc.X)^2 + (l.Y - loc.Y)^2); if d >= (minDist or 0) then table.insert(botsOut, { actor = c, dist = d }) end end end end end)
	table.sort(mobs, function(a, b) return a.dist < b.dist end); table.sort(botsOut, function(a, b) return a.dist < b.dist end)
	return mobs, botsOut
end
local function findNearestHostile(ps, pl, loc, minDist)
	local mobs, botsOut = collectHostiles(ps, pl, loc, minDist)
	if #mobs > 0 then return mobs[1].actor, true end; if #botsOut > 0 then return botsOut[1].actor, false end; return nil, false
end
local function warpNearZone(h, loc, slotIdx)
	if not alive(h) then return end
	pcall(function()
		local w = UEDataStore.getWorldContext(); local ang = ((slotIdx or 0) * 0.57) + (math.random() * 0.35); local rad = 1700 + ((slotIdx or 0) % 4) * 380 + math.random() * 250
		local tx, ty, tz = loc.X + math.cos(ang) * rad, loc.Y + math.sin(ang) * rad, (loc.Z or 0) + 120
		pcall(function() local hit = FHitResult(); local ok = KismetSystemLibrary.LineTraceSingle(w, FVector(tx, ty, (loc.Z or 0) + 3000), FVector(tx, ty, (loc.Z or 0) - 3000), ETraceTypeQuery.TraceTypeQuery1, false, {h}, EDrawDebugTrace.None, hit, true); if ok and hit and hit.bBlockingHit and hit.ImpactPoint then tz = hit.ImpactPoint.Z + 110 end end)
		h:K2_SetActorLocation(FVector(tx, ty, tz), false, FHitResult(), true)
		local nav = import("NavigationSystemV1").GetNavigationSystem(w); if nav ~= nil then nav:RegisterNavigationInvoker(h, 6000, 8000) end
	end)
end
local function summonAmbushWave(ps, pl, loc)
	M._ambTry = (M._ambTry or 0) + 1; boss(({3, 1, 2})[((M._ambTry - 1) % 3) + 1]); if M._ambTry == 1 then boss(1) end
	local mobs, botsOut = collectHostiles(ps, pl, loc, 0); local pool, active, slot = {}, {}, 1
	for _, e in ipairs(mobs) do table.insert(pool, e) end; for _, e in ipairs(botsOut) do table.insert(pool, e) end
	for _, e in ipairs(pool) do if #active >= 11 then break end; if alive(e.actor) then if e.dist > 4200 then warpNearZone(e.actor, loc, slot) end; table.insert(active, e.actor); slot = slot + 1 end end
	M._ambSquad = active; if not alive(M._ambHvt) and #active > 0 then M._ambHvt = active[1] end
end
local function scanHvt(ps, pl, loc)
	local mc, bb, bd = 0, nil, nil
	pcall(function() local ml = ps.MonstersInBattle; for i=0,(ml and ml:Num() or 0)-1 do local m = ml:Get(i); if alive(m) then local l = m:K2_GetActorLocation(); if l then mc=mc+1; local d=math.sqrt((l.X-loc.X)^2+(l.Y-loc.Y)^2); if not bd or d<bd then bb,bd=m,d end end end end end)
	if M._pm and mc < M._pm then M._mk = M._mk + (M._pm - mc) end; M._pm = mc
	if bb then M._hvt, M._boss = bb, true elseif M._hvt and not alive(M._hvt) then M._killHvt, M._hvt = true, nil end
	if not M._hvt and not M._killHvt then local c, isB = findNearestHostile(ps, pl, loc, 1000); if c then M._hvt, M._boss = c, isB end end
	if alive(M._hvt) then local l = M._hvt:K2_GetActorLocation(); if l then local dx, dy = l.X-loc.X, l.Y-loc.Y; return math.floor(math.sqrt(dx*dx+dy*dy)/100), dir8(dx,dy) end end
end
function M.tickBattle(bs, dt)
	if not M.isEnabled() then return end; if not M._t then M.resetState() end; M._t = M._t + (dt or 0)
	local ps = UEDataStore and UEDataStore.getPlayerState and UEDataStore.getPlayerState() or nil; if not isValid(ps) then return end
	local st, gs = ps:GetPlayerBattleState(), UEDataStore.getGameState(); local okR, rnd = pcall(function() return gs:GetBattleRound() end); rnd = (okR and tonumber(rnd)) or 0
	if st == EStPlayerBattleState.Dead then if M._land and not M._ext and not bs._ff7fsResultSaved and rnd>=2 then M._ext=true; M._smp=0; hud("KIA - FAILED","Samples lost",FLinearColor(0.95,0.22,0.22,0.95)); pcall(bs.ff7fsSaveBattleResultSnapshot,bs,"pve_wipe",2) end; return end
	if EStPlayerBattleState and st ~= EStPlayerBattleState.Battle then hud("PVE EXTRACTION","Land to start"); return end
	local pl = ps:GetCurrentCharacter(); local loc = isValid(pl) and pl:K2_GetActorLocation() or nil; if not loc then return end
	if not M._land then
		local mv = pl.CharacterMovement; if isValid(mv) and mv.IsMovingOnGround and not mv:IsMovingOnGround() then M._air=true; hud("INFILTRATING","Land to lock EZ"); return end
		if M._air or M._t>15 then M._land, M._bNext = true, M._t+6; local s = math.floor(math.abs(loc.X)+math.abs(loc.Y)+os.clock()*1000); local a, d = ((s%360)/180)*math.pi, 25000+(s%7000); M._zx, M._zy = math.max(-45000,math.min(45000,loc.X+math.cos(a)*d)), math.max(-45000,math.min(45000,loc.Y+math.sin(a)*d)) else return end
	end
	if not M._boss and M._bTry<3 and rnd>=1 and M._t>=M._bNext then M._bTry=M._bTry+1; M._bNext=M._t+25; boss(({2,1,3})[M._bTry] or 2) end
	local hd, hdir = scanHvt(ps, pl, loc); local pk = 0; pcall(function() pk = tonumber(bs._battlePlayerDataStore._killCount) or 0 end); if not M._bk then M._bk = pk end
	local rk = math.max(0, pk-M._bk) + M._mk; M._smp = 1 + (M._killHvt and 2 or 0) + math.floor(rk/2); if not M._done and (M._killHvt or rk>=4) then M._done = true end
	bs._ff7fsPveSamples, bs._ff7fsPveHvtCleared, bs._ff7fsActiveMatchEvent = M._smp, M._killHvt and 1 or 0, M._done and string.format("pve_m2_s%d_hvt%d",M._smp,M._killHvt and 1 or 0) or "pve_m2_incomplete"
	local dx, dy = M._zx-loc.X, M._zy-loc.Y; local dCm = math.sqrt(dx*dx+dy*dy); local dM, dir = math.floor(dCm/100), dir8(dx,dy); local yaw; pcall(function() yaw = UEDataStore.getPlayerController():GetControlRotation().Yaw end); local th = turn(dx,dy,yaw)
	if not M._done then if M._t>=M._nh then M._nh=M._t+0.2; hud(string.format("HVT OR %d/4 | %d SMPL",math.min(4,rk),M._smp), string.format("EZ %dm %s%s%s",dM,dir,th,hd and string.format(" | HVT %dm %s",hd,hdir) or ""), FLinearColor(0.95,0.68,0.18,0.92)) end; return end
	if dCm <= 3500 and not M._ext then
		M._et = M._et + (dt or 0); local rem = math.max(0, math.ceil(45 - M._et)); if not M._amb and rem<=30 then M._amb=true; M._ambNext=M._t+2.5; summonAmbushWave(ps, pl, loc) end
		local sq = 0; if M._amb then for _, a in ipairs(M._ambSquad or {}) do if alive(a) then sq = sq + 1 end end; if (not alive(M._ambHvt) or sq < 6) and M._t >= (M._ambNext or 0) then M._ambNext = M._t + 3.0; summonAmbushWave(ps, pl, loc); sq = 0; for _, a in ipairs(M._ambSquad or {}) do if alive(a) then sq = sq + 1 end end end end
		local ambTxt = "HOLD 35m ZONE"; if M._amb then local esc = math.max(0, sq - (alive(M._ambHvt) and 1 or 0)); if alive(M._ambHvt) then local al = M._ambHvt:K2_GetActorLocation(); if al then local adx, ady = al.X-loc.X, al.Y-loc.Y; ambTxt = string.format("AMBUSH HVT %dm %s (+%d)", math.floor(math.sqrt(adx*adx+ady*ady)/100), dir8(adx,ady), esc) end elseif sq > 0 then ambTxt = string.format("AMBUSH SQUAD (%d)", sq) end end
		if M._t>=M._nh then M._nh=M._t+0.2; hud(string.format("%sEXT %ds | %d SMPL",M._amb and "AMBUSH! " or "",rem,M._smp), ambTxt, M._amb and FLinearColor(0.96,0.28,0.22,0.95) or FLinearColor(0.16,0.92,0.72,0.95)) end
		if M._et>=45 then M._ext=true; hud(string.format("EXTRACTED! +%d SMPL",M._smp),"Returning to HQ...",FLinearColor(0.20,0.98,0.55,1.0)); pcall(bs.ff7fsSaveBattleResultSnapshot,bs,"pve_extracted",1); pcall(function() bs._scene:requestReturnLobby() end) end
	else if M._et>0 and not M._ext then M._et=0 end; if M._t>=M._nh then M._nh=M._t+0.2; hud(string.format("EZ OPEN | %d SMPL",M._smp), string.format("EZ %dm %s%s",dM,dir,th), FLinearColor(0.18,0.88,0.96,0.95)) end end
end
function M.disposeBattle() M._t, M._l1, M._l2, M._bdr, M._hvt, M._ambHvt, M._ambSquad = nil, nil, nil, nil, nil, nil, nil end
Global.ExtractionDirector = M; return M
