if type(getgenv) == "function" and type(getgenv().AuraAtmRobStop) == "function" then
    pcall(getgenv().AuraAtmRobStop)
end

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local HttpService = game:GetService("HttpService")
local TeleportService = game:GetService("TeleportService")
local VirtualInputManager = game:GetService("VirtualInputManager")
local PathfindingService = game:GetService("PathfindingService")
local CollectionService = game:GetService("CollectionService")

local LocalPlayer = Players.LocalPlayer
local Workspace = workspace
local PlaceId = game.PlaceId
local JobId = game.JobId

local okLib, Library = pcall(function()
    return loadstring(game:HttpGet("https://api.getaura.icu/newui.lua"))()
end)
if not okLib or not Library then
    warn("[AuraAtmRob] Failed to load New UI:", Library)
    return
end

local State = {
    Running = true,
    Enabled = false,
    AutoSell = true,
    AutoServerHop = true,
    AutoExecute = true,
    MatchCarSpeed = true,
    CustomFlySpeed = 160,
    AntiCrashDamage = true,
    ApplyAntiCrashUI = nil,
    ParkDistance = 26,
    BombSafeDistance = 32,
    BombWaitSeconds = 3.2,
    CollectRange = 16.5,
    SkipPoliceNear = true,
    PoliceRange = 75,
    HealthDetector = true,
    MinHealth = 40,
    Busy = false,
    EscapingToCar = false,
    Phase = "Idle",
    AtmStatus = "Scanning...",
    FreeAtms = 0,
    RemoteStatus = "Pending",
    CarStatus = "No vehicle",
    RobbedCount = 0,
    HopCount = 0,
    Logs = {},
    VisitedFile = "Aura_AtmRob_VisitedServers.json",
    ConfigFile = "Aura_AtmRob_Config.json",
    AutoExecUrl = "https://raw.githubusercontent.com/fluxgitscripts/tw3eaSAS/refs/heads/main/.py",
    Collected = {},
    SkippedAtms = {},
    AtmFailCounts = {},
    LastHopAt = 0,
}

local configReady = false

local function loadSavedConfig()
    if type(isfile) ~= "function" or type(readfile) ~= "function" then return end
    local ok, raw = pcall(function()
        if not isfile(State.ConfigFile) then return nil end
        return readfile(State.ConfigFile)
    end)
    if not ok or type(raw) ~= "string" or raw == "" then return end
    local okJ, data = pcall(function()
        return HttpService:JSONDecode(raw)
    end)
    if not okJ or type(data) ~= "table" then return end
    if type(data.Enabled) == "boolean" then State.Enabled = data.Enabled end
    if type(data.AutoServerHop) == "boolean" then State.AutoServerHop = data.AutoServerHop end
    if type(data.AntiCrashDamage) == "boolean" then State.AntiCrashDamage = data.AntiCrashDamage end
    if type(data.MatchCarSpeed) == "boolean" then State.MatchCarSpeed = data.MatchCarSpeed end
    if type(data.CustomFlySpeed) == "number" then State.CustomFlySpeed = math.clamp(data.CustomFlySpeed, 60, 160) end
    if type(data.SkipPoliceNear) == "boolean" then State.SkipPoliceNear = data.SkipPoliceNear end
    if type(data.PoliceRange) == "number" then State.PoliceRange = math.clamp(data.PoliceRange, 30, 140) end
    if type(data.HealthDetector) == "boolean" then State.HealthDetector = data.HealthDetector end
    if type(data.MinHealth) == "number" then State.MinHealth = math.clamp(data.MinHealth, 10, 95) end
    if State.Enabled then
        State.Phase = "Started ATM Auto Rob"
    end
end

local function saveConfig()
    if not configReady or type(writefile) ~= "function" then return end
    pcall(function()
        local data = {
            Enabled = State.Enabled == true,
            AutoServerHop = State.AutoServerHop == true,
            AntiCrashDamage = State.AntiCrashDamage == true,
            MatchCarSpeed = State.MatchCarSpeed == true,
            CustomFlySpeed = State.CustomFlySpeed,
            SkipPoliceNear = State.SkipPoliceNear == true,
            PoliceRange = State.PoliceRange,
            HealthDetector = State.HealthDetector == true,
            MinHealth = State.MinHealth,
        }
        writefile(State.ConfigFile, HttpService:JSONEncode(data))
    end)
end

local function clickScreenOnce()
    task.spawn(function()
        repeat task.wait(0.1) until game:IsLoaded()
        local producer = nil
        local tLoad = os.clock() + 20
        repeat
            local okP, resP = pcall(function()
                return require(LocalPlayer.PlayerScripts.Code.producer).producer
            end)
            if okP and resP then
                producer = resP
                local okS, st = pcall(function() return producer:getState() end)
                if okS and st and st.playerData and st.playerData.isLoaded then
                    break
                end
            end
            task.wait(0.15)
        until os.clock() >= tLoad

        if producer then
            local tScreen = os.clock() + 8
            while os.clock() < tScreen do
                local okS, st = pcall(function() return producer:getState() end)
                if okS and st and st.startScreen then
                    if st.startScreen.showStartScreen == true or st.startScreen.showTeleportScreen == true then
                        break
                    end
                else
                    break
                end
                task.wait(0.15)
            end
        end

        task.wait(0.25)
        local cam = Workspace.CurrentCamera
        if not cam then return end
        local x = cam.ViewportSize.X * 0.5
        local y = cam.ViewportSize.Y * 0.9
        local holdTime = 0.05

        local okM = pcall(function()
            local vim = game:GetService("VirtualInputManager")
            vim:SendMouseButtonEvent(x, y, 0, true, game, 0)
            task.wait(holdTime)
            vim:SendMouseButtonEvent(x, y, 0, false, game, 0)
        end)
        if UserInputService.TouchEnabled then
            pcall(function()
                local vim = game:GetService("VirtualInputManager")
                vim:SendTouchEvent(0, 0, x, y)
                task.wait(holdTime)
                vim:SendTouchEvent(0, 2, x, y)
            end)
        end
        if not okM then
            pcall(function()
                if mousemoveabs and mouse1press and mouse1release then
                    mousemoveabs(x, y)
                    mouse1press()
                    task.wait(holdTime)
                    mouse1release()
                elseif mouse1click then
                    mouse1click()
                else
                    local vu = game:GetService("VirtualUser")
                    vu:CaptureController()
                    vu:ClickButton1(Vector2.new(x, y))
                end
            end)
        end
    end)
end

loadSavedConfig()

local function pushLog(msg)
    local line = string.format("[%s] %s", os.date("%H:%M:%S"), tostring(msg))
    table.insert(State.Logs, 1, line)
    while #State.Logs > 10 do
        table.remove(State.Logs)
    end
end

local function setPhase(txt)
    local str = tostring(txt)
    if State.Phase == str then return end
    State.Phase = str
    pushLog(str)
end

local function getCharacter()
    return LocalPlayer.Character
end

local function getHumanoid()
    local c = getCharacter()
    return c and c:FindFirstChildOfClass("Humanoid") or nil
end

local function getRoot()
    local c = getCharacter()
    local h = c and c:FindFirstChildOfClass("Humanoid")
    return (h and h.RootPart) or (c and c:FindFirstChild("HumanoidRootPart")) or nil
end

local function getOwnVehicle()
    local vehicles = Workspace:FindFirstChild("Vehicles")
    if not vehicles then return nil end
    local v = vehicles:FindFirstChild(LocalPlayer.Name)
    if v and v:IsA("Model") then
        if not v.PrimaryPart then
            v.PrimaryPart = v:FindFirstChild("DriveSeat") or v:FindFirstChildWhichIsA("BasePart", true)
        end
        return v
    end
    return nil
end

local cachedVehicleConfigs = nil
local function getVehicleMaxSpeed(veh)
    if not cachedVehicleConfigs then
        local repCode = ReplicatedStorage:FindFirstChild("Code")
        local vehFolder = repCode and repCode:FindFirstChild("vehicles")
        local cfgMod = vehFolder and vehFolder:FindFirstChild("configs")
        if cfgMod then
            pcall(function()
                local getId = getthreadidentity or get_thread_identity or getidentity
                local setId = setthreadidentity or set_thread_identity or setidentity
                local oldId = (type(getId) == "function") and select(2, pcall(getId)) or nil
                if type(setId) == "function" then pcall(setId, 2) end
                local ok, res = pcall(require, cfgMod)
                if type(setId) == "function" and oldId then pcall(setId, oldId) end
                if ok and type(res) == "table" and type(res.VehicleConfigurations) == "table" then
                    cachedVehicleConfigs = res.VehicleConfigurations
                end
            end)
        end
    end
    if not (veh and cachedVehicleConfigs) then return nil end
    local cfgName = nil
    pcall(function() cfgName = veh:GetAttribute("Config") end)
    local entry = cfgName and cachedVehicleConfigs[cfgName]
    local maxSpd = entry and tonumber(entry.maxSpeed)
    if maxSpd and maxSpd > 0 then
        return maxSpd, cfgName
    end
    return nil, cfgName
end

local remoteInstanceCache = {}

local function findRemoteFolder()
    local bestCount = 0
    local bestFolder = nil
    for _, child in pairs(ReplicatedStorage:GetChildren()) do
        if child:IsA("Folder") then
            local score = 0
            for _, d in ipairs(child:GetChildren()) do
                if (d:IsA("RemoteEvent") or d:IsA("RemoteFunction") or d:IsA("UnreliableRemoteEvent"))
                    and d.Name:match("^%x+%-%x+%-%x+%-%x+%-%x+$") then
                    score = score + 1
                end
            end
            if score > bestCount then
                bestCount = score
                bestFolder = child
            end
        end
    end
    return bestFolder
end

local getConstantsFn = (debug and debug.getconstants) or getconstants
local getProtosFn = (debug and debug.getprotos) or getprotos
local getProtoFn = (debug and debug.getproto) or getproto
local getUpvaluesFn = (debug and debug.getupvalues) or getupvalues

local function getFunctionConstants(fn)
    if not fn or not getConstantsFn then return {} end
    local ok, result = pcall(getConstantsFn, fn)
    return (ok and type(result) == "table") and result or {}
end

local function getFunctionProtos(fn)
    if not fn or type(fn) ~= "function" then return {} end
    if getProtosFn then
        local ok, result = pcall(getProtosFn, fn)
        if ok and type(result) == "table" and #result > 0 then
            return result
        end
    end
    if getProtoFn then
        local protos = {}
        for i = 1, 20 do
            local ok, p = pcall(getProtoFn, fn, i, true)
            if not ok or not p then
                ok, p = pcall(getProtoFn, fn, i)
            end
            if ok and p then
                if type(p) == "table" then
                    for _, sub in ipairs(p) do table.insert(protos, sub) end
                else
                    table.insert(protos, p)
                end
            else
                break
            end
        end
        if #protos > 0 then return protos end
    end
    if getUpvaluesFn then
        local ok, upvals = pcall(getUpvaluesFn, fn)
        if ok and type(upvals) == "table" then
            local funcs = {}
            for _, u in pairs(upvals) do
                if type(u) == "function" then table.insert(funcs, u) end
            end
            return funcs
        end
    end
    return {}
end

local function findUUIDDeep(fn, depth)
    depth = depth or 0
    if not fn or depth > 4 then return nil end
    for _, c in pairs(getFunctionConstants(fn)) do
        if type(c) == "string" and c:match("^%x+%-%x+%-%x+%-%x+%-%x+$") then
            return c
        end
    end
    for _, p in pairs(getFunctionProtos(fn)) do
        local found = findUUIDDeep(p, depth + 1)
        if found then return found end
    end
    return nil
end

local RemoteIds = {}
local RemoteFolderInstance = nil
local Remotes = {}
local InteractCodes = {}
local lastRemoteScanAt = 0

local function scanGameRemotes()
    lastRemoteScanAt = os.clock()
    local ids = {
        VehicleLock = nil,
        Interactable = nil,
        BuyItem = nil,
        SellItem = nil,
        EquipItem = nil,
        Detonate = nil,
        PlaceBomb = nil,
        MoneyCode = nil,
        ItemCode = nil,
        MoneyDropCode = nil,
        ItemDropCode = nil,
        DriveSeatCode = nil,
        RemoteFolder = nil,
    }

    local folder = findRemoteFolder()
    ids.RemoteFolder = folder and folder.Name or nil

    local uuidPattern = "^%w+-%w+-%w+-%w+-%w+$"
    local gcOk, gcObjects = pcall(getgc, true)
    if gcOk and type(gcObjects) == "table" then
        for _, entry in next, gcObjects, nil do
            if type(entry) == "table" then
                if not ids.VehicleLock and rawget(entry, "onLockInput") and rawget(entry, "onLockEventServer") then
                    ids.VehicleLock = findUUIDDeep(entry.onLockInput) or findUUIDDeep(entry.onLockEventServer)
                end
                if not ids.Interactable and type(rawget(entry, "Interactable")) == "table" then
                    ids.Interactable = findUUIDDeep(entry.Interactable.interact) or findUUIDDeep(entry.Interactable.interactStart)
                end
                if not ids.EquipItem and rawget(entry, "equipTool") and rawget(entry, "unequipTool") then
                    ids.EquipItem = findUUIDDeep(entry.equipTool)
                end
                if not ids.Detonate and rawget(entry, "detonateBombs") and rawget(entry, "onInventoryOpenInput") then
                    ids.Detonate = findUUIDDeep(entry.detonateBombs)
                end
                if not ids.PlaceBomb and rawget(entry, "onThrowInput") and rawget(entry, "onThrowServer") then
                    local isStopStick = false
                    for _, c in pairs(getFunctionConstants(entry.onThrowInput)) do
                        if type(c) == "string" and string.find(string.lower(c), "stopstick", 1, true) then
                            isStopStick = true
                            break
                        end
                    end
                    if not isStopStick then
                        ids.PlaceBomb = findUUIDDeep(entry.onThrowInput)
                        if not ids.PlaceBomb then
                            for _, fnCand in pairs(entry) do
                                if type(fnCand) == "function" then
                                    ids.PlaceBomb = findUUIDDeep(fnCand)
                                    if ids.PlaceBomb then break end
                                end
                            end
                        end
                    end
                end
            end

            if type(entry) == "function" and (not islclosure or islclosure(entry)) then
                local consts = getFunctionConstants(entry)
                local hasMultiplier, hasName, hasStore, hasGamepass = false, false, false, false
                local directRemoteId = nil
                for _, c in pairs(consts) do
                    if type(c) == "string" then
                        if c == "crimeBossBuyMultiplier" then hasMultiplier = true
                        elseif c == "name" then hasName = true
                        elseif c == "showItemStoreMenu" then hasStore = true
                        elseif c == "gamepassRequired" then hasGamepass = true
                        elseif c:match(uuidPattern) then directRemoteId = c end
                    end
                end
                if hasName and hasStore and directRemoteId then
                    if hasGamepass and not ids.BuyItem then
                        ids.BuyItem = directRemoteId
                    elseif not hasGamepass and not ids.SellItem then
                        ids.SellItem = directRemoteId
                    end
                end
                if hasMultiplier then
                    local foundSell = false
                    for _, proto in pairs(getFunctionProtos(entry)) do
                        local pHasName, pHasStore, pHasGamepass = false, false, false
                        local remoteId = nil
                        for _, c in pairs(getFunctionConstants(proto)) do
                            if type(c) == "string" then
                                if c == "name" then pHasName = true
                                elseif c == "showItemStoreMenu" then pHasStore = true
                                elseif c == "gamepassRequired" then pHasGamepass = true
                                elseif c:match(uuidPattern) then remoteId = c end
                            end
                        end
                        if pHasName and pHasStore and remoteId then
                            if pHasGamepass then
                                ids.BuyItem = remoteId
                            elseif not foundSell then
                                ids.SellItem = remoteId
                                foundSell = true
                            end
                        end
                    end
                end
            end
        end
    end

    pcall(function()
        local getId = getthreadidentity or get_thread_identity or getidentity
        local setId = setthreadidentity or set_thread_identity or setidentity
        local oldId = (type(getId) == "function") and select(2, pcall(getId)) or nil
        if type(setId) == "function" then pcall(setId, 2) end
        local reflect = require(ReplicatedStorage.Code.rbxts_include.node_modules["@flamework"].core.out).Reflect
        local gcList = (gcOk and type(gcObjects) == "table") and gcObjects or {}
        local function getInteractCode(targetName)
            for _, entry in next, gcList, nil do
                if type(entry) == "table" then
                    local id = nil
                    pcall(function()
                        local mt = getmetatable(entry)
                        if type(mt) ~= "table" then return end
                        local toStr = rawget(mt, "__tostring")
                        if not toStr then return end
                        local okCall, res = pcall(toStr, entry)
                        if okCall and res == targetName then
                            id = reflect.getMetadata(entry, "identifier")
                        end
                    end)
                    if id then return id end
                end
            end
            return nil
        end

        ids.MoneyCode = getInteractCode("MoneyCollectInteractable")
        ids.ItemCode = getInteractCode("ItemCollectInteractable")
        ids.MoneyDropCode = getInteractCode("MoneyDropInteractable")
        ids.ItemDropCode = getInteractCode("ItemDropInteractable")
        ids.DriveSeatCode = getInteractCode("DriveSeatInteractable")

        local codeRoot = ReplicatedStorage:FindFirstChild("Code")
        local interFolder = codeRoot and codeRoot:FindFirstChild("components") and codeRoot.components:FindFirstChild("interactables")
        if interFolder then
            local function readInterId(modName, exportName)
                local modObj = interFolder:FindFirstChild(modName)
                if not modObj then return nil end
                local okM, resM = pcall(require, modObj)
                if okM and type(resM) == "table" and resM[exportName] then
                    return reflect.getMetadata(resM[exportName], "identifier")
                end
                return nil
            end
            ids.MoneyCode = ids.MoneyCode or readInterId("moneyCollectInteractable", "MoneyCollectInteractable")
            ids.ItemCode = ids.ItemCode or readInterId("itemCollectInteractable", "ItemCollectInteractable")
            ids.MoneyDropCode = ids.MoneyDropCode or readInterId("moneyDropInteractable", "MoneyDropInteractable")
            ids.ItemDropCode = ids.ItemDropCode or readInterId("itemDropInteractable", "ItemDropInteractable")
            ids.DriveSeatCode = ids.DriveSeatCode or readInterId("driveSeatInteractable", "DriveSeatInteractable")

            if not ids.Interactable then
                local baseInter = interFolder:FindFirstChild("interactable")
                if baseInter then
                    local okB, resB = pcall(require, baseInter)
                    if okB and type(resB) == "table" and resB.Interactable then
                        ids.Interactable = findUUIDDeep(resB.Interactable.interact) or findUUIDDeep(resB.Interactable.interactStart)
                    end
                end
            end
        end

        local function inspectExportTbl(tbl)
            if type(tbl) ~= "table" then return end
            if not ids.EquipItem and rawget(tbl, "equipTool") and rawget(tbl, "unequipTool") then
                ids.EquipItem = findUUIDDeep(tbl.equipTool)
                ids.UnequipItem = findUUIDDeep(tbl.unequipTool)
            end
            if not ids.Detonate and rawget(tbl, "detonateBombs") then
                ids.Detonate = findUUIDDeep(tbl.detonateBombs)
            end
            if not ids.PlaceBomb and rawget(tbl, "onThrowInput") and rawget(tbl, "onThrowServer") then
                ids.PlaceBomb = findUUIDDeep(tbl.onThrowInput)
            end
            if not ids.VehicleLock and rawget(tbl, "onLockInput") then
                ids.VehicleLock = findUUIDDeep(tbl.onLockInput)
            end
            for _, vFn in pairs(tbl) do
                if type(vFn) == "function" then
                    local cs = getFunctionConstants(vFn)
                    local hasName, hasStore, hasGamepass, remId = false, false, false, nil
                    for _, c in pairs(cs) do
                        if type(c) == "string" then
                            if c == "name" then hasName = true
                            elseif c == "showItemStoreMenu" then hasStore = true
                            elseif c == "gamepassRequired" then hasGamepass = true
                            elseif c:match(uuidPattern) then remId = c end
                        end
                    end
                    if hasName and hasStore and remId then
                        if hasGamepass and not ids.BuyItem then ids.BuyItem = remId
                        elseif not hasGamepass and not ids.SellItem then ids.SellItem = remId end
                    end
                end
            end
        end

        if codeRoot and (not ids.EquipItem or not ids.Detonate or not ids.PlaceBomb or not ids.BuyItem or not ids.SellItem or not ids.VehicleLock) then
            for _, modObj in ipairs(codeRoot:GetDescendants()) do
                if modObj:IsA("ModuleScript") then
                    local nm = string.lower(modObj.Name)
                    if string.find(nm, "bomb", 1, true)
                        or string.find(nm, "throw", 1, true)
                        or string.find(nm, "inventory", 1, true)
                        or string.find(nm, "dealer", 1, true)
                        or string.find(nm, "store", 1, true)
                        or string.find(nm, "shop", 1, true)
                        or string.find(nm, "lock", 1, true) then
                        local okM, resM = pcall(require, modObj)
                        if okM and type(resM) == "table" then
                            inspectExportTbl(resM)
                            for _, sub in pairs(resM) do
                                if type(sub) == "table" then
                                    inspectExportTbl(sub)
                                end
                            end
                        end
                    end
                end
            end
        end

        if type(setId) == "function" and oldId then pcall(setId, oldId) end
    end)

    ids.PlaceBomb = ids.PlaceBomb or "ac9a431a-e750-4a9d-b503-3ea7dbd9bc26"
    RemoteIds = ids
    RemoteFolderInstance = folder or (ids.RemoteFolder and ReplicatedStorage:FindFirstChild(ids.RemoteFolder)) or ReplicatedStorage:FindFirstChild("shared/modules/globalNetworking@GlobalEvents")

    local function findRem(uuid)
        if not uuid then return nil end
        if remoteInstanceCache[uuid] and remoteInstanceCache[uuid].Parent then
            return remoteInstanceCache[uuid]
        end
        if RemoteFolderInstance then
            local direct = RemoteFolderInstance:FindFirstChild(uuid)
            if direct then
                remoteInstanceCache[uuid] = direct
                return direct
            end
        end
        for _, d in ipairs(ReplicatedStorage:GetDescendants()) do
            if (d:IsA("RemoteEvent") or d:IsA("RemoteFunction") or d:IsA("UnreliableRemoteEvent")) and d.Name == uuid then
                remoteInstanceCache[uuid] = d
                return d
            end
        end
        return nil
    end

    Remotes = {
        rob = findRem(ids.Interactable) or findRem("956632ea-735a-4fc8-8ae0-3664a4e709df"),
        sell = findRem(ids.SellItem) or findRem("e69484fd-55f2-4ab8-8eb9-05609d102ac6"),
        equip = findRem(ids.EquipItem) or findRem("d026182b-b784-40b6-a656-96837289946b"),
        unequip = findRem(ids.UnequipItem),
        buy = findRem(ids.BuyItem) or findRem("35d846e7-a532-4ab4-b484-8be55ed6736b"),
        bomb = findRem(ids.Detonate) or findRem("2d5befcc-1470-4790-8f88-829fb6e7351e"),
        placeBomb = findRem(ids.PlaceBomb) or findRem("ac9a431a-e750-4a9d-b503-3ea7dbd9bc26"),
        lock = findRem(ids.VehicleLock),
    }

    InteractCodes = {
        money = ids.MoneyCode,
        items = ids.ItemCode,
        moneyDrop = ids.MoneyDropCode,
        itemDrop = ids.ItemDropCode,
        driveSeat = ids.DriveSeatCode or "NJ5",
    }

    local parts = {}
    for _, k in ipairs({ "rob", "buy", "sell", "equip", "placeBomb", "bomb" }) do
        table.insert(parts, k .. "=" .. (Remotes[k] and "OK" or "MISS"))
    end
    table.insert(parts, "mCode=" .. (InteractCodes.money and "OK" or "MISS"))
    table.insert(parts, "iCode=" .. (InteractCodes.items and "OK" or "MISS"))
    table.insert(parts, "dCode=" .. (InteractCodes.moneyDrop and "OK" or "MISS"))
    State.RemoteStatus = table.concat(parts, " | ")
    pushLog("Remotes: " .. State.RemoteStatus)
    return ids
end

local function fireInteractRemote(target, code, action)
    if not Remotes.rob or not target or not code then return false end
    local ok = pcall(function()
        Remotes.rob:FireServer(target, code, action)
    end)
    return ok
end

local cachedRoduxStore = nil
local lastRoduxScanAt = 0

local function getRoduxStore()
    if cachedRoduxStore and type(cachedRoduxStore.getState) == "function" then
        return cachedRoduxStore
    end
    local now = os.clock()
    if (now - lastRoduxScanAt) < 12 then
        return nil
    end
    lastRoduxScanAt = now
    pcall(function()
        local okGc, objs = pcall(getgc, true)
        if not okGc or type(objs) ~= "table" then return end
        for _, entry in next, objs, nil do
            if type(entry) == "table" and rawget(entry, "getState") then
                local okS, st = pcall(entry.getState, entry)
                if okS and type(st) == "table" and (type(st.playerData) == "table" or type(st.wantedData) == "table") then
                    cachedRoduxStore = entry
                    break
                end
            end
        end
    end)
    return cachedRoduxStore
end

local function getPlayerMoney()
    local val = nil
    pcall(function()
        local ls = LocalPlayer:FindFirstChild("leaderstats")
        local m = ls and (ls:FindFirstChild("Cash") or ls:FindFirstChild("Money") or ls:FindFirstChild("Euro"))
        if m and (m:IsA("IntValue") or m:IsA("NumberValue")) then
            val = m.Value
        end
    end)
    if val ~= nil then return val end
    local store = getRoduxStore()
    if store then
        local okS, st = pcall(store.getState, store)
        if okS and type(st) == "table" and type(st.playerData) == "table" and type(st.playerData.money) == "number" then
            val = st.playerData.money
        end
    end
    return val
end

local function getItemCount(itemName)
    local target = string.lower(tostring(itemName))
    local count = 0
    local firstTool = nil
    local function scanContainer(container)
        if not container then return end
        for _, ch in ipairs(container:GetChildren()) do
            if ch:IsA("Tool") and string.find(string.lower(ch.Name), target, 1, true) then
                if not firstTool then firstTool = ch end
                local qty = ch:GetAttribute("Amount") or ch:GetAttribute("Count") or ch:GetAttribute("Quantity")
                if type(qty) ~= "number" then
                    local valObj = ch:FindFirstChild("Amount") or ch:FindFirstChild("Count") or ch:FindFirstChild("Quantity")
                    if valObj and (valObj:IsA("IntValue") or valObj:IsA("NumberValue")) then
                        qty = valObj.Value
                    end
                end
                count = count + ((type(qty) == "number" and qty > 0) and math.floor(qty) or 1)
            end
        end
    end
    scanContainer(getCharacter())
    scanContainer(LocalPlayer:FindFirstChild("Backpack"))
    if count > 0 then
        return count, firstTool
    end
    local store = getRoduxStore()
    if not store then return 0, nil end
    local stateCount = 0
    local seenTbl = {}
    local function scanTbl(tbl, depth)
        if stateCount > 0 or type(tbl) ~= "table" or seenTbl[tbl] or depth > 4 then return end
        seenTbl[tbl] = true
        for k, v in pairs(tbl) do
            if type(k) == "string" and string.find(string.lower(k), target, 1, true) then
                if type(v) == "number" and v > 0 then
                    stateCount = math.floor(v)
                    return
                end
                if v == true then
                    stateCount = 1
                    return
                end
                if type(v) == "table" then
                    local q = v.amount or v.Amount or v.count or v.Count or v.quantity or v.Quantity
                    stateCount = (type(q) == "number" and q > 0) and math.floor(q) or 1
                    return
                end
            elseif type(v) == "string" and string.find(string.lower(v), target, 1, true) then
                stateCount = 1
                return
            elseif type(v) == "table" then
                scanTbl(v, depth + 1)
            end
        end
    end
    local okS, st = pcall(store.getState, store)
    if okS and type(st) == "table" and type(st.playerData) == "table" and type(st.playerData.inventory) == "table" then
        scanTbl(st.playerData.inventory, 1)
    end
    return stateCount, nil
