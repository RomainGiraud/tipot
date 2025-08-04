local toggle = true

local function print(text)
	DEFAULT_CHAT_FRAME:AddMessage(text)
end

local function int(i)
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

-- https://wowpedia.fandom.com/wiki/UI_Scale
-- local current = GetCurrentResolution()
-- local pmult = 1
-- if current then
--     local resolutions = { GetScreenResolutions() }
--     for i, entry in resolutions do
--         if i == current then
--             print(format('Current resolution: %s', entry))
-- 	        local _, _, width, height = string.find(entry, "(%d+)x(%d+)")
--             print('Resolution width: ' .. width .. ' height: ' .. height)
--             pmult = (768/height) / UIParent:GetScale()
--             break
--         end
--     end
-- end
-- print(format('mult: %s', pmult))

-- SetCVar("UIScale", 0.7111111111)
-- local scale = GetCVar("UIScale")
-- print(format('UI Scale: %s', scale))

local main = genFrame("Tipot", 0)
main:SetFrameStrata("FULLSCREEN_DIALOG")
main:SetBackdropColor(0, 0, 0, 1)
main:SetHeight(CELL_SIZE)
main:SetWidth(CELL_SIZE * CELL_ROWS)

local unitPlayer = "player"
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
end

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
