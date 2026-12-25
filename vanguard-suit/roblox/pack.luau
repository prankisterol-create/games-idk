-- lune run pack.luau : wraps the sources into one file that Roblox Studio can insert
local fs, roblox = require("@lune/fs"), require("@lune/roblox")
local here = debug.info(1, "s"):gsub('^%[string "', ""):gsub('"%]$', ""):gsub("[^/]*$", "")
if here == "" then here = "./" end
local root = roblox.Instance.new("Script"); root.Name = "VanguardSuit"
root.Source = fs.readFile(here .. "src/Server.server.luau")
for _, m in { "Config", "Motion", "SuitData" } do
	local s = roblox.Instance.new("ModuleScript"); s.Name = m
	s.Source = fs.readFile(here .. "src/" .. m .. ".luau"); s.Parent = root
end
local c = roblox.Instance.new("LocalScript"); c.Name = "Client"
c.Source = fs.readFile(here .. "src/Client.client.luau"); c.Parent = root
fs.writeFile(here .. "VanguardSuit.rbxmx", roblox.serializeModel({ root }, true))
print("wrote VanguardSuit.rbxmx")
