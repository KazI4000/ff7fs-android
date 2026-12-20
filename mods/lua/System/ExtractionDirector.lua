pcall( require, "System/ErrorReporter" )
local M = {}
function M.isEnabled() local now = os.clock(); if M._en ~= nil and now < (M._enNext or 0) then return M._en end; M._enNext = now + 1.0; local d = (type(ff7fsGetFilesDir) == "function" and ff7fsGetFilesDir()) or "/data/data/com.square_enix.android_googleplay.ff7fsww/files"; local f = io.open(d .. "/ff7fs/pve_mode.flag", "r"); if f then f:close(); M._en = true else M._en = false end; return M._en end
function M.resetState() if M._uiRoot ~= nil then pcall(function() M._uiRoot:RemoveFromViewport() end) end; M._t, M._nh, M._air, M._land, M._zx, M._zy, M._et, M._ext, M._hvt, M._killHvt, M._done, M._bk, M._mk, M._pm, M._smp, M._boss, M._bTry, M._bNext, M._amb, M._ambTry, M._ambNext, M._ambHvt, M._ambSquad, M._uiRoot, M._l1, M._l2, M._bdr, M._wpBg, M._wp, M._wpBgSlot, M._wpSlot = 0, 0, false, false, 0, 0, 0, false, nil, false, false, nil, 0, nil, 1, false, 0, 0, false, 0, 0, nil, {}, nil, nil, nil, nil, nil, nil, nil, nil end
local function dir8(dx, dy) local d = (math.deg(math.atan(dy, dx)) + 360) % 360; local c = {"E","NE","N","NW","W","SW","S","SE"}; return c[(math.floor((d + 22.5) / 45) % 8) + 1] end
local function turn(dx, dy, yaw) if not yaw then return "" end; local r = ((math.deg(math.atan(dy, dx)) - yaw + 540) % 360) - 180; if math.abs(r) < 20 then return " [▲ AHEAD]" elseif math.abs(r) > 150 then return " [▼ BEHIND]" elseif r > 0 then return string.format(" [▶ RIGHT %d°]", math.floor(r)) else return string.format(" [◀ LEFT %d°]", math.floor(-r)) end end
local function slotAt(c, w, ax, ay, alx, aly, px, py, sx, sy) local sl = c:AddChildToCanvas(w); if sl ~= nil then local a = FAnchors(); a.Minimum = FVector2D(ax, ay); a.Maximum = FVector2D(ax, ay); sl:SetAnchors(a); sl:SetAlignment(FVector2D(alx, aly)); sl:SetAutoSize(sx == nil); if sx then sl:SetSize(FVector2D(sx, sy)) end; sl:SetPosition(FVector2D(px, py)) end; return sl end
local function ensureHud()
	if M._uiRoot ~= nil and slua ~= nil and slua.isValid(M._uiRoot) and M._l1 ~= nil and slua.isValid(M._l1) then
		local inVp = false; pcall(function() inVp = M._uiRoot:IsInViewport() end)
		if not inVp then pcall(function() M._uiRoot:AddToViewport(8500) end) end
		pcall(M._uiRoot.SetVisibility, M._uiRoot, ESlateVisibility.HitTestInvisible)
		return true
	end
	if LuaUtility == nil or PathUtility == nil or ExImage == nil or ExTextBlock == nil then return false end
	local ok = pcall(function()
		local root = LuaUtility.loadUI(PathUtility.getUIUMGPath("Lobby/Common/Backgorund2d_WBP.Backgorund2d_WBP")); if not root then return end
		local bg = root:FindWidget("background"); local c = bg and bg:GetParent(); if not c then return end
		bg:SetVisibility(ESlateVisibility.Collapsed); root:SetVisibility(ESlateVisibility.HitTestInvisible); c:SetVisibility(ESlateVisibility.HitTestInvisible)
		local tex = slua.loadObject("/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture")
		local fm, fs; pcall(function() fm = FontHolder.getInstance():getFontData(Define.FontName.DEFAULT_MEDIUM_WHITE); fs = FontHolder.getInstance():getFontData(Define.FontName.DEFAULT_SMALL_WHITE) or fm end)
		local bdr = ExImage(); if tex then bdr:SetBrushFromTexture(tex, false) end; bdr:SetColorAndOpacity(FLinearColor(0.03,0.06,0.11,0.82)); bdr:SetVisibility(ESlateVisibility.HitTestInvisible); slotAt(c, bdr, 0.5, 0, 0.5, 0, 0, 64, 460, 62)
		local l1 = ExTextBlock(); if fm then pcall(l1.SetFontDataAsset, l1, fm) end; l1:SetText("PVE EXTRACTION"); pcall(l1.SetColorAndOpacity, l1, FSlateColor(FLinearColor(0.95,0.68,0.18,0.98))); l1:SetVisibility(ESlateVisibility.HitTestInvisible); slotAt(c, l1, 0.5, 0, 0.5, 0, 0, 69)
		local l2 = ExTextBlock(); if fs then pcall(l2.SetFontDataAsset, l2, fs) end; l2:SetText("Land to start contract"); pcall(l2.SetColorAndOpacity, l2, FSlateColor(FLinearColor(0.88,0.93,0.98,0.96))); l2:SetVisibility(ESlateVisibility.HitTestInvisible); slotAt(c, l2, 0.5, 0, 0.5, 0, 0, 97)
		local wpBg = ExImage(); if tex then wpBg:SetBrushFromTexture(tex, false) end; wpBg:SetColorAndOpacity(FLinearColor(0.03,0.06,0.11,0.72)); wpBg:SetVisibility(ESlateVisibility.Collapsed); M._wpBgSlot = slotAt(c, wpBg, 0, 0, 0.5, 0.5, 640, 160, 190, 30)
		local wp = ExTextBlock(); if fs then pcall(wp.SetFontDataAsset, wp, fs) end; wp:SetText("◇ EZ"); pcall(wp.SetColorAndOpacity, wp, FSlateColor(FLinearColor(0.98,0.74,0.20,0.96))); wp:SetVisibility(ESlateVisibility.Collapsed); M._wpSlot = slotAt(c, wp, 0, 0, 0.5, 0.5, 640, 160)
		root:AddToViewport(8500); M._uiRoot, M._bdr, M._l1, M._l2, M._wpBg, M._wp = root, bdr, l1, l2, wpBg, wp
	end)
	return ok and M._l1 ~= nil
