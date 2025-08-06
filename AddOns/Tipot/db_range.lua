DB["ranges"] = {
    ["WARLOCK"] = {
        ["Spell_Shadow_ShadowBolt"] = 30,
        ["Spell_Fire_Immolation"] = 30,
        ["Spell_Fire_SoulBurn"] = 30,
        ["Spell_Fire_Fireball02"] = 30,
        ["Spell_Fire_Fireball"] = 30,
        ["Spell_Shadow_Possession"] = 20,
        ["Spell_Shadow_SiphonMana"] = 20,
        ["Spell_Shadow_LifeDrain02"] = 20,
    },
}

local _, class, _ = UnitClass("player")
function GetRange()
    local target = UnitLevel("target")
    if target < 0 then return 0 end

    local distance = 999
    for i = 1, 120 do t = GetActionTexture(i)
        if t then
            for k, v in pairs(DB["ranges"][class]) do
                if string.find(t, k) and IsActionInRange(i) == 1 and v < distance then
                    distance = v
                end
            end
        end
    end

    if distance == 999 then
        distance = 0
    end
    return distance
end
