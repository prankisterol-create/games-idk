-- lune run test.luau <ref.json> : runs the real server + client scripts against a mock Roblox and checks every plate against Blender
local fs, serde, roblox, process, luau = require("@lune/fs"), require("@lune/serde"), require("@lune/roblox"), require("@lune/process"), require("@lune/luau")
local task = require("@lune/task")
local CFrame, Vector3, Instance = roblox.CFrame, roblox.Vector3, roblox.Instance
local here = debug.info(1, "s"):gsub('^%[string "', ""):gsub('"%]$', ""):gsub("[^/]*$", "")
local ref = serde.decode("json", fs.readFile(process.args[1]))
local pack = roblox.deserializeModel(fs.readFile(here .. "VanguardSuit.rbxmx"))[1]
local clock, warnings, fails = 100, {}, 0
local ARM = process.args[4] == "arm"                     -- also check the arm-only setting
if ARM then pack.Config.Source = pack.Config.Source:gsub("FullSuit = true", "FullSuit = false") end
local function check(ok, msg) if not ok then fails += 1; print("FAIL " .. msg) else print("ok   " .. msg) end end

local function signal() local s = { list = {} }; function s:Connect(f) table.insert(self.list, f); return { Disconnect = function() end } end; function s:Fire(...) for _, f in self.list do f(...) end end; return s end
local sig = {}
local function sigOf(inst, name) local k = name .. "|" .. inst:GetFullName(); sig[k] = sig[k] or signal(); return sig[k] end
for class, names in { Players = { "PlayerAdded", "PlayerRemoving" }, Player = { "CharacterAdded" }, RemoteEvent = { "OnServerEvent" }, RunService = { "RenderStepped", "Stepped" } } do
	for _, n in names do roblox.implementProperty(class, n, function(i) return sigOf(i, n) end) end
end
local M = roblox.implementMethod
M("Instance", "WaitForChild", function(i, n) return i:FindFirstChild(n) end)
M("Workspace", "GetServerTimeNow", function() return clock end)
M("Players", "GetPlayers", function(p) local t = {}; for _, x in p:GetChildren() do if x.ClassName == "Player" then table.insert(t, x) end end; return t end)
local tagged = signal()
M("CollectionService", "GetTagged", function() return {} end)
M("CollectionService", "GetInstanceAddedSignal", function() return tagged end)
M("Debris", "AddItem", function(_, i) i:Destroy() end)
local plays, sparks = 0, 0
M("Sound", "Play", function() plays += 1 end)
M("ParticleEmitter", "Emit", function() sparks += 1 end)
local bound
M("ContextActionService", "BindAction", function(_, n, f, touch, ...) bound = { f = f, touch = touch, keys = { ... } } end)
M("ContextActionService", "SetTitle", function() end); M("ContextActionService", "SetPosition", function() end)
local fire = signal()
M("RemoteEvent", "FireServer", function(r) sigOf(r, "OnServerEvent"):Fire(game_player) end)
roblox.implementProperty("BasePart", "Position", function(i) return i.CFrame.Position end)
local callbacks = {}
roblox.implementProperty("BindableFunction", "OnInvoke", function(i) return callbacks[i.Name] end, function(i, f) callbacks[i.Name] = f end)
local chars = {}
roblox.implementProperty("Player", "Character", function(i) return chars[i.Name] end)
local joints = {}
roblox.implementProperty("Weld", "Part0", function(i) return joints[i:GetAttribute("id")] end, function(i, v) local id = i:GetAttribute("id") or tostring(math.random()); i:SetAttribute("id", id); joints[id] = v end)
roblox.implementProperty("Weld", "Part1", function() return nil end, function() end)

local game = Instance.new("DataModel")
local ws = game:GetService("Workspace")
local env; local cache = {}
local function run(inst, extra)
	local e = { script = inst }
	for k, v in env do e[k] = v end
	return luau.load(inst.Source, { debugName = inst.Name, environment = e, injectGlobals = true })()
end
env = { game = game, workspace = ws, Instance = Instance, CFrame = CFrame, Vector3 = Vector3, Enum = roblox.Enum, Color3 = roblox.Color3, UDim2 = roblox.UDim2, Vector2 = roblox.Vector2, ColorSequence = roblox.ColorSequence, NumberSequence = roblox.NumberSequence, NumberRange = roblox.NumberRange,
	os = { clock = function() return clock end }, task = task, warn = function(...) table.insert(warnings, table.concat({ ... }, " ")) end,
	require = function(m) if not cache[m] then cache[m] = run(m) end; return cache[m] end }

