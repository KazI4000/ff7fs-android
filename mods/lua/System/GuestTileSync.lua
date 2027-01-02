-- Keeps Midgar's World Composition tiles loaded around players in multiplayer.
local M = {}

local MAPS = { "MidgarCityS4", "MidgarCity", "MidgarSlum" }
local LAYERS = { "Landscape", "Terrain", "NoCull", "Indoor", "Accessory", "Megastructure", "Ornament", "FX" }
-- Upper-plate ground tiles use their own naming (x0y4A), so they are listed here.
local GROUND = {
	MidgarCity = { x0y0 = "A", x0y1 = "ABC", x0y2 = "A B C D E", x1y0 = "A BC D", x1y2 = "AC B D",
		x2y0 = "A B C D", x2y1 = "A B C D", x2y2 = "ABCD" },
	MidgarCityS4 = { x0y4 = "A B C D", x1y4 = "A B C D", x2y3 = "A B C D", x3y2 = "A B C D",
		x4y0 = "A B C D", x4y1 = "A B C D" },
}

local function cellOf( v )
	return math.max( 0, math.min( 4, math.floor( ( v + 127500 ) / 51000 ) ) )
end

local function worldContext()
	return UEDataStore and UEDataStore.getWorldContext and UEDataStore.getWorldContext()
end

local function statics()
	return GameplayStatics or ( import and import( "GameplayStatics" ) )
end

local function hold( l )
	l.bDisableDistanceStreaming = true
	l:SetShouldBeLoaded( true )
	l:SetShouldBeVisible( true )
end

local function lookup( world, name, found )
	local ok, l = pcall( statics().GetStreamingLevel, world, name )
	if ok and isValid( l ) then
		table.insert( found, l )
		pcall( hold, l )
	end
end

function M.isHost()
	local w = worldContext()
	local gs = statics()
	local ok, gm = pcall( gs and gs.GetGameMode, w )
	return ( isValid( w ) and ok and isValid( gm ) ) == true
end