end

local function getBombCount()
    local c = getItemCount("Bomb")
    return c
end

local function hasInventoryItem(itemName)
    local cnt, tool = getItemCount(itemName)
    return cnt > 0, tool
end

local KEEP_ITEMS = {
    bomb = true,
    phone = true,
    lockpick = true,
    handcuffs = true,
    keycard = true,
    flashlight = true,
    radio = true,
    wallet = true,
    ["id card"] = true,
    ["police baton"] = true,
    ["radar gun"] = true,
    taser = true,
    bandage = true,
    medkit = true,
}

local function getSellableItems()
    local seen = {}
    local list = {}
    local function addName(n)
        if type(n) ~= "string" or n == "" then return end
        local low = string.lower(n)
        if KEEP_ITEMS[low] or string.find(low, "bomb", 1, true) or seen[n] then return end
        seen[n] = true
        table.insert(list, n)
    end
    local bp = LocalPlayer:FindFirstChild("Backpack")
    if bp then
        for _, ch in ipairs(bp:GetChildren()) do
            if ch:IsA("Tool") then addName(ch.Name) end
        end
    end
    local char = getCharacter()
    if char then
        for _, ch in ipairs(char:GetChildren()) do
            if ch:IsA("Tool") then addName(ch.Name) end
        end
    end
    return list
end

local function setVehFlyVelocity(veh, vel)
    if not veh or not veh.PrimaryPart then return end
    pcall(function()
        veh.PrimaryPart.AssemblyLinearVelocity = vel
        veh.PrimaryPart.AssemblyAngularVelocity = Vector3.zero
    end)
end

local function killVehVelocity(veh)
    if not veh then return end
    for _, part in ipairs(veh:GetDescendants()) do
        if part:IsA("BasePart") then
            pcall(function()
                part.AssemblyLinearVelocity = Vector3.zero
                part.AssemblyAngularVelocity = Vector3.zero
            end)
        end
    end
end

local function pivotVehicle(veh, cf)
    if not veh or not veh.Parent then return end
    pcall(function() veh:PivotTo(cf) end)
end

local function getVehicleFlySpeed(veh)
    if State.MatchCarSpeed then
        local maxSpd, cfgName = getVehicleMaxSpeed(veh)
        if maxSpd then
            local spd = math.clamp(math.floor(maxSpd - 5), 35, 160)
            State.CarStatus = string.format("%s (max %d -> %d)", tostring(cfgName or "Car"), math.floor(maxSpd), spd)
            return spd
        end
    end
    local spd = math.clamp(State.CustomFlySpeed, 35, 160)
    State.CarStatus = string.format("Custom speed (%d)", spd)
    return spd
end

local walkToPos
local hasClearCorridor
local findBestApproachPos
local alignMoveCharWaypoints

local function ensureSeatedInCar(timeoutSec)
    local prevEscaping = State.EscapingToCar
    State.EscapingToCar = true
    local function finishSeat(res)
        State.EscapingToCar = prevEscaping
        return res
    end
    local function waitSeatedSettle(veh)
        pcall(function()
            if veh:GetAttribute("ParkingBrake") ~= true then
                veh:SetAttribute("ParkingBrake", true)
            end
        end)
        killVehVelocity(veh)
        local tSitEnd = os.clock() + 1.0
        while State.Running and State.Enabled and os.clock() < tSitEnd do
            killVehVelocity(veh)
            task.wait(0.05)
        end
    end
    local triedEntering = false
    local deadline = os.clock() + math.max(timeoutSec or 22, 22)
    while State.Running and State.Enabled and os.clock() < deadline do
        local hum = getHumanoid()
        local root = getRoot()
        local veh = getOwnVehicle()
        if not hum or not root then
            task.wait(0.2)
            continue
        end
        if not veh then
            State.CarStatus = "Spawn your vehicle!"
            setPhase("Waiting for own vehicle...")
            task.wait(0.6)
            continue
        end
        local ds = veh:FindFirstChild("DriveSeat")
        if not ds or not ds:IsA("Seat") then
            task.wait(0.3)
            continue
        end
        if hum.SeatPart == ds and ds.Occupant == hum then
            if triedEntering then
                waitSeatedSettle(veh)
            end
            getVehicleFlySpeed(veh)
            return finishSeat(veh)
        end
        if veh.PrimaryPart and veh.PrimaryPart.CFrame.UpVector.Y < 0.5 then
            local lvCar = veh.PrimaryPart.CFrame.LookVector
            local flatCar = Vector3.new(lvCar.X, 0, lvCar.Z)
            local upright = (flatCar.Magnitude > 0.05) and CFrame.lookAt(Vector3.zero, flatCar.Unit) or CFrame.identity
            killVehVelocity(veh)
            pivotVehicle(veh, CFrame.new(veh.PrimaryPart.Position + Vector3.new(0, 1.5, 0)) * upright)
            task.wait(0.15)
        end
        local distToSeat = (root.Position - ds.Position).Magnitude
        local seatRp = RaycastParams.new()
        seatRp.FilterType = Enum.RaycastFilterType.Exclude
        local seatIgnore = { getCharacter() }
        local vehFolder = Workspace:FindFirstChild("Vehicles")
        if vehFolder then table.insert(seatIgnore, vehFolder) end
        seatRp.FilterDescendantsInstances = seatIgnore
        seatRp.IgnoreWater = true
        local wallBetweenSeat = Workspace:Raycast(root.Position + Vector3.new(0, 1.0, 0), ds.Position - root.Position, seatRp)
        if distToSeat > 3.6 or wallBetweenSeat ~= nil then
            setPhase(wallBetweenSeat and string.format("Flying over wall to car (%.0fm)...", distToSeat) or string.format("Going to car (%.0fm)...", distToSeat))
            walkToPos(ds.Position, 1.5, 26.0, { veh = veh, drive = ds })
            task.wait(0.12)
            local nowRoot = getRoot()
            if nowRoot then
                local remD = (nowRoot.Position - ds.Position).Magnitude
                local remBlock = Workspace:Raycast(nowRoot.Position + Vector3.new(0, 1.0, 0), ds.Position - nowRoot.Position, seatRp)
                if remD > 3.6 and not remBlock then
                    local approachPt = findBestApproachPos(getCharacter(), veh, ds, nowRoot.Position, seatRp)
                    if hasClearCorridor(nowRoot.Position, approachPt, seatRp, 0.7) then
                        alignMoveCharWaypoints(getCharacter(), nowRoot, hum, { approachPt }, 18, true, seatRp)
                    end
                    nowRoot = getRoot()
                    if nowRoot and (nowRoot.Position - ds.Position).Magnitude > 3.8 and not remBlock then
                        local chNow = getCharacter()
                        if chNow and (nowRoot.Position - approachPt).Magnitude <= 6.5 then
                            local lvN = nowRoot.CFrame.LookVector
                            local flN = Vector3.new(lvN.X, 0, lvN.Z)
                            local rotN = (flN.Magnitude > 0.05) and CFrame.lookAt(Vector3.zero, flN.Unit) or CFrame.identity
                            pcall(function() chNow:PivotTo(CFrame.new(approachPt) * rotN) end)
                            nowRoot.AssemblyLinearVelocity = Vector3.zero
                            nowRoot.AssemblyAngularVelocity = Vector3.zero
                            task.wait(0.08)
                        end
                    end
                    nowRoot = getRoot()
                end
            end
            local stillBlocked = nowRoot and Workspace:Raycast(nowRoot.Position + Vector3.new(0, 1.0, 0), ds.Position - nowRoot.Position, seatRp)
            if not nowRoot or (nowRoot.Position - ds.Position).Magnitude > 5.5 or stillBlocked ~= nil then
                continue
            end
        end
        pcall(function()
            if veh:GetAttribute("Locked") == true and Remotes.lock then
                Remotes.lock:FireServer()
            end
        end)
        triedEntering = true
        pcall(function() ds.Disabled = false end)
        local dsCode = InteractCodes.driveSeat or "NJ5"
        if not Remotes.rob and (os.clock() - lastRemoteScanAt) >= 8 then
            scanGameRemotes()
        end
        if Remotes.rob and dsCode then
            pcall(function() Remotes.rob:FireServer(ds, dsCode, "stop") end)
        else
            setPhase("Interact remote missing (cannot sit)")
            task.wait(0.5)
            continue
        end
        local seatedConfirmed = false
        local retriedSit = false
        local waitStart = os.clock()
        local waitEnd = waitStart + 0.75
        while os.clock() < waitEnd do
            if hum.SeatPart == ds and ds.Occupant == hum then
                seatedConfirmed = true
                break
            end
            if not retriedSit and (os.clock() - waitStart) >= 0.25 then
                retriedSit = true
                pcall(function() Remotes.rob:FireServer(ds, dsCode, "stop") end)
            end
            RunService.Heartbeat:Wait()
        end
        if seatedConfirmed then
            waitSeatedSettle(veh)
            if hum.SeatPart == ds and ds.Occupant == hum then
                getVehicleFlySpeed(veh)
                return finishSeat(veh)
            end
        end
    end
    return finishSeat(nil)
end

local function setVehBeingTowed(veh, val)
    veh:SetAttribute("IsBeingTowed", val)
end

local function setVehParkingBrake(veh, val)
    if veh and veh.GetAttribute and veh:GetAttribute("ParkingBrake") ~= val then
        veh:SetAttribute("ParkingBrake", val)
    end
end

local hasBlockcastFn = nil
pcall(function()
    local fn = Workspace.Blockcast
    if type(fn) == "function" then
        hasBlockcastFn = fn
    end
end)

local function sweepBoxHit(p1, p2, width, height, rp, yCenterOffset)
    local d = p2 - p1
    if d.Magnitude < 0.2 then return false, nil end
    local centerP1 = p1 + Vector3.new(0, yCenterOffset or 0, 0)
    local flat = Vector3.new(d.X, 0, d.Z)
    if hasBlockcastFn then
        local cf = (flat.Magnitude > 0.05) and CFrame.lookAt(centerP1, centerP1 + flat.Unit) or CFrame.new(centerP1)
        local okBc, bcHit = pcall(hasBlockcastFn, Workspace, cf, Vector3.new(width, height, 0.2), d, rp)
        if okBc then
            return bcHit ~= nil, bcHit
        end
    end
    local sideVec = (flat.Magnitude > 0.05) and flat.Unit:Cross(Vector3.new(0, 1, 0)).Unit or Vector3.new(1, 0, 0)
    local halfW = width * 0.5
    local halfH = height * 0.5
    for _, hy in ipairs({ -halfH * 0.75, 0, halfH * 0.75 }) do
        for _, lx in ipairs({ -halfW, -halfW * 0.5, 0, halfW * 0.5, halfW }) do
            local r = Workspace:Raycast(centerP1 + sideVec * lx + Vector3.new(0, hy, 0), d, rp)
            if r then return true, r end
        end
    end
    return false, nil
end

local function tweenVehicleSync(veh, targetCF, duration, velCap, guardRp)
    if not veh or not veh.Parent or not veh.PrimaryPart then return false, "invalid" end
    local ds = veh:FindFirstChild("DriveSeat")
    local startCF = veh.PrimaryPart.CFrame
    local lastSafeCF = startCF
    local startT = os.clock()
    local prevPos = startCF.Position
    local prevT = startT
    local prevVel = Vector3.zero
    local dur = math.max(0.10, duration)
    while State.Running and State.Enabled do
        if not veh.Parent or not veh.PrimaryPart then return false, "invalid" end
        local hum = getHumanoid()
        if not hum or (ds and (hum.SeatPart ~= ds or ds.Occupant ~= hum)) then
            killVehVelocity(veh)
            pivotVehicle(veh, lastSafeCF)
            return false, "unseated"
        end
        local now = os.clock()
        local alpha = math.clamp((now - startT) / dur, 0, 1)
        local smoothAlpha = alpha * alpha * (3 - 2 * alpha)
        local nextCF = startCF:Lerp(targetCF, smoothAlpha)
        if guardRp then
            local dy = nextCF.Position.Y - prevPos.Y
            local isDescending = dy < -0.15
            local boxH = isDescending and 7.4 or 7.6
            local boxY = isDescending and 1.2 or 1.4
            local moveFlat = Vector3.new(nextCF.Position.X - prevPos.X, 0, nextCF.Position.Z - prevPos.Z)
            local castTo = nextCF.Position + (moveFlat.Magnitude > 0.05 and moveFlat.Unit * 5.0 or Vector3.zero)
            local blocked = sweepBoxHit(prevPos, castTo, 9.6, boxH, guardRp, boxY)
            if blocked then
                killVehVelocity(veh)
                pivotVehicle(veh, lastSafeCF)
                return false, "blocked"
            end
        end
        local dt = math.max(now - prevT, 1 / 60)
        local rawVel = (nextCF.Position - prevPos) / dt
        if rawVel.Magnitude > velCap then
            rawVel = rawVel.Unit * velCap
        end
        local vel = prevVel:Lerp(rawVel, 0.45)
        if vel.Magnitude > velCap then
            vel = vel.Unit * velCap
        end
        pivotVehicle(veh, nextCF)
        setVehFlyVelocity(veh, vel)
        prevVel = vel
        pcall(setVehBeingTowed, veh, true)
        pcall(setVehParkingBrake, veh, true)
        lastSafeCF = nextCF
        prevPos = nextCF.Position
        prevT = now
        if alpha >= 1 then
            killVehVelocity(veh)
            return true, "ok"
        end
        RunService.Heartbeat:Wait()
    end
    killVehVelocity(veh)
    return false, "stopped"
end

local function groundTap(veh, skyPos, rot, guardRp, velCap)
    local rp = guardRp
    if not rp then
        rp = RaycastParams.new()
        rp.FilterType = Enum.RaycastFilterType.Exclude
        rp.FilterDescendantsInstances = { veh, getCharacter() }
        rp.IgnoreWater = true
        rp.RespectCanCollide = true
    end

    local minY, maxY = math.huge, -math.huge
    local hitCount = 0
    for _, off in ipairs({
        Vector3.zero,
        Vector3.new(4.5, 0, 0),
        Vector3.new(-4.5, 0, 0),
        Vector3.new(0, 0, 4.5),
        Vector3.new(0, 0, -4.5),
    }) do
        local r = Workspace:Raycast(Vector3.new(skyPos.X + off.X, skyPos.Y + 12, skyPos.Z + off.Z), Vector3.new(0, -320, 0), rp)
        if r then
            hitCount = hitCount + 1
            if r.Position.Y < minY then minY = r.Position.Y end
            if r.Position.Y > maxY then maxY = r.Position.Y end
        end
    end

    if hitCount < 5 or (maxY - minY) > 4.5 or (skyPos.Y - maxY) > 135 then
        return false
    end

    local landPos = Vector3.new(skyPos.X, maxY + 3.2, skyPos.Z)
    if sweepBoxHit(skyPos, landPos, 9.6, 7.2, rp, 1.4) or sweepBoxHit(landPos, skyPos, 9.6, 7.2, rp, 1.4) then
        return false
    end
    local opTap = OverlapParams.new()
    opTap.FilterType = Enum.RaycastFilterType.Exclude
    local tapIg = { veh }
    if getCharacter() then table.insert(tapIg, getCharacter()) end
    opTap.FilterDescendantsInstances = tapIg
    if #Workspace:GetPartBoundsInBox(CFrame.new(landPos + Vector3.new(0, 2.2, 0)) * rot, Vector3.new(10, 5.5, 13), opTap) > 0 then
        return false
    end

    local cap = math.min(velCap or 160, 160)
    local okDown = tweenVehicleSync(veh, CFrame.new(landPos) * rot, 0.28, cap, rp)
    if not okDown then
        return false
    end
    task.wait(0.28)
    tweenVehicleSync(veh, CFrame.new(skyPos) * rot, 0.28, cap, rp)
    return true
end

local isPoliceThreatActive

local function isHealthLow()
    if not State.HealthDetector then return false end
    local hum = getHumanoid()
    if not hum then return false end
    return hum.Health > 0 and hum.Health <= State.MinHealth
end

local function flyVehicleTo(targetPos, settleSec)
    local veh = ensureSeatedInCar(12)
    if not veh or not veh.PrimaryPart then
        return false
    end

    local prevTowed = veh:GetAttribute("IsBeingTowed")
    pcall(function() veh:SetAttribute("IsBeingTowed", true) end)
    pcall(setVehParkingBrake, veh, true)
    if type(State.ApplyAntiCrashUI) == "function" then
        State.ApplyAntiCrashUI(true)
    end

    local tpSpeed = getVehicleFlySpeed(veh)
    local velCap = math.min(tpSpeed, 160)
    if veh.PrimaryPart.CFrame.UpVector.Y < 0.5 then
        killVehVelocity(veh)
        local lvU = veh.PrimaryPart.CFrame.LookVector
        local fU = Vector3.new(lvU.X, 0, lvU.Z)
        local rU = (fU.Magnitude > 0.05) and CFrame.lookAt(Vector3.zero, fU.Unit) or CFrame.identity
        pivotVehicle(veh, CFrame.new(veh.PrimaryPart.Position + Vector3.new(0, 1.5, 0)) * rU)
    end
    local startPos = veh.PrimaryPart.Position
    local lvRot = veh.PrimaryPart.CFrame.LookVector
    local flatRot = Vector3.new(lvRot.X, 0, lvRot.Z)
    local rot = (flatRot.Magnitude > 0.05) and CFrame.lookAt(Vector3.zero, flatRot.Unit) or CFrame.identity
    local horizDist = Vector2.new(targetPos.X - startPos.X, targetPos.Z - startPos.Z).Magnitude

    local function segDur(dist, minD)
        return math.max(minD or 0.22, dist / tpSpeed)
    end

    local function restoreAntiCrash()
        local keepOn = (State.AntiCrashDamage == true) or (prevTowed == true)
        pcall(function() veh:SetAttribute("IsBeingTowed", keepOn) end)
        if type(State.ApplyAntiCrashUI) == "function" then
            State.ApplyAntiCrashUI(State.AntiCrashDamage == true)
        end
    end

    local function abortFly()
        killVehVelocity(veh)
        restoreAntiCrash()
        return false
    end

    local rp = RaycastParams.new()
    rp.FilterType = Enum.RaycastFilterType.Exclude
    rp.FilterDescendantsInstances = { veh, getCharacter() }
    rp.IgnoreWater = true
    rp.RespectCanCollide = true

    local function hasWallBetween(p1, p2)
        local d = p2 - p1
        if d.Magnitude < 0.8 then return false end
        local flat = Vector3.new(d.X, 0, d.Z)
        local isDescend = (d.Y < -0.5) and (flat.Magnitude < math.abs(d.Y) * 1.2)
        local boxH = isDescend and 7.4 or 7.6
        local boxY = isDescend and 1.2 or 1.4
        local castTo = p2 + (flat.Magnitude > 0.05 and flat.Unit * 4.5 or Vector3.zero)
        local hitAny = sweepBoxHit(p1, castTo, 9.6, boxH, rp, boxY)
        return hitAny
    end

    local function getSafeGroundY(px, pz, refY)
        local maxGround = nil
        for _, off in ipairs({
            Vector3.zero,
            Vector3.new(4.2, 0, 0),
            Vector3.new(-4.2, 0, 0),
            Vector3.new(0, 0, 4.2),
            Vector3.new(0, 0, -4.2),
        }) do
            local r = Workspace:Raycast(Vector3.new(px + off.X, refY + 8, pz + off.Z), Vector3.new(0, -260, 0), rp)
            if r and (not maxGround or r.Position.Y > maxGround) then
                maxGround = r.Position.Y
            end
        end
        return maxGround
    end

    if horizDist <= 28 and not hasWallBetween(startPos, targetPos) then
        if not tweenVehicleSync(veh, CFrame.new(targetPos) * rot, segDur(horizDist, 0.16), velCap, rp) then
            return abortFly()
        end
    else
        local curPos = startPos
        local airElapsed = 0
        local maxCruiseY = math.max(startPos.Y, targetPos.Y) + 360
        local holdHighSteps = 0
        local safety = 0
        local cornerLockCount = 0
        local preferredSideSign = nil
        local bestFlatDist = horizDist
        local noProgressSteps = 0

        local initGround = getSafeGroundY(startPos.X, startPos.Z, startPos.Y)
        local startClearY = (initGround or startPos.Y) + 55
        if hasWallBetween(startPos, Vector3.new(targetPos.X, startPos.Y, targetPos.Z)) then
            local risePos = Vector3.new(startPos.X, math.min(maxCruiseY, startClearY + 55), startPos.Z)
            if not hasWallBetween(startPos, risePos) then
                local riseDur = segDur(math.abs(risePos.Y - startPos.Y), 0.22)
                if not tweenVehicleSync(veh, CFrame.new(risePos) * rot, riseDur, velCap, rp) then
                    return abortFly()
                end
                curPos = risePos
                airElapsed = airElapsed + riseDur
                holdHighSteps = 3
            end
        end

        while State.Running and State.Enabled and safety < 160 do
            if isHealthLow() then
                return abortFly()
            end
            safety = safety + 1
            local flatRem = Vector3.new(targetPos.X - curPos.X, 0, targetPos.Z - curPos.Z)
            local flatDist = flatRem.Magnitude
            if flatDist <= 10 then break end

            if flatDist < bestFlatDist - 6 then
                bestFlatDist = flatDist
                noProgressSteps = 0
                preferredSideSign = nil
            else
                noProgressSteps = noProgressSteps + 1
            end

            local stepDist = math.min(flatDist, 40)
            local dir = flatRem.Unit
            local lookAhead = math.min(flatDist, stepDist + 24)

            local steeredDir = dir
            local probeEnd = Vector3.new(curPos.X + dir.X * lookAhead, curPos.Y, curPos.Z + dir.Z * lookAhead)
            local hitFwd = hasWallBetween(curPos, probeEnd)

            if hitFwd then
                local foundSide = nil
                if noProgressSteps < 3 then
                    local s = preferredSideSign or 1
                    local angleOrder = { 35 * s, 70 * s, 105 * s, -35 * s, -70 * s, -105 * s, 140 * s, -140 * s, 180 }
                    for _, deg in ipairs(angleOrder) do
                        local rad = math.rad(deg)
                        local testDir = Vector3.new(
                            dir.X * math.cos(rad) - dir.Z * math.sin(rad),
                            0,
                            dir.X * math.sin(rad) + dir.Z * math.cos(rad)
                        )
                        local testLook = (math.abs(deg) >= 135) and math.min(lookAhead, 26) or lookAhead
                        local testEnd = Vector3.new(curPos.X + testDir.X * testLook, curPos.Y, curPos.Z + testDir.Z * testLook)
                        if not hasWallBetween(curPos, testEnd) then
                            foundSide = testDir
                            if math.abs(deg) > 0 and math.abs(deg) < 180 then
                                preferredSideSign = (deg > 0) and 1 or -1
                            end
                            if math.abs(deg) >= 135 then
                                stepDist = math.min(stepDist, 22)
                            end
                            break
                        end
                    end
                else
                    noProgressSteps = 0
                    preferredSideSign = nil
                end
                if foundSide then
                    steeredDir = foundSide
                    hitFwd = false
                    cornerLockCount = 0
                end
            else
                cornerLockCount = 0
            end

            local nextX = curPos.X + steeredDir.X * stepDist
            local nextZ = curPos.Z + steeredDir.Z * stepDist

            local targetY
            if hitFwd then
                local ceilHit = Workspace:Raycast(curPos + Vector3.new(0, 4, 0), Vector3.new(0, 44, 0), rp)
                local climbStep = 0
                if not ceilHit then
                    climbStep = 38
                elseif ceilHit.Distance >= 14 then
                    climbStep = ceilHit.Distance - 6
                end
                if climbStep > 0 and curPos.Y < maxCruiseY - 5 then
                    local climbPos = Vector3.new(curPos.X, math.min(maxCruiseY, curPos.Y + climbStep), curPos.Z)
                    local climbDur = segDur(math.abs(climbPos.Y - curPos.Y), 0.16)
                    local okClimb, reasonClimb = tweenVehicleSync(veh, CFrame.new(climbPos) * rot, climbDur, velCap, rp)
                    if not okClimb then
                        if reasonClimb == "blocked" and veh.Parent and veh.PrimaryPart then
                            curPos = veh.PrimaryPart.Position
                            cornerLockCount = cornerLockCount + 1
                            RunService.Heartbeat:Wait()
                            continue
                        end
                        return abortFly()
                    end
                    curPos = climbPos
                    airElapsed = airElapsed + climbDur
                    holdHighSteps = 4
                    cornerLockCount = 0
                    continue
                else
                    local backedOut = false
                    local openSkyCand = nil
                    for _, escDist in ipairs({ 10, 18, 26 }) do
                        for _, escDeg in ipairs({ 90, -90, 45, -45, 135, -135, 180, 0 }) do
                            local rad = math.rad(escDeg)
                            local escDir = Vector3.new(
                                dir.X * math.cos(rad) - dir.Z * math.sin(rad),
                                0,
                                dir.X * math.sin(rad) + dir.Z * math.cos(rad)
                            )
                            local escEnd = Vector3.new(curPos.X + escDir.X * escDist, curPos.Y, curPos.Z + escDir.Z * escDist)
                            if not hasWallBetween(curPos, escEnd) then
                                local skyClear = not Workspace:Raycast(escEnd + Vector3.new(0, 4, 0), Vector3.new(0, 46, 0), rp)
                                if skyClear then
                                    openSkyCand = { pos = escEnd, dist = escDist }
                                    break
                                elseif not openSkyCand then
                                    openSkyCand = { pos = escEnd, dist = escDist }
                                end
                            end
                        end
                        if openSkyCand and not Workspace:Raycast(openSkyCand.pos + Vector3.new(0, 4, 0), Vector3.new(0, 46, 0), rp) then
                            break
                        end
                    end
                    if openSkyCand then
                        local escDur = segDur(openSkyCand.dist, 0.14)
                        local okEsc, reasonEsc = tweenVehicleSync(veh, CFrame.new(openSkyCand.pos) * rot, escDur, velCap, rp)
                        if not okEsc then
                            if reasonEsc == "blocked" and veh.Parent and veh.PrimaryPart then
                                curPos = veh.PrimaryPart.Position
                                cornerLockCount = cornerLockCount + 1
                                RunService.Heartbeat:Wait()
                                continue
                            end
                            return abortFly()
                        end
                        curPos = openSkyCand.pos
                        airElapsed = airElapsed + escDur
                        holdHighSteps = 3
                        cornerLockCount = 0
                        backedOut = true
                    end
                    if backedOut then continue end
                    cornerLockCount = cornerLockCount + 1
                    RunService.Heartbeat:Wait()
                    targetY = curPos.Y
                end
            elseif holdHighSteps > 0 then
                holdHighSteps = holdHighSteps - 1
                targetY = curPos.Y
            else
                local safeGroundNext = getSafeGroundY(nextX, nextZ, curPos.Y)
                local safeGroundMid = getSafeGroundY((curPos.X + nextX) * 0.5, (curPos.Z + nextZ) * 0.5, curPos.Y)
                local safeFloorY = safeGroundNext or targetPos.Y
                if safeGroundMid and safeGroundMid > safeFloorY then
                    safeFloorY = safeGroundMid
                end
                local desiredY = math.max(targetPos.Y + 40, safeFloorY + 55)
                if desiredY < curPos.Y then
                    if flatDist > 22 then
                        targetY = math.max(desiredY, curPos.Y - 12)
                    else
                        targetY = math.max(desiredY, curPos.Y - 18)
                    end
                else
                    targetY = math.min(maxCruiseY, desiredY)
                end
            end

            if cornerLockCount >= 6 then
                return abortFly()
            end

            local nextPos = Vector3.new(nextX, targetY, nextZ)
            if hasWallBetween(curPos, nextPos) then
                local flatOnly = Vector3.new(nextX, curPos.Y, nextZ)
                if not hasWallBetween(curPos, flatOnly) then
                    nextPos = flatOnly
                else
                    local climbPos = Vector3.new(curPos.X, math.min(maxCruiseY, curPos.Y + 36), curPos.Z)
                    if not hasWallBetween(curPos, climbPos) then
                        local climbDur = segDur(math.abs(climbPos.Y - curPos.Y), 0.15)
                        local okC2, reasonC2 = tweenVehicleSync(veh, CFrame.new(climbPos) * rot, climbDur, velCap, rp)
                        if not okC2 then
                            if reasonC2 == "blocked" and veh.Parent and veh.PrimaryPart then
                                curPos = veh.PrimaryPart.Position
                                cornerLockCount = cornerLockCount + 1
                                RunService.Heartbeat:Wait()
                                continue
                            end
                            return abortFly()
                        end
                        curPos = climbPos
                        airElapsed = airElapsed + climbDur
                        holdHighSteps = 4
                    else
                        cornerLockCount = cornerLockCount + 1
                        RunService.Heartbeat:Wait()
                    end
                    continue
                end
            end

            local legDist = (nextPos - curPos).Magnitude
            local legDur = segDur(legDist, 0.12)
            local okLeg, reasonLeg = tweenVehicleSync(veh, CFrame.new(nextPos) * rot, legDur, velCap, rp)
            if not okLeg then
                if reasonLeg == "blocked" and veh.Parent and veh.PrimaryPart then
                    curPos = veh.PrimaryPart.Position
                    local climbEsc = Vector3.new(curPos.X, math.min(maxCruiseY, curPos.Y + 32), curPos.Z)
                    if not hasWallBetween(curPos, climbEsc) then
                        if tweenVehicleSync(veh, CFrame.new(climbEsc) * rot, segDur(32, 0.15), velCap, rp) then
                            curPos = climbEsc
                            holdHighSteps = 4
                        end
                    end
                    cornerLockCount = cornerLockCount + 1
                    continue
                end
                return abortFly()
            end
            curPos = nextPos
            airElapsed = airElapsed + legDur

            if flatDist > 55 and airElapsed >= 2.15 then
                if groundTap(veh, curPos, rot, rp, velCap) then
                    local hNow = getHumanoid()
                    local dNow = veh:FindFirstChild("DriveSeat")
                    if not hNow or (dNow and hNow.SeatPart ~= dNow) then
                        return abortFly()
                    end
                    airElapsed = 0.15
                else
                    airElapsed = 1.6
                end
            end
        end

        local endFlatDist = Vector2.new(targetPos.X - curPos.X, targetPos.Z - curPos.Z).Magnitude
        if endFlatDist > 22 then
            return abortFly()
        end

        local hoverPos = Vector3.new(targetPos.X, math.max(targetPos.Y + 14, curPos.Y), targetPos.Z)
        if not hasWallBetween(curPos, hoverPos) and (hoverPos - curPos).Magnitude > 2 then
            if not tweenVehicleSync(veh, CFrame.new(hoverPos) * rot, segDur((hoverPos - curPos).Magnitude, 0.15), velCap, rp) then
                return abortFly()
            end
            curPos = hoverPos
        else
            hoverPos = Vector3.new(targetPos.X, math.max(targetPos.Y + 18, curPos.Y), targetPos.Z)
        end
        if hasWallBetween(curPos, targetPos) then
            return abortFly()
        end
        if not tweenVehicleSync(veh, CFrame.new(targetPos) * rot, segDur(math.abs(hoverPos.Y - targetPos.Y), 0.16), velCap, rp) then
            return abortFly()
        end
    end

    killVehVelocity(veh)
    pivotVehicle(veh, CFrame.new(targetPos) * rot)
    pcall(setVehParkingBrake, veh, true)
    local holdSec = (settleSec == nil) and 1.0 or settleSec
    if holdSec > 0 then
        local tEnd = os.clock() + holdSec
        while State.Running and os.clock() < tEnd do
            if isPoliceThreatActive and isPoliceThreatActive(targetPos) then
                break
            end
            killVehVelocity(veh)
            task.wait(0.05)
        end
    end
    restoreAntiCrash()
    return true