-- a fake import: random scale, axis settings and position, inside a folder together with somebody's map
local data = run(pack.SuitData)
math.randomseed(tonumber(process.args[2] or "7"))
local S = ({ 1, 0.01, 100, 3.28084, 0.28 })[math.random(5)]
local Q = CFrame.Angles(math.random(0, 3) * math.pi / 2, math.random(0, 3) * math.pi / 2, math.random(0, 3) * math.pi / 2)
local where = Vector3.new(math.random(-50, 50), math.random(0, 20), math.random(-50, 50))
local baked = math.random() < 0.5                        -- some importers bake the axis change into the mesh, some rotate the part
local map = Instance.new("Model"); map.Name = "MyMap"; map.Parent = ws
local house = Instance.new("Part"); house.Name = "House"; house.Parent = map
local import = Instance.new("Model"); import.Name = "VanguardSuit"; import.Parent = map
local inner = CFrame.Angles(0, math.pi, 0)                -- file axes differ from suit axes by a half turn
local real = if process.args[3] then serde.decode("json", fs.readFile(process.args[3])) else nil -- boxes measured from the exported file
for _, p in data.Pieces do
	local m = Instance.new("MeshPart"); m.Name = p.n
	local o = data.Offsets[p.l]
	m.CFrame = CFrame.new(Q * ((Vector3.new(unpack(p.c)) + Vector3.new(unpack(o))) * S) + where) * (if baked then CFrame.identity else Q * inner)
	m.Size = Vector3.new(unpack(p.z)) * S
	if real then m.CFrame = CFrame.new(Q * (Vector3.new(unpack(real[p.n].c)) * S) + where) * Q; m.Size = Vector3.new(unpack(real[p.n].z)) * S end
	m.Anchored = true
	local sa = Instance.new("SurfaceAppearance"); sa.Parent = m
	m.Parent = import
end
local player = Instance.new("Player"); player.Name = "Tester"; player.Parent = game:GetService("Players")
game_player = player
local gui = Instance.new("PlayerGui"); gui.Name = "PlayerGui"; gui.Parent = player
local ch = Instance.new("Model"); ch.Name = "Tester"; ch.Parent = ws
local hum = Instance.new("Humanoid"); hum.RigType = roblox.Enum.HumanoidRigType.R6; hum.Health = 100; hum.Parent = ch
local world = CFrame.new(12, 3, -7) * CFrame.Angles(0, 0.7, 0)
for limb, o in data.Offsets do local b = Instance.new("Part"); b.Name = limb; b.CFrame = world * CFrame.new(unpack(o)); b.Parent = ch end
local hrp = Instance.new("Part"); hrp.Name = "HumanoidRootPart"; hrp.Parent = ch
local sh = Instance.new("Configuration"); sh.Name = "Right Shoulder"; sh.Parent = ch.Torso
local trans = CFrame.identity
roblox.implementProperty("Configuration", "Transform", function() return trans end, function(_, v) trans = v end)
local face = Instance.new("Decal"); face.Name = "face"; face.Transparency = 0; face.Parent = ch.Head
local hat = Instance.new("Accessory"); hat.Name = "Hair"; hat.Parent = ch
local handle = Instance.new("Part"); handle.Name = "Handle"; handle.Transparency = 0; handle.Parent = hat
chars.Tester = ch
pcall(function() player.Character = ch end)

