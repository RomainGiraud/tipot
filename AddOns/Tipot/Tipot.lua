local toggle = true

local function print(text)
	DEFAULT_CHAT_FRAME:AddMessage(text)
end

local function int(i)
    return bit.band(bit.rshift(i, 16), 255) / 255, bit.band(bit.rshift(i, 8), 255) / 255, bit.band(i, 255) / 255, 1
end

local CELL_SIZE = 1 -- 1-9
local CELL_SPACING = 0 -- 0 or 1
local function genFrame(name, x, y)
    local f = CreateFrame("Frame", name, UIParent)

    local xx = x * floor(CELL_SIZE + CELL_SPACING)
    local yy = floor(-y * (CELL_SIZE + CELL_SPACING))

    f:SetPoint("TOPLEFT", xx, yy)
    f:SetHeight(CELL_SIZE)
    f:SetWidth(CELL_SIZE)
    f:SetBackdrop({
        bgFile = "Interface\\AddOns\\Tipot\\white.tga",
        insets = { top = 0, left = 0, bottom = 0, right = 0 },
    })
    f:SetFrameStrata("TOOLTIP")
    f:SetBackdropColor(0, 0, 0, 1)
    -- print('Generate Frame ' .. name .. ' at ' .. xx .. ' ' .. yy)
    return f
end

local CELL_COLUMNS = 10
local CELL_ROWS = 10

local main = genFrame("Tipot", 0, 0)
main:SetFrameStrata("FULLSCREEN_DIALOG")
main:SetBackdropColor(1, 1, 1, 1)
main:SetHeight(CELL_SIZE * CELL_COLUMNS + CELL_SPACING * (CELL_COLUMNS - 1))
main:SetWidth(CELL_SIZE * CELL_ROWS + CELL_SPACING * (CELL_ROWS - 1))

local unitPlayer = "player"
local posX, posY = GetPlayerMapPosition(unitPlayer)
local name = UnitName(unitPlayer)
local level = UnitLevel(unitPlayer)
print(format('Player: %s (%s), Position: %s, %s', name, level, posX or 'nil', posY or 'nil'))

local p_level = genFrame("level", 0, 0)
local p_health = genFrame("health", 1, 0)
local p_health_max = genFrame("health_max", 2, 0)
local p_power = genFrame("power", 3, 0)
local p_power_max = genFrame("power_max", 4, 0)

function main:onUpdate()
    if not toggle then
        return
    end

    p_level:SetBackdropColor(int(UnitLevel(unitPlayer)))
    p_health:SetBackdropColor(int(UnitHealth(unitPlayer)))
    p_health_max:SetBackdropColor(int(UnitHealthMax(unitPlayer)))
    p_power:SetBackdropColor(int(UnitMana(unitPlayer)))
    p_power_max:SetBackdropColor(int(UnitManaMax(unitPlayer)))
end
main:SetScript("OnUpdate", main.onUpdate)

SLASH_TipotCOMMAND1 = '/tipot'
SLASH_TipotCOMMAND2 = '/tpt'
SlashCmdList["TipotCOMMAND"] = function(msg)
    if msg == "toggle" then
        toggle = not toggle
        print('State: '..tostring(toggle))
    elseif msg == "target" then
        print(UnitName("target") or "No target selected")
        print('Health: ' .. UnitHealth("target") .. '/' .. UnitHealthMax("target"))
        print('Level: ' .. UnitLevel("target"))
    else
        print('Usage: /tipot toggle')
    end
end
