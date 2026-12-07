"""The shared material palette."""
from vox import Palette


def make():
    p = Palette()
    a = p.add
    # shell, rock, soil, paths
    a("shell_dark", "#3c2f21", 0.07); a("shell_mid", "#5b4529", 0.08); a("shell_light", "#7d6234", 0.08)
    a("rim", "#2f2418", 0.06); a("rim_wood", "#6b4a2a", 0.07)
    a("amber", "#ffb04a", 0.04, glow=7.0, floor=0.22)
    a("soil", "#6a4a30", 0.09); a("soil_dark", "#4d3624", 0.08)
    a("grass", "#78bd3f", 0.10); a("grass2", "#62a83a", 0.10); a("grass3", "#8fcf4e", 0.10); a("moss", "#4f8a38", 0.09)
    a("rock", "#8a8c94", 0.10); a("rock_dark", "#62646f", 0.10); a("rock_light", "#a9abb3", 0.08); a("rock_moss", "#6f8a58", 0.10)
    a("sand", "#dcc79c", 0.06); a("path", "#bdae8d", 0.08); a("cobble", "#9b968a", 0.10); a("cobble2", "#7e7a72", 0.10)
    # turtle
    a("skin", "#33b08c", 0.06); a("skin_light", "#62d6a4", 0.06); a("skin_dark", "#1e6f62", 0.07); a("skin_deep", "#154a47", 0.06)
    a("belly", "#e6d9a2", 0.05); a("belly_dark", "#b9a874", 0.06)
    a("vein", "#27f0d2", 0.04, glow=5.0, floor=0.10); a("vein_deep", "#1bb8c8", 0.04, glow=4.0, floor=0.10)
    a("eye_white", "#f5f3ea", 0.02); a("pupil", "#0d0d16", 0.0); a("eye_glint", "#ffffff", 0.0, glow=1.0, floor=1.0)
    a("beak", "#d8b45a", 0.05); a("mouth", "#8c3a3a", 0.05)
    a("kelp", "#4fc23a", 0.12); a("kelp2", "#86dc45", 0.12); a("kelp_dark", "#2c8a3a", 0.10); a("flower_y", "#ffe45a", 0.04); a("flower_p", "#ff9acb", 0.04)
    # architecture
    a("red", "#c9302a", 0.05); a("red_dark", "#8f221e", 0.06); a("red_light", "#e2493a", 0.05)
    a("plaster", "#f0e8d4", 0.04); a("plaster2", "#e2d4b4", 0.05); a("wood", "#7a4c2c", 0.07); a("wood_dark", "#4a2c1b", 0.07); a("wood_light", "#a8743f", 0.07)
    a("teal", "#2e9d90", 0.06); a("teal_dark", "#1f716b", 0.06); a("teal_light", "#49bfae", 0.06)
    a("tile_gray", "#59616d", 0.06); a("tile_gray2", "#454c58", 0.06); a("tile_blue", "#3f5f8f", 0.06); a("tile_blue2", "#324c75", 0.06)
    a("tile_brown", "#8a4a32", 0.06); a("tile_brown2", "#6e3a28", 0.06); a("thatch", "#c9a55a", 0.12); a("thatch2", "#a8853e", 0.12)
    a("gold", "#f2c23c", 0.04, glow=0.35, floor=0.35); a("gold_dark", "#c18f22", 0.05)
    a("window", "#ffc062", 0.06, glow=7.0, floor=0.0); a("window2", "#ffd9a0", 0.06, glow=6.0, floor=0.0)
    a("lantern_red", "#ff4a3a", 0.05, glow=6.0, floor=0.12); a("lantern_wh", "#fff0cf", 0.04, glow=6.0, floor=0.12)
    a("lantern_gold", "#ffb23a", 0.04, glow=6.5, floor=0.12)
    a("stone", "#b4b0a6", 0.08); a("stone_dark", "#8c8880", 0.08); a("stone_moss", "#7e9462", 0.09)
    a("noren_blue", "#2a4a9a", 0.04); a("noren_red", "#d43a2e", 0.04); a("noren_wh", "#f0f0ea", 0.03)
    a("awn_r", "#e03a2e", 0.04); a("awn_y", "#f0c23a", 0.04); a("awn_g", "#4aa84a", 0.04); a("awn_b", "#3a78d8", 0.04); a("awn_w", "#f3efe4", 0.03)
    a("black", "#1c1a22", 0.04); a("iron", "#3a3c46", 0.06); a("glass", "#8fd3e8", 0.05, glow=1.2, floor=0.35)
    # nature
    a("trunk", "#5c3d26", 0.08); a("trunk_dark", "#3f2819", 0.08); a("birch", "#e8e2d2", 0.06)
    a("sakura", "#ffb6cf", 0.10); a("sakura2", "#ff8fb4", 0.10); a("sakura3", "#ffd9e6", 0.08); a("sakura_deep", "#f06a98", 0.08)
    a("maple", "#e64a1a", 0.10); a("maple2", "#ff8a22", 0.10); a("maple3", "#c22818", 0.10)
    a("ginkgo", "#ffd23a", 0.08); a("ginkgo2", "#f0b020", 0.08)
    a("pine", "#1f5c37", 0.10); a("pine2", "#2b7a48", 0.10); a("pine3", "#1a4a2e", 0.08)
    a("leaf", "#4aa83a", 0.12); a("leaf2", "#6cc044", 0.12); a("leaf3", "#35862f", 0.10)
    a("bamboo", "#78c24a", 0.06); a("bamboo2", "#9ad65a", 0.06); a("bamboo_leaf", "#4fa83a", 0.1)
    a("willow", "#98c84a", 0.1); a("wisteria", "#9a6cdc", 0.1); a("wisteria2", "#b890ee", 0.1); a("wisteria3", "#7a4cc0", 0.08)
    a("flower_r", "#ff4a5a", 0.05); a("flower_w", "#ffffff", 0.04); a("flower_b", "#6a8cff", 0.05); a("flower_o", "#ff9a2a", 0.05)
    a("hydr", "#6a8cf0", 0.1); a("hydr2", "#b07ae8", 0.1); a("lotus", "#ff9fc4", 0.06); a("lily", "#3f9a4a", 0.08)
    a("fire", "#ff7a2a", 0.1, glow=5.0, floor=0.5)
    # water
    a("water", "#46c4e6", 0.05); a("water_deep", "#2c9bd0", 0.05); a("water_light", "#8ee4f4", 0.05)
    a("foam", "#f2fbff", 0.03); a("fall1", "#dff6ff", 0.04); a("fall2", "#9fdcf2", 0.05); a("fall3", "#ffffff", 0.0)
    a("koi_o", "#ff7a22", 0.05); a("koi_w", "#fff6ec", 0.03); a("koi_r", "#e83a2a", 0.05); a("koi_k", "#222230", 0.03)
    a("steam", "#f4f6ff", 0.03)
    # sky things
    a("cloud", "#f7f6ff", 0.035); a("cloud2", "#e9eaf8", 0.035); a("cloud3", "#dcdcf2", 0.04)
    a("crane", "#fbfbf6", 0.03); a("crane_black", "#17171d", 0.03); a("crane_red", "#e8302a", 0.04); a("crane_leg", "#3a3a40", 0.03)
    a("sail", "#f2e6c8", 0.05); a("sail_red", "#d4382e", 0.05); a("balloon", "#d94a30", 0.06); a("balloon2", "#f2b53a", 0.06); a("balloon3", "#2e8a9a", 0.06)
    a("jelly", "#ff8fe0", 0.05, glow=4.5, floor=0.35); a("jelly2", "#8f9aff", 0.05, glow=4.5, floor=0.35); a("jelly3", "#8fffe0", 0.05, glow=4.5, floor=0.35)
    a("dragon", "#18c9a8", 0.05); a("dragon2", "#f2d64a", 0.05); a("dragon_belly", "#fff2c0", 0.04); a("dragon_mane", "#e83a6a", 0.05)
    a("dragon_glow", "#ffe27a", 0.04, glow=5.0, floor=0.4)
    a("ray", "#5a6ad8", 0.06); a("ray2", "#e8f0ff", 0.04); a("ray_glow", "#7affd8", 0.04, glow=4.0, floor=0.3)
    a("whale", "#6a7a98", 0.05); a("whale_belly", "#d8e2ee", 0.04)
    a("mount", "#7d80a8", 0.06); a("mount_snow", "#f4f4ff", 0.04); a("mount_dark", "#5a5a82", 0.06)
    a("candle", "#fff2b0", 0.0, glow=9.0, floor=0.0); a("spark", "#ffd88a", 0.0, glow=12.0, floor=0.5)
    a("crystal", "#7affea", 0.05, glow=3.4, floor=0.3); a("crystal2", "#c09aff", 0.05, glow=3.4, floor=0.3)
    a("mush1", "#52e8cc", 0.05, glow=1.5, floor=0.25); a("mush2", "#a58cff", 0.05, glow=1.5, floor=0.25)
    return p


P = make()