function M.pin3x3( bs, world, centers )
	if not statics() or not isValid( world ) then return end
	bs._ff7fsPinned, bs._ff7fsRetry = bs._ff7fsPinned or {}, bs._ff7fsRetry or {}
	local pinned, retry, now = bs._ff7fsPinned, bs._ff7fsRetry, os.time()
	local want = { ground = true }
	for _, c in ipairs( centers ) do
		for dx = -1, 1 do for dy = -1, 1 do
			local nx, ny = c.gx + dx, c.gy + dy
			if nx >= 0 and nx <= 4 and ny >= 0 and ny <= 4 then want[nx .. "_" .. ny] = true end
		end end
	end
	for k in pairs( want ) do
		if not pinned[k] and now >= ( retry[k] or 0 ) then
			local found = {}
			if k == "ground" then
				for map, cells in pairs( GROUND ) do
					for cell, parts in pairs( cells ) do
						for part in parts:gmatch( "%S+" ) do
							lookup( world, map .. "_Landscape_" .. cell .. part, found )
						end
					end
				end
				if ff7fsLog then ff7fsLog( "[Tiles] ground found=" .. #found ) end
			else
				for _, map in ipairs( MAPS ) do
					for _, layer in ipairs( LAYERS ) do
						lookup( world, map .. "_" .. layer .. "_x" .. ( k:gsub( "_", "_y" ) ), found )
					end
				end
			end
			if #found > 0 then pinned[k] = found else retry[k] = now + 5 end
		end
	end
	for k, levels in pairs( pinned ) do
		if not want[k] then
			for _, l in ipairs( levels ) do pcall( function() l.bDisableDistanceStreaming = false end ) end
			pinned[k] = nil
		end
	end
end

-- Something in the game keeps cancelling our requests, so restore them every frame.
function M.keep( bs )
	for _, levels in pairs( bs._ff7fsPinned or {} ) do
		for _, l in ipairs( levels ) do
			pcall( function()
				if not ( l.bDisableDistanceStreaming and l.bShouldBeLoaded and l.bShouldBeVisible ) then hold( l ) end
			end )
		end
	end
end

-- Safety net: bring back a player who has dropped far below the map.
function M.rescue( bs, ch, mv, loc, key, grounded )
	if not ( loc and loc.Z and isValid( mv ) and EMovementMode ) then return end
	bs._ff7fsSafe = bs._ff7fsSafe or {}
	local s = bs._ff7fsSafe[key] or {}
	bs._ff7fsSafe[key] = s
	if grounded and mv.MovementMode == EMovementMode.MOVE_Walking then s.x, s.y, s.z = loc.X, loc.Y, loc.Z return end
	if loc.Z > -2000 or os.time() < ( s.next or 0 ) then return end
	s.next = os.time() + 3
	local to = s.z and FVector( s.x, s.y, s.z + 150 )
	if not to then
		if key == "guest" then return end -- the host decides where an unlanded guest goes
		local ok, h = pcall( function() return UEDataStore.getPlayerState():GetCurrentCharacter():K2_GetActorLocation() end )
		if not ( ok and h and h.Z and h.Z > -2000 ) then return end
		to = FVector( h.X + 150, h.Y, h.Z + 200 )
	end
	pcall( mv.StopMovementImmediately, mv )
	pcall( ch.K2_SetActorLocation, ch, to, false, FHitResult(), true )
	if ff7fsLog then ff7fsLog( string.format( "[Rescue] %s at X=%.0f Y=%.0f", key, loc.X, loc.Y ) ) end
end

-- Called every frame on both devices.
function M.tickHost( bs )
	M.keep( bs )
	local clk = bs._ff7fsBotClock or 0.0
	if clk < ( bs._ff7fsTileNext or 0.0 ) then return end
	bs._ff7fsTileNext = clk + 0.15
	local ok, err = pcall( function()
		if not M.isHost() then return end
		local cm = ConnectionManager and ConnectionManager.getInstance and ConnectionManager.getInstance()
		if cm and cm.fetchHostGuestTiles and clk >= ( bs._ff7fsPollNext or 0.0 ) then
			bs._ff7fsPollNext = clk + 0.35
			cm:fetchHostGuestTiles( function( okR, d ) if okR and d and d.guests then bs._ff7fsRepGuests = d.guests end end )
		end
		local byPid, centers = {}, {}
		for _, g in ipairs( bs._ff7fsRepGuests or {} ) do
			if g.gx and g.gy then table.insert( centers, { gx = g.gx, gy = g.gy } ) end
			if g.pid then byPid[tostring( g.pid )] = g end
		end
		local st, myPs = UEDataStore.getGameState(), UEDataStore.getPlayerState()
		if isValid( st ) and st.PlayerArray then
			for i = 0, st.PlayerArray:Num() - 1 do
				local ps = st.PlayerArray:Get( i )
				if isValid( ps ) and ps ~= myPs and not ps.bIsABot then
					local ch = ps:GetCurrentCharacter()
					local loc = isValid( ch ) and ch:K2_GetActorLocation() or nil
					if loc and loc.X then
						table.insert( centers, { gx = cellOf( loc.X ), gy = cellOf( loc.Y ) } )
						if byPid[tostring( ps.PlayerId or "" )] then
							M.rescue( bs, ch, ch.CharacterMovement, loc, "host-" .. tostring( ps.PlayerId ), true )
						end
					end
				end
			end
		end
		if #centers > 0 then M.pin3x3( bs, worldContext(), centers ) end
	end )
	if not ok and ff7fsLog then ff7fsLog( "[Tiles] host ERR " .. tostring( err ) ) end
end

function M.tickGuest( bs )
	local clock = bs._ff7fsBotClock or 0.0
	if clock < ( bs._ff7fsGuestNext or 0.0 ) then return end
	bs._ff7fsGuestNext = clock + 0.12
	local ok, err = pcall( function()
		if M.isHost() then return end
		local myPs = UEDataStore and UEDataStore.getPlayerState and UEDataStore.getPlayerState() or nil
		if not isValid( myPs ) or myPs.GetPlayerBattleState == nil or myPs:GetPlayerBattleState() ~= EStPlayerBattleState.Battle then return end
		local player = myPs:GetCurrentCharacter()
		if not isValid( player ) or not isValid( player.CharacterMovement ) then return end
		local mv, loc = player.CharacterMovement, player:K2_GetActorLocation()
		if not loc or loc.Z == nil then return end
		local gx, gy = cellOf( loc.X ), cellOf( loc.Y )
		local w = worldContext()
		if loc.Z <= 44000.0 and isValid( w ) then M.pin3x3( bs, w, { { gx = gx, gy = gy } } ) end

		if bs._ff7fsObjTypes == nil and StBattleLibrary and StBattleLibrary.GetEmptyTraceSignalObjectTypes and ECollisionChannel then
			local ot = StBattleLibrary.GetEmptyTraceSignalObjectTypes()
			if ot and ot.Add then ot:Add( StBattleLibrary.ConvertToObjectType( ECollisionChannel.ECC_WorldStatic ) ); bs._ff7fsObjTypes = ot end
		end
		local hasFloor = false
		if loc.Z <= 44000.0 and bs._ff7fsObjTypes and CommonUtility and CommonUtility.useLineTraceSingle then
			local ign = StBattleLibrary.GetEmptyTraceSignalIgnoreActors()
			if ign and ign.Add then ign:Add( player ) end
			local okT, isHit = pcall( CommonUtility.useLineTraceSingle, FVector( loc.X, loc.Y, loc.Z + 40.0 ), FVector( loc.X, loc.Y, loc.Z - 1400.0 ), bs._ff7fsObjTypes, ign, false )
			hasFloor = okT and isHit == true
		end

		local cell = gx .. "_" .. gy
		local moved = bs._ff7fsRepX == nil or ( math.abs( loc.X - bs._ff7fsRepX ) + math.abs( loc.Y - bs._ff7fsRepY ) + math.abs( loc.Z - bs._ff7fsRepZ ) > 120.0 )
		if moved or bs._ff7fsRepCell ~= cell or clock >= ( bs._ff7fsRepNext or 0.0 ) then
			bs._ff7fsRepX, bs._ff7fsRepY, bs._ff7fsRepZ = loc.X, loc.Y, loc.Z
			bs._ff7fsRepCell, bs._ff7fsRepNext = cell, clock + 0.35
			local cm = ConnectionManager and ConnectionManager.getInstance and ConnectionManager.getInstance()
			if cm and cm.reportGuestTile then cm:reportGuestTile( { pid = tostring( myPs.PlayerId or "" ), x = loc.X, y = loc.Y, z = loc.Z, gx = gx, gy = gy, has_floor = hasFloor } ) end
		end
		M.rescue( bs, player, mv, loc, "guest", hasFloor )
	end )
	if not ok and ff7fsLog then ff7fsLog( "[Tiles] guest ERR " .. tostring( err ) ) end
end

return M
