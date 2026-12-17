local M = {}
function M.isEnabled() local d = (type(ff7fsGetFilesDir) == "function" and ff7fsGetFilesDir()) or "/data/data/com.square_enix.android_googleplay.ff7fsww/files"
	local f = io.open(d .. "/ff7fs/pve_mode.flag", "r"); if f then f:close(); return true end; return false end
function M.resetState() M._t, M._nh, M._air, M._land, M._zx, M._zy, M._et, M._ext, M._hvt, M._killHvt, M._done, M._bk, M._mk, M._pm, M._smp, M._boss, M._bTry, M._bNext, M._amb, M._ambTry, M._ambNext, M._ambHvt, M._ambSquad, M._l1, M._l2, M._bdr, M._wp = 0, 0, false, false, 0, 0, 0, false, nil, false, false, nil, 0, nil, 1, false, 0, 0, false, 0, 0, nil, {}, nil, nil, nil end
local function dir8(dx, dy) local d = (math.deg(math.atan(dy, dx)) + 360) % 360; local c = {"E","NE","N","NW","W","SW","S","SE"}; return c[(math.floor((d + 22.5) / 45) % 8) + 1] end
local function turn(dx, dy, yaw)
	if not yaw then return "" end
	local r = ((math.deg(math.atan(dy, dx)) - yaw + 540) % 360) - 180
	if math.abs(r) < 20 then return " [WP: ▲ AHEAD]"
	elseif math.abs(r) > 150 then return " [WP: ▼ BEHIND]"
	elseif r > 0 then return string.format(" [WP: ▶ RIGHT %d°]", math.floor(r))
	else return string.format(" [WP: ◀ LEFT %d°]", math.floor(-r)) end
end
local function updateWaypoint(wx, wy, wz, dM, dir, th, isOpen)
	local ui = Global and Global.UIManager; if not ui then return end
	pcall(function()
		local pc = UEDataStore and UEDataStore.getPlayerController and UEDataStore.getPlayerController() or nil; if not isValid(pc) then return end
		local W, S, T = import("WidgetTree"), import("CanvasPanelSlot"), import("TextBlock")
		local root = ui:GetRootWidget() or (ui._uiTop and ui._uiTop:GetRootWidget()); if not root then return end
		if not M._wp then
			local tree = W.ConstructWidgetTree(root); M._wp = tree:ConstructWidget(T); root:AddChild(M._wp)
			local sl = M._wp.Slot and Cast(S, M._wp.Slot); if sl then sl:SetAnchors(FAnchors(0, 0, 0, 0)); sl:SetAlignment(FVector2D(0.5, 0.5)); sl:SetSize(FVector2D(220, 32)) end
		end
		local scr = FVector2D(0, 0); local ok = pc.ProjectWorldLocationToScreen and pc:ProjectWorldLocationToScreen(FVector(wx, wy, wz + 180), scr, true)
		local vx, vy = 1280, 720; pcall(function() local sz = pc:GetViewportSize(); if sz and sz.X > 100 then vx, vy = sz.X, sz.Y end end)
		local sx, sy = (ok and scr and scr.X or (vx * 0.5)), (ok and scr and scr.Y or (vy * 0.22))
		sx = math.max(90, math.min(vx - 90, sx)); sy = math.max(135, math.min(vy - 90, sy))
		local sl = M._wp.Slot and Cast(S, M._wp.Slot); if sl then sl:SetPosition(FVector2D(sx, sy)) end
		M._wp:SetText(FText.FromString(string.format("%s [EZ %dm %s]", isOpen and "◆" or "◇", dM, dir)))
		M._wp:SetColorAndOpacity(FSlateColor(isOpen and FLinearColor(0.18, 0.96, 0.78, 0.98) or FLinearColor(0.98, 0.74, 0.20, 0.92)))
	end)