end
local function updateWaypoint(wx, wy, wz, dM, dir, th, isOpen)
	if not ensureHud() or not M._wp then return end
	pcall(function()
		local pc = UEDataStore and UEDataStore.getPlayerController and UEDataStore.getPlayerController() or nil; if not isValid(pc) then return end
		local scr = FVector2D(0, 0); local ok, scrOut = false, nil
		if pc.ProjectWorldLocationToScreen then ok, scrOut = pc:ProjectWorldLocationToScreen(FVector(wx, wy, wz + 220), scr, true) end
		local pt = (type(scrOut) == "userdata" and scrOut.X) and scrOut or scr
		local vx, vy = 1280, 720; pcall(function() local sz = pc:GetViewportSize(); if sz and sz.X > 100 then vx, vy = sz.X, sz.Y end end)
		local sx = math.max(115, math.min(vx - 115, ok and pt and pt.X or (vx * 0.5)))
		local sy = math.max(145, math.min(vy - 95, ok and pt and pt.Y or (vy * 0.24)))
		M._wpBg:SetVisibility(ESlateVisibility.HitTestInvisible); M._wp:SetVisibility(ESlateVisibility.HitTestInvisible)
		if M._wpBgSlot then M._wpBgSlot:SetPosition(FVector2D(sx, sy)) end; if M._wpSlot then M._wpSlot:SetPosition(FVector2D(sx, sy)) end
		M._wp:SetText(string.format("%s EZ %dm %s", isOpen and "◆" or "◇", dM, dir)); pcall(M._wp.SetColorAndOpacity, M._wp, FSlateColor(isOpen and FLinearColor(0.18,0.96,0.78,0.98) or FLinearColor(0.98,0.74,0.20,0.95)))
	end)
