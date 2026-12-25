-- VANGUARD suit, client side: plays the unfolding for every suit you can see, plus input, light and sound.
local CollectionService = game:GetService("CollectionService")
local ContextActionService = game:GetService("ContextActionService")
local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local Pack = game:GetService("ReplicatedStorage"):WaitForChild("VanguardSuit")
local Config = require(Pack:WaitForChild("Config"))
local Motion = require(Pack:WaitForChild("Motion"))
local byName = {}
for _, p in Motion.Pieces do byName[p.n] = p end

local LENGTH = Motion.Length
local HELMET = byName.H_inF.t + 0.2      -- hair is tucked away just before the helmet closes
local suits = {}                         -- [suit model] = controller

local function sound(id: string, parent: Instance, volume: number, pitch: number)
	if id == "" then return end
	local s = Instance.new("Sound")
	s.SoundId, s.Volume, s.PlaybackSpeed, s.RollOffMaxDistance = id, volume * Config.Volume, pitch, 90
	s.Parent = parent
	s:Play()
	Debris:AddItem(s, 8)
end

local function build(suit: Model)
	local character = suit.Parent
	local total = suit:GetAttribute("Count") or 0
	while suit.Parent and #suit:GetChildren() < total do task.wait() end -- streaming / replication
	if not suit.Parent then return end
	local c = { suit = suit, character = character, plates = {}, hidden = {}, T = nil, click = 0, lights = {} }
	for _, part in suit:GetChildren() do
		local p = byName[part.Name]
		local weld = p and part:WaitForChild("Joint", 5)
		if weld then
			table.insert(c.plates, { p = p, part = part, weld = weld, rest = part:GetAttribute("Rest"), full = part:GetAttribute("Full"), state = -1 })
			if part.Name == "RA_D_core_G" or part.Name == "T_core_G" then
				local light = Instance.new("PointLight")
				light.Color, light.Range, light.Brightness, light.Shadows = Config.GlowColor, 9, 0, false
				light.Parent = part
				c.lights[p] = light
			end
		end
	end
	local spark = Instance.new("ParticleEmitter")
	spark.Texture, spark.Rate, spark.Enabled = "rbxasset://textures/particles/sparkles_main.dds", 0, false
	spark.Color, spark.LightEmission = ColorSequence.new(Color3.fromRGB(255, 214, 140), Color3.fromRGB(255, 120, 40)), 1
	spark.Size, spark.Lifetime = NumberSequence.new(0.14, 0), NumberRange.new(0.15, 0.4)
	spark.Speed, spark.SpreadAngle, spark.Acceleration = NumberRange.new(3, 8), Vector2.new(180, 180), Vector3.new(0, -24, 0)
	c.spark = spark
	suits[suit] = c
end

local function setHidden(c, hide: boolean)                -- hats, hair and the printed face
	if not Config.HideHatsAndHair or not Config.FullSuit or c.hide == hide then return end
	c.hide = hide
	if hide then
		local head = c.character:FindFirstChild("Head")
		for _, d in c.character:GetDescendants() do
			if (d:IsA("BasePart") and d:FindFirstAncestorOfClass("Accessory")) or (d:IsA("Decal") and d.Parent == head) then
				c.hidden[d] = d.Transparency
				d.Transparency = 1
			end
		end
	else
		for d, old in c.hidden do if d.Parent then d.Transparency = old end end
		table.clear(c.hidden)
	end
end

local function step(c, T: number, live: boolean)
	local rising = c.T == nil or T >= c.T
	c.T = T
	local clicks = 0
	for _, q in c.plates do
		local p = q.p
		local state = if T <= p.t then 0 elseif T >= p.Stop then 2 else 1   -- folded, moving, locked
		if state == 1 or state ~= q.state then
			local visible, cf, k = Motion.pose(p, T)
			q.weld.C0 = cf * q.rest
			q.part.Size = if k > 0.999 then q.full else q.full * k
			if state ~= q.state then q.part.Transparency = if visible then 0 else 1 end
			if live and q.state == 1 and (state == 2 or state == 0) and not p.Glow then clicks += 1; c.last = q.part end
			q.state = state
		end
		if p.Glow then
			local on = math.clamp((T - (p.Stop - 0.06)) / 0.38, 0, 1)
			if p.n == "H_face_G" and on > 0 and on < 1 then on *= (if math.floor(T * 28) % 2 == 0 then 1 else 0.25) end -- eyes stutter on
			if on ~= q.on then
				q.on = on
				q.part.Material = if on > 0.05 then Enum.Material.Neon else Enum.Material.SmoothPlastic
				q.part.Color = Config.OffColor:Lerp(Config.GlowColor, on)
				if c.lights[p] then c.lights[p].Brightness = 2.2 * on end
			end
		end
	end
	setHidden(c, T > HELMET)
	if clicks > 0 and c.last then
		local now = os.clock()
		if now - c.click > 0.06 then
			c.click = now
			if Config.OpenSound == "" or not rising then
				local list = Config.ClickSounds
				if #list > 0 then sound(list[math.random(#list)], c.last, 0.5, 0.8 + math.random() * 0.5) end
			end
			c.spark.Parent = c.last
			c.spark:Emit(6)
		end
	end
end

RunService.RenderStepped:Connect(function()
	local now = workspace:GetServerTimeNow()
	for suit, c in suits do
		if not suit:IsDescendantOf(workspace) then
			suits[suit] = nil
			continue
		end
		local open, stamp = suit:GetAttribute("Open"), suit:GetAttribute("Stamp") or 0
		local e = math.max(now - stamp, 0)
		local T = if open then math.min(e * Config.OpenSpeed, LENGTH) else math.max(LENGTH - e * Config.CloseSpeed, 0)
		if c.stamp ~= stamp then
			c.stamp = stamp
			if e < 1 and stamp > 0 then
				local root = c.character:FindFirstChild("HumanoidRootPart")
				if root then
					sound(if open then Config.OpenSound else Config.CloseSound, root, 1, if open then Config.OpenSpeed else 1)
					sound(Config.PowerSound, root, 0.6, if open then 1.1 else 0.7)
				end
			end
		end
		if T ~= c.T then step(c, T, e < 12) end
	end
end)

-- lift the forearm so the device can be seen firing up (runs after animations are applied)
RunService.Stepped:Connect(function()
	if not Config.RaiseArm then return end
	for _, c in suits do
		local T = c.T
		if T and T > 0 and T < 2.7 then
			local torso = c.character:FindFirstChild("Torso")
			local motor = torso and torso:FindFirstChild("Right Shoulder")
			if motor then
				local w = math.min(math.clamp(T / 0.35, 0, 1), math.clamp((2.7 - T) / 0.7, 0, 1))
				w = w * w * (3 - 2 * w)
				motor.Transform = motor.Transform:Lerp(CFrame.Angles(math.rad(-14), 0, math.rad(82)), w)
			end
		end
	end
end)

for _, suit in CollectionService:GetTagged("VanguardSuit") do task.spawn(build, suit) end
CollectionService:GetInstanceAddedSignal("VanguardSuit"):Connect(build)

local remote = Pack:WaitForChild("Toggle")
ContextActionService:BindAction("VanguardToggle", function(_, state)
	if state == Enum.UserInputState.Begin then remote:FireServer() end
	return Enum.ContextActionResult.Sink
end, true, Config.Key, Config.GamepadKey)
ContextActionService:SetTitle("VanguardToggle", "SUIT")
ContextActionService:SetPosition("VanguardToggle", Config.ButtonPosition)
