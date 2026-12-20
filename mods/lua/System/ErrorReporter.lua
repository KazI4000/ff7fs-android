-----------------------------------------------------
--
-- ErrorReporter
-- [FF7FS local preservation] Anonymous client-side Lua error capture & scrubbing.
-- Sends deduplicated LUA_ERR events over ConnectionManager:sendTelemetry().
--
-----------------------------------------------------
Global.FF7FS_ErrorReporter = Global.FF7FS_ErrorReporter or {}
local M = Global.FF7FS_ErrorReporter

M._seen = M._seen or {}
M._count = M._count or 0
local MAX_REPORTS_PER_SESSION = 8

local function scrubText( s )
    local txt = tostring( s or "" )
    -- Strip local Android/Linux/Windows user paths
    txt = txt:gsub( "/data/user/%d+/[^%s:%)\"']+", "<android_path>" )
    txt = txt:gsub( "/data/data/[^%s:%)\"']+", "<android_path>" )
    txt = txt:gsub( "/sdcard/[^%s:%)\"']+", "<sdcard_path>" )
    txt = txt:gsub( "/home/[^%s:%)\"']+", "<user_path>" )
    txt = txt:gsub( "[A-Za-z]:\\[^%s:%)\"']+", "<win_path>" )
    -- Strip IPv4 addresses and long hex/token strings
    txt = txt:gsub( "%d+%.%d+%.%d+%.%d+", "<ip>" )
    txt = txt:gsub( "github_pat_[%w_]+", "<redacted_token>" )
    txt = txt:gsub( "%x%x%x%x%x%x%x%x%x%x%x%x%x%x%x%x%x%x%x%x%x%x%x%x+", "<redacted_hex>" )
    return txt
end

function M.report( src, err, trace )
    if M._count >= MAX_REPORTS_PER_SESSION then return false end
    local cleanSrc = scrubText( src or "LuaMod" )
    local cleanErr = scrubText( err or "Unknown Lua error" )
    local cleanTrace = scrubText( trace or ( debug and debug.traceback and debug.traceback( "", 2 ) ) or "" )
    local key = cleanSrc .. "|" .. cleanErr:sub( 1, 160 )
    if M._seen[key] then return false end
    M._seen[key] = true
    M._count = M._count + 1

    pcall( function()
        if not ConnectionManager or not ConnectionManager.getInstance then return end
        local cm = ConnectionManager.getInstance()
        if cm == nil or cm.sendTelemetry == nil then return end
        cm:sendTelemetry( {
            kind = "event",
            event = "LUA_ERR",
            src = cleanSrc,
            detail = cleanErr:sub( 1, 600 ),
            trace = cleanTrace:sub( 1, 2500 ),
            version = "1.4.2",
        } )
    end )
    return true
end

function M.safeCall( src, fn, ... )
    if type( fn ) ~= "function" then return false, "not a function" end
    local args = { ... }
    return xpcall(
        function() return fn( table.unpack( args ) ) end,
        function( err )
            local tb = ( debug and debug.traceback and debug.traceback( tostring( err ), 2 ) ) or tostring( err )
            M.report( src, err, tb )
            return err
        end
    )
end

Global.FF7FS_ReportError = M.report
Global.FF7FS_SafeCall = M.safeCall
return M