end

local function makeNavRaycastParams(char)
    local rp = RaycastParams.new()
    rp.FilterType = Enum.RaycastFilterType.Exclude
    local ignore = {}
    if char then table.insert(ignore, char) end
    local vf = Workspace:FindFirstChild("Vehicles")
    if vf then table.insert(ignore, vf) end
    rp.FilterDescendantsInstances = ignore
    rp.IgnoreWater = true
    rp.RespectCanCollide = true
    return rp
end

hasClearCorridor = function(fromPos, toPos, rp, margin)
    local delta = toPos - fromPos
    local dist = delta.Magnitude
    if dist < 1.2 then return true end
    local w = math.max(2.6, (margin or 1.4) * 2.1)
    local blocked = sweepBoxHit(fromPos, toPos, w, 4.4, rp, 0.2)
    return not blocked
end

local function snapPosAboveGround(pos, rp)
    local hit = Workspace:Raycast(pos + Vector3.new(0, 3, 0), Vector3.new(0, -14, 0), rp)
    if hit then
        return Vector3.new(pos.X, hit.Position.Y + 3.0, pos.Z)
    end
    return pos
end

local function snapToNavFloor(pos, rp)
    local hit = Workspace:Raycast(pos + Vector3.new(0, 4, 0), Vector3.new(0, -18, 0), rp)
    if hit then
        return Vector3.new(pos.X, hit.Position.Y + 0.5, pos.Z)
    end
    return pos
end

findBestApproachPos = function(char, veh, drive, hrpPos, rp)
    local dCF = drive.CFrame
    local candidates = {
        { pt = drive.Position - dCF.RightVector * 2.3 + Vector3.new(0, 1.8, 0), bonus = -6 },
        { pt = drive.Position - dCF.RightVector * 2.9 + Vector3.new(0, 1.8, 0), bonus = -5 },
        { pt = drive.Position - dCF.RightVector * 3.5 + Vector3.new(0, 1.8, 0), bonus = -3 },
        { pt = drive.Position + dCF.RightVector * 2.6 + Vector3.new(0, 1.8, 0), bonus = 0 },
        { pt = drive.Position + dCF.RightVector * 3.4 + Vector3.new(0, 1.8, 0), bonus = 0 },
        { pt = drive.Position - dCF.LookVector * 3.4 + Vector3.new(0, 1.8, 0), bonus = 2 },
        { pt = drive.Position + Vector3.new(0, 2.4, 0), bonus = 4 },
    }
    local bestPos = nil
    local bestScore = math.huge
    local seatEye = drive.Position + Vector3.new(0, 1.8, 0)
    for _, item in ipairs(candidates) do
        local cand = item.pt
        if not Workspace:Raycast(seatEye, cand - seatEye, rp) then
            local gHit = Workspace:Raycast(cand + Vector3.new(0, 3, 0), Vector3.new(0, -14, 0), rp)
            if gHit then
                local grounded = Vector3.new(cand.X, gHit.Position.Y + 3.0, cand.Z)
                local dSeat = (grounded - drive.Position).Magnitude
                if dSeat <= 5.2 then
                    local dMe = (grounded - hrpPos).Magnitude
                    local sc = dSeat * 2.0 + dMe * 0.25 + item.bonus
                    if sc < bestScore then
                        bestScore = sc
                        bestPos = grounded
                    end
                end
            end
        end
    end
    return bestPos or (drive.Position - dCF.RightVector * 2.4 + Vector3.new(0, 2.4, 0))
end

local manualAntiFall = true
local autoAntiFallCount = 0
local autoAntiFallUntil = 0
local antiFallConn = nil
local antiFallRp = RaycastParams.new()
antiFallRp.FilterType = Enum.RaycastFilterType.Exclude
antiFallRp.IgnoreWater = true
antiFallRp.RespectCanCollide = true
local antiFallChar = nil

local function refreshAntiFallConn()
    local shouldRun = State.Running and (manualAntiFall or (autoAntiFallCount > 0) or (os.clock() < autoAntiFallUntil))
    if shouldRun and not antiFallConn then
        antiFallConn = RunService.Heartbeat:Connect(function()
            local now = os.clock()
            if not State.Running or (not manualAntiFall and autoAntiFallCount <= 0 and now >= autoAntiFallUntil) then
                if antiFallConn then
                    antiFallConn:Disconnect()
                    antiFallConn = nil
                end
                return
            end
            local char = getCharacter()
            if not char then return end
            local hum_ = char:FindFirstChildOfClass("Humanoid")
            if hum_ and hum_.SeatPart then return end
            local root = char:FindFirstChild("HumanoidRootPart")
            if not root then return end
            if root.AssemblyLinearVelocity.Y < -14 then
                if antiFallChar ~= char then
                    antiFallChar = char
                    antiFallRp.FilterDescendantsInstances = { char }
                end
                local ray = Workspace:Raycast(root.Position, Vector3.new(0, -28, 0), antiFallRp)
                if ray then
                    local vel = root.AssemblyLinearVelocity
                    root.AssemblyLinearVelocity = Vector3.new(vel.X * 0.35, 0, vel.Z * 0.35)
                    root.Velocity = Vector3.zero
                end
            end
        end)
    elseif not shouldRun and antiFallConn then
        antiFallConn:Disconnect()
        antiFallConn = nil
    end
end

local function setAntiFall(enabled)
    if enabled then
        autoAntiFallCount = autoAntiFallCount + 1
    else
        autoAntiFallCount = math.max(0, autoAntiFallCount - 1)
    end
    refreshAntiFallConn()
end

local function pulseAntiFall(durationSec)
    local d = durationSec or 4.0
    local untilT = os.clock() + d
    if untilT > autoAntiFallUntil then
        autoAntiFallUntil = untilT
    end
    refreshAntiFallConn()
    task.delay(d + 0.05, refreshAntiFallConn)
end

local function isPolicePlayer(p)
    if not p or p == LocalPlayer then return false end
    if p.Team then
        local tn = string.lower(p.Team.Name)
        if string.find(tn, "police", 1, true)
            or string.find(tn, "polizei", 1, true)
            or string.find(tn, "swat", 1, true)
            or string.find(tn, "sek", 1, true)
            or string.find(tn, "cop", 1, true)
            or string.find(tn, "sheriff", 1, true)
            or string.find(tn, "federal", 1, true)
            or string.find(tn, "traffic", 1, true) then
            return true
        end
    end
    local pJob = p:GetAttribute("Team") or p:GetAttribute("Job")
    if type(pJob) == "string" then
        local jl = string.lower(pJob)
        if string.find(jl, "police", 1, true) or string.find(jl, "polizei", 1, true) or string.find(jl, "cop", 1, true) or string.find(jl, "swat", 1, true) then
            return true
        end
    end
    if p:GetAttribute("IsPolice") == true then return true end
    local ch = p.Character
    if ch then
        if ch:GetAttribute("IsPolice") == true then return true end
        local cJob = ch:GetAttribute("Team") or ch:GetAttribute("Job")
        if type(cJob) == "string" then
            local cl = string.lower(cJob)
            if string.find(cl, "police", 1, true) or string.find(cl, "polizei", 1, true) or string.find(cl, "cop", 1, true) or string.find(cl, "swat", 1, true) then
                return true
            end
        end
        for _, item in ipairs(ch:GetChildren()) do
            if item:IsA("Tool") then
                local ln = string.lower(item.Name)
                if string.find(ln, "handcuff", 1, true)
                    or string.find(ln, "taser", 1, true)
                    or string.find(ln, "baton", 1, true)
                    or string.find(ln, "radar", 1, true) then
                    return true
                end
            end
        end
    end
    local bp = p:FindFirstChild("Backpack")
    if bp then
        for _, item in ipairs(bp:GetChildren()) do
            if item:IsA("Tool") then
                local ln = string.lower(item.Name)
                if string.find(ln, "handcuff", 1, true)
                    or string.find(ln, "taser", 1, true)
                    or string.find(ln, "baton", 1, true)
                    or string.find(ln, "radar", 1, true) then
                    return true
                end
            end
        end
    end
    local vf = Workspace:FindFirstChild("Vehicles")
    local pv = vf and vf:FindFirstChild(p.Name)
    if pv then
        if pv:GetAttribute("IsPolice") == true or pv:GetAttribute("Emergency") == true then
            return true
        end
        local vn = string.lower(pv.Name)
        if string.find(vn, "police", 1, true) or string.find(vn, "polizei", 1, true) or string.find(vn, "patrol", 1, true) then
            return true
        end
    end
    return false
end

local function isPoliceNearPos(pos, range)
    if not State.SkipPoliceNear or not pos then return false end
    local r = range or State.PoliceRange
    for _, p in ipairs(Players:GetPlayers()) do
        if isPolicePlayer(p) then
            local ch = p.Character
            local pHum = ch and ch:FindFirstChildOfClass("Humanoid")
            local pHrp = ch and (ch:FindFirstChild("HumanoidRootPart") or ch.PrimaryPart)
            if pHrp and (not pHum or pHum.Health > 0) then
                local effectiveRange = (pHum and pHum.SeatPart ~= nil) and (r + 25) or r
                if (pHrp.Position - pos).Magnitude <= effectiveRange then
                    return true, p
                end
            end
        end
    end
    return false, nil
end

isPoliceThreatActive = function(extraPos, range)
    if not State.SkipPoliceNear then return false end
    local myRoot = getRoot()
    if myRoot and isPoliceNearPos(myRoot.Position, range) then
        return true
    end
    if extraPos and isPoliceNearPos(extraPos, range) then
        return true
    end
    return false
end

local function waitUntilHealthRecovered()
    if not isHealthLow() then return true end
    local resumeHp = math.min(99, (State.MinHealth or 40) + 5)
    local humCheck = getHumanoid()
    if not (humCheck and humCheck.SeatPart) then
        setPhase(string.format("Low HP (<= %d) -> Returning to car...", State.MinHealth))
        ensureSeatedInCar(15)
    end
    while State.Running and State.Enabled and State.HealthDetector do
        local humNow = getHumanoid()
        if humNow and humNow.Health > resumeHp then
            setPhase(string.format("HP recovered (> %d) -> Resuming...", resumeHp))
            return true
        end
        if not (humNow and humNow.SeatPart) then
            ensureSeatedInCar(10)
        end
        State.Phase = string.format("Low HP (%.0f) -> Healing (> %d)...", humNow and humNow.Health or 0, resumeHp)
        task.wait(0.4)
    end
    return false
end

local function isNavAborted()
    if (not State.Running) or (not State.Enabled) then
        return true
    end
    if not State.EscapingToCar and (isHealthLow() or (isPoliceThreatActive(nil) and not (State.AllowPoliceAtDealer and not isPlayerWanted()))) then
        return true
    end
    return false
end

local activeBreadcrumbTrail = nil

