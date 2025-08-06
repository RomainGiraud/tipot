local toggle = true

local function print(text)
	DEFAULT_CHAT_FRAME:AddMessage(text)
end

local function int(i)
    i = i + 1 -- adjust for the background color
    return bit.band(bit.rshift(i, 16), 255) / 255, bit.band(bit.rshift(i, 8), 255) / 255, bit.band(i, 255) / 255, 1
end

local CELL_SIZE = 2
local CELL_SPACING = 2
local CELL_ROWS = 100

local function genFrame(name, x, parent)
    local f = CreateFrame("Frame", name, parent or UIParent)

    local xx = x * CELL_SIZE + (x * CELL_SPACING)
    local yy = 0 -- -y * CELL_SIZE
    -- print('Generate Frame ' .. name .. ' at ' .. xx .. ' ' .. yy)

    f:SetPoint("TOPLEFT", xx, yy)
    f:SetBackdrop({
        bgFile = "Interface\\AddOns\\Tipot\\white.tga",
        insets = { top = 0, left = 0, bottom = 0, right = 0 },
    })
    f:SetHeight(CELL_SIZE)
    f:SetWidth(CELL_SIZE)
    f:SetFrameStrata("TOOLTIP")
    f:SetBackdropColor(0, 0, 0, 0)
    -- print('Generate Frame ' .. name .. ' at ' .. xx .. ' ' .. yy)
    return f
end

-- From pfQuest
-- vanilla+tbc: do the best to detect the minimap arrow
local minimaparrow = ({Minimap:GetChildren()})[9]
for k, v in pairs({Minimap:GetChildren()}) do
  if v:IsObjectType("Model") and not v:GetName() then
    if string.find(strlower(v:GetModel()), "interface\\minimap\\minimaparrow") then
      minimaparrow = v
      break
    end
  end
end
-- vanilla+tbc: return the player facing based on the minimap arrow
GetPlayerFacing = GetPlayerFacing or function()
    return minimaparrow:GetFacing()
end

local main = genFrame("Tipot", 0)
main.InCombat = false
main.Channeling = false
main:SetFrameStrata("FULLSCREEN_DIALOG")
main:SetBackdropColor(0, 0, 0, 1)
main:SetHeight(CELL_SIZE)
main:SetWidth(CELL_SIZE * CELL_ROWS)

local unitPlayer = "player"
local unitTarget = "target"
local posX, posY = GetPlayerMapPosition(unitPlayer)
local name = UnitName(unitPlayer)
local level = UnitLevel(unitPlayer)
print(format('[tipot] %s level %s', name, level))

local p_level = genFrame("level", 0, main)
local p_health = genFrame("health", 1, main)
local p_health_max = genFrame("health_max", 2, main)
local p_power = genFrame("power", 3, main)
local p_power_max = genFrame("power_max", 4, main)
local p_posx = genFrame("pos_x", 5, main)
local p_posy = genFrame("pos_y", 6, main)
local p_continent = genFrame("continent", 7, main)
local p_zone = genFrame("zone", 8, main)
local p_area = genFrame("area", 9, main)
local p_facing = genFrame("facing", 10, main)
local p_target_level = genFrame("target_level", 11, main)
local p_in_combat = genFrame("in_combat", 12, main)
local p_in_range = genFrame("in_range", 13, main)
local p_channeling = genFrame("channeling", 14, main)

function main:onUpdate()
    if not toggle then
        return
    end

    -- https://wowwiki-archive.fandom.com/wiki/API_GetPlayerMapPosition
    SetMapToCurrentZone()

    p_level:SetBackdropColor(int(UnitLevel(unitPlayer)))
    p_health:SetBackdropColor(int(UnitHealth(unitPlayer)))
    p_health_max:SetBackdropColor(int(UnitHealthMax(unitPlayer)))
    p_power:SetBackdropColor(int(UnitMana(unitPlayer)))
    p_power_max:SetBackdropColor(int(UnitManaMax(unitPlayer)))

    local posX, posY = GetPlayerMapPosition(unitPlayer)
    p_posx:SetBackdropColor(int(posX * 1000))
    p_posy:SetBackdropColor(int(posY * 1000))
    -- print(format('[tipot] %s pos: %.2f, %.2f', name, posX * 100, posY * 100))

    p_continent:SetBackdropColor(int(GetCurrentMapContinent()))
    p_zone:SetBackdropColor(int(GetCurrentMapZone()))
    p_area:SetBackdropColor(int(DB["areas"][GetMapInfo()] or 0))

    p_facing:SetBackdropColor(int(GetPlayerFacing() * 1000))

    local targetLevel = UnitLevel(unitTarget)
    if not targetLevel or targetLevel < 0 then
        targetLevel = 99
    end
    p_target_level:SetBackdropColor(int(targetLevel))

    p_in_combat:SetBackdropColor(int(main.InCombat and 1 or 0))
    p_in_range:SetBackdropColor(int(GetRange()))
    p_channeling:SetBackdropColor(int(main.Channeling and 1 or 0))
end

main:RegisterEvent("PLAYER_REGEN_DISABLED")
main:RegisterEvent("PLAYER_REGEN_ENABLED")
main:RegisterEvent("SPELLCAST_START")
main:RegisterEvent("SPELLCAST_INTERRUPTED")
main:RegisterEvent("SPELLCAST_FAILED")
main:RegisterEvent("SPELLCAST_STOP")

main:SetScript("OnEvent", function(eventArg)
    if event == "PLAYER_REGEN_DISABLED" then
        main.InCombat = true
    elseif event == "PLAYER_REGEN_ENABLED" then
        main.InCombat = false
    elseif event == "SPELLCAST_START" then
        main.Channeling = true
    elseif event == "SPELLCAST_INTERRUPTED" or event == "SPELLCAST_FAILED" or event == "SPELLCAST_STOP" then
        main.Channeling = false
    end
end)

main:SetScript("OnUpdate", main.onUpdate)

SLASH_TipotCOMMAND1 = '/tipot'
SLASH_TipotCOMMAND2 = '/tpt'
SlashCmdList["TipotCOMMAND"] = function(msg)
    if msg == "toggle" then
        toggle = not toggle
        print('State: '..tostring(toggle))
        -- if toggle then
        --     main:Show()
        -- else
        --     main:Hide()
        -- end
    elseif msg == "target" then
        print(UnitName("target") or "No target selected")
        print('Health: ' .. UnitHealth("target") .. '/' .. UnitHealthMax("target"))
        print('Level: ' .. UnitLevel("target"))
    else
        print('Usage: /tipot toggle')
    end
end
