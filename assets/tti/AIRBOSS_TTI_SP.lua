-- AIRBOSS DOC https://flightcontrol-master.github.io/MOOSE_DOCS_DEVELOP/Documentation/Ops.Airboss.html

--AIRBOSS SETTINGS
-- airboss_enable = true

-- airboss_enable_markzones = true

-- airboss_enable_smokezones = true

-- airboss_enable_niceguy = true

-- airboss_enable_tanker = true

-- airboss_enable_rescue_helo = true

function startCvnxRelay()
	if firstSpawnedCvnxRelay ~= true then
		timer.scheduleFunction(function() 
			Group.getByName("CVN7X Relay"):activate()
			tti.debug("AIRBOX CVNX Relay spawned")
		end, nil, timer.getTime() + 7  )
	end
	firstSpawnedCvnxRelay = true
end

function startAirbossOnCvnSpawn()

if mission_era == "modern" or mission_era == "cold_war" then
if carrierOpsTheatre == true then

if carrierCvnExist == true then

BASE:I(cloudBase) 
BASE:I(weatherVisibility )
if type(weatherVisibility) == "number" and weatherVisibility > 5 and type(cloudBase) == "number" then
    if cloudBase > 3000 then
        airbossCASE = 1
    elseif cloudBase > 1000 then
        airbossCASE = 2
    else
        airbossCASE = 3
    end
else
    airbossCASE = 3
end

if force_airboss_case == true then
airbossCASE = airboss_case_override
tti.debug("Airboss set to CASE OVERRIDE ACTIVE")
end

tti.debug("Airboss set to CASE " .. airbossCASE .. " ops.")


local airbossCVN = AIRBOSS:New("CVN-7X", "CVN-7X")

-- PML - Stash globally so startCarrierMovementHold() (below, same file) can suppress AIRBOSS's
-- PML - own "unexpected standstill" watchdog while we're intentionally holding the carrier.
tti.airbossCVN = airbossCVN

airbossCVN:SetTACAN(43, "X", "CVN")
airbossCVN:SetICLS(5, "LSO")
airbossCVN:SetLSORadio(261)
airbossCVN:SetMarshalRadio(261)
airbossCVN:SetPatrolAdInfinitum(true)
airbossCVN:SetCarrierControlledArea(45)
airbossCVN:SetStaticWeather(false)
airbossCVN:SetMenuSingleCarrier()
airbossCVN:SetRecoveryCase(1)
airbossCVN:SetMaxLandingPattern(3)
airbossCVN:SetDefaultPlayerSkill(AIRBOSS.Difficulty.NORMAL) -- other options EASY / HARD
airbossCVN:SetHandleAIOFF()
airbossCVN:SetMenuRecovery(30, carrier_wod_target_kts or 30, true)
airbossCVN:SetMenuMarkZones(airboss_enable_markzones)
airbossCVN:SetMenuSmokeZones(airboss_enable_smokezones)
airbossCVN:SetAirbossNiceGuy(airboss_enable_niceguy)
airbossCVN:SetRadioRelayMarshal("CVN7X Relay")
airbossCVN:SetRadioRelayLSO("CVN7X Relay")
airbossCVN:SetSoundfilesFolder("Airboss Soundfiles/")
--airbossCVN:Load(nil, "Greenie Board.csv")
--airbossCVN:SetAutoSave(nil, "Greenie Board.csv")

-- create fake recovery window at the end of the mission play
--local window1 = airbossCVN:AddRecoveryWindow("07:31", "23:55", 1, 0, false)
local window1 = airbossCVN:AddRecoveryWindow("07:31", "23:55", airbossCASE, 0, false)

airbossCVN:Start()
--startCvnxRelay()