alignMoveCharWaypoints = function(char, hrp_, hum, waypoints, speed, keepGrounded, rp, strictExact)
    if not (char and char.Parent and hrp_ and hrp_.Parent and hum and hum.Health > 0) then return false end
    if #waypoints == 0 then return true end
    rp = rp or makeNavRaycastParams(char)
    setAntiFall(true)

    local moveSpeed = math.clamp(tonumber(speed) or 22, 8, 90)
    local endGoal = waypoints[#waypoints]

    for _, old in ipairs(hrp_:GetChildren()) do
        if old.Name == "__AuraAtmFlyAtt" or old:IsA("AlignPosition") or old:IsA("AlignOrientation") then
            pcall(function() old:Destroy() end)
        end
    end

    hrp_.AssemblyLinearVelocity = Vector3.zero
    hrp_.AssemblyAngularVelocity = Vector3.zero

    local att = Instance.new("Attachment")
    att.Name = "__AuraAtmFlyAtt"
    att.Parent = hrp_

    local ap = Instance.new("AlignPosition")
    ap.Attachment0 = att
    ap.Mode = Enum.PositionAlignmentMode.OneAttachment
    ap.MaxForce = 1e6
    ap.Responsiveness = 95
    ap.Parent = hrp_

    local ao = Instance.new("AlignOrientation")
    ao.Attachment0 = att
    ao.Mode = Enum.OrientationAlignmentMode.OneAttachment
    ao.MaxTorque = 1e6
    ao.Responsiveness = 80
    ao.Parent = hrp_

    local function isFiniteVec(v)
        return v ~= nil and v.X == v.X and v.Y == v.Y and v.Z == v.Z
            and math.abs(v.X) < 1e6 and math.abs(v.Y) < 1e6 and math.abs(v.Z) < 1e6
    end

    local curPos = hrp_.Position
    if isFiniteVec(curPos) then
        ap.Position = curPos
    end
    local function pushTrailPt(pt, isGroundedNow)
        if not activeBreadcrumbTrail or not isFiniteVec(pt) then return end
        local n = #activeBreadcrumbTrail
        local prev = activeBreadcrumbTrail[n]
        if not prev or prev.grounded ~= isGroundedNow or (pt - prev.pos).Magnitude >= 4.5 then
            activeBreadcrumbTrail[n + 1] = { pos = pt, grounded = isGroundedNow }
        end
    end
    pushTrailPt(curPos, keepGrounded)
    local initFlat = Vector3.new(hrp_.CFrame.LookVector.X, 0, hrp_.CFrame.LookVector.Z)
    ao.CFrame = (initFlat.Magnitude > 0.05) and CFrame.lookAt(Vector3.zero, initFlat.Unit) or (hrp_.CFrame - hrp_.CFrame.Position)
    hum.PlatformStand = true

    local function isForwardBlocked(pos, dir, distCheck)
        local flatD = Vector3.new(dir.X, 0, dir.Z)
        if flatD.Magnitude < 0.05 then return false end
        flatD = flatD.Unit
        local blocked = sweepBoxHit(pos, pos + flatD * distCheck, 3.2, 4.4, rp, 0.2)
        return blocked
    end

    local function hasWideHeadroom(pos, heightCheck)
        for _, off in ipairs({
            Vector3.zero,
            Vector3.new(1.5, 0, 0),
            Vector3.new(-1.5, 0, 0),
            Vector3.new(0, 0, 1.5),
            Vector3.new(0, 0, -1.5),
        }) do
            if Workspace:Raycast(pos + off, Vector3.new(0, heightCheck, 0), rp) then
                return false
            end
        end
        return true
    end

    local function hasFloorUnderneath(pos, minTargetY)
        local highestY = nil
        for _, off in ipairs({
            Vector3.zero,
            Vector3.new(1.6, 0, 0),
            Vector3.new(-1.6, 0, 0),
            Vector3.new(0, 0, 1.6),
            Vector3.new(0, 0, -1.6),
        }) do
            local fHit = Workspace:Raycast(pos + off + Vector3.new(0, 1.0, 0), Vector3.new(0, -11.0, 0), rp)
            if fHit and fHit.Position.Y > (minTargetY + 0.5) then
                if not highestY or fHit.Position.Y > highestY then
                    highestY = fHit.Position.Y
                end
            end
        end
        return highestY ~= nil, highestY
    end

    local function findNearbyOpenEdge(pos, prefFlat, minTargetY)
        local bestPos = nil
        local bestScore = math.huge
        local hasPref = prefFlat and prefFlat.Magnitude > 0.2
        local prefUnit = hasPref and prefFlat.Unit or Vector3.new(1, 0, 0)
        for _, r in ipairs({ 6, 12, 20, 30 }) do
            for deg = 0, 330, 30 do
                local rad = math.rad(deg)
                local dir = Vector3.new(math.cos(rad), 0, math.sin(rad))
                local cand = pos + dir * r
                if not hasFloorUnderneath(cand, minTargetY) and hasClearCorridor(pos, cand, rp, 1.1) then
                    local alignPen = hasPref and ((1 - dir:Dot(prefUnit)) * 6) or 0
                    local sc = r + alignPen
                    if sc < bestScore then
                        bestScore = sc
                        bestPos = cand
                    end
                end
            end
            if bestPos then break end
        end
        return bestPos
    end

    local okAll = true
    local climbIgnoreGroundUntil = 0
    local lastRealPos = hrp_.Position
    local lastRealT = os.clock()

    for wpIdx, rawGoal in ipairs(waypoints) do
        if isNavAborted() then okAll = false; break end
        local isLastWp = (wpIdx == #waypoints)
        local tol = strictExact and (isLastWp and 1.8 or 1.6) or (isLastWp and 2.5 or 3.4)
        local t0 = os.clock()
        local wpDist = (rawGoal - curPos).Magnitude
        local maxT = math.max(2.5, (wpDist / math.max(moveSpeed, 14)) * 2.5 + 1.5)

        local function isAtCurrentWp(pNow)
            if keepGrounded then
                local flatD = Vector3.new(rawGoal.X - pNow.X, 0, rawGoal.Z - pNow.Z).Magnitude
                return flatD <= tol and math.abs(rawGoal.Y - pNow.Y) <= 4.8
            end
            return (rawGoal - pNow).Magnitude <= tol
        end

        local stallHits = 0
        while not isAtCurrentWp(curPos) and (os.clock() - t0) < maxT do
            if isNavAborted() or not (char.Parent and hrp_.Parent and hum.Parent and hum.Health > 0) or hum.SeatPart ~= nil then
                okAll = false
                break
            end
            local dt = math.clamp(RunService.Heartbeat:Wait(), 1 / 240, 0.08)
            local nowLoop = os.clock()
            hum.PlatformStand = true

            if (hrp_.Position - lastRealPos).Magnitude > 0.9 then
                lastRealPos = hrp_.Position
                lastRealT = nowLoop
                stallHits = 0
            elseif (nowLoop - lastRealT) > 0.65 then
                lastRealT = nowLoop
                stallHits = stallHits + 1
                if stallHits >= 4 then
                    okAll = false
                    break
                end
                local hasOpenSkyStuck = hasWideHeadroom(hrp_.Position + Vector3.new(0, 1.0, 0), 7.5)
                if hasOpenSkyStuck then
                    local pushVec = Vector3.new(rawGoal.X - hrp_.Position.X, 0, rawGoal.Z - hrp_.Position.Z)
                    local nudge = (pushVec.Magnitude > 0.2) and pushVec.Unit * 2.0 or Vector3.zero
                    local liftCand = hrp_.Position + Vector3.new(0, 3.6, 0) + nudge
                    if not Workspace:Raycast(hrp_.Position + Vector3.new(0, 1.0, 0), liftCand - (hrp_.Position + Vector3.new(0, 1.0, 0)), rp) then
                        climbIgnoreGroundUntil = nowLoop + 0.55
                        curPos = liftCand
                        ap.Position = curPos
                    else
                        climbIgnoreGroundUntil = nowLoop + 0.55
                        curPos = hrp_.Position + Vector3.new(0, 3.4, 0)
                        ap.Position = curPos
                    end
                else
                    local bestNudge = nil
                    local bestNudgeDist = math.huge
                    for _, probeD in ipairs({
                        Vector3.new(1, 0, 0),
                        Vector3.new(-1, 0, 0),
                        Vector3.new(0, 0, 1),
                        Vector3.new(0, 0, -1),
                    }) do
                        if not Workspace:Raycast(hrp_.Position, probeD * 3.8, rp) then
                            local cand = hrp_.Position + probeD * 2.6
                            local d = (cand - rawGoal).Magnitude
                            if d < bestNudgeDist then
                                bestNudgeDist = d
                                bestNudge = cand
                            end
                        end
                    end
                    if bestNudge then
                        curPos = bestNudge
                        ap.Position = curPos
                    elseif not strictExact then
                        local escDir = Vector3.new(curPos.X - rawGoal.X, 0, curPos.Z - rawGoal.Z)
                        if escDir.Magnitude > 0.2 then
                            escDir = escDir.Unit
                            local backSpot = hrp_.Position + escDir * 3.0
                            if not Workspace:Raycast(hrp_.Position, escDir * 3.6, rp) then
                                curPos = backSpot
                                ap.Position = curPos
                            end
                        end
                    end
                end
            end

            if (hrp_.Position - curPos).Magnitude > 10 then
                curPos = hrp_.Position
                ap.Position = curPos
            end

            local toGoal = rawGoal - curPos
            local distLeft = toGoal.Magnitude
            if isAtCurrentWp(curPos) then
                curPos = keepGrounded and Vector3.new(rawGoal.X, curPos.Y, rawGoal.Z) or rawGoal
                ap.Position = curPos
                break
            end

            local moveDir = toGoal.Unit
            local flat = Vector3.new(toGoal.X, 0, toGoal.Z)

            if keepGrounded and flat.Magnitude > 1.2 then
                local baseDir = flat.Unit
                local probeDist = math.min(5.0, flat.Magnitude + 1.0)
                local isStairClimb = (rawGoal.Y - curPos.Y) > 2.6 or ((rawGoal.Y - curPos.Y) > 0.8 and flat.Magnitude <= 26)
                local stairSlopeClear = isStairClimb
                    and not sweepBoxHit(curPos + Vector3.new(0, 1.8, 0), curPos + baseDir * math.min(4.2, probeDist) + Vector3.new(0, 3.8, 0), 2.2, 3.0, rp, 0)
                if stairSlopeClear or (strictExact and isStairClimb) then
                    moveDir = (baseDir * 0.82 + Vector3.new(0, 0.57, 0)).Unit
                elseif isForwardBlocked(curPos, baseDir, probeDist) then
                    local narrowSteer = nil
                    if not strictExact then
                        for _, deg in ipairs({ 32, -32, 58, -58, 82, -82 }) do
                            local rad = math.rad(deg)
                            local testDir = Vector3.new(
                                baseDir.X * math.cos(rad) - baseDir.Z * math.sin(rad),
                                0,
                                baseDir.X * math.sin(rad) + baseDir.Z * math.cos(rad)
                            )
                            if not isForwardBlocked(curPos, testDir, 4.2)
                                and not isForwardBlocked(curPos + testDir * 2.8, baseDir, 4.2) then
                                narrowSteer = testDir
                                break
                            end
                        end
                    end

                    if narrowSteer then
                        moveDir = narrowSteer
                    else
                        local hopLift = nil
                        local ceilAtGoal = Workspace:Raycast(rawGoal + Vector3.new(0, 2, 0), Vector3.new(0, 110, 0), rp)
                        local maxClimbLimit = ceilAtGoal and (rawGoal.Y + 10) or (math.max(curPos.Y, rawGoal.Y) + 75)
                        if curPos.Y < maxClimbLimit then
                            for _, liftH in ipairs({ 3.0, 4.2, 5.5, 9.0, 14.0, 22.0, 34.0, 48.0, 64.0 }) do
                                if (ceilAtGoal or strictExact) and liftH > 5.5 then break end
                                local testPos = curPos + Vector3.new(0, liftH, 0)
                                if not Workspace:Raycast(curPos, Vector3.new(0, liftH + 2.2, 0), rp)
                                    and not isForwardBlocked(testPos, baseDir, math.min(7.5, probeDist + 2.5)) then
                                    hopLift = liftH
                                    break
                                end
                            end
                        end

                        if hopLift then
                            climbIgnoreGroundUntil = nowLoop + 0.45
                            moveDir = isForwardBlocked(curPos, baseDir, 4.0) and Vector3.new(0, 1, 0) or (baseDir * 0.75 + Vector3.new(0, 0.65, 0)).Unit
                        elseif not strictExact then
                            local steered = nil
                            for _, deg in ipairs({ 95, -95, 128, -128, 160, -160 }) do
                                local rad = math.rad(deg)
                                local testDir = Vector3.new(
                                    baseDir.X * math.cos(rad) - baseDir.Z * math.sin(rad),
                                    0,
                                    baseDir.X * math.sin(rad) + baseDir.Z * math.cos(rad)
                                )
                                if not isForwardBlocked(curPos, testDir, 4.2) then
                                    steered = testDir
                                    break
                                end
                            end
                            if steered then
                                moveDir = steered
                            elseif isForwardBlocked(curPos, baseDir, 2.4) then
                                local _, wallFront = sweepBoxHit(curPos, curPos + baseDir * 4.0, 2.8, 4.0, rp, 0.2)
                                if wallFront then
                                    local nF = Vector3.new(wallFront.Normal.X, 0, wallFront.Normal.Z)
                                    if nF.Magnitude > 0.1 then
                                        local tA = Vector3.new(-nF.Z, 0, nF.X).Unit
                                        moveDir = not isForwardBlocked(curPos, tA, 3.0) and tA or -tA
                                    end
                                end
                            end
                        end
                    end
                end
            elseif not keepGrounded and rawGoal.Y < curPos.Y - 4 then
                local floorStillBelow, floorYHit = hasFloorUnderneath(curPos, rawGoal.Y + 4)
                if floorStillBelow then
                    local horizDir = (flat.Magnitude > 2.0) and flat.Unit or nil
                    if not horizDir then
                        local edgeTarget = findNearbyOpenEdge(curPos, flat, rawGoal.Y + 4)
                        if edgeTarget then
                            local eVec = Vector3.new(edgeTarget.X - curPos.X, 0, edgeTarget.Z - curPos.Z)
                            if eVec.Magnitude > 0.3 then
                                horizDir = eVec.Unit
                            end
                        end
                    end
                    if horizDir then
                        if isForwardBlocked(curPos, horizDir, 4.8) then
                            local steered = nil
                            for _, deg in ipairs({ 45, -45, 85, -85, 120, -120 }) do
                                local rad = math.rad(deg)
                                local testDir = Vector3.new(
                                    horizDir.X * math.cos(rad) - horizDir.Z * math.sin(rad),
                                    0,
                                    horizDir.X * math.sin(rad) + horizDir.Z * math.cos(rad)
                                )
                                if not isForwardBlocked(curPos, testDir, 5.0) then
                                    steered = testDir
                                    break
                                end
                            end
                            if steered then
                                horizDir = steered
                            elseif hasWideHeadroom(curPos, 6.5) then
                                horizDir = (horizDir * 0.45 + Vector3.new(0, 0.89, 0)).Unit
                            end
                        end
                        moveDir = horizDir
                    elseif floorYHit and curPos.Y < floorYHit + 3.0 then
                        moveDir = Vector3.new(0, 1, 0)
                    end
                end
            end

            local stepDist = math.min(distLeft, moveSpeed * dt)
            local nextPos = curPos + moveDir * stepDist

            if not keepGrounded and rawGoal.Y < curPos.Y - 4 and nextPos.Y < curPos.Y - 0.02 then
                local nextHasFloor, nextFloorY = hasFloorUnderneath(nextPos, rawGoal.Y + 4)
                if nextHasFloor then
                    local safeY = math.max(curPos.Y, (nextFloorY or curPos.Y) + 2.8)
                    nextPos = Vector3.new(nextPos.X, safeY, nextPos.Z)
                end
            end

            if keepGrounded and nowLoop >= climbIgnoreGroundUntil then
                local ceilProbe = Workspace:Raycast(nextPos + Vector3.new(0, 1.0, 0), Vector3.new(0, 4.5, 0), rp)
                local probeUp = ceilProbe and math.max(0.4, math.min(2.2, ceilProbe.Distance - 0.5)) or 4.5
                local gHit = Workspace:Raycast(nextPos + Vector3.new(0, probeUp, 0), Vector3.new(0, -40, 0), rp)
                if gHit then
                    local targetY = gHit.Position.Y + 3.0
                    nextPos = Vector3.new(nextPos.X, curPos.Y + math.clamp(targetY - curPos.Y, -28 * dt, 24 * dt), nextPos.Z)
                end
            end

            local reachedDoorEarly = false
            local seg = nextPos - curPos
            if seg.Magnitude > 0.05 then
                local hitAny, wallHit = sweepBoxHit(curPos, nextPos, 2.8, 4.4, rp, 0.2)
                if hitAny and wallHit then
                    local hitInst = wallHit.Instance
                    local hitDoor = false
                    if strictExact and isLastWp and distLeft <= 4.5 and hitInst then
                        if hitInst.Transparency >= 0.08 or not hitInst.CanCollide then
                            hitDoor = true
                        else
                            local curP = hitInst
                            for _ = 1, 3 do
                                if not curP then break end
                                local nm = string.lower(curP.Name)
                                if string.find(nm, "door", 1, true) or string.find(nm, "glass", 1, true) or string.find(nm, "sliding", 1, true) then
                                    hitDoor = true
                                    break
                                end
                                curP = curP.Parent
                            end
                        end
                    end
                    if hitDoor then
                        reachedDoorEarly = true
                    elseif wallHit.Normal.Y >= 0.6 then
                        nextPos = Vector3.new(nextPos.X, math.max(nextPos.Y, wallHit.Position.Y + 3.0), nextPos.Z)
                    elseif (rawGoal.Y > curPos.Y + 0.6 or strictExact) and wallHit.Position.Y <= (curPos.Y + 0.15) then
                        local stepCand = Vector3.new(nextPos.X, math.max(nextPos.Y, wallHit.Position.Y + 3.0), nextPos.Z)
                        if not sweepBoxHit(curPos + Vector3.new(0, 1.4, 0), stepCand + Vector3.new(0, 1.4, 0), 2.4, 2.8, rp, 0) then
                            nextPos = stepCand
                        else
                            nextPos = curPos
                        end
                    elseif not keepGrounded and rawGoal.Y < curPos.Y - 4 then
                        local nFlat = Vector3.new(wallHit.Normal.X, 0, wallHit.Normal.Z)
                        local slideFlat = Vector3.new(seg.X, 0, seg.Z) - nFlat * Vector3.new(seg.X, 0, seg.Z):Dot(nFlat)
                        local pushOut = Vector3.zero
                        if nFlat.Magnitude > 0.1 then
                            local nU = nFlat.Unit
                            local distWall = (curPos - wallHit.Position):Dot(nU)
                            if distWall < 3.2 then
                                local candPush = nU * math.min(2.2, 3.2 - distWall)
                                if not sweepBoxHit(curPos, curPos + candPush, 2.4, 3.8, rp, 0.2) then
                                    pushOut = candPush
                                end
                            end
                        end
                        nextPos = curPos + slideFlat + pushOut
                    elseif hasWideHeadroom(curPos, 5.5) and curPos.Y < rawGoal.Y + 12 and not keepGrounded then
                        climbIgnoreGroundUntil = nowLoop + 0.4
                        local pushOut = Vector3.zero
                        local nFlat = Vector3.new(wallHit.Normal.X, 0, wallHit.Normal.Z)
                        if nFlat.Magnitude > 0.1 then
                            local nU = nFlat.Unit
                            local distWall = (curPos - wallHit.Position):Dot(nU)
                            if distWall < 3.2 then
                                local candPush = nU * math.min(2.2, 3.2 - distWall)
                                if not sweepBoxHit(curPos, curPos + candPush, 2.4, 3.8, rp, 0.2) then
                                    pushOut = candPush
                                end
                            end
                        end
                        nextPos = curPos + Vector3.new(0, math.min(3.5, moveSpeed * dt), 0) + pushOut
                    else
                        local slide = seg - wallHit.Normal * seg:Dot(wallHit.Normal)
                        if not sweepBoxHit(curPos, curPos + slide, 2.6, 4.2, rp, 0.2) then
                            nextPos = curPos + slide
                        elseif not strictExact then
                            local nFlat = Vector3.new(wallHit.Normal.X, 0, wallHit.Normal.Z)
                            if nFlat.Magnitude > 0.1 then
                                local tang = Vector3.new(-nFlat.Z, 0, nFlat.X).Unit
                                local candA = curPos + tang * stepDist
                                local candB = curPos - tang * stepDist
                                if not sweepBoxHit(curPos, candA, 2.6, 4.2, rp, 0.2) then
                                    nextPos = candA
                                elseif not sweepBoxHit(curPos, candB, 2.6, 4.2, rp, 0.2) then
                                    nextPos = candB
                                else
                                    nextPos = curPos
                                end
                            else
                                nextPos = curPos
                            end
                        else
                            local nFlat = Vector3.new(wallHit.Normal.X, 0, wallHit.Normal.Z)
                            local setFlat = curPos
                            if nFlat.Magnitude > 0.1 then
                                local tang = Vector3.new(-nFlat.Z, 0, nFlat.X).Unit
                                local candA = curPos + tang * stepDist
                                local candB = curPos - tang * stepDist
                                if (candA - rawGoal).Magnitude < (candB - rawGoal).Magnitude and not sweepBoxHit(curPos, candA, 2.6, 4.2, rp, 0.2) then
                                    setFlat = candA
                                elseif not sweepBoxHit(curPos, candB, 2.6, 4.2, rp, 0.2) then
                                    setFlat = candB
                                end
                            end
                            nextPos = setFlat
                        end
                    end
                end
            end

            if reachedDoorEarly then
                break
            end
            if isFiniteVec(nextPos) then
                curPos = nextPos
                ap.Position = curPos
                pushTrailPt(curPos, keepGrounded and nowLoop >= climbIgnoreGroundUntil)
            end

            local flatFace = Vector3.new(moveDir.X, 0, moveDir.Z)
            if flatFace.Magnitude > 0.1 and isFiniteVec(flatFace) then
                ao.CFrame = CFrame.lookAt(Vector3.zero, flatFace.Unit)
            end
        end
        if not okAll then break end
    end
    pushTrailPt(curPos, keepGrounded)

    pcall(function() ap:Destroy() end)
    pcall(function() ao:Destroy() end)
    pcall(function() att:Destroy() end)
    setAntiFall(false)
    pulseAntiFall(3.5)
    if hum and hum.Parent then
        hum.PlatformStand = false
        pcall(function() hum:ChangeState(Enum.HumanoidStateType.GettingUp) end)
    end
    if hrp_ and hrp_.Parent then
        hrp_.AssemblyLinearVelocity = Vector3.zero
        hrp_.AssemblyAngularVelocity = Vector3.zero
        local lv = hrp_.CFrame.LookVector
        local flatLv = Vector3.new(lv.X, 0, lv.Z)
        if flatLv.Magnitude > 0.05 then
            pcall(function()
                hrp_.CFrame = CFrame.lookAt(hrp_.Position, hrp_.Position + flatLv.Unit)
            end)
        end
    end
    return okAll and ((endGoal - hrp_.Position).Magnitude <= 8.5)
end

local function computePathWaypoints(startPos, goalPos, rp, quickMode)
    if isNavAborted() then return nil end
    local navStart = snapToNavFloor(startPos, rp)
    local navGoal = snapToNavFloor(goalPos, rp)
    local path = nil

    local function tryCompute(sPos, gPos)
        if isNavAborted() then return nil end
        local p = nil
        local done = false
        task.spawn(function()
            local okPath, res = pcall(function()
                local obj = PathfindingService:CreatePath({
                    AgentRadius = 1.2,
                    AgentHeight = 5.5,
                    AgentCanJump = true,
                    AgentCanClimb = false,
                    WaypointSpacing = 6,
                })
                obj:ComputeAsync(sPos, gPos)
                return obj
            end)
            if okPath and res and res.Status == Enum.PathStatus.Success then
                p = res
            end
            done = true
        end)
        local tEnd = os.clock() + 1.5
        while not done and os.clock() < tEnd do
            task.wait(0.02)
        end
        return p
    end

    path = tryCompute(navStart, navGoal)
    if not path then
        for _, gOff in ipairs({ Vector3.new(3.5, 0, 0), Vector3.new(-3.5, 0, 0), Vector3.new(0, 0, 3.5), Vector3.new(0, 0, -3.5) }) do
            if isNavAborted() then return nil end
            path = tryCompute(navStart, snapToNavFloor(goalPos + gOff, rp))
            if path then break end
        end
    end
    if not path and not quickMode then
        for _, off in ipairs({ Vector3.new(4.5, 0, 0), Vector3.new(-4.5, 0, 0), Vector3.new(0, 0, 4.5), Vector3.new(0, 0, -4.5) }) do
            if isNavAborted() then return nil end
            path = tryCompute(snapToNavFloor(startPos + off, rp), navGoal)
            if path then break end
        end
    end
    if not path then return nil end
    local raw = path:GetWaypoints()
    if #raw == 0 then return nil end

    local pts = { startPos }
    for _, wp in ipairs(raw) do
        local yLift = (wp.Action == Enum.PathWaypointAction.Jump) and 4.0 or 2.8
        local pPos = wp.Position + Vector3.new(0, yLift, 0)
        if (pPos - pts[#pts]).Magnitude >= 3.0 then
            table.insert(pts, pPos)
        end
    end
    if (goalPos - pts[#pts]).Magnitude >= 2.5 then
        table.insert(pts, goalPos)
    end

    local smoothed = {}
    local i = 1
    while i < #pts do
        local furthest = i + 1
        for j = #pts, i + 2, -1 do
            if math.abs(pts[j].Y - pts[i].Y) <= 5 and hasClearCorridor(pts[i], pts[j], rp, 1.65) then
                furthest = j
                break
            end
        end
        table.insert(smoothed, pts[furthest])
        i = furthest
    end
    return smoothed
end

walkToPos = function(targetPos, acceptDist, timeoutSec, opts)
    local char = getCharacter()
    local hum = getHumanoid()
    local hrp_ = getRoot()
    if not (char and hum and hrp_ and hum.Parent and hrp_.Parent and hum.Health > 0) then
        return false
    end

    local rp = makeNavRaycastParams(char)
    local goalPos = targetPos
    if type(opts) == "table" and opts.veh and opts.drive then
        goalPos = findBestApproachPos(char, opts.veh, opts.drive, hrp_.Position, rp)
    else
        goalPos = snapPosAboveGround(targetPos, rp)
    end

    local tol = math.max(2.5, acceptDist or 5.0)
    if (goalPos - hrp_.Position).Magnitude <= tol or (targetPos - hrp_.Position).Magnitude <= tol then
        return true
    end

    local moveSpeed = 22
    local totalDist = (goalPos - hrp_.Position).Magnitude

    if hasClearCorridor(hrp_.Position, goalPos, rp, 1.3) then
        pushLog(string.format("Nav: Direct (%.0fm)", totalDist))
        alignMoveCharWaypoints(char, hrp_, hum, { goalPos }, moveSpeed, true, rp)
        return (targetPos - hrp_.Position).Magnitude <= (tol + 4.0) or (goalPos - hrp_.Position).Magnitude <= (tol + 4.0)
    end

    if math.abs(goalPos.Y - hrp_.Position.Y) <= 10 and totalDist <= 120 then
        local preFlatWps = computePathWaypoints(hrp_.Position, goalPos, rp, false)
        if isNavAborted() then return false end
        if preFlatWps and #preFlatWps > 0 then
            pushLog("Nav: GroundPath (" .. tostring(#preFlatWps) .. " wps)")
            alignMoveCharWaypoints(char, hrp_, hum, preFlatWps, moveSpeed, true, rp)
            if (targetPos - hrp_.Position).Magnitude <= (tol + 4.5) or (goalPos - hrp_.Position).Magnitude <= (tol + 4.5) then
                return true
            end
        end
    end

    local hopFlatDist = Vector2.new(goalPos.X - hrp_.Position.X, goalPos.Z - hrp_.Position.Z).Magnitude
    local maxHopRange = (type(opts) == "table" and opts.veh) and 95 or 40
    local ceilGoalHop = Workspace:Raycast(goalPos + Vector3.new(0, 2, 0), Vector3.new(0, 110, 0), rp)
    if not ceilGoalHop and hopFlatDist <= maxHopRange and math.abs(goalPos.Y - hrp_.Position.Y) <= 18 then
        local hopBaseY = math.max(hrp_.Position.Y, goalPos.Y)
        for _, hopH in ipairs({ 7, 11, 16, 22, 30, 42, 56, 72 }) do
            local hopY = hopBaseY + hopH
            local upP = Vector3.new(hrp_.Position.X, hopY, hrp_.Position.Z)
            local acrossP = Vector3.new(goalPos.X, hopY, goalPos.Z)
            if hasClearCorridor(hrp_.Position, upP, rp, 0.8)
                and hasClearCorridor(upP, acrossP, rp, 0.9)
                and hasClearCorridor(acrossP, goalPos, rp, 0.8) then
                pushLog("Nav: WallHop")
                if alignMoveCharWaypoints(char, hrp_, hum, { upP, acrossP, goalPos }, moveSpeed, false, rp) then
                    return true
                end
                if isNavAborted() then return false end
                break
            end
        end
    end

    local function hasOpenDropColumn(topPt, groundMaxY)
        local dropSpan = math.max(22, topPt.Y - groundMaxY + 12)
        for _, off in ipairs({
            Vector3.zero,
            Vector3.new(1.9, 0, 0),
            Vector3.new(-1.9, 0, 0),
            Vector3.new(0, 0, 1.9),
            Vector3.new(0, 0, -1.9),
        }) do
            local rHit = Workspace:Raycast(topPt + off, Vector3.new(0, -dropSpan, 0), rp)
            if rHit and rHit.Position.Y > groundMaxY then
                return false, nil
            end
        end
        local cHit = Workspace:Raycast(topPt, Vector3.new(0, -(topPt.Y - groundMaxY + 75), 0), rp)
        if cHit and cHit.Position.Y <= groundMaxY then
            return true, cHit.Position.Y
        end
        return false, nil
    end

    local function findEdgeDropCandidates(curPosNow, allowIntermediate)
        local ceilNow = Workspace:Raycast(curPosNow + Vector3.new(0, 2, 0), Vector3.new(0, 90, 0), rp)
        local edgeLowY = curPosNow.Y + 2.0
        local edgeHighY = curPosNow.Y + 8.5
        if ceilNow then
            edgeLowY = math.min(edgeLowY, ceilNow.Position.Y - 2.6)
        end
        local maxGroundY = allowIntermediate and (curPosNow.Y - 6.0) or (goalPos.Y + 4.5)
        local directCands = {}
        local pathCands = {}

        local sliceT0 = os.clock()
        for _, centerRef in ipairs({ curPosNow, goalPos }) do
            for _, dOut in ipairs({ 10, 20, 34, 52 }) do
                for deg = 0, 330, 30 do
                    if (os.clock() - sliceT0) > 0.005 then
                        RunService.Heartbeat:Wait()
                        sliceT0 = os.clock()
                    end
                    local rad = math.rad(deg)
                    local cx = centerRef.X + math.cos(rad) * dOut
                    local cz = centerRef.Z + math.sin(rad) * dOut
                    local probeLow = Vector3.new(cx, edgeLowY, cz)
                    local okCol, gY = hasOpenDropColumn(probeLow, maxGroundY)
                    if okCol and gY then
                        local dropBot = Vector3.new(cx, gY + 3.0, cz)
                        local clearToGoal = hasClearCorridor(dropBot, goalPos, rp, 1.1)
                        local openGoalBonus = clearToGoal and -120 or 0
                        local distScore = (probeLow - curPosNow).Magnitude + (goalPos - dropBot).Magnitude + openGoalBonus

                        if hasClearCorridor(curPosNow, probeLow, rp, 1.2)
                            and hasClearCorridor(probeLow, dropBot, rp, 2.1) then
                            table.insert(directCands, {
                                edgeWps = { probeLow },
                                dropTop = probeLow,
                                dropBot = dropBot,
                                groundedEdge = false,
                                score = distScore,
                            })
                        elseif not ceilNow then
                            local upP = Vector3.new(curPosNow.X, edgeHighY, curPosNow.Z)
                            local dropTopH = Vector3.new(cx, edgeHighY, cz)
                            if hasClearCorridor(curPosNow, upP, rp, 0.8)
                                and hasClearCorridor(upP, dropTopH, rp, 1.3)
                                and hasOpenDropColumn(dropTopH, maxGroundY)
                                and hasClearCorridor(dropTopH, dropBot, rp, 2.2) then
                                table.insert(directCands, {
                                    edgeWps = { upP, dropTopH },
                                    dropTop = dropTopH,
                                    dropBot = dropBot,
                                    groundedEdge = false,
                                    score = distScore + 12,
                                })
                            end
                        end

                        if #directCands == 0 then
                            local walkDest = snapPosAboveGround(Vector3.new(cx, curPosNow.Y + 2.5, cz), rp)
                            if walkDest.Y >= curPosNow.Y - 4.0 and hasClearCorridor(probeLow, dropBot, rp, 2.0) then
                                table.insert(pathCands, {
                                    walkDest = walkDest,
                                    dropTop = probeLow,
                                    dropBot = dropBot,
                                    score = distScore,
                                })
                            end
                        end
                    end
                end
            end
        end

        if #directCands > 0 then
            table.sort(directCands, function(a, b) return a.score < b.score end)
            return directCands[1]
        end

        if #pathCands > 0 then
            table.sort(pathCands, function(a, b) return a.score < b.score end)
            for idx = 1, math.min(#pathCands, 4) do
                if isNavAborted() then return nil end
                local pc = pathCands[idx]
                local wps = computePathWaypoints(curPosNow, pc.walkDest, rp, true)
                if wps and #wps > 0 then
                    table.insert(wps, pc.dropTop)
                    return {
                        edgeWps = wps,
                        dropTop = pc.dropTop,
                        dropBot = pc.dropBot,
                        groundedEdge = true,
                        score = pc.score,
                    }
                end
            end
        end
        return nil
    end

    local ceilStartEarly = Workspace:Raycast(hrp_.Position + Vector3.new(0, 2, 0), Vector3.new(0, 110, 0), rp)
    local ceilGoalEarly = Workspace:Raycast(goalPos + Vector3.new(0, 2, 0), Vector3.new(0, 110, 0), rp)
    local dY = goalPos.Y - hrp_.Position.Y

    for dropPass = 1, 4 do
        if dY >= -10.0 or isNavAborted() then break end
        hrp_ = getRoot()
        if not hrp_ then return false end

        local chosenPlan = nil
        if dY < -10 and not ceilStartEarly and not ceilGoalEarly then
            local overGoal = Vector3.new(goalPos.X, hrp_.Position.Y + 8.5, goalPos.Z)
            local okCol = hasOpenDropColumn(overGoal, goalPos.Y + 4.5)
            local upP = Vector3.new(hrp_.Position.X, hrp_.Position.Y + 8.5, hrp_.Position.Z)
            if okCol
                and hasClearCorridor(hrp_.Position, upP, rp, 0.8)
                and hasClearCorridor(upP, overGoal, rp, 1.5)
                and hasClearCorridor(overGoal, goalPos, rp, 2.8) then
                chosenPlan = {
                    edgeWps = { upP, overGoal },
                    dropTop = overGoal,
                    dropBot = goalPos,
                    groundedEdge = false,
                }
            end
        end

        if not chosenPlan then
            chosenPlan = findEdgeDropCandidates(hrp_.Position, false)
        end
        if not chosenPlan then
            chosenPlan = findEdgeDropCandidates(hrp_.Position, true)
        end

        if not chosenPlan then
            break
        end

        pushLog(string.format("Nav: EdgeEscape #%d", dropPass))
        alignMoveCharWaypoints(char, hrp_, hum, chosenPlan.edgeWps, moveSpeed, chosenPlan.groundedEdge, rp)
        if isNavAborted() then return false end

        hrp_ = getRoot()
        if not hrp_ then return false end
        if hasClearCorridor(hrp_.Position, chosenPlan.dropBot, rp, 1.8) then
            pushLog("Nav: ClearDropDown")
            alignMoveCharWaypoints(char, hrp_, hum, { chosenPlan.dropTop, chosenPlan.dropBot }, moveSpeed, false, rp)
        else
            local retryPlan = findEdgeDropCandidates(hrp_.Position, false) or findEdgeDropCandidates(hrp_.Position, true)
            if retryPlan then
                alignMoveCharWaypoints(char, hrp_, hum, retryPlan.edgeWps, moveSpeed, retryPlan.groundedEdge, rp)
                if not isNavAborted() then
                    alignMoveCharWaypoints(char, hrp_, hum, { retryPlan.dropTop, retryPlan.dropBot }, moveSpeed, false, rp)
                end
            end
        end
        if isNavAborted() then return false end

        hrp_ = getRoot()
        if not hrp_ then return false end
        dY = goalPos.Y - hrp_.Position.Y
        ceilStartEarly = Workspace:Raycast(hrp_.Position + Vector3.new(0, 2, 0), Vector3.new(0, 110, 0), rp)
        if dY >= -5.5 and hasClearCorridor(hrp_.Position, goalPos, rp, 1.2) then
            alignMoveCharWaypoints(char, hrp_, hum, { goalPos }, moveSpeed, true, rp)
            return (targetPos - hrp_.Position).Magnitude <= (tol + 4.5) or (goalPos - hrp_.Position).Magnitude <= (tol + 4.5)
        end
    end

    local isIndoorOrUnderground = (ceilStartEarly ~= nil) or (ceilGoalEarly ~= nil) or (goalPos.Y < -2) or (hrp_.Position.Y < -2)

    if isIndoorOrUnderground then
        local indoorWps = computePathWaypoints(hrp_.Position, goalPos, rp, false)
        if isNavAborted() then return false end
        if indoorWps and #indoorWps > 0 then
            pushLog("Nav: IndoorPath (" .. tostring(#indoorWps) .. " wps)")
            alignMoveCharWaypoints(char, hrp_, hum, indoorWps, moveSpeed, true, rp)
            if (targetPos - hrp_.Position).Magnitude <= (tol + 4.5) or (goalPos - hrp_.Position).Magnitude <= (tol + 4.5) then
                return true
            end
        end
        if ceilStartEarly and not ceilGoalEarly then
            local exitGoal = snapPosAboveGround(Vector3.new(hrp_.Position.X, math.max(hrp_.Position.Y, goalPos.Y) + 4, hrp_.Position.Z), rp)
            for _, dOut in ipairs({ 18, 34, 52 }) do
                local foundExit = false
                for deg = 0, 315, 45 do
                    local rad = math.rad(deg)
                    local probe = Vector3.new(hrp_.Position.X + math.cos(rad) * dOut, goalPos.Y + 8, hrp_.Position.Z + math.sin(rad) * dOut)
                    local gHit = Workspace:Raycast(probe, Vector3.new(0, -30, 0), rp)
                    if gHit and not Workspace:Raycast(gHit.Position + Vector3.new(0, 3, 0), Vector3.new(0, 100, 0), rp) then
                        exitGoal = Vector3.new(probe.X, gHit.Position.Y + 3.0, probe.Z)
                        local exitWps = computePathWaypoints(hrp_.Position, exitGoal, rp, true)
                        if exitWps and #exitWps > 0 then
                            pushLog("Nav: ExitTunnel (" .. tostring(#exitWps) .. " wps)")
                            alignMoveCharWaypoints(char, hrp_, hum, exitWps, moveSpeed, true, rp)
                            foundExit = true
                            break
                        end
                    end
                end
                if foundExit then break end
            end
        end
    end

    if dY > 10 then
        local horizToRoof = Vector2.new(goalPos.X - hrp_.Position.X, goalPos.Z - hrp_.Position.Z).Magnitude
        if horizToRoof > 38 then
            local skyCands = {}
            for _, rProbe in ipairs({ 18, 30 }) do
                for deg = 0, 315, 45 do
                    local rad = math.rad(deg)
                    local candG = snapPosAboveGround(Vector3.new(goalPos.X + math.cos(rad) * rProbe, hrp_.Position.Y + 4, goalPos.Z + math.sin(rad) * rProbe), rp)
                    if not Workspace:Raycast(candG + Vector3.new(0, 2, 0), Vector3.new(0, 110, 0), rp) then
                        table.insert(skyCands, { pos = candG, dist = (candG - hrp_.Position).Magnitude })
                    end
                end
            end
            table.sort(skyCands, function(a, b) return a.dist < b.dist end)
            local baseWaypoints = nil
            for i = 1, math.min(#skyCands, 2) do
                if isNavAborted() then return false end
                baseWaypoints = computePathWaypoints(hrp_.Position, skyCands[i].pos, rp, true)
                if baseWaypoints and #baseWaypoints > 0 then break end
            end
            if baseWaypoints and #baseWaypoints > 0 then
                alignMoveCharWaypoints(char, hrp_, hum, baseWaypoints, moveSpeed, true, rp)
                if isNavAborted() then return false end
            elseif #skyCands > 0 then
                alignMoveCharWaypoints(char, hrp_, hum, { skyCands[1].pos }, moveSpeed, true, rp)
                if isNavAborted() then return false end
            end
        end

        local nowHoriz = Vector2.new(goalPos.X - hrp_.Position.X, goalPos.Z - hrp_.Position.Z).Magnitude
        local ceilS0 = Workspace:Raycast(hrp_.Position + Vector3.new(0, 2, 0), Vector3.new(0, 110, 0), rp)
        local ceilG0 = Workspace:Raycast(goalPos + Vector3.new(0, 2, 0), Vector3.new(0, 110, 0), rp)
        if nowHoriz <= 115 and not ceilS0 and not ceilG0 then
            local topY = math.max(hrp_.Position.Y, goalPos.Y) + 6
            local upP = Vector3.new(hrp_.Position.X, topY, hrp_.Position.Z)
            local overP = Vector3.new(goalPos.X, topY, goalPos.Z)
            if hasClearCorridor(hrp_.Position, upP, rp, 0.8)
                and hasClearCorridor(upP, overP, rp, 0.9)
                and hasClearCorridor(overP, goalPos, rp, 0.8) then
                if alignMoveCharWaypoints(char, hrp_, hum, { upP, overP, goalPos }, moveSpeed, false, rp) then
                    return true
                end
            end
        end
    end

    local triedFlatNav = (math.abs(dY) <= 12 and totalDist <= 450)
    local waypoints = triedFlatNav and computePathWaypoints(hrp_.Position, goalPos, rp, false) or nil
    if isNavAborted() then return false end
    if waypoints and #waypoints > 0 then
        pushLog("Nav: Path (" .. tostring(#waypoints) .. " wps)")
        alignMoveCharWaypoints(char, hrp_, hum, waypoints, moveSpeed, true, rp)
        if (targetPos - hrp_.Position).Magnitude <= (tol + 4.5) or (goalPos - hrp_.Position).Magnitude <= (tol + 4.5) then
            return true
        end
    end

    if not triedFlatNav and totalDist > 95 and math.abs(dY) <= 12 then
        local groundTarget = snapPosAboveGround(Vector3.new(goalPos.X, hrp_.Position.Y + 4, goalPos.Z), rp)
        local baseWaypoints = computePathWaypoints(hrp_.Position, groundTarget, rp, true)
        if isNavAborted() then return false end
        if baseWaypoints and #baseWaypoints > 0 then
            alignMoveCharWaypoints(char, hrp_, hum, baseWaypoints, moveSpeed, true, rp)
            if (targetPos - hrp_.Position).Magnitude <= (tol + 4.5) or (goalPos - hrp_.Position).Magnitude <= (tol + 4.5) then
                return true
            end
        end
    end

    local function tryWalkThroughDoorway()
        local fVec = Vector3.new(goalPos.X - hrp_.Position.X, 0, goalPos.Z - hrp_.Position.Z)
        if fVec.Magnitude < 2 then return false end
        local wHit = Workspace:Raycast(hrp_.Position + Vector3.new(0, 0.8, 0), fVec, rp)
        if not wHit then return false end
        local nF = Vector3.new(wHit.Normal.X, 0, wHit.Normal.Z)
        if nF.Magnitude < 0.1 then return false end
        local outNormal = nF.Unit
        local inward = -outNormal
        local tangent = Vector3.new(-outNormal.Z, 0, outNormal.X)

        local function isDoorOrGlassInst(inst)
            if not inst then return false end
            if inst:IsA("BasePart") and not inst.CanCollide then
                return true
            end
            local cur = inst
            for _ = 1, 3 do
                if not cur then break end
                local ln = string.lower(cur.Name)
                if string.find(ln, "door", 1, true)
                    or string.find(ln, "sliding", 1, true)
                    or string.find(ln, "entry", 1, true)
                    or string.find(ln, "gate", 1, true) then
                    return true
                end
                cur = cur.Parent
            end
            return false
        end

        local bestDoor = nil
        local bestScore = math.huge
        local doorSliceT0 = os.clock()
        for dAlong = 3, 63, 3 do
            for _, sign in ipairs({ 1, -1 }) do
                for _, offWall in ipairs({ 5.0, 9.0 }) do
                    if (os.clock() - doorSliceT0) > 0.005 then
                        RunService.Heartbeat:Wait()
                        doorSliceT0 = os.clock()
                    end
                    local candRaw = wHit.Position + outNormal * offWall + tangent * (dAlong * sign)
                    local candOut = snapPosAboveGround(Vector3.new(candRaw.X, hrp_.Position.Y + 1.5, candRaw.Z), rp)
                    if math.abs(candOut.Y - hrp_.Position.Y) <= 7 then
                        local reachOk = hasClearCorridor(hrp_.Position, candOut, rp, 1.0)
                        local probeOrig = candOut + Vector3.new(0, 1.4, 0)
                        local doorProbe = Workspace:Raycast(probeOrig, inward * (offWall + 12), rp)
                        local isOpening = false
                        if not doorProbe then
                            isOpening = true
                        elseif isDoorOrGlassInst(doorProbe.Instance) then
                            local beyondOrigin = doorProbe.Position + inward * 1.8
                            local deeper = Workspace:Raycast(beyondOrigin, inward * 5.0, rp)
                            if not deeper or isDoorOrGlassInst(deeper.Instance) then
                                isOpening = true
                            end
                        end
                        if isOpening then
                            local insidePt = snapPosAboveGround(candOut + inward * (offWall + 6.5), rp)
                            local score = dAlong + offWall + (insidePt - goalPos).Magnitude * 0.35 + (reachOk and -40 or 0)
                            if score < bestScore then
                                bestScore = score
                                bestDoor = { outside = candOut, inside = insidePt, directOut = reachOk }
                            end
                        end
                    end
                end
            end
            if bestDoor and bestDoor.directOut then break end
        end

        if not bestDoor then return false end
        pushLog("Nav: DoorwayScan -> SideEntry")
        if bestDoor.directOut then
            alignMoveCharWaypoints(char, hrp_, hum, { bestDoor.outside }, moveSpeed, true, rp)
        else
            local sideWps = computePathWaypoints(hrp_.Position, bestDoor.outside, rp, false)
            if sideWps and #sideWps > 0 then
                alignMoveCharWaypoints(char, hrp_, hum, sideWps, moveSpeed, true, rp)
            else
                alignMoveCharWaypoints(char, hrp_, hum, { bestDoor.outside }, moveSpeed, true, rp)
            end
        end
        if isNavAborted() then return false end

        task.wait(0.25)
        alignMoveCharWaypoints(char, hrp_, hum, { bestDoor.inside }, moveSpeed, true, rp)
        if isNavAborted() then return false end

        hrp_ = getRoot()
        if not hrp_ then return false end
        local insideWps = hasClearCorridor(hrp_.Position, goalPos, rp, 1.1) and { goalPos } or computePathWaypoints(hrp_.Position, goalPos, rp, false)
        if insideWps and #insideWps > 0 then
            alignMoveCharWaypoints(char, hrp_, hum, insideWps, moveSpeed, true, rp)
        end
        return (targetPos - hrp_.Position).Magnitude <= (tol + 4.5) or (goalPos - hrp_.Position).Magnitude <= (tol + 4.5)
    end

    if tryWalkThroughDoorway() then
        return true
    end
    if isNavAborted() then return false end

    local flatDir = Vector3.new(goalPos.X - hrp_.Position.X, 0, goalPos.Z - hrp_.Position.Z)
    if flatDir.Magnitude > 1 then
        local baseDir = flatDir.Unit
        local pathProbes = 0
        for _, deg in ipairs({ 35, -35, 70, -70, 105, -105 }) do
            if isNavAborted() then return false end
            local rad = math.rad(deg)
            local rotDir = Vector3.new(
                baseDir.X * math.cos(rad) - baseDir.Z * math.sin(rad),
                0,
                baseDir.X * math.sin(rad) + baseDir.Z * math.cos(rad)
            )
            for _, probeDist in ipairs({ 20, 40 }) do
                local cand = snapPosAboveGround(hrp_.Position + rotDir * probeDist, rp)
                if hasClearCorridor(hrp_.Position, cand, rp, 1.2) then
                    local tail = hasClearCorridor(cand, goalPos, rp, 1.2) and { goalPos } or nil
                    if not tail and pathProbes < 1 then
                        pathProbes = pathProbes + 1
                        tail = computePathWaypoints(cand, goalPos, rp, true)
                    end
                    if tail then
                        local fullWps = { cand }
                        for _, wp in ipairs(tail) do table.insert(fullWps, wp) end
                        alignMoveCharWaypoints(char, hrp_, hum, fullWps, moveSpeed, true, rp)
                        return (targetPos - hrp_.Position).Magnitude <= (tol + 4.5) or (goalPos - hrp_.Position).Magnitude <= (tol + 4.5)
                    end
                end
            end
        end
    end

    local ceilStart = Workspace:Raycast(hrp_.Position + Vector3.new(0, 2, 0), Vector3.new(0, 110, 0), rp)
    local ceilGoal = Workspace:Raycast(goalPos + Vector3.new(0, 2, 0), Vector3.new(0, 110, 0), rp)
    if ceilStart then
        for _, dOut in ipairs({ 14, 28, 42 }) do
            local exited = false
            for angleDeg = 0, 315, 45 do
                local rad = math.rad(angleDeg)
                local cand = snapPosAboveGround(hrp_.Position + Vector3.new(math.cos(rad) * dOut, 0, math.sin(rad) * dOut), rp)
                if not Workspace:Raycast(cand + Vector3.new(0, 2, 0), Vector3.new(0, 110, 0), rp)
                    and hasClearCorridor(hrp_.Position, cand, rp, 1.0) then
                    if alignMoveCharWaypoints(char, hrp_, hum, { cand }, moveSpeed, true, rp) then
                        ceilStart = nil
                        exited = true
                        break
                    end
                end
            end
            if exited then break end
        end
    end

    if not ceilStart and not ceilGoal then
        local topY = math.max(hrp_.Position.Y, goalPos.Y) + 6
        local upPos = Vector3.new(hrp_.Position.X, topY, hrp_.Position.Z)
        local overPos = Vector3.new(goalPos.X, topY, goalPos.Z)
        if hasClearCorridor(hrp_.Position, upPos, rp, 0.8)
            and hasClearCorridor(upPos, overPos, rp, 0.9)
            and hasClearCorridor(overPos, goalPos, rp, 0.8) then
            alignMoveCharWaypoints(char, hrp_, hum, { upPos, overPos, goalPos }, moveSpeed, false, rp)
            return (targetPos - hrp_.Position).Magnitude <= (tol + 4.5) or (goalPos - hrp_.Position).Magnitude <= (tol + 4.5)
        end
    end

    alignMoveCharWaypoints(char, hrp_, hum, { goalPos }, moveSpeed, true, rp)
    return (targetPos - hrp_.Position).Magnitude <= (tol + 4.5) or (goalPos - hrp_.Position).Magnitude <= (tol + 4.5)
end

local function exitVehicle()
    local hum = getHumanoid()
    local veh = getOwnVehicle()
    pulseAntiFall(5.5)
    if veh then
        killVehVelocity(veh)
        setVehParkingBrake(veh, false)
    end
    if hum and hum.SeatPart then
        hum.Sit = false
        task.wait(0.08)
        if hum.SeatPart then
            hum.Jump = true
            task.wait(0.10)
            hum.Sit = false
        end
        task.wait(0.12)
        local root = getRoot()
        if root then
            root.AssemblyLinearVelocity = Vector3.zero
            root.AssemblyAngularVelocity = Vector3.zero
            local rp = makeNavRaycastParams(getCharacter())
            local hit = Workspace:Raycast(root.Position + Vector3.new(0, 2, 0), Vector3.new(0, -16, 0), rp)
            if hit and (root.Position.Y - hit.Position.Y) > 4.2 then
                root.CFrame = CFrame.new(root.Position.X, hit.Position.Y + 3.0, root.Position.Z)
                root.AssemblyLinearVelocity = Vector3.zero
            end
        end
    end
end

local UNDERGROUND_DEALER_BLACKLIST = Vector3.new(-1397.5172, -23.68423, 3770.4617)
local SURFACE_DEALER_SPOTS = {
    {
        pos = Vector3.new(-1412.05, 5.43, 3364.87),
        carDrop = Vector3.new(-1406.1714, 5.4276, 3357.1152),
    },
    {
        pos = Vector3.new(-505.28, 5.43, 3816.66),
        carDrop = Vector3.new(-510.839, 5.4276, 3814.6697),
    },
    {
        pos = Vector3.new(-1501.3336, 4.927606, 3674.4993),
        carDrop = Vector3.new(-1477.1533, 5.427606, 3663.8713),
    },
    {
        pos = Vector3.new(-1408.9014, 4.927606, 3190.8384),
        carDrop = Vector3.new(-1393.2366, 5.427608, 3208.6497),
        walkPos = Vector3.new(-1407.1351, 5.427608, 3199.0652),
    },
    {
        pos = Vector3.new(-1643.4, 4.93, 2669.63),
        carDrop = Vector3.new(-1640.08, 5.72, 2682.12),
    },
}

local function findKnownDealerSpot(pos)
    if not pos then return nil end
    for _, spot in ipairs(SURFACE_DEALER_SPOTS) do
        if (pos - spot.pos).Magnitude <= 18 then
            return spot
        end
    end
    return nil
end

local emptyDealerSpots = {}

local function findNearestDealerPos(onlyLive)
    local root = getRoot()
    local myPos = root and root.Position or Vector3.zero
    local bestPos = nil
    local bestDist = math.huge
    local function checkModel(m)
        if not m or not m:IsA("Model") then return end
        local p = m.PrimaryPart or m:FindFirstChild("HumanoidRootPart") or m:FindFirstChildWhichIsA("BasePart", true)
        if p then
            local posNow = p.Position
            if posNow.Y < -2 or (posNow - UNDERGROUND_DEALER_BLACKLIST).Magnitude <= 24 then
                return
            end
            local d = (posNow - myPos).Magnitude
            if d < bestDist then
                bestDist = d
                bestPos = posNow
            end
        end
    end
    local dealers = Workspace:FindFirstChild("Dealers")
    if dealers then
        for _, ch in ipairs(dealers:GetChildren()) do checkModel(ch) end
    end
    local spawned = Workspace:FindFirstChild("Spawned")
    if spawned then
        for _, ch in ipairs(spawned:GetChildren()) do
            if string.find(string.lower(ch.Name), "dealer", 1, true) then
                if ch:IsA("Model") then
                    checkModel(ch)
                else
                    for _, sub in ipairs(ch:GetChildren()) do checkModel(sub) end
                end
            end
        end
    end
    if bestPos then
        return bestPos, true
    end
    if onlyLive then
        return nil, false
    end
    local nowClockD = os.clock()
    local fbSpot = SURFACE_DEALER_SPOTS[1]
    local fbDist = math.huge
    for _, spot in ipairs(SURFACE_DEALER_SPOTS) do
        local exp = emptyDealerSpots[spot]
        if not exp or nowClockD >= exp then
            local d = (spot.pos - myPos).Magnitude
            if d < fbDist then
                fbDist = d
                fbSpot = spot
            end
        end
    end
    return fbSpot.pos, false
end

local atmPosCache = setmetatable({}, { __mode = "k" })

local function getAtmPosition(atm)
    if not atm then return nil, nil end
    local cached = atmPosCache[atm]
    if cached and atm.Parent then
        return cached.pos, cached.cf
    end
    local pos, cf = nil, nil
    if atm:IsA("BasePart") then
        pos, cf = atm.Position, atm.CFrame
    elseif atm:IsA("Model") then
        local boxCF = atm:GetBoundingBox()
        pos, cf = boxCF.Position, boxCF
    else
        local p = atm:FindFirstChildWhichIsA("BasePart", true)
        if p then pos, cf = p.Position, p.CFrame end
    end
    if pos and cf and atm.Parent then
        atmPosCache[atm] = { pos = pos, cf = cf }
    end
    return pos, cf
end

local function classifyAtmColor(atm)
    if not atm or not atm.Parent then return "unknown" end

    local screenUnit = atm:FindFirstChild("Screen Unit")
    local statusLight = screenUnit and screenUnit:FindFirstChild("Status_Light")
    if statusLight and statusLight:IsA("BasePart") then
        local c = statusLight.Color
        if statusLight.Material == Enum.Material.Neon and c.G > 0.35 and c.G > c.R * 1.3 and c.G > c.B * 1.15 then
            return "green"
        end
        return "red"
    end

    local lowerBody = atm:FindFirstChild("Lower Body")
    local bodyDoor = lowerBody and lowerBody:FindFirstChild("Body_Door")
    if bodyDoor and bodyDoor:IsA("BasePart") and bodyDoor.Material == Enum.Material.CorrodedMetal then
        return "red"
    end

    for _, attrName in ipairs({ "Robbed", "IsRobbed", "Disabled", "OnCooldown", "Cooldown", "Broken", "Destroyed" }) do
        local v = atm:GetAttribute(attrName)
        if v == true or (type(v) == "number" and v > 0) then
            return "red"
        end
    end
    local stateAttr = atm:GetAttribute("State") or atm:GetAttribute("Status")
    if type(stateAttr) == "string" then
        local low = string.lower(stateAttr)
        if string.find(low, "robb", 1, true) or string.find(low, "cool", 1, true) or string.find(low, "red", 1, true) or string.find(low, "broken", 1, true) then
            return "red"
        elseif string.find(low, "ready", 1, true) or string.find(low, "avail", 1, true) or string.find(low, "green", 1, true) or string.find(low, "open", 1, true) then
            return "green"
        end
    end

    local foundGreen = false
    local foundRed = false
    for _, d in ipairs(atm:GetDescendants()) do
        if d:IsA("BasePart") then
            local col = d.Color
            local sz = d.Size
            local maxDim = math.max(sz.X, sz.Y, sz.Z)
            local isIndicator = (maxDim <= 2.4) and (d.Material == Enum.Material.Neon or string.find(string.lower(d.Name), "light", 1, true) or string.find(string.lower(d.Name), "led", 1, true) or string.find(string.lower(d.Name), "status", 1, true) or string.find(string.lower(d.Name), "indicator", 1, true) or string.find(string.lower(d.Name), "card", 1, true) or string.find(string.lower(d.Name), "slot", 1, true) or maxDim <= 0.9)
            if isIndicator and d.Transparency < 0.8 then
                if col.G > 0.50 and col.G > col.R * 1.3 and col.G > col.B * 1.15 then
                    foundGreen = true
                elseif col.R > 0.50 and col.R > col.G * 1.3 and col.R > col.B * 1.15 then
                    foundRed = true
                end
            end
        elseif d:IsA("SurfaceGui") or d:IsA("BillboardGui") then
            for _, g in ipairs(d:GetDescendants()) do
                if g:IsA("Frame") or g:IsA("ImageLabel") then
                    local col = g:IsA("Frame") and g.BackgroundColor3 or g.ImageColor3
                    if col.G > 0.50 and col.G > col.R * 1.3 and col.G > col.B * 1.15 then
                        foundGreen = true
                    elseif col.R > 0.50 and col.R > col.G * 1.3 and col.R > col.B * 1.15 then
                        foundRed = true
                    end
                end
            end
        elseif d:IsA("PointLight") or d:IsA("SurfaceLight") then
            if d.Enabled then
                local col = d.Color
                if col.G > 0.50 and col.G > col.R * 1.3 then
                    foundGreen = true
                elseif col.R > 0.50 and col.R > col.G * 1.3 then
                    foundRed = true
                end
            end
        end
    end

    if foundRed and not foundGreen then return "red" end
    if foundGreen then return "green" end
    return "unknown"
end

local function scanAtms(yieldSpread)
    local spawned = Workspace:FindFirstChild("Spawned")
    local atmRoot = spawned and spawned:FindFirstChild("AtmRobbery")
    if not atmRoot then
        State.FreeAtms = 0
        State.AtmStatus = "AtmRobbery folder not found"
        return {}, 0, 0, 0, {}
    end

    local candidates = {}
    local unknownList = {}
    local greenCount = 0
    local freeMapCount = 0
    local redCount = 0
    local unknownCount = 0
    local list = {}

    if atmRoot:IsA("Model") and atmRoot:FindFirstChildWhichIsA("BasePart") and not atmRoot:FindFirstChildWhichIsA("Model") then
        table.insert(list, atmRoot)
    else
        for _, ch in ipairs(atmRoot:GetChildren()) do
            if ch:IsA("Model") or ch:IsA("Folder") or ch:IsA("BasePart") then
                table.insert(list, ch)
            end
        end
        if #list == 0 and atmRoot:IsA("Model") then
            table.insert(list, atmRoot)
        end
    end

    local nowClock = os.clock()
    local myPos = (getRoot() and getRoot().Position) or Vector3.zero
    for idx, atm in ipairs(list) do
        if yieldSpread and idx % 5 == 0 then
            RunService.Heartbeat:Wait()
        end
        if atm and atm.Parent then
            local status = classifyAtmColor(atm)
            local pos, cf = getAtmPosition(atm)
            local skipVal = State.SkippedAtms[atm]
            local isSkipped = (skipVal == true) or (type(skipVal) == "number" and nowClock < skipVal)
            if pos and cf then
                if status == "green" then
                    freeMapCount = freeMapCount + 1
                    if not isSkipped then
                        greenCount = greenCount + 1
                        table.insert(candidates, {
                            inst = atm,
                            pos = pos,
                            cf = cf,
                            dist = (pos - myPos).Magnitude,
                            status = status,
                        })
                    end
                elseif status == "red" then
                    redCount = redCount + 1
                else
                    unknownCount = unknownCount + 1
                    if not isSkipped then
                        table.insert(unknownList, {
                            inst = atm,
                            pos = pos,
                            cf = cf,
                            dist = (pos - myPos).Magnitude,
                            status = status,
                        })
                    end
                end
            end
        end
    end

    table.sort(candidates, function(a, b) return a.dist < b.dist end)
    table.sort(unknownList, function(a, b) return a.dist < b.dist end)
    State.FreeAtms = freeMapCount
    State.AtmStatus = string.format("Free: %d/%d | Ready: %d | Red: %d | Unk: %d", freeMapCount, #list, greenCount, redCount, unknownCount)
    return candidates, greenCount, redCount, unknownCount, unknownList
end

local function isBankAtmPos(atmPos)
    return math.abs(atmPos.X - (-1187)) <= 26
        and math.abs(atmPos.Z - 3160) <= 26
        and atmPos.Y >= -5 and atmPos.Y <= 20
end

local function isHospitalAtmPos(atmPos)
    return math.abs(atmPos.X - (-215)) <= 42
        and math.abs(atmPos.Z - 1115) <= 42
        and atmPos.Y >= -5 and atmPos.Y <= 28
end

local function isParkingGarageAtmPos(atmPos)
    return math.abs(atmPos.X - (-1338)) <= 28
        and math.abs(atmPos.Z - 3735) <= 28
        and atmPos.Y <= -10
end

local function countFreeBankAtms()
    local greenAtms = scanAtms()
    local cnt = 0
    for _, entry in ipairs(greenAtms) do
        if isBankAtmPos(entry.pos) then
            cnt = cnt + 1
        end
    end
    return cnt
end

local function computeAtmParkAndStandSpots(atmPos, atmCF)
    local look = atmCF.LookVector
    local flatLook = Vector3.new(look.X, 0, look.Z)
    if flatLook.Magnitude < 0.05 then flatLook = Vector3.new(0, 0, 1) end
    flatLook = flatLook.Unit
    local flatRight = Vector3.new(-flatLook.Z, 0, flatLook.X)
    local dirs = { flatLook, -flatLook, flatRight, -flatRight }

    local rp = RaycastParams.new()
    rp.FilterType = Enum.RaycastFilterType.Exclude
    local filterList = {}
    if getCharacter() then table.insert(filterList, getCharacter()) end
    local vf = Workspace:FindFirstChild("Vehicles")
    if vf then table.insert(filterList, vf) end
    rp.FilterDescendantsInstances = filterList
    rp.IgnoreWater = true
    rp.RespectCanCollide = true

    local op = OverlapParams.new()
    op.FilterType = Enum.RaycastFilterType.Exclude
    op.FilterDescendantsInstances = filterList

    local skyHitCount = 0
    for _, sOff in ipairs({
        Vector3.zero,
        Vector3.new(4, 0, 0),
        Vector3.new(-4, 0, 0),
        Vector3.new(0, 0, 4),
        Vector3.new(0, 0, -4),
    }) do
        local sHit = Workspace:Raycast(atmPos + sOff + Vector3.new(0, 3, 0), Vector3.new(0, 120, 0), rp)
        if sHit then
            skyHitCount = skyHitCount + 1
        end
    end
    local isUndergroundOrIndoor = (atmPos.Y < -2) or (skyHitCount >= 3)

    local function evalWideSurface(x, z, fromSkyY)
        local hit = Workspace:Raycast(Vector3.new(x, fromSkyY, z), Vector3.new(0, -240, 0), rp)
        if not hit or hit.Normal.Y < 0.88 then return nil end
        local p = hit.Position
        if Workspace:Raycast(p + Vector3.new(0, 2, 0), Vector3.new(0, 100, 0), rp) then
            return nil
        end
        for _, cOff in ipairs({
            Vector3.new(4.2, 0, 4.2),
            Vector3.new(-4.2, 0, 4.2),
            Vector3.new(4.2, 0, -4.2),
            Vector3.new(-4.2, 0, -4.2),
        }) do
            local ch = Workspace:Raycast(Vector3.new(x + cOff.X, p.Y + 4.5, z + cOff.Z), Vector3.new(0, -8.5, 0), rp)
            if not ch or ch.Normal.Y < 0.82 or math.abs(ch.Position.Y - p.Y) > 1.3 then
                return nil
            end
        end
        if #Workspace:GetPartBoundsInBox(CFrame.new(p + Vector3.new(0, 3.4, 0)), Vector3.new(8.2, 5.2, 11.2), op) > 0 then
            return nil
        end
        return Vector3.new(x, p.Y + 2.8, z)
    end

    local frontPos = nil
    local frontDir = flatLook
    for _, dir in ipairs(dirs) do
        local p = atmPos + dir * 4.5
        if not Workspace:Raycast(atmPos + Vector3.new(0, 2, 0), dir * 4.8, rp) then
            local g = Workspace:Raycast(Vector3.new(p.X, atmPos.Y + 4, p.Z), Vector3.new(0, -14, 0), rp)
            frontPos = g and Vector3.new(p.X, g.Position.Y + 2.8, p.Z) or Vector3.new(p.X, atmPos.Y + 1.5, p.Z)
            frontDir = dir
            break
        end
    end
    if not frontPos then
        frontPos = Vector3.new(atmPos.X + flatLook.X * 4.5, atmPos.Y + 1.5, atmPos.Z + flatLook.Z * 4.5)
    end

    local parkPos = nil
    if isUndergroundOrIndoor then
        local skyStartY = math.max(atmPos.Y + 140, 120)
        for _, ringDist in ipairs({ 0, 14, 24, 34, 46 }) do
            if ringDist == 0 then
                parkPos = evalWideSurface(atmPos.X, atmPos.Z, skyStartY)
            else
                for deg = 0, 315, 45 do
                    local rad = math.rad(deg)
                    local cand = evalWideSurface(atmPos.X + math.cos(rad) * ringDist, atmPos.Z + math.sin(rad) * ringDist, skyStartY)
                    if cand then
                        parkPos = cand
                        break
                    end
                end
            end
            if parkPos then break end
        end
    else
        local skyStartY = atmPos.Y + 55
        local groundFallbackPark = nil
        for _, distOff in ipairs({ State.ParkDistance, State.ParkDistance + 8, State.ParkDistance - 6 }) do
            for _, dir in ipairs(dirs) do
                local cand = evalWideSurface(atmPos.X + dir.X * distOff, atmPos.Z + dir.Z * distOff, skyStartY)
                if cand then
                    if math.abs(cand.Y - (atmPos.Y + 2.8)) <= 10 then
                        parkPos = cand
                        break
                    elseif not groundFallbackPark then
                        groundFallbackPark = cand
                    end
                end
            end
            if parkPos then break end
            for deg = 0, 315, 45 do
                local rad = math.rad(deg)
                local cand = evalWideSurface(atmPos.X + math.cos(rad) * distOff, atmPos.Z + math.sin(rad) * distOff, skyStartY)
                if cand then
                    if math.abs(cand.Y - (atmPos.Y + 2.8)) <= 10 then
                        parkPos = cand
                        break
                    elseif not groundFallbackPark then
                        groundFallbackPark = cand
                    end
                end
            end
            if parkPos then break end
        end
        if not parkPos and groundFallbackPark then
            parkPos = groundFallbackPark
        end
    end
    if not parkPos then
        local fb = Workspace:Raycast(Vector3.new(atmPos.X + frontDir.X * State.ParkDistance, math.max(atmPos.Y + 120, 100), atmPos.Z + frontDir.Z * State.ParkDistance), Vector3.new(0, -220, 0), rp)
        parkPos = fb and Vector3.new(fb.Position.X, fb.Position.Y + 2.8, fb.Position.Z) or Vector3.new(atmPos.X + frontDir.X * State.ParkDistance, atmPos.Y + 2.8, atmPos.Z + frontDir.Z * State.ParkDistance)
    end

    local safePos = nil
    local bestClearDist = 0
    for deg = 0, 330, 30 do
        local rad = math.rad(deg)
        local dir = Vector3.new(math.cos(rad), 0, math.sin(rad))
        local hitW = Workspace:Raycast(frontPos + Vector3.new(0, 1.5, 0), dir * State.BombSafeDistance, rp)
        local clearD = hitW and math.max(0, hitW.Distance - 3.5) or State.BombSafeDistance
        if clearD > bestClearDist then
            local endPt = frontPos + dir * clearD
            local g = Workspace:Raycast(endPt + Vector3.new(0, 5, 0), Vector3.new(0, -16, 0), rp)
            if g then
                bestClearDist = clearD
                safePos = Vector3.new(endPt.X, g.Position.Y + 2.8, endPt.Z)
            end
        end
    end
    if not safePos then
        safePos = Vector3.new(frontPos.X + frontDir.X * State.BombSafeDistance, frontPos.Y, frontPos.Z + frontDir.Z * State.BombSafeDistance)
    end

    return parkPos, frontPos, safePos
end

local performServerHop

local WANTED_WAIT_POS = Vector3.new(-429, 38, 3866)
local SAFE_HOP_POS = Vector3.new(-736, 6, 3141)
local function getWantedProducer()
    local store = getRoduxStore()
    if store then
        local okS, st = pcall(store.getState, store)
        if okS and type(st) == "table" and type(st.wantedData) == "table" then
            return store
        end
    end
    return nil
end

local function getWantedSecondsRemaining()
    local rem = nil
    pcall(function()
        local prod = getWantedProducer()
        local wd = prod and prod:getState().wantedData
        if wd and wd.data and wd.data.removeTime then
            rem = wd.data.removeTime - os.time()
        end
    end)
    return rem
end

local function isPlayerWanted()
    local root = getRoot()
    if root and root:GetAttribute("IsWanted") == true then
        return true
    end
    local rem = getWantedSecondsRemaining()
    return rem ~= nil and rem > 0
end

local function formatWantedTime(seconds)
    if not seconds or seconds < 0 then
        seconds = 0
    end
    local total = math.floor(seconds)
    local mins = math.floor(total / 60)
    local secs = total % 60
    if mins > 0 then
        return string.format("%d:%02d", mins, secs)
    end
    return string.format("%ds", secs)
end

local function goToDealerSpot(dealerPos)
    local function isDealerPoliceBlocked()
        return isPlayerWanted() and isPoliceThreatActive(dealerPos)
    end

    local function waitWhilePoliceAtDealerIfWanted()
        if not isDealerPoliceBlocked() then return true end
        local humW = getHumanoid()
        if not (humW and humW.SeatPart) then
            ensureSeatedInCar(10)
        end
        local rEscape = getRoot()
        if rEscape and (rEscape.Position - WANTED_WAIT_POS).Magnitude > 42 then
            setPhase("Wanted + Police -> Escaping to safe spot...")
            flyVehicleTo(WANTED_WAIT_POS, 0)
        end
        while State.Running and State.Enabled and isPlayerWanted() and isPoliceNearPos(dealerPos) do
            if isHealthLow() then
                setPhase(string.format("Low HP (<= %d) -> Returning to car...", State.MinHealth))
                return false
            end
            local rem = getWantedSecondsRemaining()
            local timeStr = rem and formatWantedTime(rem) or "waiting"
            State.Phase = string.format("Wanted (%s) + Police at Dealer -> Waiting safely...", timeStr)
            task.wait(0.5)
        end
        return State.Running and State.Enabled and not isHealthLow()
    end

    if not waitWhilePoliceAtDealerIfWanted() then
        return false
    end

    local curRoot = getRoot()
    local curHum = getHumanoid()
    local rpNear = makeNavRaycastParams(getCharacter())
    local alreadyNearDealer = curRoot
        and (curRoot.Position - dealerPos).Magnitude <= 36
        and math.abs(curRoot.Position.Y - dealerPos.Y) <= 10
        and hasClearCorridor(curRoot.Position, dealerPos + Vector3.new(0, 2.5, 0), rpNear, 1.0)

    if alreadyNearDealer then
        setPhase("Near Dealer -> Walking straight there...")
        if curHum and curHum.SeatPart then
            local vehNow = getOwnVehicle()
            if vehNow then killVehVelocity(vehNow) end
            task.wait(0.25)
            exitVehicle()
        end
    else
        local rpD = makeNavRaycastParams(getCharacter())
        local opD = OverlapParams.new()
        opD.FilterType = Enum.RaycastFilterType.Exclude
        local fList = {}
        if getCharacter() then table.insert(fList, getCharacter()) end
        local vfD = Workspace:FindFirstChild("Vehicles")
        if vfD then table.insert(fList, vfD) end
        opD.FilterDescendantsInstances = fList

        local knownSpot = findKnownDealerSpot(dealerPos)
        local parkTarget = nil
        local bestParkScore = math.huge
        local groundFallbackD = nil
        if knownSpot and knownSpot.carDrop then
            parkTarget = knownSpot.carDrop + Vector3.new(0, 2.2, 0)
        else
            local skyFromY = math.max(dealerPos.Y + 65, 65)
            for _, rPark in ipairs({ 14, 22, 30, 40, 52, 64 }) do
                for deg = 0, 315, 45 do
                    local rad = math.rad(deg)
                    local px = dealerPos.X + math.cos(rad) * rPark
                    local pz = dealerPos.Z + math.sin(rad) * rPark
                    local hit = Workspace:Raycast(Vector3.new(px, skyFromY, pz), Vector3.new(0, -180, 0), rpD)
                    if hit and hit.Normal.Y >= 0.88 then
                        local p = hit.Position
                        if not Workspace:Raycast(p + Vector3.new(0, 2, 0), Vector3.new(0, 100, 0), rpD) then
                            local cornersOk = true
                            for _, cOff in ipairs({
                                Vector3.new(4.2, 0, 4.2),
                                Vector3.new(-4.2, 0, 4.2),
                                Vector3.new(4.2, 0, -4.2),
                                Vector3.new(-4.2, 0, -4.2),
                            }) do
                                local ch = Workspace:Raycast(Vector3.new(px + cOff.X, p.Y + 4.5, pz + cOff.Z), Vector3.new(0, -8.5, 0), rpD)
                                if not ch or ch.Normal.Y < 0.82 or math.abs(ch.Position.Y - p.Y) > 1.3 then
                                    cornersOk = false
                                    break
                                end
                            end
                            if cornersOk and #Workspace:GetPartBoundsInBox(CFrame.new(p + Vector3.new(0, 3.4, 0)), Vector3.new(8.2, 5.2, 11.2), opD) == 0 then
                                local cand = Vector3.new(px, p.Y + 2.8, pz)
                                local dy = math.abs(cand.Y - (dealerPos.Y + 2.8))
                                if dy <= 10 then
                                    local clearLine = hasClearCorridor(cand, dealerPos + Vector3.new(0, 2.5, 0), rpD, 1.0)
                                    local sc = rPark + dy * 2 + (clearLine and -100 or 0)
                                    if sc < bestParkScore then
                                        bestParkScore = sc
                                        parkTarget = cand
                                    end
                                elseif not groundFallbackD then
                                    groundFallbackD = cand
                                end
                            end
                        end
                    end
                end
            end
            parkTarget = parkTarget or groundFallbackD or (dealerPos + Vector3.new(0, 3, 24))
        end
        if not flyVehicleTo(parkTarget, 1.0) then
            return false
        end
        task.wait(0.25)
        local livePos, hasLiveDealer = findNearestDealerPos(true)
        if hasLiveDealer and livePos and (livePos - dealerPos).Magnitude > 35 then
            if knownSpot then emptyDealerSpots[knownSpot] = os.clock() + 90 end
            return false
        elseif not hasLiveDealer and knownSpot then
            emptyDealerSpots[knownSpot] = os.clock() + 90
            return false
        end
        if not waitWhilePoliceAtDealerIfWanted() then
            return false
        end
        exitVehicle()
        if knownSpot and knownSpot.walkPos then
            State.AllowPoliceAtDealer = true
            walkToPos(knownSpot.walkPos + Vector3.new(0, 2.5, 0), 3.6, 8)
            State.AllowPoliceAtDealer = false
        end
    end
    local char = getCharacter()
    local hum = getHumanoid()
    local hrp_ = getRoot()
    local rp = makeNavRaycastParams(char)
    if char and hum and hrp_ then
        if hrp_.Position.Y - dealerPos.Y > 8 then
            setPhase("Flying down to Dealer...")
            local dropSpot = Vector3.new(dealerPos.X, dealerPos.Y + 3.0, dealerPos.Z + 4)
            if hasClearCorridor(hrp_.Position, Vector3.new(dealerPos.X, hrp_.Position.Y, dealerPos.Z + 4), rp, 0.8) then
                State.AllowPoliceAtDealer = true
                alignMoveCharWaypoints(char, hrp_, hum, {
                    Vector3.new(dealerPos.X, hrp_.Position.Y, dealerPos.Z + 4),
                    dropSpot,
                }, 22, false, rp)
                State.AllowPoliceAtDealer = false
            end
        end
    end

    hrp_ = getRoot()
    local bestStand = dealerPos
    local bestStandScore = math.huge
    for _, rStand in ipairs({ 5.0, 3.8 }) do
        for deg = 0, 315, 45 do
            local rad = math.rad(deg)
            local offsetVec = Vector3.new(math.cos(rad) * rStand, 0, math.sin(rad) * rStand)
            if not Workspace:Raycast(dealerPos + Vector3.new(0, 2.0, 0), offsetVec, rp) then
                local rawCand = dealerPos + offsetVec
                local g = Workspace:Raycast(rawCand + Vector3.new(0, 5, 0), Vector3.new(0, -14, 0), rp)
                if g and g.Normal.Y >= 0.75 then
                    local standPt = Vector3.new(rawCand.X, g.Position.Y + 3.0, rawCand.Z)
                    local clearBonus = (hrp_ and hasClearCorridor(hrp_.Position, standPt, rp, 0.9)) and -50 or 0
                    local dMe = hrp_ and (standPt - hrp_.Position).Magnitude or 0
                    local sc = dMe + rStand + clearBonus
                    if sc < bestStandScore then
                        bestStandScore = sc
                        bestStand = standPt
                    end
                end
            end
        end
    end

    if isDealerPoliceBlocked() then
        setPhase("Wanted + Police at Dealer -> Waiting in car...")
        ensureSeatedInCar(10)
        if not waitWhilePoliceAtDealerIfWanted() then
            return false
        end
        return goToDealerSpot(dealerPos)
    end

    State.AllowPoliceAtDealer = true
    walkToPos(bestStand, 4.2, 14)
    State.AllowPoliceAtDealer = false
    if isDealerPoliceBlocked() then
        setPhase("Wanted + Police at Dealer -> Waiting in car...")
        ensureSeatedInCar(10)
        if not waitWhilePoliceAtDealerIfWanted() then
            return false
        end
        return goToDealerSpot(dealerPos)
    end
    local rootNow = getRoot()
    if rootNow and (rootNow.Position - dealerPos).Magnitude > 9 then
        State.AllowPoliceAtDealer = true
        walkToPos(bestStand, 4.2, 10)
        State.AllowPoliceAtDealer = false
        if isDealerPoliceBlocked() then
            setPhase("Wanted + Police at Dealer -> Waiting in car...")
            ensureSeatedInCar(10)
            if not waitWhilePoliceAtDealerIfWanted() then
                return false
            end
            return goToDealerSpot(dealerPos)
        end
    end
    rootNow = getRoot()
    if not rootNow or (rootNow.Position - dealerPos).Magnitude > 14 then
        return false
    end
    return true
end

local function buyBombAtDealer(targetCount)
    local needCount = targetCount
    if not needCount then
        needCount = (countFreeBankAtms() >= 2) and 2 or 1
    end
    needCount = math.max(1, needCount)
    if getBombCount() >= needCount then
        return true
    end
    for attempt = 1, 3 do
        if not State.Running or not State.Enabled or isHealthLow() then
            return false
        end
        if getBombCount() >= needCount then
            return true
        end
        local dealerPos = findNearestDealerPos()
        local labelTxt = (needCount >= 2) and "Flying to Dealer (need 2 Bombs)..." or "Flying to Dealer..."
        setPhase(attempt == 1 and labelTxt or string.format("Retrying Dealer (%d/3)...", attempt))
        if goToDealerSpot(dealerPos) then
            task.wait(0.25)
            if not Remotes.buy then
                setPhase("Buy remote missing!")
                return false
            end
            local buyLoopCount = 0
            while State.Running and State.Enabled and not isHealthLow() and getBombCount() < needCount and buyLoopCount < (needCount + 1) do
                buyLoopCount = buyLoopCount + 1
                local prevBombs = getBombCount()
                local beforeMoney = getPlayerMoney()
                pcall(function()
                    Remotes.buy:FireServer("Bomb", "Dealer")
                end)
                local boughtThis = false
                for _ = 1, 24 do
                    task.wait(0.1)
                    if getBombCount() > prevBombs then
                        boughtThis = true
                        break
                    end
                    local nowMoney = getPlayerMoney()
                    if beforeMoney and nowMoney and nowMoney < beforeMoney then
                        task.wait(0.25)
                        boughtThis = true
                        break
                    end
                end
                if boughtThis then
                    local curB = math.max(getBombCount(), prevBombs + 1)
                    setPhase(string.format("Bomb bought (%d/%d)!", math.min(curB, needCount), needCount))
                    if curB >= needCount then
                        return true
                    end
                    task.wait(0.25)
                else
                    break
                end
            end
            if getBombCount() >= 1 then
                return true
            end
        else
            ensureSeatedInCar(10)
            task.wait(0.4)
        end
    end
    if getBombCount() >= 1 then
        return true
    end
    setPhase("Failed to buy Bomb")
    return false
end

local function sellLootAtDealer()
    if not State.AutoSell or not Remotes.sell then return end
    local items = getSellableItems()
    if #items == 0 then return end
    local dealerPos = findNearestDealerPos()
    setPhase(string.format("Selling %d item(s) at Dealer...", #items))
    if goToDealerSpot(dealerPos) == false then
        return
    end
    for _, itemName in ipairs(items) do
        pcall(function()
            Remotes.sell:FireServer(itemName, "Dealer")
        end)
        task.wait(0.08)
    end
    task.wait(0.35)
    ensureSeatedInCar(8)
end

local function equipFists()
    local char = getCharacter()
    local hum = getHumanoid()
    if not char or not hum or hum.Health <= 0 then return end
    local bp = LocalPlayer:FindFirstChild("Backpack")
    if bp then
        for _, ch in ipairs(bp:GetChildren()) do
            if ch:IsA("Tool") and string.find(string.lower(ch.Name), "fist", 1, true) then
                pcall(function() hum:EquipTool(ch) end)
                task.wait(0.08)
                break
            end
        end
    end
    local held = char:FindFirstChildWhichIsA("Tool")
    if held and not string.find(string.lower(held.Name), "fist", 1, true) then
        pcall(function() hum:UnequipTools() end)
        if Remotes.unequip then
            pcall(function() Remotes.unequip:FireServer(held.Name) end)
            pcall(function() Remotes.unequip:FireServer() end)
        end
        if Remotes.equip then
            pcall(function() Remotes.equip:FireServer("Fists") end)
        end
    elseif not held and Remotes.equip then
        pcall(function() Remotes.equip:FireServer("Fists") end)
    end
end

local function equipAndPlaceBomb(atmPos)
    local char = getCharacter()
    local hum = getHumanoid()
    local hrp = getRoot()
    if not char or not hum or not hrp then return false end
    if isHealthLow() or isPoliceThreatActive(atmPos) then return false end

    if atmPos then
        local lookAt = Vector3.new(atmPos.X, hrp.Position.Y, atmPos.Z)
        if (lookAt - hrp.Position).Magnitude > 0.5 then
            hrp.CFrame = CFrame.lookAt(hrp.Position, lookAt)
        end
    end

    local beforeBombs = getBombCount()
    local _, tool = hasInventoryItem("Bomb")
    if tool and tool.Parent == LocalPlayer:FindFirstChild("Backpack") then
        pcall(function() hum:EquipTool(tool) end)
        task.wait(0.2)
    end
    if not char:FindFirstChildWhichIsA("Tool") and Remotes.equip then
        pcall(function() Remotes.equip:FireServer("Bomb") end)
        for _ = 1, 20 do
            task.wait(0.06)
            if char:FindFirstChildWhichIsA("Tool") then break end
        end
    end

    local equipped = char:FindFirstChildWhichIsA("Tool")
    if not equipped then
        return false
    end

    if isHealthLow() or isPoliceThreatActive(atmPos) then
        equipFists()
        return false
    end

    task.wait(0.35)
    if isHealthLow() or isPoliceThreatActive(atmPos) then
        equipFists()
        return false
    end

    local aimPos = atmPos
    if atmPos then
        aimPos = Vector3.new(atmPos.X, hrp.Position.Y - 1.8, atmPos.Z)
    else
        aimPos = equipped:GetPivot().Position + hrp.CFrame.LookVector * 3.5
    end

    if Remotes.placeBomb then
        pcall(function()
            Remotes.placeBomb:FireServer(equipped, aimPos)
        end)
        for _ = 1, 12 do
            task.wait(0.05)
            if not equipped.Parent or equipped.Parent ~= char or getBombCount() < beforeBombs then
                equipFists()
                return true
            end
        end
    end

    if equipped.Parent == char and getBombCount() >= beforeBombs and RemoteIds.PlaceBomb then
        pcall(function()
            local getId = getthreadidentity or get_thread_identity or getidentity
            local setId = setthreadidentity or set_thread_identity or setidentity
            local oldId = (type(getId) == "function") and select(2, pcall(getId)) or nil
            if type(setId) == "function" then pcall(setId, 2) end
            local netMod = require(ReplicatedStorage.Code.modules.networking)
            local ev = netMod and netMod.ClientEvents and netMod.ClientEvents[RemoteIds.PlaceBomb]
            if ev and type(ev.fire) == "function" then
                ev:fire(equipped, aimPos)
            end
            if type(setId) == "function" and oldId then pcall(setId, oldId) end
        end)
        task.wait(0.3)
    end

    if equipped.Parent == char and getBombCount() >= beforeBombs then
        pcall(function() equipped:Activate() end)
        pcall(function()
            VirtualInputManager:SendKeyEvent(true, Enum.KeyCode.Q, false, game)
            task.wait(0.08)
            VirtualInputManager:SendKeyEvent(false, Enum.KeyCode.Q, false, game)
        end)
        task.wait(0.25)
        pcall(function()
            local vp = Workspace.CurrentCamera and Workspace.CurrentCamera.ViewportSize or Vector2.new(1280, 720)
            VirtualInputManager:SendMouseButtonEvent(vp.X * 0.5, vp.Y * 0.5, 0, true, game, 0)
            task.wait(0.08)
            VirtualInputManager:SendMouseButtonEvent(vp.X * 0.5, vp.Y * 0.5, 0, false, game, 0)
        end)
        task.wait(0.25)
    end

    equipFists()
    return true
end

local function getCollectInstPos(inst)
    if inst:IsA("BasePart") then
        return inst.Position
    elseif inst:IsA("Model") then
        local ok, piv = pcall(function() return inst:GetPivot().Position end)
        if ok and piv then return piv end
    end
    return nil
end

local function hasVisibleCollectMesh(inst)
    if inst:IsA("BasePart") and inst.Transparency < 0.99 then
        return true
    end
    for _, d in ipairs(inst:GetDescendants()) do
        if d:IsA("BasePart") and d.Transparency < 0.99 then
            return true
        end
    end
    return false
end

local function isStillCollectable(inst, code)
    if not inst or not inst.Parent or not code then return false end
    if inst:GetAttribute("Disabled") == true then return false end
    local isEnabled = inst:GetAttribute("Enabled")
    if code == InteractCodes.money then
        return isEnabled == true
    elseif code == InteractCodes.items then
        return isEnabled == true and inst:GetAttribute("Collectable") ~= false
    end
    if isEnabled == false then return false end
    if isEnabled == nil and inst:IsA("BasePart") and inst.Transparency >= 0.99 then
        return hasVisibleCollectMesh(inst)
    end
    return true
end

local function isCollectableAtmLootFallback(desc)
    if not (desc:IsA("BasePart") or desc:IsA("Model")) then return false end
    if desc:GetAttribute("Disabled") == true or desc:GetAttribute("Collectable") == false then
        return false
    end
    if desc:GetAttribute("Enabled") ~= true then
        return false
    end
    local nm = string.lower(desc.Name)
    if string.find(nm, "money_box_", 1, true)
        or string.find(nm, "safe_door", 1, true)
        or string.find(nm, "body_door", 1, true)
        or string.find(nm, "status_light", 1, true)
        or string.find(nm, "hinge", 1, true)
        or string.find(nm, "bolt", 1, true)
        or string.find(nm, "slot", 1, true) then
        return false
    end
    local pName = desc.Parent and string.lower(desc.Parent.Name) or ""
    if pName == "lower body" or pName == "safe door" or pName == "screen unit" or pName == "cassettes" then
        return false
    end
    return hasVisibleCollectMesh(desc)
end

local function collectNearbyAtmMoney(centerPos, maxDuration)
    if not Remotes.rob or (not InteractCodes.money and not InteractCodes.items and not InteractCodes.moneyDrop and not InteractCodes.itemDrop) then
        scanGameRemotes()
    end
    local autoCollect = Remotes.rob
    if not autoCollect then
        pushLog("Collect skipped: interact remote missing")
        return false
    end

    local baseDur = math.min(maxDuration or 20, 20)
    local startT = os.clock()
    local deadline = startT + baseDur
    local hardDeadline = startT + 45
    local collectedAny = false
    local failCooldown = {}
    local debrisRetry = {}
    local isPolice = LocalPlayer.Team and LocalPlayer.Team.Name == "Police"
    local emptyStreak = 0

    local function ensureFlyingDisabledForCollect(waitGround)
        local hum = getHumanoid()
        local root = getRoot()
        if root then
            for _, ch in ipairs(root:GetChildren()) do
                if ch.Name == "__AuraAtmFlyAtt"
                    or ch:IsA("AlignPosition")
                    or ch:IsA("AlignOrientation")
                    or ch:IsA("BodyPosition")
                    or ch:IsA("BodyVelocity")
                    or ch:IsA("LinearVelocity") then
                    pcall(function() ch:Destroy() end)
                end
            end
            root.AssemblyAngularVelocity = Vector3.zero
            local v = root.AssemblyLinearVelocity
            if v.Y > 0 or math.abs(v.X) > 25 or math.abs(v.Z) > 25 then
                root.AssemblyLinearVelocity = Vector3.new(0, math.min(0, v.Y), 0)
            end
        end
        if hum and hum.Parent then
            hum.PlatformStand = false
            hum.Sit = false
            local st = hum:GetState()
            if st == Enum.HumanoidStateType.PlatformStanding or st == Enum.HumanoidStateType.Physics then
                pcall(function() hum:ChangeState(Enum.HumanoidStateType.GettingUp) end)
            end
            if waitGround then
                local settleEnd = os.clock() + 0.45
                while State.Running and State.Enabled and os.clock() < settleEnd do
                    hum.PlatformStand = false
                    if hum.FloorMaterial ~= Enum.Material.Air and root and root.Parent and math.abs(root.AssemblyLinearVelocity.Y) < 2.5 then
                        break
                    end
                    task.wait(0.03)
                end
                if hum and hum.Parent and root and root.Parent then
                    hum:MoveTo(root.Position)
                end
            end
        end
    end

    local function walkToLootOnFoot(targetPos, acceptDist, maxWaitSec)
        ensureFlyingDisabledForCollect(true)
        local hum = getHumanoid()
        local root = getRoot()
        if not (hum and root and hum.Health > 0 and targetPos) then return false end
        local stopAt = os.clock() + (maxWaitSec or 2.4)
        local lastProgPos = root.Position
        local lastProgT = os.clock()
        local lastMoveFire = 0
        local tol = acceptDist or 3.6
        while State.Running and State.Enabled and os.clock() < stopAt do
            hum = getHumanoid()
            root = getRoot()
            if not (hum and root and hum.Health > 0) then break end
            if isHealthLow() or isPoliceThreatActive(targetPos) then break end
            if (targetPos - root.Position).Magnitude <= tol then
                pcall(function() hum:MoveTo(root.Position) end)
                return true
            end
            local nowT = os.clock()
            if (nowT - lastMoveFire) >= 0.22 then
                lastMoveFire = nowT
                pcall(function() hum:MoveTo(targetPos) end)
            end
            local flatMove = Vector3.new(root.Position.X - lastProgPos.X, 0, root.Position.Z - lastProgPos.Z).Magnitude
            if flatMove >= 0.4 then
                lastProgPos = root.Position
                lastProgT = nowT
            elseif (nowT - lastProgT) >= 0.26 then
                lastProgT = nowT
                lastProgPos = root.Position
                pcall(function() hum.Jump = true end)
            end
            task.wait(0.04)
        end
        if hum and hum.Parent and root and root.Parent then
            pcall(function() hum:MoveTo(root.Position) end)
            return (targetPos - root.Position).Magnitude <= (tol + 0.6)
        end
        return false
    end

    ensureFlyingDisabledForCollect(true)
    equipFists()

    local function tryFlyOverLootDebris(targetPos)
        local char = LocalPlayer.Character
        local root = getRoot()
        local hum = getHumanoid()
        if not (char and root and hum and hum.Health > 0 and targetPos) then return false end
        local rp = makeNavRaycastParams(char)
        local curPos = root.Position
        local ceilAtCur = Workspace:Raycast(curPos + Vector3.new(0, 1.0, 0), Vector3.new(0, 14.0, 0), rp)
        local maxUp = ceilAtCur and math.max(2.4, ceilAtCur.Distance - 2.3) or 8.0
        local baseY = math.max(curPos.Y, targetPos.Y + 2.2)

        local flatVec = Vector3.new(targetPos.X - curPos.X, 0, targetPos.Z - curPos.Z)
        local dirUnit = (flatVec.Magnitude > 0.2) and flatVec.Unit or Vector3.new(0, 0, 1)
        local sideVec = Vector3.new(-dirUnit.Z, 0, dirUnit.X)
        local destCandidates = {
            targetPos,
            targetPos - dirUnit * math.min(1.4, flatVec.Magnitude * 0.28),
            targetPos + sideVec * 1.5,
            targetPos - sideVec * 1.5,
            targetPos - dirUnit * math.min(2.6, flatVec.Magnitude * 0.48),
        }

        for _, destBase in ipairs(destCandidates) do
            for _, lift in ipairs({ 2.4, 3.2, 4.2, 5.4 }) do
                local flightY = baseY + lift
                local needUp = flightY - curPos.Y
                if needUp <= maxUp and not Workspace:Raycast(curPos + Vector3.new(0, 0.8, 0), Vector3.new(0, math.max(0.8, needUp + 1.5), 0), rp) then
                    local upP = Vector3.new(curPos.X, flightY, curPos.Z)
                    local overP = Vector3.new(destBase.X, flightY, destBase.Z)
                    local floorHit = Workspace:Raycast(overP + Vector3.new(0, 0.5, 0), Vector3.new(0, -14.0, 0), rp)
                    local landY = targetPos.Y + 2.2
                    if floorHit and floorHit.Position.Y <= (targetPos.Y + 2.2) then
                        landY = math.max(landY, floorHit.Position.Y + 2.5)
                    end
                    landY = math.min(flightY - 0.3, landY)
                    if not sweepBoxHit(upP, overP, 1.4, 2.6, rp, 0) then
                        local landP = Vector3.new(destBase.X, landY, destBase.Z)
                        setPhase("Flying over ATM debris to loot...")
                        local okHop = alignMoveCharWaypoints(char, root, hum, { upP, overP, landP }, 22, false, rp)
                        if okHop then
                            return true
                        end
                    end
                end
            end
        end
        return false
    end

    local function bumpCollectDeadline()
        local ext = os.clock() + 20
        if ext > deadline then
            deadline = math.min(hardDeadline, ext)
        end
    end

    local function findBestAtmCollectTarget(hrpPos)
        local now = os.clock()
        local bestInst, bestCode, bestPos, bestScore = nil, nil, nil, math.huge
        local anyOnCooldown = false

        local function consider(inst, code, priorityBias)
            if not code then return end
            if not isStillCollectable(inst, code) then return end
            local pos = getCollectInstPos(inst)
            if not pos then return end
            local d = (pos - hrpPos).Magnitude
            if centerPos and (pos - centerPos).Magnitude > 65 and d > 24 then return end
            local cd = failCooldown[inst]
            if cd and now < cd then
                anyOnCooldown = true
                return
            end
            local score = d - (priorityBias or 0)
            if score < bestScore then
                bestScore = score
                bestInst = inst
                bestCode = code
                bestPos = pos
            end
        end

        if InteractCodes.money and not isPolice then
            for _, inst in ipairs(CollectionService:GetTagged("Money Collect Interactable")) do
                consider(inst, InteractCodes.money, 1.5)
            end
        end
        if InteractCodes.items and not isPolice then
            for _, inst in ipairs(CollectionService:GetTagged("Item Collect Interactable")) do
                consider(inst, InteractCodes.items, 0.5)
            end
        end
        if InteractCodes.moneyDrop then
            for _, inst in ipairs(CollectionService:GetTagged("Money Drop Interactable")) do
                if isPolice or inst.Name == LocalPlayer.Name or (centerPos and getCollectInstPos(inst) and (getCollectInstPos(inst) - centerPos).Magnitude <= 60) then
                    consider(inst, InteractCodes.moneyDrop, 2.0)
                end
            end
        end
        if InteractCodes.itemDrop then
            for _, inst in ipairs(CollectionService:GetTagged("Item Drop Interactable")) do
                if isPolice or inst.Name == LocalPlayer.Name or inst.Name == inst:GetAttribute("ItemName") or (centerPos and getCollectInstPos(inst) and (getCollectInstPos(inst) - centerPos).Magnitude <= 60) then
                    consider(inst, InteractCodes.itemDrop, 1.0)
                end
            end
        end

        if not bestInst then
            local spawned = Workspace:FindFirstChild("Spawned")
            local atmFolder = spawned and spawned:FindFirstChild("AtmRobbery")
            if atmFolder then
                local fallbackCode = InteractCodes.money or InteractCodes.items or InteractCodes.moneyDrop
                for _, desc in ipairs(atmFolder:GetDescendants()) do
                    if not failCooldown[desc] and isCollectableAtmLootFallback(desc) then
                        local pos = getCollectInstPos(desc)
                        if pos and (not centerPos or (pos - centerPos).Magnitude <= 60) then
                            local nm = string.lower(desc.Name)
                            local c = (string.find(nm, "item", 1, true) and InteractCodes.items) or fallbackCode
                            consider(desc, c, 0.2)
                        end
                    end
                end
            end
        end

        return bestInst, bestCode, bestPos, anyOnCooldown
    end

    while State.Running and State.Enabled and os.clock() < deadline do
        if isHealthLow() then return collectedAny end
        local root = getRoot()
        local hum = getHumanoid()
        if not root or not hum or hum.Health <= 0 then break end

        local inst, code, pos, anyOnCooldown = findBestAtmCollectTarget(root.Position)
        if not inst or not code or not pos then
            if anyOnCooldown then
                emptyStreak = 0
                task.wait(0.20)
            elseif collectedAny then
                emptyStreak = emptyStreak + 1
                if emptyStreak >= 10 then break end
                task.wait(0.25)
            else
                task.wait(0.25)
            end
            continue
        end
        emptyStreak = 0

        if isPoliceNearPos(pos) then
            setPhase("Police nearby! Aborting collect.")
            return collectedAny
        end

        local collectRange = math.max(12, State.CollectRange or 16)
        local isRetry = debrisRetry[inst]
        debrisRetry[inst] = nil

        ensureFlyingDisabledForCollect(false)

        if (pos - root.Position).Magnitude > 4.0 or isRetry then
            walkToLootOnFoot(pos, isRetry and 3.0 or 3.8, 2.2)
            root = getRoot()
            if not root then break end
            pos = getCollectInstPos(inst) or pos
        end

        if (pos - root.Position).Magnitude > 4.6 then
            local charNow = LocalPlayer.Character
            local rpLoot = charNow and makeNavRaycastParams(charNow) or nil
            local flatLootDist = Vector3.new(pos.X - root.Position.X, 0, pos.Z - root.Position.Z).Magnitude
            local debrisBlocked = rpLoot and flatLootDist > 3.5 and flatLootDist <= 24
                and sweepBoxHit(root.Position + Vector3.new(0, -0.4, 0), Vector3.new(pos.X, root.Position.Y - 0.4, pos.Z), 2.0, 2.8, rpLoot, 0)

            if isRetry or debrisBlocked or (pos - root.Position).Magnitude > 5.0 then
                tryFlyOverLootDebris(pos)
                ensureFlyingDisabledForCollect(true)
                root = getRoot()
                if not root then break end
                pos = getCollectInstPos(inst) or pos
                if (pos - root.Position).Magnitude > 4.6 then
                    walkToLootOnFoot(pos, 3.2, 1.8)
                    root = getRoot()
                    if not root then break end
                    pos = getCollectInstPos(inst) or pos
                end
            end
        end

        if isPoliceThreatActive(pos) or isHealthLow() then
            if isPoliceThreatActive(pos) then
                setPhase("Police detected! Returning to car...")
            end
            return collectedAny
        end

        ensureFlyingDisabledForCollect(true)

        local okStart = pcall(function()
            autoCollect:FireServer(inst, code, "start")
        end)
        if not okStart then
            debrisRetry[inst] = true
            failCooldown[inst] = os.clock() + 1.0
            task.wait(0.08)
            continue
        end

        local waitStart = os.clock()
        local aborted = false
        local abortPolice = false
        while State.Running and State.Enabled and (os.clock() - waitStart) < 2.48 do
            if not isStillCollectable(inst, code) then
                collectedAny = true
                bumpCollectDeadline()
                aborted = true
                break
            end
            local humNow = getHumanoid()
            local rootNow = getRoot()
            local posNow = getCollectInstPos(inst)
            if isPoliceThreatActive(posNow) then
                aborted = true
                abortPolice = true
                break
            end
            if not (humNow and humNow.Health > 0 and not isHealthLow() and rootNow and posNow)
                or (posNow - rootNow.Position).Magnitude > (collectRange + 1.8) then
                aborted = true
                break
            end
            task.wait(0.03)
        end

        if State.Running and State.Enabled and not aborted and isStillCollectable(inst, code) then
            pcall(function()
                autoCollect:FireServer(inst, code, "stop")
            end)
            local confirmDead = os.clock() + 0.35
            while State.Running and State.Enabled and os.clock() < confirmDead do
                if not isStillCollectable(inst, code) then
                    collectedAny = true
                    bumpCollectDeadline()
                    break
                end
                task.wait(0.02)
            end
            if isStillCollectable(inst, code) then
                debrisRetry[inst] = true
                failCooldown[inst] = os.clock() + 0.9
            else
                collectedAny = true
                bumpCollectDeadline()
            end
        else
            if not isStillCollectable(inst, code) then
                collectedAny = true
                bumpCollectDeadline()
            else
                pcall(function()
                    autoCollect:FireServer(inst, code, "cancel")
                end)
            end
            if abortPolice then
                setPhase("Police detected! Returning to car...")
                return collectedAny
            end
        end
    end

    return collectedAny
end

local function loadVisitedServers()
    local data = {}
    pcall(function()
        if isfile and readfile and isfile(State.VisitedFile) then
            local decoded = HttpService:JSONDecode(readfile(State.VisitedFile))
            if type(decoded) == "table" then
                data = decoded
            end
        end
    end)
    return data
end

local function saveVisitedServers(tbl)
    local now = os.time()
    for id, ts in pairs(tbl) do
        if type(ts) ~= "number" or (now - ts) > 3600 then
            tbl[id] = nil
        end
    end
    pcall(function()
        if writefile then
            writefile(State.VisitedFile, HttpService:JSONEncode(tbl))
        end
    end)
end

local function queueAutoExecute()
    if not State.AutoExecute then return end
    local qFn = (syn and syn.queue_on_teleport) or queue_on_teleport or (fluxus and fluxus.queue_on_teleport)
    if not qFn then return end
    pcall(function()
        qFn([[
            task.spawn(function()
                repeat task.wait(0.5) until game:IsLoaded()
                task.wait(2.5)
                loadstring(game:HttpGet("]] .. State.AutoExecUrl .. [["))()
            end)
        ]])
    end)
end

performServerHop = function()
    if os.clock() - State.LastHopAt < 5 then return end
    State.LastHopAt = os.clock()
    State.HopCount = State.HopCount + 1
    setPhase("No green ATM -> Server hopping...")
    queueAutoExecute()

    local visited = loadVisitedServers()
    if JobId and JobId ~= "" then
        visited[JobId] = os.time()
    end
    saveVisitedServers(visited)

    local candidates = {}
    local fallback = {}
    local cursor = nil
    for _ = 1, 5 do
        local url = string.format(
            "https://games.roblox.com/v1/games/%d/servers/Public?sortOrder=Desc&limit=100%s",
            PlaceId,
            cursor and ("&cursor=" .. HttpService:UrlEncode(cursor)) or ""
        )
        local ok, res = pcall(function()
            return HttpService:JSONDecode(game:HttpGet(url))
        end)
        if not ok or not res or not res.data then break end
        for _, srv in ipairs(res.data) do
            if srv.id and srv.id ~= JobId and type(srv.playing) == "number" and type(srv.maxPlayers) == "number" then
                if srv.playing >= 8 and (srv.maxPlayers - srv.playing) >= 4 then
                    if not visited[srv.id] then
                        table.insert(candidates, srv)
                    else
                        table.insert(fallback, srv)
                    end
                end
            end
        end
        if #candidates >= 10 or not res.nextPageCursor then break end
        cursor = res.nextPageCursor
    end

    local pool = (#candidates > 0) and candidates or fallback
    if #pool == 0 then
        pcall(function() TeleportService:Teleport(PlaceId, LocalPlayer) end)
        return
    end
    local chosen = pool[math.random(1, #pool)]
    visited[chosen.id] = os.time()
    saveVisitedServers(visited)
    if not pcall(function()
        TeleportService:TeleportToPlaceInstance(PlaceId, chosen.id, LocalPlayer)
    end) then
        pcall(function() TeleportService:Teleport(PlaceId, LocalPlayer) end)
    end
end

local function prepareSafeHop()
    local function getCurrentEntityPos()
        local veh = getOwnVehicle()
        if veh and veh.PrimaryPart then
            local hum = getHumanoid()
            local ds = veh:FindFirstChild("DriveSeat")
            if hum and ds and hum.SeatPart == ds then
                return veh.PrimaryPart.Position
            end
        end
        local root = getRoot()
        return root and root.Position or nil
    end

    local function isAtTargetSpot(targetPos, maxDist)
        local p = getCurrentEntityPos()
        if not p then return false end
        return (p - targetPos).Magnitude <= (maxDist or 30)
    end

    local function flyUntilAtSpot(targetPos, labelText, maxAttempts, requireWanted)
        local tries = 0
        while State.Running and State.Enabled and (tries < (maxAttempts or 4)) do
            if isHealthLow() then
                ensureSeatedInCar(12)
                if not waitUntilHealthRecovered() then return "aborted" end
            end
            if requireWanted and not isPlayerWanted() then
                return "cleared"
            end
            if isAtTargetSpot(targetPos, 32) then
                return "ok"
            end
            tries = tries + 1
            if tries == 1 then
                setPhase(labelText)
            else
                setPhase(string.format("Not at spot -> Retry %d...", tries))
            end
            local okFly = flyVehicleTo(targetPos, isPoliceThreatActive() and 0 or nil)
            task.wait(0.25)
            if okFly and isAtTargetSpot(targetPos, 35) then
                return "ok"
            end
            if not isAtTargetSpot(targetPos, 35) then
                ensureSeatedInCar(12)
                task.wait(0.35)
            end
        end
        return isAtTargetSpot(targetPos, 40) and "ok" or "failed"
    end

    if isPlayerWanted() then
        while State.Running and State.Enabled and isPlayerWanted() do
            if isHealthLow() then
                ensureSeatedInCar(12)
                if not waitUntilHealthRecovered() then return end
            end
            if not isAtTargetSpot(WANTED_WAIT_POS, 42) then
                local flyRes = flyUntilAtSpot(WANTED_WAIT_POS, "Wanted! Flying to wait position...", 4, true)
                if flyRes == "lowhp" or not State.Running or not State.Enabled then
                    return
                end
                if flyRes == "cleared" or not isPlayerWanted() then
                    break
                end
            end
            local rem = getWantedSecondsRemaining()
            local timeStr = rem and formatWantedTime(rem) or "waiting"
            State.Phase = string.format("Wanted (%s) @ wait position", timeStr)
            task.wait(0.5)
        end
        if not State.Running or not State.Enabled then return end
        setPhase("Wanted cleared! Waiting 3s...")
        task.wait(3)
        performServerHop()
    else
        local flyRes = flyUntilAtSpot(SAFE_HOP_POS, "Not wanted! Flying to safe position...", 4, false)
        if flyRes == "lowhp" or not State.Running or not State.Enabled then return end
        setPhase("Not wanted -> Server hopping...")
        performServerHop()
    end
end

local BANK_POS_1_ROOF = Vector3.new(-1192, 61, 3157)
local BANK_POS_2_EDGE = Vector3.new(-1192, 64, 3212)
local BANK_POS_3_LAND = Vector3.new(-1192, 7, 3212)
local BANK_POS_4_ENTRANCE = Vector3.new(-1167, 7, 3212)
local BANK_POS_5_DOOR = Vector3.new(-1168, 9, 3180)
local BANK_POS_6_HALL = Vector3.new(-1171, 9, 3160)
local BANK_ATM_1_FRONT = Vector3.new(-1180, 9, 3165)
local BANK_ATM_2_FRONT = Vector3.new(-1180, 9, 3155)

local HOSP_POS_1_ROOF = Vector3.new(-218, 58.5, 1132)
local HOSP_POS_2_EDGE = Vector3.new(-260, 59.5, 1139)
local HOSP_POS_2_DROP = Vector3.new(-260, 7, 1139)
local HOSP_POS_3_LAND = Vector3.new(-260, 7, 1112)
local HOSP_POS_4_DOOR = Vector3.new(-241, 8, 1112)
local HOSP_POS_5_ATM = Vector3.new(-225, 8, 1110)

local GAR_POS_1_ROOF = Vector3.new(-1384, 22.5, 3746)
local GAR_POS_2_EDGE = Vector3.new(-1413, 25, 3749)
local GAR_POS_3_DOOR1 = Vector3.new(-1411, 7, 3745)
local GAR_POS_4_TOP = Vector3.new(-1387, 7, 3747)
local GAR_POS_5_S1 = Vector3.new(-1388, 1, 3771)
local GAR_POS_6_S2 = Vector3.new(-1397, 1, 3770)
local GAR_POS_7_S3 = Vector3.new(-1396, -7, 3751)
local GAR_POS_8_S4 = Vector3.new(-1386, -7, 3752)
local GAR_POS_9_S5 = Vector3.new(-1386, -14, 3771)
local GAR_POS_10_S6 = Vector3.new(-1396, -14, 3771)
local GAR_POS_11_B1 = Vector3.new(-1396, -22, 3751)
local GAR_POS_12_B2 = Vector3.new(-1381, -22, 3750)
local GAR_POS_13_DOOR2 = Vector3.new(-1381, -22, 3744)
local GAR_POS_14_HALL = Vector3.new(-1381, -22, 3731)
local GAR_POS_15_ATM = Vector3.new(-1338, -22, 3730)

local function moveAlongWaypointsExact(waypoints, keepGrounded, speed)
    local char = getCharacter()
    local hum = getHumanoid()
    local hrp_ = getRoot()
    if not (char and hum and hrp_) then return false end
    local rp = makeNavRaycastParams(char)
    return alignMoveCharWaypoints(char, hrp_, hum, waypoints, 22, keepGrounded, rp, true)
end

local function waitSecondsAbortOnThreat(sec, atmPos)
    local endT = os.clock() + (sec or 0)
    while State.Running and State.Enabled and os.clock() < endT do
        if isHealthLow() then
            return "lowhp"
        end
        if isPoliceThreatActive(atmPos) then
            return "police"
        end
        task.wait(0.08)
    end
    return "ok"
end

local function markAtmFailed(atmInst)
    if not atmInst then return end
    State.AtmFailCounts = State.AtmFailCounts or {}
    local c = (State.AtmFailCounts[atmInst] or 0) + 1
    State.AtmFailCounts[atmInst] = c
    State.SkippedAtms[atmInst] = (c >= 2) and true or (os.clock() + 40)
end

local function robCustomRoofRouteAtm(atmEntry, cfg)
    local atm = atmEntry.inst
    local atmPos = atmEntry.pos
    if not atm or not atm.Parent then return false end
    if not hasInventoryItem("Bomb") then return false end

    setPhase(string.format("Flying to %s roof...", cfg.label))
    if not flyVehicleTo(cfg.roofParkPos) then
        markAtmFailed(atm)
        return false
    end

    if isHealthLow() then
        setPhase(string.format("Low HP (<= %d) -> Returning to car...", State.MinHealth))
        return false
    end
    if isPoliceThreatActive(atmPos) then
        setPhase(string.format("Police near %s ATM -> Next ATM", cfg.label))
        State.SkippedAtms[atm] = os.clock() + 60
        return false
    end

    local function leaveFromDoorOnly()
        State.EscapingToCar = true
        moveAlongWaypointsExact(cfg.leaveFromDoorWps, true, 34)
        local vehTop = getOwnVehicle()
        local dsTop = vehTop and vehTop:FindFirstChild("DriveSeat")
        if dsTop and dsTop.Position.Y >= (cfg.roofEdgePos.Y - 12) then
            moveAlongWaypointsExact({ cfg.roofEdgePos }, false, 36)
        end
        State.EscapingToCar = false
        setPhase("Locating car -> Sitting in DriveSeat...")
        ensureSeatedInCar(15)
    end

    local function leaveToRoof()
        State.EscapingToCar = true
        moveAlongWaypointsExact(cfg.safeSpotWps, true, 32)
        task.wait(cfg.secondDoorWaitSec or cfg.doorWaitSec)
        if cfg.leaveStairWps then
            moveAlongWaypointsExact(cfg.leaveStairWps, true, 30)
            task.wait(cfg.doorWaitSec)
        end
        moveAlongWaypointsExact(cfg.leaveFromDoorWps, true, 34)
        local vehTop = getOwnVehicle()
        local dsTop = vehTop and vehTop:FindFirstChild("DriveSeat")
        if dsTop and dsTop.Position.Y >= (cfg.roofEdgePos.Y - 12) then
            moveAlongWaypointsExact({ cfg.roofEdgePos }, false, 36)
        end
        State.EscapingToCar = false
        setPhase("Locating car -> Sitting in DriveSeat...")
        ensureSeatedInCar(15)
    end

    exitVehicle()
    setPhase(string.format("Dropping down from %s roof...", cfg.label))
    moveAlongWaypointsExact({ cfg.roofEdgePos }, false, 34)
    if cfg.dropGroundPos then
        moveAlongWaypointsExact({ cfg.dropGroundPos }, false, 36)
        moveAlongWaypointsExact({ cfg.landPos }, true, 34)
    else
        moveAlongWaypointsExact({ cfg.landPos }, false, 36)
    end
    if cfg.approachDoorWps and #cfg.approachDoorWps > 0 then
        moveAlongWaypointsExact(cfg.approachDoorWps, true, 34)
    end
    setPhase(string.format("Waiting %.1fs at %s door...", cfg.doorWaitSec, cfg.label))
    local doorStatus = waitSecondsAbortOnThreat(cfg.doorWaitSec, atmPos)
    if doorStatus == "lowhp" then
        setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
        leaveFromDoorOnly()
        return false
    elseif doorStatus == "police" then
        setPhase(string.format("Police near %s -> Returning to car!", cfg.label))
        State.SkippedAtms[atm] = os.clock() + 60
        leaveFromDoorOnly()
        return false
    end

    if cfg.stairSteps and #cfg.stairSteps > 0 then
        setPhase(string.format("Walking %s stairs...", cfg.label))
        moveAlongWaypointsExact(cfg.stairSteps, true, 30)
        if cfg.secondDoorWaitSec and cfg.secondDoorWaitSec > 0 then
            setPhase(string.format("Waiting %.1fs at lower door...", cfg.secondDoorWaitSec))
            local door2Status = waitSecondsAbortOnThreat(cfg.secondDoorWaitSec, atmPos)
            if door2Status == "lowhp" then
                setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
                leaveToRoof()
                return false
            elseif door2Status == "police" then
                setPhase(string.format("Police near %s -> Returning to car!", cfg.label))
                State.SkippedAtms[atm] = os.clock() + 60
                leaveToRoof()
                return false
            end
        end
    end

    local anyGotCash = false
    while State.Running and State.Enabled do
        setPhase(string.format("Walking to %s ATM...", cfg.label))
        moveAlongWaypointsExact(cfg.toAtmWps, true, 30)

        if isHealthLow() then
            setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
            leaveToRoof()
            return anyGotCash
        end
        if isPoliceThreatActive(atmPos) then
            setPhase(string.format("Police near %s ATM -> Returning to car!", cfg.label))
            State.SkippedAtms[atm] = os.clock() + 60
            leaveToRoof()
            return anyGotCash
        end

        if classifyAtmColor(atm) ~= "green" then
            setPhase(string.format("%s ATM is red -> Leaving", cfg.label))
            State.SkippedAtms[atm] = true
            break
        end

        setPhase(string.format("Placing bomb on %s ATM...", cfg.label))
        if not equipAndPlaceBomb(atmPos) then
            if isHealthLow() then
                setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
                leaveToRoof()
                return anyGotCash
            end
            if isPoliceThreatActive(atmPos) then
                setPhase(string.format("Police near %s -> Returning to car!", cfg.label))
                State.SkippedAtms[atm] = os.clock() + 60
                leaveToRoof()
                return anyGotCash
            end
            setPhase("Failed to place bomb")
            markAtmFailed(atm)
            break
        end
        if isHealthLow() then
            setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
            leaveToRoof()
            return anyGotCash
        end
        if isPoliceThreatActive(atmPos) then
            setPhase(string.format("Police near %s -> Returning to car!", cfg.label))
            State.SkippedAtms[atm] = os.clock() + 60
            leaveToRoof()
            return anyGotCash
        end

        setPhase(string.format("Moving to %s safe spot...", cfg.label))
        moveAlongWaypointsExact(cfg.safeSpotWps, true, 32)
        task.wait(0.25)

        if isHealthLow() then
            setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
            leaveToRoof()
            if Remotes.bomb then pcall(function() Remotes.bomb:FireServer() end) end
            return anyGotCash
        end
        if isPoliceThreatActive(atmPos) then
            setPhase(string.format("Police detected! Returning to car..."))
            State.SkippedAtms[atm] = os.clock() + 60
            leaveToRoof()
            if Remotes.bomb then pcall(function() Remotes.bomb:FireServer() end) end
            return anyGotCash
        end

        setPhase("Detonating bomb...")
        if Remotes.bomb then
            pcall(function() Remotes.bomb:FireServer() end)
        end
        local detStatus = waitSecondsAbortOnThreat(State.BombWaitSeconds, atmPos)
        if detStatus == "lowhp" then
            setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
            leaveToRoof()
            return anyGotCash
        elseif detStatus == "police" then
            setPhase("Police detected! Aborting & returning to car...")
            State.SkippedAtms[atm] = os.clock() + 60
            leaveToRoof()
            return anyGotCash
        end

        setPhase(string.format("Collecting cash at %s ATM...", cfg.label))
        moveAlongWaypointsExact(cfg.collectWps, true, 32)
        if isPoliceThreatActive(atmPos) then
            setPhase("Police detected! Returning to car...")
            State.SkippedAtms[atm] = os.clock() + 60
            leaveToRoof()
            return anyGotCash
        end
        local gotCash = collectNearbyAtmMoney(atmPos, 20)
        if isPoliceThreatActive(atmPos) then
            setPhase("Police detected! Returning to car...")
            State.SkippedAtms[atm] = os.clock() + 60
            leaveToRoof()
            return anyGotCash
        end
        if isHealthLow() then
            setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
            State.SkippedAtms[atm] = os.clock() + 60
            leaveToRoof()
            return anyGotCash
        end

        State.SkippedAtms[atm] = true
        if gotCash then
            anyGotCash = true
            State.RobbedCount = State.RobbedCount + 1
            setPhase(string.format("%s ATM robbed!", cfg.label))
        else
            setPhase(string.format("%s ATM done", cfg.label))
        end

        local nextBankAtm = nil
        if cfg.label == "Bank" and not isPoliceThreatActive(atmPos) then
            local remAtms = scanAtms()
            for _, candE in ipairs(remAtms) do
                if candE.inst ~= atm and isBankAtmPos(candE.pos) and classifyAtmColor(candE.inst) == "green" and not isPoliceNearPos(candE.pos) then
                    nextBankAtm = candE
                    break
                end
            end
        end
        if nextBankAtm and hasInventoryItem("Bomb") then
            atm = nextBankAtm.inst
            atmPos = nextBankAtm.pos
            local tf2 = (atmPos.Z > 3160) and BANK_ATM_1_FRONT or BANK_ATM_2_FRONT
            cfg.toAtmWps = { tf2 }
            cfg.collectWps = { BANK_POS_6_HALL, tf2 }
            setPhase("Next Bank ATM free -> Robbing #2...")
        elseif nextBankAtm and not hasInventoryItem("Bomb") then
            setPhase("2nd Bank ATM free -> Buying bomb...")
            leaveToRoof()
            if State.AutoSell then
                sellLootAtDealer()
            end
            if buyBombAtDealer(1) and ensureSeatedInCar(10) and not isPoliceNearPos(nextBankAtm.pos) and classifyAtmColor(nextBankAtm.inst) == "green" then
                local tf2 = (nextBankAtm.pos.Z > 3160) and BANK_ATM_1_FRONT or BANK_ATM_2_FRONT
                cfg.toAtmWps = { tf2 }
                cfg.collectWps = { BANK_POS_6_HALL, tf2 }
                return robCustomRoofRouteAtm(nextBankAtm, cfg)
            end
            return anyGotCash
        else
            break
        end
    end

    leaveToRoof()
    if State.AutoSell then
        sellLootAtDealer()
    end
    return anyGotCash
end

local function robBankAtm(atmEntry)
    local targetFront = (atmEntry.pos.Z > 3160) and BANK_ATM_1_FRONT or BANK_ATM_2_FRONT
    return robCustomRoofRouteAtm(atmEntry, {
        label = "Bank",
        roofParkPos = BANK_POS_1_ROOF,
        roofEdgePos = BANK_POS_2_EDGE,
        landPos = BANK_POS_3_LAND,
        approachDoorWps = { BANK_POS_4_ENTRANCE, BANK_POS_5_DOOR },
        doorWaitSec = 0.2,
        toAtmWps = { BANK_POS_6_HALL, targetFront },
        safeSpotWps = { BANK_POS_6_HALL, BANK_POS_5_DOOR },
        collectWps = { BANK_POS_6_HALL, targetFront },
        leaveFromDoorWps = { BANK_POS_4_ENTRANCE, BANK_POS_3_LAND },
    })
end

local function robHospitalAtm(atmEntry)
    return robCustomRoofRouteAtm(atmEntry, {
        label = "Hospital",
        roofParkPos = HOSP_POS_1_ROOF,
        roofEdgePos = HOSP_POS_2_EDGE,
        dropGroundPos = HOSP_POS_2_DROP,
        landPos = HOSP_POS_3_LAND,
        approachDoorWps = { HOSP_POS_4_DOOR },
        doorWaitSec = 0.2,
        toAtmWps = { HOSP_POS_5_ATM },
        safeSpotWps = { HOSP_POS_4_DOOR },
        collectWps = { HOSP_POS_5_ATM },
        leaveFromDoorWps = { HOSP_POS_3_LAND, HOSP_POS_2_DROP },
    })
end

local function robParkingGarageAtm(atmEntry)
    return robCustomRoofRouteAtm(atmEntry, {
        label = "Garage",
        roofParkPos = GAR_POS_1_ROOF,
        roofEdgePos = GAR_POS_2_EDGE,
        landPos = GAR_POS_3_DOOR1,
        approachDoorWps = {},
        doorWaitSec = 0.2,
        stairSteps = {
            GAR_POS_4_TOP,
            GAR_POS_5_S1,
            GAR_POS_6_S2,
            GAR_POS_7_S3,
            GAR_POS_8_S4,
            GAR_POS_9_S5,
            GAR_POS_10_S6,
            GAR_POS_11_B1,
            GAR_POS_12_B2,
            GAR_POS_13_DOOR2,
        },
        secondDoorWaitSec = 0.2,
        toAtmWps = { GAR_POS_14_HALL, GAR_POS_15_ATM },
        safeSpotWps = { GAR_POS_14_HALL, GAR_POS_13_DOOR2 },
        collectWps = { GAR_POS_14_HALL, GAR_POS_15_ATM },
        leaveStairWps = {
            GAR_POS_12_B2,
            GAR_POS_11_B1,
            GAR_POS_10_S6,
            GAR_POS_9_S5,
            GAR_POS_8_S4,
            GAR_POS_7_S3,
            GAR_POS_6_S2,
            GAR_POS_5_S1,
            GAR_POS_4_TOP,
            GAR_POS_3_DOOR1,
        },
        leaveFromDoorWps = {},
    })
end

local function robOneAtm(atmEntry)
    local atm = atmEntry.inst
    local atmPos = atmEntry.pos
    local atmCF = atmEntry.cf
    if not atm or not atm.Parent then return false end
    if not hasInventoryItem("Bomb") then return false end

    if isBankAtmPos(atmPos) then
        return robBankAtm(atmEntry)
    elseif isHospitalAtmPos(atmPos) then
        return robHospitalAtm(atmEntry)
    elseif isParkingGarageAtmPos(atmPos) then
        return robParkingGarageAtm(atmEntry)
    end

    if isHealthLow() then
        setPhase(string.format("Low HP (<= %d) -> Returning to car...", State.MinHealth))
        return false
    end

    if isPoliceNearPos(atmPos) then
        setPhase("Police near ATM -> Next ATM")
        State.SkippedAtms[atm] = os.clock() + 60
        return false
    end

    local parkPos, frontPos, safePos = computeAtmParkAndStandSpots(atmPos, atmCF)

    setPhase("Flying to ATM (safe park)...")
    if not flyVehicleTo(parkPos, isPoliceThreatActive() and 0 or nil) then
        markAtmFailed(atm)
        return false
    end

    if isHealthLow() then
        setPhase(string.format("Low HP (<= %d) -> Returning to car...", State.MinHealth))
        return false
    end
    if isPoliceThreatActive(atmPos) then
        setPhase("Police near ATM -> Next ATM")
        State.SkippedAtms[atm] = os.clock() + 60
        return false
    end

    exitVehicle()
    local outboundTrail = {}
    local carExitRoot = getRoot()
    if carExitRoot then
        outboundTrail[1] = { pos = carExitRoot.Position, grounded = true }
    end

    local function returnToCarSameWay(timeoutSec)
        activeBreadcrumbTrail = nil
        local prevEsc = State.EscapingToCar
        State.EscapingToCar = true
        setPhase("Returning same way to car...")

        local char = getCharacter()
        local hum = getHumanoid()
        local root = getRoot()
        if char and hum and root and hum.Health > 0 and #outboundTrail >= 2 then
            local rp = makeNavRaycastParams(char)
            local vehNow = getOwnVehicle()
            local dsNow = vehNow and vehNow:FindFirstChild("DriveSeat")
            local seatRp = RaycastParams.new()
            seatRp.FilterType = Enum.RaycastFilterType.Exclude
            local seatIgnore = { char }
            local vf = Workspace:FindFirstChild("Vehicles")
            if vf then table.insert(seatIgnore, vf) end
            seatRp.FilterDescendantsInstances = seatIgnore
            seatRp.IgnoreWater = true

            local function canReachCarDirect()
                local rNow = getRoot()
                if not (rNow and dsNow and dsNow.Parent) then return false end
                local d = (rNow.Position - dsNow.Position).Magnitude
                if d > 22 then return false end
                return Workspace:Raycast(rNow.Position + Vector3.new(0, 1.0, 0), dsNow.Position - rNow.Position, seatRp) == nil
            end

            local carStillAtTrailStart = dsNow and dsNow.Parent and (dsNow.Position - outboundTrail[1].pos).Magnitude <= 28
            if carStillAtTrailStart and not canReachCarDirect() then
                local startIdx = #outboundTrail
                local bestClearIdx = nil
                for idx = 1, #outboundTrail do
                    if hasClearCorridor(root.Position, outboundTrail[idx].pos, rp, 0.8) then
                        bestClearIdx = idx
                        break
                    end
                end
                if bestClearIdx then
                    startIdx = bestClearIdx
                elseif (root.Position - outboundTrail[#outboundTrail].pos).Magnitude > 6.5 then
                    walkToPos(outboundTrail[#outboundTrail].pos, 5.0, 6.0)
                end

                local idx = startIdx
                while idx >= 1 and State.Running and State.Enabled do
                    if canReachCarDirect() then break end
                    local chunkMode = outboundTrail[idx].grounded
                    local chunkWps = {}
                    while idx >= 1 and outboundTrail[idx].grounded == chunkMode do
                        table.insert(chunkWps, outboundTrail[idx].pos)
                        idx = idx - 1
                    end
                    if #chunkWps > 0 then
                        alignMoveCharWaypoints(getCharacter(), getRoot(), getHumanoid(), chunkWps, 24, chunkMode, rp)
                    end
                end
            end
        end

        local vehFound = getOwnVehicle()
        if vehFound and vehFound:FindFirstChild("DriveSeat") then
            setPhase("Locating car -> Sitting in DriveSeat...")
        end
        local seatedVeh = ensureSeatedInCar(timeoutSec or 15)
        State.EscapingToCar = prevEsc
        return seatedVeh
    end

    setPhase("Walking to ATM...")
    activeBreadcrumbTrail = outboundTrail
    local reachedFront = walkToPos(frontPos, 6.0, 7.0)
    activeBreadcrumbTrail = nil
    if not reachedFront then
        if isHealthLow() then
            setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
            State.SkippedAtms[atm] = os.clock() + 60
            returnToCarSameWay(15)
            return false
        end
        setPhase(isPoliceThreatActive(atmPos) and "Police detected -> Back to car!" or "Could not reach ATM")
        State.SkippedAtms[atm] = os.clock() + 60
        returnToCarSameWay(15)
        return false
    end

    if isHealthLow() then
        setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
        State.SkippedAtms[atm] = os.clock() + 60
        returnToCarSameWay(15)
        return false
    end
    if isPoliceThreatActive(atmPos) then
        setPhase("Police detected! Returning to car...")
        State.SkippedAtms[atm] = os.clock() + 60
        returnToCarSameWay(15)
        return false
    end

    if classifyAtmColor(atm) ~= "green" then
        setPhase("ATM is no longer green -> Skipping")
        State.SkippedAtms[atm] = true
        returnToCarSameWay(15)
        return false
    end

    setPhase("Placing bomb on ATM...")
    if not equipAndPlaceBomb(atmPos) then
        if isHealthLow() then
            setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
            returnToCarSameWay(15)
            return false
        end
        if isPoliceThreatActive(atmPos) then
            setPhase("Police detected! Returning to car...")
            State.SkippedAtms[atm] = os.clock() + 60
            returnToCarSameWay(15)
            return false
        end
        setPhase("Failed to place bomb")
        markAtmFailed(atm)
        returnToCarSameWay(15)
        return false
    end
    if isHealthLow() then
        setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
        returnToCarSameWay(15)
        return false
    end
    if isPoliceThreatActive(atmPos) then
        setPhase("Police detected! Returning to car...")
        State.SkippedAtms[atm] = os.clock() + 60
        returnToCarSameWay(15)
        return false
    end

    setPhase("Moving to safe distance...")
    walkToPos(safePos, 7.5, 6.0)
    task.wait(0.25)

    if isHealthLow() then
        setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
        State.SkippedAtms[atm] = os.clock() + 60
        returnToCarSameWay(15)
        if Remotes.bomb then pcall(function() Remotes.bomb:FireServer() end) end
        return false
    end
    if isPoliceThreatActive(atmPos) then
        setPhase("Police detected! Returning to car...")
        State.SkippedAtms[atm] = os.clock() + 60
        returnToCarSameWay(15)
        if Remotes.bomb then pcall(function() Remotes.bomb:FireServer() end) end
        return false
    end

    setPhase("Detonating bomb...")
    if Remotes.bomb then
        pcall(function() Remotes.bomb:FireServer() end)
    end
    local detWaitRes = waitSecondsAbortOnThreat(State.BombWaitSeconds, atmPos)

    if detWaitRes == "lowhp" or isHealthLow() then
        setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
        State.SkippedAtms[atm] = os.clock() + 60
        returnToCarSameWay(15)
        return false
    end
    if detWaitRes == "police" or isPoliceThreatActive(atmPos) then
        setPhase("Police detected! Returning to car...")
        State.SkippedAtms[atm] = os.clock() + 60
        returnToCarSameWay(15)
        return false
    end

    setPhase("Walking back to collect cash...")
    walkToPos(frontPos, 6.5, 7.0)
    if isHealthLow() then
        setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
        returnToCarSameWay(15)
        return false
    end
    if isPoliceThreatActive(atmPos) then
        setPhase("Police detected! Returning to car...")
        State.SkippedAtms[atm] = os.clock() + 60
        returnToCarSameWay(15)
        return false
    end
    local gotCash = collectNearbyAtmMoney(atmPos, 20)
    if isPoliceThreatActive(atmPos) then
        setPhase("Police detected! Returning to car...")
        State.SkippedAtms[atm] = os.clock() + 60
        returnToCarSameWay(15)
        return false
    end

    if isHealthLow() then
        setPhase(string.format("Low HP (<= %d) -> Returning to car!", State.MinHealth))
        State.SkippedAtms[atm] = os.clock() + 60
        returnToCarSameWay(15)
        return false
    end

    State.SkippedAtms[atm] = true
    if gotCash then
        State.RobbedCount = State.RobbedCount + 1
        setPhase("ATM robbed! Collected cash.")
    else
        setPhase("Finished ATM (no cash detected)")
    end

    if State.AutoSell and #getSellableItems() > 0 then
        local dPos = findNearestDealerPos()
        local curR = getRoot()
        if curR and (curR.Position - dPos).Magnitude <= 90 and math.abs(curR.Position.Y - dPos.Y) <= 14 then
            sellLootAtDealer()
        end
    end

    returnToCarSameWay(15)
    if State.AutoSell then
        sellLootAtDealer()
    end
    return gotCash
end

local function mainLoopStep()
    if State.Busy or not State.Enabled then return end
    if isHealthLow() then
        State.Busy = true
        pcall(waitUntilHealthRecovered)
        State.Busy = false
        return
    end
    State.Busy = true
    local ok, err = pcall(function()
        if not hasInventoryItem("Bomb") then
            local dPos = findNearestDealerPos()
            local curR = getRoot()
            local rpLoop = makeNavRaycastParams(getCharacter())
            if curR and (curR.Position - dPos).Magnitude <= 36 and math.abs(curR.Position.Y - dPos.Y) <= 10
                and hasClearCorridor(curR.Position, dPos + Vector3.new(0, 2.5, 0), rpLoop, 1.0) then
                if not buyBombAtDealer() then
                    task.wait(1.5)
                    return
                end
            end
        end

        if not ensureSeatedInCar(10) then
            return
        end

        if not hasInventoryItem("Bomb") then
            if not buyBombAtDealer() then
                task.wait(1.5)
                return
            end
            ensureSeatedInCar(8)
        end

        setPhase("Scanning for green ATM...")
        local nowT = os.clock()
        local hasTimedSkips = false
        for k, v in pairs(State.SkippedAtms) do
            if type(v) == "number" then
                if nowT >= v or not k or not k.Parent then
                    State.SkippedAtms[k] = nil
                else
                    hasTimedSkips = true
                end
            elseif not k or not k.Parent then
                State.SkippedAtms[k] = nil
            end
        end

        local greenAtms, greenCnt, redCnt, unknownCount, unknownList = scanAtms()
        if State.SkipPoliceNear and #greenAtms > 0 then
            local safeAtms = {}
            for _, entry in ipairs(greenAtms) do
                if isPoliceNearPos(entry.pos) then
                    State.SkippedAtms[entry.inst] = os.clock() + 60
                else
                    table.insert(safeAtms, entry)
                end
            end
            greenAtms = safeAtms
        end
        local policeHere = isPoliceThreatActive()
        if #greenAtms == 0 and not policeHere then
            if unknownCount and unknownCount > 0 and unknownList and #unknownList > 0 then
                setPhase("Streaming unknown ATMs...")
                local unk = unknownList[1]
                local streamSpot = Vector3.new(unk.pos.X, math.max(unk.pos.Y + 4, 8), unk.pos.Z + 18)
                flyVehicleTo(streamSpot)
                task.wait(1.0)
                greenAtms, greenCnt, redCnt, unknownCount = scanAtms()
            elseif (greenCnt + redCnt + (unknownCount or 0)) < 3 then
                setPhase("Streaming city ATMs...")
                flyVehicleTo(Vector3.new(-1020, 14, 3260))
                task.wait(1.2)
                greenAtms, greenCnt, redCnt, unknownCount = scanAtms()
            end
        end

        if #greenAtms == 0 and not policeHere then
            for _ = 1, 2 do
                if isPoliceThreatActive() then break end
                task.wait(1.5)
                greenAtms, greenCnt, redCnt, unknownCount = scanAtms()
                if #greenAtms > 0 then break end
            end
        end

        if #greenAtms == 0 then
            if hasTimedSkips and (redCnt or 0) == 0 and not policeHere then
                setPhase("ATMs on temp cooldown (waiting...)")
                task.wait(8)
                return
            end
            pushLog(string.format("Hop Check: Green=%d Red=%d Unk=%d", greenCnt or 0, redCnt or 0, unknownCount or 0))
            if State.AutoServerHop then
                prepareSafeHop()
            else
                setPhase("No green ATM found (waiting...)")
                task.wait(3)
            end
            return
        end

        if isBankAtmPos(greenAtms[1].pos) and countFreeBankAtms() >= 2 and getBombCount() < 2 then
            if buyBombAtDealer(2) then
                ensureSeatedInCar(10)
            end
        end

        if #greenAtms > 0 and isPoliceThreatActive() then
            setPhase("Police detected! Escaping to next ATM...")
            State.PoliceEscapeNow = true
        end
        local robOk = robOneAtm(greenAtms[1])
        if not robOk and isPoliceThreatActive() then
            State.PoliceEscapeNow = true
        end
    end)
    if not ok then
        pushLog("Err: " .. tostring(err))
    end
    State.Busy = false
end

local Window = Library:MakeWindow({
    Name = "Aura",
    SaveConfig = false,
    LastUpdate = {
        "[+] ATM Robbery Auto Farm (Green Check & Safe Park)",
        "[+] Auto Remote Finder + Bomb Buy + Detonate + Auto Collect",
        "[+] Vehicle Max-Speed Teleport & Auto Sell at Dealer",
        "[+] Server Hop + Auto Execute Support"
    }
})

local MainTab = Window:MakeTab({ Name = "ATM Rob", Icon = "rbxassetid://10747364031" })
local SettingsTab = Window:MakeTab({ Name = "Settings", Icon = "rbxassetid://10734950309" })
local InfoTab = Window:MakeTab({ Name = "Info", Icon = "rbxassetid://101281914831085" })

MainTab:AddSection({ Name = "Live Status" })
local phasePara = MainTab:AddParagraph("Status", State.Phase)
local statsPara = MainTab:AddParagraph("Stats", "Robbed: 0 | Free ATMs: 0 | Hops: 0")

MainTab:AddSection({ Name = "Automation" })
MainTab:AddToggle({
    Name = "Auto ATM Rob",
    Default = State.Enabled,
    Flag = "AtmRobEnabled",
    Callback = function(v)
        State.Enabled = v
        setPhase(v and "Started ATM Auto Rob" or "Stopped")
        saveConfig()
    end
})

MainTab:AddToggle({
    Name = "Server Hop",
    Default = State.AutoServerHop,
    Flag = "AtmAutoHop",
    Callback = function(v)
        State.AutoServerHop = v
        saveConfig()
    end
})

SettingsTab.SubTab = "Vehicle Flight"
SettingsTab:AddSection({ Name = "Vehicle Flight" })
local antiCrashSuppressCb = false
local antiCrashToggle = SettingsTab:AddToggle({
    Name = "Anti Crash Damage",
    Default = State.AntiCrashDamage,
    Flag = "AntiCrashDamageToggle",
    Callback = function(enabled)
        if not antiCrashSuppressCb then
            State.AntiCrashDamage = enabled
            saveConfig()
        end
        local vf = Workspace:FindFirstChild("Vehicles")
        if not vf then return end
        local veh = vf:FindFirstChild(LocalPlayer.Name)
        if not veh then return end
        veh:SetAttribute("IsBeingTowed", enabled)
    end
})
State.ApplyAntiCrashUI = function(enabled)
    antiCrashSuppressCb = true
    pcall(function()
        if antiCrashToggle and type(antiCrashToggle.Set) == "function" then
            antiCrashToggle:Set(enabled)
        elseif Library and Library.Flags and Library.Flags["AntiCrashDamageToggle"] and type(Library.Flags["AntiCrashDamageToggle"].Set) == "function" then
            Library.Flags["AntiCrashDamageToggle"]:Set(enabled)
        end
    end)
    antiCrashSuppressCb = false
end

SettingsTab:AddToggle({
    Name = "Match Car Max Speed",
    Default = State.MatchCarSpeed,
    Flag = "AtmMatchCarSpeed",
    Callback = function(v)
        State.MatchCarSpeed = v
        saveConfig()
    end
})

SettingsTab:AddSlider({
    Name = "Custom Fly Speed",
    Min = 60,
    Max = 160,
    Default = State.CustomFlySpeed,
    Increment = 5,
    ValueName = "spd",
    Flag = "AtmCustomSpeed",
    Callback = function(v)
        State.CustomFlySpeed = v
        saveConfig()
    end
})

SettingsTab.SubTab = "Safety"
SettingsTab:AddSection({ Name = "Police Detection" })
SettingsTab:AddToggle({
    Name = "Police Detector (Next ATM / Hop)",
    Default = State.SkipPoliceNear,
    Flag = "AtmSkipPolice",
    Callback = function(v)
        State.SkipPoliceNear = v
        saveConfig()
    end
})

SettingsTab:AddSlider({
    Name = "Police Check Range",
    Min = 30,
    Max = 140,
    Default = State.PoliceRange,
    Increment = 5,
    ValueName = "studs",
    Flag = "AtmPoliceRange",
    Callback = function(v)
        State.PoliceRange = v
        saveConfig()
    end
})

SettingsTab:AddSection({ Name = "Health Detection" })
SettingsTab:AddToggle({
    Name = "Health Detector (Wait for Heal)",
    Default = State.HealthDetector,
    Flag = "AtmHealthDetector",
    Callback = function(v)
        State.HealthDetector = v
        saveConfig()
    end
})

SettingsTab:AddSlider({
    Name = "Min Health (Retreat)",
    Min = 10,
    Max = 95,
    Default = State.MinHealth,
    Increment = 5,
    ValueName = "HP",
    Flag = "AtmMinHealth",
    Callback = function(v)
        State.MinHealth = v
        saveConfig()
    end
})

InfoTab:AddSection({ Name = "Diagnostics" })
local infoRemPara = InfoTab:AddParagraph("Remotes", State.RemoteStatus)
local infoAtmPara = InfoTab:AddParagraph("ATMs", State.AtmStatus)
local infoCarPara = InfoTab:AddParagraph("Vehicle", State.CarStatus)

InfoTab:AddSection({ Name = "Activity Log" })
local infoLogPara = InfoTab:AddParagraph("Events", "Ready.")

Library:Init()
configReady = true
refreshAntiFallConn()
clickScreenOnce()

task.spawn(scanGameRemotes)

if type(getgenv) == "function" then
    getgenv().AuraAtmRobStop = function()
        State.Running = false
        State.Enabled = false
        manualAntiFall = false
        autoAntiFallCount = 0
        autoAntiFallUntil = 0
        refreshAntiFallConn()
        pcall(function() Library:Destroy() end)
    end
end

local function bgAtmScanTick()
    scanAtms(true)
end

task.spawn(function()
    while State.Running do
        pcall(bgAtmScanTick)
        task.wait(5.0)
    end
end)

local lastUiCarCheckT = 0
local prevPhaseStr, prevStatsStr, prevRemStr, prevAtmStr, prevCarStr, prevLogStr = "", "", "", "", "", ""

local function uiRefreshTick()
    local nowT = os.clock()
    local veh = getOwnVehicle()
    if veh then
        if State.AntiCrashDamage and veh:GetAttribute("IsBeingTowed") ~= true then
            pcall(setVehBeingTowed, veh, true)
        end
        if (nowT - lastUiCarCheckT) >= 3.0 then
            lastUiCarCheckT = nowT
            getVehicleFlySpeed(veh)
        end
    end

    if State.Phase ~= prevPhaseStr then
        prevPhaseStr = State.Phase
        phasePara:Set(prevPhaseStr)
    end
    local statsStr = string.format("Robbed: %d | Free ATMs: %d | Hops: %d", State.RobbedCount, State.FreeAtms, State.HopCount)
    if statsStr ~= prevStatsStr then
        prevStatsStr = statsStr
        statsPara:Set(statsStr)
    end
    if State.RemoteStatus ~= prevRemStr then
        prevRemStr = State.RemoteStatus
        infoRemPara:Set(prevRemStr)
    end
    if State.AtmStatus ~= prevAtmStr then
        prevAtmStr = State.AtmStatus
        infoAtmPara:Set(prevAtmStr)
    end
    if State.CarStatus ~= prevCarStr then
        prevCarStr = State.CarStatus
        infoCarPara:Set(prevCarStr)
    end
    local logStr = #State.Logs > 0 and table.concat(State.Logs, "\n") or "Ready."
    if logStr ~= prevLogStr then
        prevLogStr = logStr
        infoLogPara:Set(logStr)
    end
end

task.spawn(function()
    while State.Running do
        pcall(uiRefreshTick)
        task.wait(0.35)
    end
end)

task.spawn(function()
    while State.Running do
        if State.Enabled and not State.Busy then
            pcall(mainLoopStep)
        end
        if State.PoliceEscapeNow then
            State.PoliceEscapeNow = false
            task.wait()
        else
            task.wait(0.4)
        end
    end
end)