end
local function hud(t, s, col) if not ensureHud() then return end; pcall(function() if M._l1 then M._l1:SetText(tostring(t)); if col then pcall(M._l1.SetColorAndOpacity, M._l1, FSlateColor(col)) end end; if M._l2 then M._l2:SetText(tostring(s)) end end) end
local function alive(a) if not isValid(a) then return false end; local ok, d = pcall(function() return (a.IsDead and a:IsDead()) or a.bIsDead or (a.GetHp and a:GetHp() <= 0) end); return not (ok and d) end
local function boss(id) local ok = false; pcall(function() local gm = GameplayStatics.GetGameMode(UEDataStore.getWorldContext()); gm:GetBattleRule():DebugForceStartExtraMission(id, 0.0); ok = true end); return ok end
local function iterHostiles(ps, gs, fn)
	local seen = {}
	if isValid(ps) then pcall(function() local ml = ps.MonstersInBattle; if ml and ml.Num then for i = 0, ml:Num()-1 do local m = ml:Get(i); if isValid(m) and not seen[tostring(m)] then seen[tostring(m)] = true; fn(m, true) end end elseif type(ml) == "table" then for _, m in pairs(ml) do if isValid(m) and not seen[tostring(m)] then seen[tostring(m)] = true; fn(m, true) end end end end) end
	if isValid(gs) then pcall(function() local arr = gs.PlayerArray; local myTid = ps and ps.TeamId; local function ck(e) if not isValid(e) or e == ps or (myTid and e.TeamId == myTid) then return end; if EStPlayerBattleState and e.GetPlayerBattleState and e:GetPlayerBattleState() ~= EStPlayerBattleState.Battle then return end; local ch = e.GetCurrentCharacter and e:GetCurrentCharacter(); if isValid(ch) and not seen[tostring(ch)] then seen[tostring(ch)] = true; fn(ch, false) end end; if arr and arr.Num then for i = 0, arr:Num()-1 do pcall(ck, arr:Get(i)) end elseif type(arr) == "table" then for _, e in pairs(arr) do pcall(ck, e) end end end) end
end
local function collectHostiles(ps, gs, loc)
	local out = {}; iterHostiles(ps, gs, function(m, mob) if alive(m) then local l; pcall(function() l = m:K2_GetActorLocation() end); if l then table.insert(out, { actor = m, dist = math.sqrt((l.X-loc.X)^2+(l.Y-loc.Y)^2), prio = mob and 0 or 1 }) end end end)
	table.sort(out, function(a, b) if a.prio ~= b.prio then return a.prio < b.prio end; return a.dist < b.dist end); return out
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
local function scanHvt(ps, gs, pl, loc)
	local mc, bb, bd = 0, nil, nil
	iterHostiles(ps, gs, function(m)
		if alive(m) then local l = m:K2_GetActorLocation(); if l then mc = mc + 1; local d = math.sqrt((l.X - loc.X)^2 + (l.Y - loc.Y)^2); if not bd or d < bd then bb, bd = m, d end end end
	end)
	if M._pm and mc < M._pm then M._mk = M._mk + (M._pm - mc) end; M._pm = mc
	if M._hvt and not alive(M._hvt) then M._killHvt, M._hvt = true, nil end
	if not M._hvt and not M._killHvt and bb then M._hvt = bb end
	if alive(M._hvt) then local hl = M._hvt:K2_GetActorLocation(); if hl then local dx, dy = hl.X - loc.X, hl.Y - loc.Y; return math.floor(math.sqrt(dx*dx + dy*dy) / 100), dir8(dx, dy) end end
