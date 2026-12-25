# Vanguard suit (Roblox R6)

A power armour that unfolds from a wrist device. 149 separate plates, about 71,000 triangles, 4 baked PBR texture sets.
Original design: no film logos, names or copied meshes.

## Put it in your game (needs Roblox Studio on a PC or Mac, about 2 minutes)

1. **Game Settings > Avatar > Avatar Type: R6.**
2. **Import the model.** Home > Import 3D > `models/VanguardSuit.glb` > Import. Leave the settings as they are and leave the model in Workspace. (`VanguardSuit.fbx` is the same model if you prefer FBX.)
3. **Add the scripts.** Right-click ServerScriptService > Insert from File > `roblox/VanguardSuit.rbxmx`.
4. **Press Play.** You spawn wearing the device. Tap **SUIT** on a phone, press **G** on a keyboard or **Y** on a gamepad.

The script finds the meshes by name, corrects any scale or axis setting from the import, welds everything to the R6 limbs and removes the imported copy from the map while the game runs. Every player in the server sees every suit unfold.

## Settings

Open `VanguardSuit > Config` in Studio.

| Setting | What it does |
|---|---|
| `FullSuit` | `true`: whole body. `false`: only the armed arm, shoulder to fist |
| `AutoEquip` | `false` if you want to hand out the suit yourself |
| `OpenSpeed`, `CloseSpeed` | speed of the unfolding and folding |
| `Key`, `ButtonPosition` | controls |
| `GlowColor` | core, eyes and thrusters |
| `HideHatsAndHair` | hides accessories inside the closed helmet |
| `OpenSound`, `CloseSound` | ids of the uploaded sounds, see below |

**Sounds:** without an upload the suit uses short clicks that ship with Roblox. For the full mechanical sound, upload `sounds/suit_up.ogg` and `sounds/suit_down.ogg` (Asset Manager > Audio) and paste the ids into `OpenSound` and `CloseSound`.

**From your own server scripts:** `game.ReplicatedStorage.VanguardSuit.SetSuit:Invoke(character, true)` opens the suit, `false` folds it.

## What is in here

| Path | |
|---|---|
| `models/VanguardSuit.glb`, `.fbx` | assembled suit for import, 1 unit = 1 stud |
| `models/VanguardSuit.blend` | Blender 5.3 scene with the animation, stage and camera |
| `models/textures/` | colour, normal and ORM (occlusion, roughness, metalness) maps |
| `roblox/src/` | the scripts in readable form |
| `viewer/` | interactive 3D viewer page |
| `blender/` | the Python that models, bakes, animates and renders everything |

## Rebuild

`python blender/build.py` (bake), `python blender/finish.py export`, `python blender/finish.py film`, `python roblox/pack.py`. Needs `bpy` 5.3, `shapely`, `scipy` and [Lune](https://lune-org.github.io/docs) for the packer and `roblox/test.luau`.