pack.Parent = game:GetService("ServerScriptService")
run(pack)
local suit = ch:FindFirstChild("VanguardSuit")
print(string.format("import: scale %g, axes %s, baked %s", S, tostring(Q.Rotation), tostring(baked)))
local expect = 0
for _, p in data.Pieces do if not ARM or p.l == "Right Arm" then expect += 1 end end
check(suit ~= nil and #suit:GetChildren() == expect, "suit rigged with all " .. expect .. " pieces")
check(#warnings == 0, "no warnings " .. table.concat(warnings, " / "))
check(house.Parent == map and import.Parent == nil, "import tidied away, the user's map untouched")
local holder = gui:FindFirstChild("VanguardClient")
check(holder ~= nil and holder:FindFirstChild("Client") ~= nil, "client script delivered")
check(suit.RA_D_house.Transparency == 0 and (ARM or suit.H_face.Transparency == 1), "only the wrist device shows at spawn")
run(holder.Client)
tagged:Fire(suit)
local render, stepped = sigOf(game:GetService("RunService"), "RenderStepped"), sigOf(game:GetService("RunService"), "Stepped")
render:Fire(); 
check(bound and bound.touch == true, "touch button bound for phones")

local function compare(label)
	return function(want)
		local worst, who, vis = 0, "", 0
		for _, p in data.Pieces do
			if ARM and p.l ~= "Right Arm" then continue end
			local part, r = suit[p.n], want[p.n]
			local shown = part.Transparency == 0
			if shown ~= (r[1] == 1) then vis += 1; who = p.n end
			local target = CFrame.new(r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10], r[11], r[12], r[13])
			local got = part.Joint.C0
			local size0 = Vector3.new(unpack(p.z))
			for _, k in { Vector3.new(1, 1, 1), Vector3.new(-1, 1, 1), Vector3.new(1, -1, 1) } do    -- compare real corners; undo the import rotation
				local corner = size0 * k * 0.5 * r[14]
				local restRot = part:GetAttribute("Rest")
				local d = (got * (restRot:Inverse() * corner) - target * corner).Magnitude
				if r[1] == 1 and d > worst then worst, who = d, p.n end
			end
			if r[1] == 1 and (part.Size.X * part.Size.Y * part.Size.Z) / (size0.X * size0.Y * size0.Z * r[14] ^ 3) - 1 > 0.02 then worst = math.max(worst, 9); who = p.n .. " size" end
		end
		check(worst < 0.002 and vis == 0, string.format("%s: worst corner error %.5f studs%s", label, worst, if vis > 0 then ", wrong visibility on " .. who else ""))
	end
end
compare("folded")(ref[1].r)
bound.f("VanguardToggle", roblox.Enum.UserInputState.Begin)
check(suit:GetAttribute("Open") == true, "button press opens the suit")
local t0, nextRef = clock, 2
local raised = 0
local frames = 0
while clock - t0 < data.Length + 0.8 do
	clock += 1 / 60; frames += 1
	local T = clock - t0
	while ref[nextRef] and T >= ref[nextRef].T do local keep = clock; clock = t0 + ref[nextRef].T; render:Fire(); compare(string.format("opening %.2fs", ref[nextRef].T))(ref[nextRef].r); clock = keep; nextRef += 1 end
	render:Fire(); trans = CFrame.identity; stepped:Fire(0, 1 / 60)
	local _, _, z = trans:ToEulerAnglesXYZ(); raised = math.max(raised, math.deg(z))
	if T > 1 and T < 1.05 then bound.f("x", roblox.Enum.UserInputState.Begin); check(suit:GetAttribute("Open") == true, "pressing again mid-move is ignored") end
end
check(raised > 75, string.format("arm lifts to show the device (%.0f degrees)", raised))
check(if ARM then handle.Transparency == 0 else handle.Transparency == 1 and face.Transparency == 1, if ARM then "hair stays visible without a helmet" else "hair and face hidden inside the helmet")
if not ARM then local eyes = suit.H_face_G; check(eyes.Material == roblox.Enum.Material.Neon and eyes.Color == cache[game:GetService("ReplicatedStorage").VanguardSuit.Config].GlowColor, "eyes reach full brightness") end
check(plays > (if ARM then 8 else 20) and sparks > 8, plays .. " sounds and " .. sparks .. " spark bursts played")
bound.f("x", roblox.Enum.UserInputState.Begin); check(suit:GetAttribute("Open") == false, "second press closes it")
for _ = 1, 60 * 5 do clock += 1 / 60; render:Fire() end
compare("folded again")(ref[1].r)
check(handle.Transparency == 0 and face.Transparency == 0, "hair and face restored")
hum.Health = 0; bound.f("x", roblox.Enum.UserInputState.Begin); check(suit:GetAttribute("Open") == false, "dead players cannot open it")
print(if fails == 0 then "ALL PASSED" else fails .. " FAILED"); process.exit(if fails == 0 then 0 else 1)
