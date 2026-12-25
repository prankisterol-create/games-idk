-- VANGUARD suit, server side: finds the imported meshes, rigs them to R6 characters, handles activation.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

-- share the settings and motion code with every client
local Pack = Instance.new("Folder")
Pack.Name = "VanguardSuit"
for _, name in { "Config", "SuitData", "Motion" } do script:WaitForChild(name).Parent = Pack end
Pack.Parent = ReplicatedStorage
local Config = require(Pack.Config)
local Motion = require(Pack.Motion)

local remote = Instance.new("RemoteEvent")
remote.Name = "Toggle"
remote.Parent = Pack

----------------------------------------------------------------- find the meshes, wherever they were dropped
local wanted = {}
for _, p in Motion.Pieces do wanted[p.n] = p end

local function findMeshes()
	local best, bestCount, bestRoot = nil, 0, nil
	for _, place in { workspace, ReplicatedStorage, ServerStorage } do
		for _, d in place:GetDescendants() do
			if d.Name == "RA_D_house" and d:IsA("BasePart") then
				local root = d.Parent
				while root ~= place and root.Parent ~= place and not root:FindFirstChild("H_face", true) do root = root.Parent end
				local found, count = {}, 0
				for _, x in root:GetDescendants() do
					if x:IsA("BasePart") and wanted[x.Name] and not found[x.Name] then found[x.Name] = x; count += 1 end
				end
				if count > bestCount then best, bestCount, bestRoot = found, count, root end
			end
		end
	end
	return best, bestCount, bestRoot
end

local parts, count, root = findMeshes()
if not parts then
	warn("[Vanguard] Meshes not found. Import VanguardSuit.glb with the 3D Importer (it can stay in Workspace), then press Play again.")
	return
end
local ok, scale, rest, err = Motion.calibrate(parts)
if not ok then warn(string.format("[Vanguard] The imported pieces look moved apart (off by %.2f studs). Re-import the model without editing it.", err)) end
if count < #Motion.Pieces then warn(string.format("[Vanguard] %d of %d pieces were imported.", count, #Motion.Pieces)) end

local template = {}
for name, part in parts do
	local p, c = wanted[name], part:Clone()
	for _, child in c:GetChildren() do if not child:IsA("SurfaceAppearance") then child:Destroy() end end
	c.Size = part.Size / scale
	c.Anchored, c.CanCollide, c.CanTouch, c.CanQuery, c.Massless = false, false, false, false, true
	c.CastShadow = not p.Glow
	if p.Glow then
		for _, child in c:GetChildren() do child:Destroy() end
		if c:IsA("MeshPart") then c.TextureID = "" end
		c.Material, c.Color, c.Reflectance = Enum.Material.SmoothPlastic, Config.OffColor, 0
	end
	template[p.Index] = c
end
for _, part in parts do part:Destroy() end          -- only the suit's own pieces are removed...
if root.Parent and root.Parent ~= game and not root:FindFirstChildWhichIsA("BasePart", true) then root:Destroy() end -- ...and their holder if nothing else is in it

----------------------------------------------------------------- put the suit on a character
local function equip(character: Model)
	local humanoid = character:WaitForChild("Humanoid", 10) :: Humanoid?
	if not humanoid then return end
	if humanoid.RigType ~= Enum.HumanoidRigType.R6 then
		warn("[Vanguard] " .. character.Name .. " is R15. Set Game Settings > Avatar > Avatar Type to R6.")
		return
	end
	if character:FindFirstChild("VanguardSuit") then return end
	local suit = Instance.new("Model")
	suit.Name = "VanguardSuit"
	local total = 0
	for i, p in Motion.Pieces do
		local source, limb = template[i], character:WaitForChild(p.l, 10)
		if source and limb and p.Used then
			local part = source:Clone()
			local visible, cf, k = Motion.pose(p, 0)
			local weld = Instance.new("Weld")
			weld.Name, weld.Part0, weld.Part1 = "Joint", limb, part
			weld.C0 = cf * rest[p.n]
			part:SetAttribute("Rest", rest[p.n]); part:SetAttribute("Full", part.Size)
			part.Transparency = if visible then 0 else 1
			part.CFrame = limb.CFrame * weld.C0
			weld.Parent = part
			part.Parent = suit
			total += 1
		end
	end
	suit:SetAttribute("Count", total)
	suit:SetAttribute("Open", false)
	suit:SetAttribute("Stamp", 0)
	suit.Parent = character
	suit:AddTag("VanguardSuit")
end

-- other server scripts can open or close a suit: ReplicatedStorage.VanguardSuit.SetSuit:Invoke(character, true)
local api = Instance.new("BindableFunction")
api.Name = "SetSuit"
api.Parent = Pack
local function set(character: Model, open: boolean?): boolean
	local suit = character and character:FindFirstChild("VanguardSuit")
	if not suit then return false end
	local now, isOpen = workspace:GetServerTimeNow(), suit:GetAttribute("Open")
	local busy = Motion.Length / (if isOpen then Config.OpenSpeed else Config.CloseSpeed)
	if now - suit:GetAttribute("Stamp") < busy then return false end      -- let the current move finish
	if open == nil then open = not isOpen end
	if open == isOpen then return false end
	suit:SetAttribute("Stamp", now)
	suit:SetAttribute("Open", open)
	return true
end
api.OnInvoke = function(character, open)
	if character and not character:FindFirstChild("VanguardSuit") then equip(character) end
	return set(character, open)
end

remote.OnServerEvent:Connect(function(player)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if humanoid and humanoid.Health > 0 then set(character, nil) end
end)

local client = script:WaitForChild("Client")
local function onPlayer(player: Player)
	local holder = Instance.new("ScreenGui")
	holder.Name, holder.ResetOnSpawn = "VanguardClient", false
	local copy = client:Clone()
	copy.Enabled = true
	copy.Parent = holder
	holder.Parent = player:WaitForChild("PlayerGui")
	if not Config.AutoEquip then return end
	player.CharacterAdded:Connect(equip)
	if player.Character then equip(player.Character) end
end
local seen = {}
local function once(player) if not seen[player] then seen[player] = true; onPlayer(player) end end
Players.PlayerAdded:Connect(once)
Players.PlayerRemoving:Connect(function(player) seen[player] = nil end)
for _, player in Players:GetPlayers() do task.spawn(once, player) end