end
local function hud(t, s, col) local ui = Global and Global.UIManager; if not ui then return end; pcall(function() if not M._l1 then local W, S, B, T = import("WidgetTree"), import("CanvasPanelSlot"), import("Border"), import("TextBlock"); local root = ui:GetRootWidget() or (ui._uiTop and ui._uiTop:GetRootWidget()); if not root then return end; local tree = W.ConstructWidgetTree(root); M._bdr = tree:ConstructWidget(B); M._bdr:SetBrushColor(FLinearColor(0.04, 0.07, 0.12, 0.78)); root:AddChild(M._bdr); local sl = M._bdr.Slot and Cast(S, M._bdr.Slot); if sl then sl:SetAnchors(FAnchors(0.5, 0, 0.5, 0)); sl:SetAlignment(FVector2D(0.5, 0)); sl:SetPosition(FVector2D(0, 68)); sl:SetSize(FVector2D(390, 60)) end; local vb = tree:ConstructWidget(import("VerticalBox")); M._bdr:AddChild(vb); M._l1 = tree:ConstructWidget(T); M._l2 = tree:ConstructWidget(T); vb:AddChild(M._l1); vb:AddChild(M._l2) end; if M._l1 then M._l1:SetText(FText.FromString(t)); if col then M._l1:SetColorAndOpacity(FSlateColor(col)) end end; if M._l2 then M._l2:SetText(FText.FromString(s)) end end) end
local function alive(a) if not isValid(a) then return false end; local ok, d = pcall(function() return a.IsDead and a:IsDead() or a.bIsDead end); return not (ok and d) end
local function boss(id) local ok = false; pcall(function() local gm = GameplayStatics.GetGameMode(UEDataStore.getWorldContext()); gm:GetBattleRule():DebugForceStartExtraMission(id, 0.0); ok = true end); return ok end
local function iterMonsters(ps, fn)
	if not isValid(ps) then return end
	pcall(function()
		local ml = ps.MonstersInBattle; if not ml then return end
		if ml.Num ~= nil and ml.Get ~= nil then for i = 0, ml:Num() - 1 do fn(ml:Get(i)) end
		elseif type(ml) == "table" then for _, m in pairs(ml) do fn(m) end end
	end)
end
local function collectMonsters(ps, loc, minDist)
	local out = {}
	iterMonsters(ps, function(m)
		if alive(m) then
			local l = m:K2_GetActorLocation()
			if l then
				local d = math.sqrt((l.X - loc.X)^2 + (l.Y - loc.Y)^2)
				if d >= (minDist or 0) then
					local nm = tostring(m)
					local prio = (nm:find("Officer") or nm:find("Shinra") or nm:find("Soldier") or nm:find("Trooper")) and 0 or 1
					table.insert(out, { actor = m, dist = d, prio = prio })
				end
			end
		end
	end)
	table.sort(out, function(a, b) if a.prio ~= b.prio then return a.prio < b.prio end; return a.dist < b.dist end)
	return out
end
local function warpNearZone(h, loc, slotIdx)
	if not alive(h) then return end
	pcall(function()
		local w = UEDataStore.getWorldContext(); local ang = ((slotIdx or 0) * 0.57) + (math.random() * 0.35); local rad = 1600 + ((slotIdx or 0) % 4) * 350 + math.random() * 220
		local tx, ty, tz = loc.X + math.cos(ang) * rad, loc.Y + math.sin(ang) * rad, (loc.Z or 0) + 120
		pcall(function() local hit = FHitResult(); local ok = KismetSystemLibrary.LineTraceSingle(w, FVector(tx, ty, (loc.Z or 0) + 3000), FVector(tx, ty, (loc.Z or 0) - 3000), ETraceTypeQuery.TraceTypeQuery1, false, {h}, EDrawDebugTrace.None, hit, true); if ok and hit and hit.bBlockingHit and hit.ImpactPoint then tz = hit.ImpactPoint.Z + 110 end end)
		h:K2_SetActorLocation(FVector(tx, ty, tz), false, FHitResult(), true)
		local nav = import("NavigationSystemV1").GetNavigationSystem(w); if nav ~= nil then nav:RegisterNavigationInvoker(h, 6000, 8000) end
	end)