if airboss_enable_tanker == true then
local carrierTanker = nil  --Ops.RecoveryTanker#RECOVERYTANKER
carrierTanker = RECOVERYTANKER:New("CVN-7X", "CVNTanker")
carrierTanker:SetTakeoffHot()
carrierTanker:SetSpeed(274) --True air speed (TAS) in knots. Default 274 knots, which results in ~250 KIAS.
carrierTanker:SetTACAN(31, "KST")
carrierTanker:SetRadio(253, "AM")
carrierTanker:SetRespawnOn()
carrierTanker:Start()
airbossCVN:SetRecoveryTanker(carrierTanker)
end

if airboss_enable_rescue_helo == true then
local RescueheloStennis=RESCUEHELO:New(UNIT:FindByName("CVN-7X"), "CVNRescue")
RescueheloStennis:SetTakeoffHot()
RescueheloStennis:Start()
end

env.info('Airboss Script Loaded... OK')
--trigger.action.outText("AIRBOSS scripts Loaded...", 10)
-- ADD TO CONFIG FILE
-- airboss_enable_markzones = true
-- airboss_enable_smokezones = true
-- airboss_enable_niceguy = true

	timer.scheduleFunction(function() 
	trigger.action.outText(	"<< If the AIRBOSS option does not appear in your F10 - Other Menu, try switching slots a few times and you will get the AIRBOSS message popups! Check the AIRBOSS documentation (link in briefing for more info) >>", 30)
	end, nil, timer.getTime() + 30  )
	
else
tti.debug("CARRIER ERROR DETECTED! Airboss Script DISABLED", true)

end
end

if airboss_enable == false then

	timer.scheduleFunction(function() 
	env.info("AIRBOSS script disabled...")
	end, nil, timer.getTime() + 8  )

end

end
end

if airboss_enable == true then
startAirbossOnCvnSpawn()
end

