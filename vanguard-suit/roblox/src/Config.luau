-- VANGUARD suit settings. Change anything here; nothing else needs editing.
return {
	AutoEquip = true,                 -- every R6 character spawns wearing the wrist device
	FullSuit = true,                  -- false = only the armed arm builds up, shoulder to fist
	Key = Enum.KeyCode.G,             -- keyboard key (phones get an on-screen SUIT button)
	GamepadKey = Enum.KeyCode.ButtonY,
	ButtonPosition = UDim2.new(1, -90, 0, 10), -- where the touch button sits

	OpenSpeed = 1,                    -- 1 = 5.7 seconds. 2 = twice as fast
	CloseSpeed = 1.6,                 -- speed of the reverse fold
	RaiseArm = true,                  -- lift the armed wrist while the device fires up
	HideHatsAndHair = true,           -- hide accessories and the face once the helmet is closed

	GlowColor = Color3.fromRGB(120, 225, 255),
	OffColor = Color3.fromRGB(24, 34, 42),

	Volume = 0.5,
	-- Upload sounds/suit_up.ogg and sounds/suit_down.ogg, then paste their ids here ("rbxassetid://123").
	-- While empty, short clicks that ship with Roblox are used.
	OpenSound = "",
	CloseSound = "",
	ClickSounds = { "rbxasset://sounds/clickfast.wav", "rbxasset://sounds/switch.wav", "rbxasset://sounds/snap.mp3" },
	PowerSound = "rbxasset://sounds/electronicpingshort.wav",
}
