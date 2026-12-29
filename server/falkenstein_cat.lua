-- wf_falkenstein: names the player who shoots at the server cat.
-- Optional, for ET: Legacy servers. Put it into the folder "legacy" of the server and add it to lua_modules, e.g.
--     set lua_modules "falkenstein_cat.lua"
-- Without it everything works too, the map then only says that "somebody" did it.

local last = {}

function et_InitGame()
    et.RegisterModname("falkenstein_cat 1.0")
end

function et_Damage(target, attacker)
    if attacker < 0 or attacker >= tonumber(et.trap_Cvar_Get("sv_maxclients")) then return end
    local name = et.gentity_get(target, "scriptName")
    if type(name) ~= "string" or not string.find(name, "^egg_cat_%d$") then return end
    local now = et.trap_Milliseconds()
    if last[attacker] and now - last[attacker] < 1000 then return end
    last[attacker] = now
    local who = et.gentity_get(attacker, "pers.netname")
    et.trap_SendServerCommand(-1, "chat \"" .. who .. " ^7shot at the server cat! ^1ANIMAL KILLER!\"")
    et.trap_SendServerCommand(-1, "cp \"" .. who .. " ^7is an animal killer!\"")
end