-- PML - Carrier Movement Hold: stops the carrier along its current route when no human
-- PML - blue player is within carrier_hold_radius_nm nm, resumes as soon as one enters.
-- PML - AI blue aircraft are ignored on purpose (see Carrier and Airboss Settings.lua).
local function startRouteHold()

	if carrierCvnExist ~= true or carrierOpsTheatre ~= true or carrier_hold_when_no_players_enable ~= true then
		return
	end

	local carrierUnit = UNIT:FindByName("CVN-7X")
	local carrierGroup = GROUP:FindByName("CVN-7X")

	if not carrierUnit or not carrierGroup then
		tti.debug("Carrier Movement Hold: CVN-7X not found, aborting.", true)
		return
	end

	-- PML - Zone recalculates from the carrier's live position every time it's checked below,
	-- PML - so it tracks the carrier automatically without needing to be recreated each scan.
	local carrierHoldZoneRadiusMeters = carrier_hold_radius_nm * 1852
	local carrierHoldZone = ZONE_UNIT:New("CVN-7X Movement Hold Zone", carrierUnit, carrierHoldZoneRadiusMeters)

	-- PML - Tracks current state so the speed command only fires on a change, not on every scan tick.
	local carrierIsMoving = true

	-- PML - RouteStop()/RouteResume() (DCS's "Stop Route" AI command) is well known to NOT reliably
	-- PML - halt naval/ship AI - confirmed in testing: the carrier kept moving despite the hold state
	-- PML - correctly switching. Ships DO reliably respect a direct speed command, so we stop/resume by
	-- PML - setting speed to 0 / restoring the last known cruising speed instead of touching the route.
	-- PML - Captured once at start as a fallback; refreshed each time we're about to stop, reading the
	-- PML - route's own programmed speed for the current leg (see the fix note below) rather than a
	-- PML - live/instantaneous reading, so it stays correct even if different legs have different speeds.
	local carrierCruiseSpeedMps = carrierGroup:GetVelocityMPS()
	if not carrierCruiseSpeedMps or carrierCruiseSpeedMps < 1 then
		carrierCruiseSpeedMps = UTILS.KnotsToMps(20) -- PML - sane fallback if captured while already stationary
	end

	local function carrierHoldZoneHasPlayer()
		-- PML - coalition.getPlayers() returns every unit sitting in a human-capable "Client" slot,
		-- PML - INCLUDING slots nobody has occupied yet (DCS auto-flies those with AI). That's why the
		-- PML - CVNTanker (a client-enabled AI-flown aircraft) was tricking this check once it got within
		-- PML - 50nm. getPlayerName() only returns non-nil when a real human is actually in the seat, so
		-- PML - gate on that too to truly exclude AI, including AI flying otherwise-player-slot aircraft.
		local blueTITplayers = coalition.getPlayers(coalition.side.BLUE)
		for _, playerUnit in ipairs(blueTITplayers) do
			if playerUnit and playerUnit:isExist() and playerUnit:getPlayerName() then
				if carrierHoldZone:IsVec3InZone(playerUnit:getPosition().p) then
					return true
				end
			end
		end
		return false
	end

	local carrierWasAlive = carrierUnit:IsAlive() == true
	local function scanCarrierMovementHold()
		local carrierAlive = carrierUnit:IsAlive()
		if carrierWasAlive and carrierAlive == nil then
			return -- Previously active carrier no longer exists.
		end
		timer.scheduleFunction(scanCarrierMovementHold, nil, timer.getTime() + carrier_hold_scan_interval)

		if not carrierAlive then
			return -- Still waiting for late activation (or temporarily inactive).
		end
		carrierWasAlive = true

		local playerInRange = carrierHoldZoneHasPlayer()

		-- PML - AIRBOSS's own status loop (onafterStatus in Moose.lua) watches for the carrier
		-- PML - sitting at 0 speed while its next waypoint expects speed > 0. It has no idea we
		-- PML - stopped it on purpose, so after 3 minutes it calls CarrierResumeRoute() and
		-- PML - force-restarts the carrier -- this is what was causing the carrier to resume
		-- PML - movement on its own ~3 min after leaving hold, even with no players anywhere
		-- PML - near it. Clear its holdtimestamp every scan while we're the one holding so that
		-- PML - 3-minute counter can never complete.
		if not carrierIsMoving and tti.airbossCVN then
			tti.airbossCVN.holdtimestamp = nil
		end

		if playerInRange and not carrierIsMoving then
			-- PML - Keep=true so this speed sticks past the next waypoint instead of being
			-- PML - overridden by that waypoint's own programmed speed.
			carrierGroup:SetSpeed(carrierCruiseSpeedMps, true)
			carrierIsMoving = true
			tti.debug("Carrier Movement Hold: human player within " .. carrier_hold_radius_nm .. "nm, carrier resuming (" .. UTILS.Round(UTILS.MpsToKnots(carrierCruiseSpeedMps), 1) .. " kts).", true)
		elseif not playerInRange and carrierIsMoving then
			-- PML - Update 2026-08-17: this used to refresh carrierCruiseSpeedMps from the
			-- PML - carrier's LIVE instantaneous velocity right before stopping, on the theory
			-- PML - that it reflects "whatever speed the carrier was actually holding." In
			-- PML - practice this caught the ship mid-acceleration whenever a player left range
			-- PML - again shortly after a resume -- confirmed in a 2026-08-16 test where the
			-- PML - carrier resumed at 19kts, was told to stop again just 30s later (before
			-- PML - finishing its acceleration), captured ~7kts as the "cruise speed", and then
			-- PML - resumed at only 7kts on every hold cycle after that. Fix: read the SAME
			-- PML - "expected speed" AIRBOSS's own standstill watchdog uses --
			-- PML - AIRBOSS:_GetNextWaypoint():GetVelocity(), the route's programmed speed for
			-- PML - the current leg -- instead of a live/transient reading. Still adapts if
			-- PML - different legs have different speeds, without the mid-acceleration trap.
			if tti.airbossCVN then
				local ok, nextWp = pcall(function() return tti.airbossCVN:_GetNextWaypoint() end)
				if ok and nextWp then
					local okV, wpSpeedMps = pcall(function() return nextWp:GetVelocity() end)
					if okV and wpSpeedMps and wpSpeedMps > 1 then
						carrierCruiseSpeedMps = wpSpeedMps
					end
				end
			end
			carrierGroup:SetSpeed(0, true)
			carrierIsMoving = false
			tti.debug("Carrier Movement Hold: no human players within " .. carrier_hold_radius_nm .. "nm, carrier stopping.", true)
		end
	end

	timer.scheduleFunction(scanCarrierMovementHold, nil, timer.getTime() + carrier_hold_scan_interval)
	tti.debug("Carrier Movement Hold: monitoring started (" .. carrier_hold_radius_nm .. "nm radius, " .. carrier_hold_scan_interval .. "s interval).", true)
end
-- Dynamic wind over deck. All speeds in knots unless explicitly marked MPS.
-- Optional overrides in Carrier and Airboss Settings.lua:
-- carrier_wod_enable = true  -- false or omitted keeps the mission route
-- carrier_wod_target_kts = 25
-- carrier_wod_max_ship_kts = 30
-- carrier_wod_min_ship_kts = 4
-- carrier_wod_leg_nm = 5
local function startWindOverDeck()
    if carrierCvnExist ~= true or carrierOpsTheatre ~= true then return end
    local unit = UNIT:FindByName("CVN-7X")
    local group = GROUP:FindByName("CVN-7X")
    if not unit or not group then return end

    local target = carrier_wod_target_kts or 25
    local maxSpeed = math.min(carrier_wod_max_ship_kts or 30,
        UTILS.KmphToKnots(unit:GetSpeedMax()))
    local minSpeed = math.min(carrier_wod_min_ship_kts or 4, maxSpeed)
    local interval = math.max(1, carrier_hold_scan_interval or 30)
    local radius = carrier_hold_radius_nm or 50
    local zone = ZONE_UNIT:New("CVN-7X Movement Hold Zone", unit, radius * 1852)
    local held, commandedHeading, commandedSpeed, destination
    local lastRouteTime = -math.huge
    local lastWarning = -math.huge
    local function hasPlayer()
        for _, player in ipairs(coalition.getPlayers(coalition.side.BLUE) or {}) do
            if player and player:isExist() and player:getPlayerName()
                and zone:IsVec3InZone(player:getPosition().p) then return true end
        end
        return false
    end
    local function delta(a, b) return math.abs((a-b+180)%360-180) end
    local function windAt(pos)
        -- DCS evaluates the mission weather at the carrier's actual deck height.
        local ok, w = pcall(atmosphere.getWind, {x=pos.x,y=18,z=pos.z})
        if ok and w and w.x and w.z then return w.x, w.z end
        -- Mission-file fallback: DCS wind.dir is the direction wind blows TO.
        local weather = env.mission and env.mission.weather
        local ground = weather and weather.wind and weather.wind.atGround
        if ground then
            local angle = math.rad(ground.dir or 0)
            return (ground.speed or 0)*math.cos(angle), (ground.speed or 0)*math.sin(angle)
        end
        return 0, 0
    end
    local function waterLeg(pos, heading, distance)
        local angle = math.rad(heading)
        -- Sample the proposed leg and a narrow corridor; not a full naval pathfinder.
        for d=0,distance,200 do
            for _, side in ipairs({-150,0,150}) do
                local x=pos.x+d*math.cos(angle)-side*math.sin(angle)
                local z=pos.z+d*math.sin(angle)+side*math.cos(angle)
                if land.getSurfaceType({x=x,y=z}) ~= land.SurfaceType.WATER then return false end
            end
        end
        return true
    end
    local function scan(_, now)
        if not unit:IsAlive() then return nil end
        local boss = tti.airbossCVN
        if carrier_hold_when_no_players_enable == true and not hasPlayer() then
            if not held or group:GetVelocityMPS() > 0.5 then group:SetSpeed(0,true) end
            if boss then boss.holdtimestamp=nil end
            if not held then tti.debug("Carrier WOD: no human BLUE players in range; holding.",true) end
            held=true
            return now+interval
        end
        local pos=unit:GetCoordinate():GetVec3()
        local heading=unit:GetHeading()
        local wx,wz=windAt(pos)
        local ambient=UTILS.MpsToKnots(math.sqrt(wx*wx+wz*wz))
        local from=heading
        if ambient>0.2 then from=(math.deg(math.atan2(-wz,-wx))+360)%360 end
        local speed=math.max(minSpeed,math.min(maxSpeed,target-ambient))
        local leg=math.max(1,carrier_wod_leg_nm or 5)*1852
        local remaining=destination and math.sqrt((pos.x-destination.x)^2+(pos.z-destination.z)^2) or 0
        local reroute=not commandedHeading or delta(from,commandedHeading)>10 or remaining<1000
        if boss and not boss.detour then reroute=true end
        if held then reroute=true end
        if reroute and (held or now-lastRouteTime>=60) then
            local chosen
            -- Prefer the exact upwind course, then shorter safe upwind legs.
            for _, distance in ipairs({leg,leg/2,leg/4}) do
                if distance>=1000 and waterLeg(pos,from,distance) then chosen=distance; break end
            end
            if chosen then
                local angle=math.rad(from)
                destination={x=pos.x+chosen*math.cos(angle),z=pos.z+chosen*math.sin(angle)}
                local coord=COORDINATE:New(destination.x,0,destination.z)
                group:SetSpeed(UTILS.KnotsToMps(speed),false)
                if boss then
                    -- Keep AIRBOSS route bookkeeping and return-to-route callback intact.
                    boss:CarrierDetour(coord,speed,false)
                else
                    group:Route({unit:GetCoordinate():WaypointGround(UTILS.KnotsToKmph(speed)),
                        coord:WaypointGround(UTILS.KnotsToKmph(speed))})
                end
                group:SetSpeed(UTILS.KnotsToMps(speed),true)
                commandedHeading,commandedSpeed=from,speed
                lastRouteTime=now
                held=false
                tti.debug(string.format("Carrier WOD: heading %03d, ship %.1f kt, ambient %.1f kt, predicted WOD %.1f kt (target %.1f).",math.floor(from+0.5)%360,speed,ambient,speed+ambient,target),true)
            else
                -- Do not deliberately route into land. Resume the authored route when possible.
                if boss and boss.detour then boss:CarrierResumeRoute() end
                if boss then group:SetSpeed(UTILS.KnotsToMps(speed),false)
                else group:SetSpeed(0,true) end
                commandedHeading,commandedSpeed,destination=nil,nil,nil
                held=false
                lastRouteTime=now
                if now-lastWarning>=120 then
                    tti.debug("Carrier WOD: no clear upwind leg; target cannot be guaranteed near shore.",true)
                    lastWarning=now
                end
            end
        elseif commandedSpeed and math.abs(speed-commandedSpeed)>=1 and not reroute then
            group:SetSpeed(UTILS.KnotsToMps(speed),true)
            commandedSpeed=speed
        end
        if boss then boss.holdtimestamp=nil end
        return now+interval
    end
    timer.scheduleFunction(scan,nil,timer.getTime()+1)
    tti.debug(string.format("Carrier WOD: monitoring started; target %.1f kt, radius %.1f nm.",target,radius),true)
end

-- Select exactly one movement controller at mission startup.
function startCarrierMovementHold()
    if carrier_wod_enable == true then
        return startWindOverDeck()
    end
    return startRouteHold()
end

startCarrierMovementHold()

tti_airboss_script_loaded = true
