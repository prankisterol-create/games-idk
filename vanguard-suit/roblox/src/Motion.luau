-- Pure motion maths, shared by server and client. The same formulas drive the Blender file.
local Data = require(script.Parent.SuitData)
local Config = require(script.Parent.Config)
local Motion = { Length = if Config.FullSuit then Data.Length else 0, Pieces = Data.Pieces }
local V3, clamp, rad, sin, pi = Vector3.new, math.clamp, math.rad, math.sin, math.pi

local limbOffset = {}
for limb, o in Data.Offsets do limbOffset[limb] = V3(o[1], o[2], o[3]) end
for i, p in Data.Pieces do
	p.Index = i
	p.Center, p.Size = V3(unpack(p.c)), V3(unpack(p.z))
	p.Slide, p.Sink = V3(unpack(p.sl)), V3(unpack(p.sk))
	p.Axis, p.Pivot = V3(unpack(p.ax)).Unit, V3(unpack(p.pv))
	p.Device, p.Glow = p.al == 1, p.gl == 1
	p.Arm = CFrame.new(p.Center - p.Pivot)
	p.Stop = p.t + p.d
	p.Used = Config.FullSuit or p.l == "Right Arm"
	if p.Used then Motion.Length = math.max(Motion.Length, p.Stop) end
end

Motion.Length += 0.45 -- after the last plate locks, the eyes and cores still have to power up

-- where a plate is at time T (0 = folded, Motion.Length = full suit): visible, CFrame in limb space, scale
function Motion.pose(p, T: number): (boolean, CFrame, number)
	local k = clamp((T - p.t) / p.d, 0, 1)
	local a = clamp(k / 0.62, 0, 1); a = a * a * (3 - 2 * a)                -- slide out of the previous plate
	local b = 1 - (1 - clamp((k - 0.30) / 0.45, 0, 1)) ^ 3                  -- rise off the body
	local f = sin(pi * clamp((k - 0.22) / 0.66, 0, 1)) + 0.05 * sin(pi * clamp((k - 0.88) / 0.12, 0, 1)) -- swing open, shut, settle
	local e = 1 - (1 - clamp(k / 0.5, 0, 1)) ^ 3
	local spin = CFrame.fromAxisAngle(p.Axis, rad(p.fl * f + p.tn * (1 - a)))
	return k > 0 or p.Device, CFrame.new(p.Pivot + p.Slide * (1 - a) + p.Sink * (1 - b)) * spin * p.Arm, p.s + (1 - p.s) * e
end

-- Works out how the meshes were imported (any scale, any 90-degree axis setting, any position)
-- by matching part positions with the blueprint. Returns size scale and each part's own rotation.
function Motion.calibrate(parts: { [string]: BasePart }): (boolean, number, { [string]: CFrame }, number)
	local want, have, n = {}, {}, 0
	local wm, hm = Vector3.zero, Vector3.zero
	for _, p in Data.Pieces do
		local part = parts[p.n]
		if part then
			n += 1
			want[n], have[n] = p.Center + limbOffset[p.l], part.CFrame.Position
			wm += want[n]; hm += have[n]
		end
	end
	if n < 8 then return false, 1, {}, math.huge end
	wm /= n; hm /= n
	local ws, hs = 0, 0
	for i = 1, n do
		want[i] -= wm; have[i] -= hm
		ws += want[i]:Dot(want[i]); hs += have[i]:Dot(have[i])
	end
	local scale = math.sqrt(hs / ws)
	local best, bestErr = CFrame.identity, math.huge
	for face = 0, 5 do
		local tilt = if face < 4 then CFrame.Angles(face * pi / 2, 0, 0) else CFrame.Angles(0, 0, if face == 4 then pi / 2 else -pi / 2)
		for turn = 0, 3 do
			local r, err = CFrame.Angles(0, turn * pi / 2, 0) * tilt, 0
			for i = 1, n do
				local d = r * want[i] - have[i] / scale
				err += d:Dot(d)
			end
			if err < bestErr then best, bestErr = r, err end
		end
	end
	local inverse, rest = best:Inverse(), {}
	for name, part in parts do rest[name] = inverse * part.CFrame.Rotation end
	bestErr = math.sqrt(bestErr / n)
	return bestErr < 0.1, scale, rest, bestErr
end

return Motion