end
local function scanHvt(ps, pl, loc)
	local mc, bb, bd = 0, nil, nil
	iterMonsters(ps, function(m)
		if alive(m) then local l = m:K2_GetActorLocation(); if l then mc = mc + 1; local d = math.sqrt((l.X - loc.X)^2 + (l.Y - loc.Y)^2); if not bd or d < bd then bb, bd = m, d end end end
	end)
	if M._pm and mc < M._pm then M._mk = M._mk + (M._pm - mc) end; M._pm = mc
	if M._hvt and not alive(M._hvt) then M._killHvt, M._hvt = true, nil end
	if not M._hvt and not M._killHvt and bb then M._hvt = bb end
	if alive(M._hvt) then local hl = M._hvt:K2_GetActorLocation(); if hl then local dx, dy = hl.X - loc.X, hl.Y - loc.Y; return math.floor(math.sqrt(dx*dx + dy*dy) / 100), dir8(dx, dy) end end
end
local function summonAmbushWave(ps, pl, loc)
	M._ambTry = (M._ambTry or 0) + 1; boss(({2, 3, 1})[((M._ambTry - 1) % 3) + 1] or 2)
	local pool = collectMonsters(ps, loc, 0)
	if #pool > 0 and #pool < 11 then
		pcall(function()
			local w = UEDataStore.getWorldContext(); local tmpl = pool[1].actor; local cls = tmpl and tmpl.GetClass and tmpl:GetClass() or nil
			if w and w.SpawnActor and cls then
				for k = #pool + 1, 11 do
					local ang = (k * 0.57); local rad = 1800 + (k % 4) * 320
					local sp = w:SpawnActor(cls, FVector(loc.X + math.cos(ang)*rad, loc.Y + math.sin(ang)*rad, (loc.Z or 0) + 120), FRotator(0, 0, 0))
					if alive(sp) then table.insert(pool, { actor = sp, dist = rad, prio = 0 }) end
				end
			end
		end)
	end
	local aliveSquad = {}; for _, a in ipairs(M._ambSquad or {}) do if alive(a) then aliveSquad[tostring(a)] = true end end
	local hvtActor = alive(M._ambHvt) and M._ambHvt or nil
	if not hvtActor then
		for _, cand in ipairs(pool) do if not aliveSquad[tostring(cand.actor)] then hvtActor = cand.actor; M._ambHvt = hvtActor; aliveSquad[tostring(hvtActor)] = true; warpNearZone(hvtActor, loc, 0); break end end
	else local hl = hvtActor:K2_GetActorLocation(); if hl and math.sqrt((hl.X-loc.X)^2+(hl.Y-loc.Y)^2) > 4500 then warpNearZone(hvtActor, loc, 0) end end
	local newSquad, slot = {}, 1; if alive(hvtActor) then table.insert(newSquad, hvtActor) end
	for _, a in ipairs(M._ambSquad or {}) do if alive(a) and a ~= hvtActor and #newSquad < 11 then table.insert(newSquad, a); local al = a:K2_GetActorLocation(); if al and math.sqrt((al.X-loc.X)^2+(al.Y-loc.Y)^2) > 4800 then warpNearZone(a, loc, slot) end; slot = slot + 1 end end
	for _, cand in ipairs(pool) do if #newSquad >= 11 then break end; if not aliveSquad[tostring(cand.actor)] then aliveSquad[tostring(cand.actor)] = true; table.insert(newSquad, cand.actor); warpNearZone(cand.actor, loc, slot); slot = slot + 1 end end
	M._ambSquad = newSquad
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
		if true then M._land, M._bNext = true, M._t+6; local s = math.floor(math.abs(loc.X)+math.abs(loc.Y)+os.clock()*1000); local a, d = ((s%360)/180)*math.pi, 9500+(s%5000); M._zx, M._zy = math.max(-45000,math.min(45000,loc.X+math.cos(a)*d)), math.max(-45000,math.min(45000,loc.Y+math.sin(a)*d)) else return end
	end
	if not M._boss and M._bTry<3 and rnd>=1 and M._t>=M._bNext then M._bTry=M._bTry+1; M._bNext=M._t+25; boss(({2,1,3})[M._bTry] or 2) end
	local hd, hdir = scanHvt(ps, pl, loc); local pk = 0; pcall(function() pk = tonumber(bs._battlePlayerDataStore._killCount) or 0 end); if not M._bk then M._bk = pk end
	local rk = math.max(0, pk-M._bk) + M._mk; M._smp = 1 + (M._killHvt and 2 or 0) + math.floor(rk/2); if not M._done and (M._killHvt or rk>=4) then M._done = true end
	bs._ff7fsPveSamples, bs._ff7fsPveHvtCleared, bs._ff7fsActiveMatchEvent = M._smp, (M._killHvt or M._ambHvtKilled) and 1 or 0, M._done and string.format("pve_m2_s%d_hvt%d",M._smp,(M._killHvt or M._ambHvtKilled) and 1 or 0) or "pve_m2_incomplete"
	local dx, dy = M._zx-loc.X, M._zy-loc.Y; local dCm = math.sqrt(dx*dx+dy*dy); local dM, dir = math.floor(dCm/100), dir8(dx,dy); local yaw; pcall(function() yaw = UEDataStore.getPlayerController():GetControlRotation().Yaw end); local th = turn(dx,dy,yaw)
	updateWaypoint(M._zx, M._zy, loc.Z or 0, dM, dir, th, M._done); if not M._done then if M._t>=M._nh then M._nh=M._t+0.2; hud(string.format("HVT OR %d/4 | %d SMPL",math.min(4,rk),M._smp), string.format("EZ %dm %s%s%s",dM,dir,th,hd and string.format(" | HVT %dm %s",hd,hdir) or ""), FLinearColor(0.95,0.68,0.18,0.92)) end; return end
	if dCm <= 3500 and not M._ext then
		M._et = M._et + (dt or 0); local rem = math.max(0, math.ceil(45 - M._et)); if not M._amb and rem<=30 then M._amb=true; M._ambNext=M._t+2.5; summonAmbushWave(ps, pl, loc) end
		local sq = 0; if M._amb then for _, a in ipairs(M._ambSquad or {}) do if alive(a) then sq = sq + 1 end end; if (not alive(M._ambHvt) or sq < 11) and M._t >= (M._ambNext or 0) then M._ambNext = M._t + 3.0; summonAmbushWave(ps, pl, loc); sq = 0; for _, a in ipairs(M._ambSquad or {}) do if alive(a) then sq = sq + 1 end end end end
		local ambTxt = "HOLD 35m ZONE"; if M._amb then local esc = math.max(0, sq - (alive(M._ambHvt) and 1 or 0)); if alive(M._ambHvt) then local al = M._ambHvt:K2_GetActorLocation(); if al then local adx, ady = al.X-loc.X, al.Y-loc.Y; ambTxt = string.format("AMBUSH HVT %dm %s (+%d)", math.floor(math.sqrt(adx*adx+ady*ady)/100), dir8(adx,ady), esc) end elseif sq > 0 then ambTxt = string.format("AMBUSH SQUAD (%d)", sq) end end
		if M._t>=M._nh then M._nh=M._t+0.2; hud(string.format("%sEXT %ds | %d SMPL",M._amb and "AMBUSH! " or "",rem,M._smp), ambTxt, M._amb and FLinearColor(0.96,0.28,0.22,0.95) or FLinearColor(0.16,0.92,0.72,0.95)) end
		if M._et>=45 then M._ext=true; hud(string.format("EXTRACTED! +%d SMPL",M._smp),"Returning to HQ...",FLinearColor(0.20,0.98,0.55,1.0)); pcall(bs.ff7fsSaveBattleResultSnapshot,bs,"pve_extracted",1); pcall(function() bs._scene:requestReturnLobby() end) end
	else if M._et>0 and not M._ext then M._et=0 end; if M._t>=M._nh then M._nh=M._t+0.2; hud(string.format("EZ OPEN | %d SMPL",M._smp), string.format("EZ %dm %s%s",dM,dir,th), FLinearColor(0.18,0.88,0.96,0.95)) end end
end
function M.disposeBattle() M._t, M._l1, M._l2, M._bdr, M._wp, M._hvt, M._ambHvt, M._ambSquad = nil, nil, nil, nil, nil, nil, nil end
Global.ExtractionDirector = M; return M
