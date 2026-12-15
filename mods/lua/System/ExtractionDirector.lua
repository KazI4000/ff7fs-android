-- [FF7FS PvE Extraction] Authorial Helldivers-style Solo Extraction Loop (Milestone 1)
local M = {}

local PVE_FLAG_PATH = "/data/data/com.square_enix.android_googleplay.ff7fsww/files/ff7fs/pve_mode.flag"

function M.isEnabled()
	local f = io.open( PVE_FLAG_PATH, "r" )
	if f then
		f:close()
		return true
	end
	return false
end

local function logPve( msg )
	if ff7fsLog then
		ff7fsLog( "[PVE_EXTRACT] " .. tostring( msg ) )
	end
end

local function showBanner( title, sub )
	pcall( function()
		if CommonUtility and CommonUtility.showAnnounce then
			CommonUtility.showAnnounce( tostring( title ), tostring( sub or "" ) )
		end
	end )
end

function M.resetState()
	M._elapsed = 0
	M._sawAirborne = false
	M._landed = false
	M._r1BossStarted = false
	M._r2BossStarted = false
	M._extractTimer = 0
	M._extractDuration = 60.0
	M._extracted = false
	M._nextAnnounce = 0
	-- Milestone 1 extraction zone: Central Sector (X=0, Y=0), radius 3500 cm (35m)
	M._ezX = 0.0
	M._ezY = 0.0
	M._ezRadius = 3500.0
end

local function triggerExtraMission( missionId, label, round )
	local world = UEDataStore.getWorldContext()
	local gameMode = ( GameplayStatics ~= nil and GameplayStatics.GetGameMode ~= nil ) and GameplayStatics.GetGameMode( world ) or nil
	local rule = ( isValid( gameMode ) and gameMode.GetBattleRule ~= nil ) and gameMode:GetBattleRule() or nil
	if not isValid( rule ) or rule.DebugForceStartExtraMission == nil then
		logPve( "BattleRule not available yet for " .. label )
		return false
	end
	local ok, err = pcall( function() rule:DebugForceStartExtraMission( missionId, 0.0 ) end )
	logPve( string.format( "Triggered Extra Mission %s (ID=%d, round=%d, ok=%s, err=%s)",
		label, missionId, round, tostring( ok ), tostring( err ) ) )
	if ok then
		showBanner( "HVT BOSS DETECTED: " .. label, "Eliminate target or extract at Central Sector (0,0)!" )
	end
	return ok
end

local function scanNearestMonster( ps, playerLoc )
	local nearestM = nil
	local count = 0
	pcall( function()
		local mList = ps.MonstersInBattle
		if mList == nil then return end
		local n = ( mList.Num ~= nil ) and mList:Num() or 0
		for i = 0, n - 1 do
			local mob = mList:Get( i )
			if isValid( mob ) and not mob.bHidden then
				local mLoc = mob:K2_GetActorLocation()
				if mLoc ~= nil then
					count = count + 1
					local dx = ( mLoc.X or 0 ) - ( playerLoc.X or 0 )
					local dy = ( mLoc.Y or 0 ) - ( playerLoc.Y or 0 )
					local dM = math.floor( math.sqrt( dx * dx + dy * dy ) / 100.0 )
					if nearestM == nil or dM < nearestM then
						nearestM = dM
					end
				end
			end
		end
	end )
	return count, nearestM
end