end
local function summonAmbushWave(ps, gs, pl, loc)
	M._ambTry = (M._ambTry or 0) + 1; boss(({2, 3, 1})[((M._ambTry - 1) % 3) + 1] or 2)
	local pool = collectHostiles(ps, gs, loc)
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
		M._land, M._bNext, M._patrol = true, M._t+3, false; M._zx, M._zy, M._zz = loc.X, loc.Y, loc.Z or 0
	end
	if not M._patrol and M._t >= (M._bNext - 1.5) then local pl2 = collectHostiles(ps, gs, loc); if #pl2 > 0 then M._patrol = true; M._hvt = pl2[1].actor; if pl2[1].dist > 6500 then warpNearZone(M._hvt, loc, 0) end; for i = 2, math.min(5, #pl2) do if pl2[i].dist > 7500 then warpNearZone(pl2[i].actor, loc, i - 1) end end end end
	if not M._boss and M._bTry<3 and rnd>=1 and M._t>=M._bNext then M._bTry=M._bTry+1; M._bNext=M._t+25; boss(({2,1,3})[M._bTry] or 2) end
	if M._t >= (M._ns or 0) then M._ns = M._t + 0.25; M._hd, M._hdir = scanHvt(ps, gs, pl, loc) end; local hd, hdir = M._hd, M._hdir; local pk = 0; pcall(function() pk = tonumber(bs._battlePlayerDataStore._killCount) or 0 end); if not M._bk then M._bk = pk end
	local rk = math.max(0, pk-M._bk) + M._mk; M._smp = 1 + (M._killHvt and 2 or 0) + math.floor(rk/2); if not M._done and (M._killHvt or rk>=4) then M._done = true end
	bs._ff7fsPveSamples, bs._ff7fsPveHvtCleared, bs._ff7fsActiveMatchEvent = M._smp, (M._killHvt or M._ambHvtKilled) and 1 or 0, M._done and string.format("pve_m2_s%d_hvt%d",M._smp,(M._killHvt or M._ambHvtKilled) and 1 or 0) or "pve_m2_incomplete"
	local dx, dy = M._zx-loc.X, M._zy-loc.Y; local dCm = math.sqrt(dx*dx+dy*dy); local dM, dir = math.floor(dCm/100), dir8(dx,dy); local yaw; pcall(function() yaw = UEDataStore.getPlayerController():GetControlRotation().Yaw end); local th = turn(dx,dy,yaw)
	if M._t >= (M._nw or 0) then M._nw = M._t + 0.05; updateWaypoint(M._zx, M._zy, M._zz or loc.Z or 0, dM, dir, th, M._done) end; if not M._done then if M._t>=M._nh then M._nh=M._t+0.2; hud(string.format("HVT OR %d/4 | %d SMPL",math.min(4,rk),M._smp), string.format("EZ %dm %s%s%s",dM,dir,th,hd and string.format(" | HVT %dm %s",hd,hdir) or ""), FLinearColor(0.95,0.68,0.18,0.92)) end; return end
	if dCm <= 3500 and not M._ext then
		M._et = M._et + (dt or 0); local rem = math.max(0, math.ceil(45 - M._et)); if not M._amb and rem<=30 then M._amb=true; M._ambNext=M._t+2.5; summonAmbushWave(ps, gs, pl, loc) end
		local sq = 0; if M._amb then for _, a in ipairs(M._ambSquad or {}) do if alive(a) then sq = sq + 1 end end; if (not alive(M._ambHvt) or sq < 11) and M._t >= (M._ambNext or 0) then M._ambNext = M._t + 3.0; summonAmbushWave(ps, gs, pl, loc); sq = 0; for _, a in ipairs(M._ambSquad or {}) do if alive(a) then sq = sq + 1 end end end end
		local ambTxt = "HOLD 35m ZONE"; if M._amb then local esc = math.max(0, sq - (alive(M._ambHvt) and 1 or 0)); if alive(M._ambHvt) then local al = M._ambHvt:K2_GetActorLocation(); if al then local adx, ady = al.X-loc.X, al.Y-loc.Y; ambTxt = string.format("AMBUSH HVT %dm %s (+%d)", math.floor(math.sqrt(adx*adx+ady*ady)/100), dir8(adx,ady), esc) end elseif sq > 0 then ambTxt = string.format("AMBUSH SQUAD (%d)", sq) end end
		if M._t>=M._nh then M._nh=M._t+0.2; hud(string.format("%sEXT %ds | %d SMPL",M._amb and "AMBUSH! " or "",rem,M._smp), ambTxt, M._amb and FLinearColor(0.96,0.28,0.22,0.95) or FLinearColor(0.16,0.92,0.72,0.95)) end
		if M._et>=45 then M._ext=true; hud(string.format("EXTRACTED! +%d SMPL",M._smp),"Returning to HQ...",FLinearColor(0.20,0.98,0.55,1.0)); pcall(bs.ff7fsSaveBattleResultSnapshot,bs,"pve_extracted",1); pcall(function() bs._scene:requestReturnLobby() end) end
	else if M._et>0 and not M._ext then M._et=0 end; if M._t>=M._nh then M._nh=M._t+0.2; hud(string.format("EZ OPEN | %d SMPL",M._smp), string.format("EZ %dm %s%s",dM,dir,th), FLinearColor(0.18,0.88,0.96,0.95)) end end
end
function M.disposeBattle() if M._uiRoot ~= nil then pcall(function() M._uiRoot:RemoveFromViewport() end) end; M._en, M._enNext, M._ns, M._nw, M._zz, M._t, M._uiRoot, M._l1, M._l2, M._bdr, M._wpBg, M._wp, M._wpBgSlot, M._wpSlot, M._hvt, M._ambHvt, M._ambSquad = nil, nil, nil, nil, nil, nil, nil, nil, nil, nil, nil, nil end
Global.ExtractionDirector = M; return M