function M.tickBattle( battleSys, dt )
	if not M.isEnabled() then return end
	if M._elapsed == nil then M.resetState() end
	M._elapsed = M._elapsed + ( dt or 0 )

	local ps = UEDataStore and UEDataStore.getPlayerState and UEDataStore.getPlayerState() or nil
	if not isValid( ps ) then return end

	local st = ps:GetPlayerBattleState()

	-- Only treat Dead as a mission wipe AFTER landing and round >= 2 (so Round 1 auto-respawn works)
	if st == EStPlayerBattleState.Dead then
		if M._landed and not M._extracted and not battleSys._ff7fsResultSaved then
			local gameState = UEDataStore and UEDataStore.getGameState and UEDataStore.getGameState() or nil
			local okR, round = pcall( function() return gameState:GetBattleRound() end )
			round = ( okR and tonumber( round ) ) or 0
			if round >= 2 then
				M._extracted = true
				logPve( "KIA — Extraction failed! Forfeiting samples." )
				pcall( battleSys.ff7fsSaveBattleResultSnapshot, battleSys, "pve_wipe", 2 )
			end
		end
		return
	end

	if EStPlayerBattleState ~= nil and st ~= EStPlayerBattleState.Battle then
		return
	end

	local player = ps:GetCurrentCharacter()
	if not isValid( player ) then return end

	-- Detect landing using CharacterMovement:IsMovingOnGround()
	if not M._landed then
		local move = player.CharacterMovement
		if isValid( move ) and move.IsMovingOnGround ~= nil then
			if not move:IsMovingOnGround() then
				M._sawAirborne = true
			elseif M._sawAirborne or M._elapsed > 15.0 then
				M._landed = true
				logPve( "Player landed in Battle state!" )
				showBanner( "EXTRACTION MISSION ACTIVE", "Eliminate HVT Boss & reach Central Sector (0,0) to extract!" )
			end
		elseif M._elapsed > 15.0 then
			M._landed = true
		end
		if not M._landed then return end
	end

	-- Round 1: trigger Mission ID 2 (Cloud Shadow, valid at round 1)
	-- Round 2: trigger Mission ID 1 (Guard Scorpion, valid at round 2)
	local gameState = UEDataStore and UEDataStore.getGameState and UEDataStore.getGameState() or nil
	local okR, round = pcall( function() return gameState:GetBattleRound() end )
	round = ( okR and tonumber( round ) ) or 0

	if not M._r1BossStarted and round >= 1 then
		if triggerExtraMission( 2, "CLOUD SHADOW", round ) then
			M._r1BossStarted = true
		end
	elseif not M._r2BossStarted and round >= 2 then
		if triggerExtraMission( 1, "GUARD SCORPION", round ) then
			M._r2BossStarted = true
		end
	end

	-- Check distance to Extraction Zone (X=0, Y=0) & live monsters
	local loc = player:K2_GetActorLocation()
	if loc == nil then return end
	local dx = ( loc.X or 0 ) - M._ezX
	local dy = ( loc.Y or 0 ) - M._ezY
	local distCm = math.sqrt( dx * dx + dy * dy )
	local distM = math.floor( distCm / 100.0 )

	if distCm <= M._ezRadius and not M._extracted then
		M._extractTimer = M._extractTimer + ( dt or 0 )
		local rem = math.max( 0, math.ceil( M._extractDuration - M._extractTimer ) )
		if M._elapsed >= M._nextAnnounce then
			M._nextAnnounce = M._elapsed + 5.0
			logPve( string.format( "HOLDING EXTRACTION ZONE — %ds remaining!", rem ) )
			showBanner( "EXTRACTING: " .. tostring( rem ) .. "s", "Hold the Extraction Zone!" )
		end
		if M._extractTimer >= M._extractDuration then
			M._extracted = true
			logPve( "EXTRACTION COMPLETE! Saving Victory (rank=1)." )
			showBanner( "EXTRACTION COMPLETE!", "Returning to Shinra HQ with samples..." )
			pcall( battleSys.ff7fsSaveBattleResultSnapshot, battleSys, "pve_extracted", 1 )
			pcall( function()
				if battleSys._scene and battleSys._scene.requestReturnLobby then
					battleSys._scene:requestReturnLobby()
				end
			end )
		end
	else
		if M._extractTimer > 0 and not M._extracted then
			M._extractTimer = 0
			logPve( "Left Extraction Zone — timer reset!" )
			showBanner( "EXTRACTION PAUSED", "Return to Extraction Zone (" .. tostring( distM ) .. "m)" )
		elseif M._elapsed >= M._nextAnnounce then
			M._nextAnnounce = M._elapsed + 15.0
			local mobCount, nearestMobM = scanNearestMonster( ps, loc )
			local mobInfo = ( nearestMobM ~= nil ) and string.format( " | Hostiles: %d (nearest %dm)", mobCount, nearestMobM ) or ""
			logPve( string.format( "Extraction Zone: %dm%s", distM, mobInfo ) )
		end
	end
end

function M.disposeBattle()
	M._elapsed = nil
end

Global.ExtractionDirector = M
return M
