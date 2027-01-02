"""
The damage and survivability check (no GUI): what a new item does to the player's own build, calculated by Path of Building's own engine.

- data/pob_engine.zip holds that engine (MIT licence, github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2; packed by tools/build_engine.py).
  It is written in Lua and runs in LuaJIT (the library "lupa"), in a process of its own: it takes 3 seconds to start and about 400 MB, so it only
  runs while it is used (Engine.IDLE), and the window never waits for it.
- Engine: the window's side. ask(...) puts a question in the queue, the answer comes back through a function.
- serve(): the other side. One question and one answer per line, as JSON, over the process's own input and output. Nothing goes online.
- carry_over(): codes from Path of Building 0.26 and older keep the campaign's rewards (100 Spirit, life, resistances) in the settings, 0.27 on the
  tree. Without this an older code loses them. A code doesn't say which version wrote it, but it brings the numbers it had: Engine.load tries it
  as it is, then with the rewards, and keeps what comes closer.
- check(): the numbers the code brought along against the engine's own. Tried with three real builds, 24 Dec 2026: 0.26 gives all 345 numbers
  exactly, 0.27 all but the ones it corrects itself (a passive with 1,600 armour that 0.26 left out, one skill's damage).
- damage(), rows(), verdict(): the engine's numbers in the player's words.

Every number is an estimate: the engine knows the game's rules, not the player's fight.
"""
import json
import os
import queue
import re
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "data", "pob_engine.zip")
FLAG = "--pob-engine"
LEFT_OUT = {"Data/TradeSiteStats.lua": b"return {}", "Data/QueryMods.lua": b"return {}", "UpdateCheck.lua": b""}       # not packed: never asked for updates
PICTURES = (".png", ".jpg", ".zst", ".dds", ".webp")

# ---------------------------------------------------------------------------------------------------------------
# the engine's side
# ---------------------------------------------------------------------------------------------------------------
WALLS = r'''
-- Path of Building's code gets what it needs for its numbers, and no way out: no files, no programs, no libraries, nothing of Python
local text = load
load = function(s, name, _, env) if env ~= nil then return text(s, name, "t", env) end return text(s, name, "t") end
loadstring = function(s, name) return text(s, name, "t") end
python, newproxy = nil, nil
io = { read = io.read, write = function() end }
os = { time = os.time, clock = os.clock, date = os.date, difftime = os.difftime, getenv = function() end }
debug = { traceback = debug.traceback, getmetatable = debug.getmetatable, getinfo = debug.getinfo, sethook = debug.sethook }
if jit then jit = { arch = jit.arch, os = jit.os, version = jit.version, version_num = jit.version_num, opt = jit.opt, on = jit.on, off = jit.off, flush = jit.flush } end
package.path, package.cpath, package.loadlib = "", "", nil
for k in pairs(package.preload) do package.preload[k] = nil end
for i = #package.loaders, 2, -1 do table.remove(package.loaders, i) end
for _, k in ipairs({ "ffi", "jit.util", "jit.profile", "string.buffer", "table.new", "table.clear", "python" }) do package.loaded[k] = nil end
package.loaded.io, package.loaded.os, package.loaded.debug, package.loaded.jit = io, os, debug, jit
'''

FILES = r'''
local read = ...
loadfile = function(name)
  local s = read(name)
  if not s then return nil, "cannot open " .. tostring(name) end
  if s:sub(1, 1) == "#" then s = "--" .. s end
  return loadstring(s, "@" .. name)
end
dofile = function(name) return assert(loadfile(name))() end
io.open = function(name, mode)
  if mode and mode:find("[wa+]") then return nil, "nothing is written" end
  local s, at = read(name), 1
  if not s then return nil, name .. ": No such file or directory" end
  local f = {}
  function f:read(what)
    if what == "*a" or what == "a" or what == "*all" then local r = s:sub(at); at = #s + 1; return r end
    if at > #s then return nil end
    local e = s:find("\n", at, true) or #s + 1
    local r = s:sub(at, e - 1); at = e + 1; return r
  end
  function f:lines() return function() return f:read("*l") end end
  function f:seek() return #s end
  function f:close() end
  return f
end
io.read = function() error("the engine stopped: " .. tostring(__mainObject__ and __mainObject__.promptMsg)) end
table.insert(package.loaders, 2, function(name)
  local file = name:gsub("%.", "/") .. ".lua"
  local s = read(file) or read(name .. "/init.lua")
  if s then return assert(loadstring(s, "@" .. file)) end
end)
'''

LUA = r'''
utf8 = { reverse = string.reverse, gsub = string.gsub, find = string.find, sub = string.sub, match = string.match,
         next = function(s, i, d) i = i + d; if i < 1 or i > #s + 1 then return nil end; return i end }
package.loaded["lua-utf8"] = utf8
arg, print = {}, function() end
dofile("HeadlessWrapper.lua")
-- its table of weapons for one hand has no sceptre: tried in the first hand, one would take the shield out of the other
data.weaponTypeInfo.Sceptre = data.weaponTypeInfo.Sceptre or { oneHand = true, melee = false, flag = "Sceptre" }

local GEAR = { "Weapon 1", "Weapon 2", "Helmet", "Body Armour", "Gloves", "Boots", "Amulet", "Ring 1", "Ring 2", "Ring 3", "Belt" }
local KEEP = { "Life", "Spirit", "EnergyShield", "Mana", "SpiritUnreserved", "LifeUnreserved", "ManaUnreserved", "Armour", "Evasion", "FireResist", "ColdResist", "LightningResist", "ChaosResist",
  "FireResistOverCap", "ColdResistOverCap", "LightningResistOverCap", "ChaosResistOverCap", "MissingFireResist", "MissingColdResist", "MissingLightningResist", "MissingChaosResist",
  "FireResistTotal", "ColdResistTotal", "LightningResistTotal", "ChaosResistTotal",
  "TotalEHP", "PhysicalMaximumHitTaken", "FireMaximumHitTaken", "ColdMaximumHitTaken", "LightningMaximumHitTaken", "ChaosMaximumHitTaken", "EffectiveMovementSpeedMod",
  "TotalDPS", "CombinedDPS", "AverageDamage", "AverageHit", "Speed", "CritChance", "Str", "Dex", "Int", "ReqStr", "ReqDex", "ReqInt", "EffectiveBlockChance", "LifeRegenRecovery", "EnergyShieldRecharge",
  "LifeOnKill", "ManaOnKill", "ManaRegenRecovery", "StunThreshold", "AilmentThreshold", "EffectiveLootRarityMod", "AreaOfEffectRadiusMetres", "Duration", "LifeLeechGainRate", "ManaLeechGainRate",
  "EnergyShieldRechargeDelay", "PresenceRadiusMetres", "ActionSpeedMod", "LifeRecoveryRateMod", "LightRadiusMod" }
local COSTS = { "LifeCost", "ManaCost" }

local parts, source = nil, nil                 -- the skills of the main group whose damage is added up (nil: only one deals any), and the skill he casts himself, when the main one is set off by it
local function fresh() wipeTable(GlobalCache.cachedData.CALCULATOR) end           -- nothing the calculator still knows of an earlier item
local function whole(v) return type(v) == "number" and v == v and math.abs(v) < 1e15 end
local function numbers(o)
  local r = {}
  for _, k in ipairs(KEEP) do if whole(o[k]) then r[k] = o[k] end end
  if type(o.Minion) == "table" then r.MinionDPS = o.Minion.CombinedDPS or o.Minion.TotalDPS end
  if parts and whole(o.FullDPS) then r.AllDPS = o.FullDPS end
  local _, base = build.calcsTab:GetMiscCalculator()
  local cast = source and GlobalCache.cachedData[(o == base or o == build.calcsTab.mainOutput) and "MAIN" or "CALCULATOR"][source]           -- what a cast costs: an explosion costs nothing, the curse before it does
  local from = cast or o                       -- its own numbers, not those of its Env: that one is used again for the next skill
  for _, k in ipairs(COSTS) do if whole(from[k]) then r[k] = from[k] end end
  if cast and whole(cast.Speed) then r.CastSpeed = cast.Speed end
  r.Level = build.characterLevel
  return r
end
local function average() return build.calcsTab.mainEnv.player.mainSkill.skillData.showAverage and true or false end      -- damage a hit, not a second
local function weapons() local env = build.calcsTab.mainEnv; return env and env.weaponSet or build.itemsTab.activeItemSet.weaponSet or 1 end      -- the weapon set the main skill uses
local function real(name) return (name == "Weapon 1" or name == "Weapon 2") and weaponSetSlotName(name, weapons()) or name end              -- the other sets have places of their own
local function settle() for _ = 1, 3 do runCallback("OnFrame") end end
local function again() build.buildFlag = true; settle() end
local function added()                         -- which skills of the main group deal damage, by Path of Building's own sum: one ignite counts, not one for each explosion
  local list, was = build.skillsTab.socketGroupList, false
  for _, g in ipairs(list) do was = was or g.includeInFullDPS; g.includeInFullDPS = false end
  local g, main = list[build.mainSocketGroup], build.calcsTab.mainEnv.player.mainSkill
  parts, source = nil, main and main.skillData.triggerSourceUUID or nil
  if g and #(g.displaySkillList or {}) > 1 and not average() and type(build.calcsTab.mainOutput.Minion) ~= "table" then
    g.includeInFullDPS = true; again()
    local r = {}
    for _, s in ipairs(build.calcsTab.mainOutput.SkillDPS or {}) do
      if whole(s.dps) and s.dps > 0 and not s.name:find("^Best ") and not s.name:find("^Full ") then r[#r + 1] = { name = StripEscapes(s.name), dps = s.dps * (s.count or 1) } end
    end
    if #r > 1 or #r == 1 and (build.calcsTab.mainOutput.CombinedDPS or 0) <= 0 then parts = r else g.includeInFullDPS = false; again() end
  elseif was then again() end
end
local function worn(slot) slot = real(slot); return build.itemsTab.items[build.itemsTab.slots[slot] and build.itemsTab.slots[slot].selItemId or 0] end
local function item_of(text)
  local ok, it = pcall(function() local i = new("Item"):Item(text); i:BuildModList(); return i end)
  if not ok or not it or not it.base then return nil end
  return it
end
local function places(it)
  local r = {}
  for _, name in ipairs(GEAR) do
    local slot = build.itemsTab.slots[real(name)]
    local third = name == "Ring 3" and not build.calcsTab.mainEnv.modDB:Flag(nil, "AdditionalRingSlot")
    if slot and not slot.inactive and not third and build.itemsTab:IsItemValidForSlot(it, real(name)) then r[#r + 1] = name end
  end
  if it.type == "Jewel" then
    for id, slot in pairs(build.itemsTab.sockets or {}) do
      if build.spec.allocNodes[id] and build.itemsTab:IsItemValidForSlot(it, slot.slotName) then r[#r + 1] = slot.slotName end
    end
  end
  return r
end
local function said(l)                         -- a line as the player reads it: "+(20-30)% to Cold Resistance" with its place in the range is "+26%", a rune's with what makes it stronger
  if not l.displayValueScalar and not (l.range and l.line:find("%(%-?[%d.]+%-%-?[%d.]+%)")) then return StripEscapes(l.line) end      -- applyRange would round the others
  local more = l.displayValueScalar and (l.valueScalar or 1) * l.displayValueScalar or l.valueScalar
  return StripEscapes(itemLib.applyRange(l.line, l.range or main.defaultItemAffixQuality, more, l.corruptedRange) or l.line)
end
local function gear(whole)                     -- what is worn, with the weapons of the main skill. whole: with each item's text
  local r = {}
  for _, name in ipairs(GEAR) do
    local it = worn(name)
    if it then r[name] = { name = it.name, title = it.title or it.name, base = it.baseName, type = it.type, rarity = it.rarity, raw = whole and it:BuildRaw() or nil } end
  end
  return r
end
local function unread(it, other)               -- its lines that the engine can't count, those of the base, too. other: only what that one doesn't have
  local function odd(i)
    local r = {}
    for _, kind in ipairs({ "enchantModLines", "runeModLines", "implicitModLines", "explicitModLines" }) do
      for _, l in ipairs(i and i[kind] or {}) do if l.extra then r[#r + 1] = said(l) end end
    end
    return r
  end
  local r, same = {}, {}
  for _, l in ipairs(odd(other)) do same[l] = true end
  for _, l in ipairs(odd(it)) do if not same[l] then r[#r + 1] = l end end
  return r
end
local function taken(old, it)                  -- what he would lose without a number showing it: lines that aren't counted, charm slots, a skill the item gives
  local r, had = unread(old, it), old and old.charmLimit or 0
  local few = had - (it.charmLimit or 0)
  if few > 0 then r[#r + 1] = had == 1 and "your charm slot" or (few == had and "all" or few) .. " of your " .. had .. " charm slots" end
  local has = {}
  for _, g in ipairs(it.grantedSkills or {}) do has[g.skillId] = true end
  for _, g in ipairs(old and old.grantedSkills or {}) do
    if not has[g.skillId] then r[#r + 1] = "the skill " .. (data.skills[g.skillId] and data.skills[g.skillId].name or g.skillId) end
  end
  return r
end
local function gone_with(it, one, two)         -- what has to leave the second hand (its place: two) when this item comes into the first (one): Path of Building's own rule
  local tab = build.itemsTab
  local other = two and tab.items[two.selItemId]
  if not it or not other then return nil end
  tab.items[-1] = it
  local stays = tab:IsItemValidForSlot(other, two.slotName, { [one.slotName] = { selItemId = -1 } }, tab.lastWeaponFlagState)
  tab.items[-1] = nil
  return not stays and other.name or nil
end
local function hands(name)                     -- the two places for weapons, asked for the first one
  if name == "Weapon 1" then return build.itemsTab.slots[real("Weapon 1")], build.itemsTab.slots[real("Weapon 2")] end
end
local function goes(it, name) local one, two = hands(name); return one and gone_with(it, one, two) or nil end
local function tried(calc, name, it)           -- the numbers with this item in its place, and without what has to leave the other hand for it
  local _, two = hands(name)
  local id = goes(it, name) and two.selItemId
  if id then two.selItemId = 0 end             -- the calculator looks at the places every time
  fresh()
  local ok, r = pcall(calc, { repSlotName = real(name), repItem = it }, parts ~= nil)
  if id then two.selItemId = id end
  if not ok then error(r) end
  return numbers(r)
end
local function waits(mods)                     -- a modifier that needs something which is off in the build ("if you've dealt a Critical Hit Recently"), or counts per something there is none of
  local env = build.calcsTab.mainEnv
  local cfg = env.player.mainSkill and env.player.mainSkill.skillCfg
  for _, m in ipairs(mods or {}) do
    for _, tag in ipairs(m) do
      if type(tag) == "table" and (tag.type == "Condition" or tag.type == "ActorCondition") and not tag.neg then
        local db, on = env.modDB, false
        if tag.type == "ActorCondition" then db = tag.actor == "enemy" and env.enemyDB or nil end
        for _, var in ipairs(tag.varList or { tag.var }) do on = on or db and (db:GetCondition(var, cfg) or cfg and tag.type == "Condition" and cfg.skillCond and cfg.skillCond[var]) and true or false end
        if db and not on then return true end
      elseif type(tag) == "table" and tag.type == "Multiplier" and tag.var and not tag.actor and env.modDB:GetMultiplier(tag.var, cfg) == 0 then return true end
    end
  end
  return false
end
local function ward_once()                     -- Path of Building 0.27: with part of the Life loss prevented, a hit takes only 1 Runic Ward for each of its damage types, and Ward lasts for ever. Here it takes what is left of the hit
  local calcs = build.calcsTab.calcs
  if calcs.wardOnce then return end
  calcs.wardOnce = true
  local was = calcs.reducePoolsByDamage
  calcs.reducePoolsByDamage = function(pool, damage, actor)
    local out = actor.output
    local ward = pool and pool.Ward or out.Ward or 0
    if ward <= 0 or (out.preventedLifeLossTotal or 0) <= 0 or actor.modDB:Sum("BASE", nil, "WardBypass") ~= 0 then return was(pool, damage, actor) end
    local without = {}
    for k, v in pairs(pool or {}) do without[k] = v end
    without.Ward = 0
    local r = was(without, damage, actor)
    local takes = math.min(r.OverkillDamage, ward)
    if takes > 0 then
      r.OverkillDamage = r.OverkillDamage - takes
      if r.OverkillDamage < 1e-9 then r.OverkillDamage = 0; r.Life = math.max(r.Life, 1) end
    end
    r.Ward = ward - takes
    r.hitPoolRemaining = r.hitPoolRemaining + math.floor(r.Ward)
    return r
  end
  if (build.calcsTab.mainOutput.Ward or 0) > 0 then again() end
end
local do_ = {}
function do_.gear() return { slots = gear(true) } end
function do_.load(q)
  loadBuildFromXML(q.xml, "build"); settle()
  if __mainObject__.promptMsg then local m = __mainObject__.promptMsg; __mainObject__.promptMsg = nil; error(m) end
  ward_once()
  if q.changed then                            -- something else was put into the build: a two-handed weapon empties the other hand, in every weapon set
    local tab, off = build.itemsTab, false
    for set = 1, 3 do
      local one, two = tab.slots[weaponSetSlotName("Weapon 1", set)], tab.slots[weaponSetSlotName("Weapon 2", set)]
      if one and gone_with(tab.items[one.selItemId], one, two) then two:SetSelItemId(0); off = true end
    end
    if off then build.buildFlag = true; settle() end
  end
  added()
  local quests, more = 0, {}
  for _, node in pairs(build.spec.allocNodes) do if node.isQuestReward then quests = quests + 1 end end
  for _, node in pairs(build.spec.nodes) do                    -- rewards of the Logbooks: an older code can't say whether he has them
    if node.isQuestReward and not node.alloc and not node.isMultipleChoiceVariant and (node.stringId or ""):find("LogbookQuest") then more[#more + 1] = { name = node.dn, lines = node.sd } end
  end
  table.sort(more, function(a, b) return a.name < b.name end)
  return { now = numbers(build.calcsTab.mainOutput), parts = parts, rewards = more, slots = gear(), set = weapons(), quests = quests, tree = build.spec.treeVersion, main = build.mainSocketGroup, level = build.characterLevel, average = average() }
end
function do_.skills(q)
  -- every skill with its numbers. q.names: only their names, that takes no time
  local r, was, seen, moved = {}, build.mainSocketGroup, {}, not q.names
  for i, g in ipairs(build.skillsTab.socketGroupList) do
    if g.enabled and not (g.displaySkillList and #g.displaySkillList > 0) then      -- one for the other weapon set can be empty until it's looked at
      build.mainSocketGroup, build.buildFlag, moved = i, true, true; settle()
    end
    if g.enabled and g.displaySkillList and #g.displaySkillList > 0 and g.displayLabel ~= "<No active skills>" then      -- that one is a support gem all by itself
      local one = { index = i, label = StripEscapes(g.displayLabel or "") }
      seen[one.label] = (seen[one.label] or 0) + 1
      if seen[one.label] > 1 then one.label = one.label .. " (" .. seen[one.label] .. ")" end            -- the same skill twice: with other gems, or another weapon set
      one.basic = g.source == "Default Attack" and #(g.gemList or {}) < 2 or nil            -- every weapon gives its own; with support gems somebody plays it
      if not q.names then
        build.mainSocketGroup = i; again(); added()
        one.now, one.average = numbers(build.calcsTab.mainOutput), average()
        local kinds = build.calcsTab.mainEnv.player.mainSkill.skillTypes or {}
        one.cond = (kinds[SkillType.HasUsageCondition] or kinds[SkillType.TargetsDestructibleCorpses]) and true or false      -- it needs corpses or a full charge first: nobody does that many of them
      end
      r[#r + 1] = one
    end
  end
  if moved then build.mainSocketGroup = was; again(); added() end
  return { skills = r, main = was }
end
function do_.skill(q)
  build.mainSocketGroup = q.index; again(); added()
  return { now = numbers(build.calcsTab.mainOutput), parts = parts, main = build.mainSocketGroup, average = average(), slots = gear(), set = weapons() }
end
function do_.item(q)
  local it = item_of(q.text)
  if not it then return { places = {}, unknown = true } end
  local calc, base = build.calcsTab:GetMiscCalculator()
  local r = {}
  for _, name in ipairs(places(it)) do
    local old = worn(name)
    r[#r + 1] = { slot = name, old = old and old.name or "", hand = goes(it, name), new = tried(calc, name, it) }
  end
  return { now = numbers(base), places = r, left = unread(it), name = it.name }
end
function do_.lines(q)
  -- what each line is worth on one item: worn as it is, and once without each of its lines
  local it = worn(q.slot)
  if not it then return { lines = {} } end
  local calc = build.calcsTab:GetMiscCalculator()
  local raw = it:BuildRaw()
  local whole, r = item_of(raw), {}
  if not whole then return { lines = {} } end
  local now = tried(calc, q.slot, whole)
  for i, l in ipairs(whole.explicitModLines) do
    local less = item_of(raw)
    table.remove(less.explicitModLines, i); less:BuildAndParseRaw()
    r[#r + 1] = { line = said(l), new = tried(calc, q.slot, less), extra = l.extra and true or false, off = waits(l.modList) }
  end
  return { now = now, lines = r, name = it.name, base = it.baseName }
end
function do_.worth(q)
  -- what each line would bring: the item in this place without its own lines (or the base given, where nothing or a unique is worn), then
  -- with each of the given ones alone
  local calc, old = build.calcsTab:GetMiscCalculator(), worn(q.slot)
  local raw = q.base
  if old and old.rarity == "RARE" then
    local less = item_of(old:BuildRaw())
    less.explicitModLines = {}; less:BuildAndParseRaw(); raw = less:BuildRaw()
  end
  local bare = item_of(raw)
  if not bare then return { worth = {}, unknown = true } end
  local base, r = tried(calc, q.slot, bare), {}
  for i, line in ipairs(q.lines) do
    local it = item_of(raw .. "\n" .. line)
    r[i] = it and tried(calc, q.slot, it) or false
  end
  return { now = base, worth = r }
end
-- ---- the Upgrades page (poe2_upgrades)
local function valid(it, name) return it and build.itemsTab:IsItemValidForSlot(it, real(name)) end
local function bare(base, own)                 -- a rare of this base without any mods. own: with the base's own line, in the middle of its roll
  local head, r = "Rarity: RARE\nNew Item\n" .. base .. "\nItem Level: 82\nImplicits: ", {}
  local it = own and item_of(head .. "0")
  if it and it.base.implicit then for l in it.base.implicit:gmatch("[^\n]+") do r[#r + 1] = itemLib.applyRange(l, 0.5) end end
  table.insert(r, 1, head .. #r)
  return table.concat(r, "\n")
end
local function anointed(lines)                 -- the passive on an amulet. Not what a Vaal Orb put there: that doesn't go on another one
  local r = {}
  for _, l in ipairs(lines or {}) do if l.line:find("^Allocates ") then r[#r + 1] = l end end
  return r
end
local function dressed(text, name)             -- as the player would wear it: full quality, and the runes and the amulet's passive of the one it replaces
  local it, old = item_of(text), worn(name)
  if it then
    local all, passive = old and old.enchantModLines, anointed(old and old.enchantModLines)
    if old then old.enchantModLines = passive end
    pcall(function() it:NormaliseQuality(); build.itemsTab:CopyAnointsAndAugments(it, true, it.type == "Amulet" and #passive > 0, real(name)); it:BuildModList() end)
    if old then old.enchantModLines = all end
  end
  return it
end
local ATTRIBUTE = { Str = 1, Dex = 2, Int = 3 }
local NAME = { Strength = "Str", Dexterity = "Dex", Intelligence = "Int" }
local function attribute(node) return node.isAttribute and (node.allocMode or 0) == 0 and NAME[node.dn] or nil end
function do_.slots(q)
  -- every place for gear: what is worn, and the numbers without it, with a bare item of its base (q.bases: another one), and with the guide's item
  local calc, base = build.calcsTab:GetMiscCalculator()
  local r, passives = {}, { Str = 0, Dex = 0, Int = 0 }
  for _, name in ipairs(GEAR) do
    local slot, old = build.itemsTab.slots[real(name)], worn(name)
    local third = name == "Ring 3" and not build.calcsTab.mainEnv.modDB:Flag(nil, "AdditionalRingSlot")
    if slot and not slot.inactive and not third then
      local function with(it) return valid(it, name) and tried(calc, name, it) or nil end
      fresh()
      local one = { empty = numbers(calc({ repSlotName = real(name) }, parts ~= nil)), at = real(name) }
      if old then
        local d, texts = old.armourData or {}, function(ls) local t = {}; for i, l in ipairs(ls or {}) do t[i] = said(l) end; return t end
        one.item = { name = old.name, title = old.title or old.name, base = old.baseName, type = old.type, rarity = old.rarity, lines = texts(old.explicitModLines), own = texts(old.implicitModLines),
          runes = texts(old.runeModLines), sockets = old.itemSocketCount or 0, corrupted = old.corrupted and true or false, passive = texts(anointed(old.enchantModLines)), ar = d.Armour or 0, ev = d.Evasion or 0, es = d.EnergyShield or 0 }
      end
      local b = q.bases and q.bases[name] or old and old.baseName
      if b then one.bare, one.base = with(dressed(bare(b), name)), with(dressed(bare(b, true), name)) end
      if q.guide and q.guide[name] then local it = item_of(q.guide[name]); one.guide = with(it); one.guide_name, one.guide_hand = it and it.name or nil, goes(it, name) end
      r[name] = one
    end
  end
  for _, node in pairs(build.spec.allocNodes) do local a = attribute(node); if a then passives[a] = passives[a] + 1 end end
  return { now = numbers(base), slots = r, passives = passives }
end
function do_.bases(q)
  -- a rare without any mods of each of these bases, with the base's own line
  local calc, r = build.calcsTab:GetMiscCalculator(), {}
  for i, b in ipairs(q.bases) do
    local it = dressed(bare(b, true), q.slot)
    r[i] = valid(it, q.slot) and tried(calc, q.slot, it) or false
  end
  return { each = r }
end
function do_.rolls(q)
  -- a new item of this base with the lines of q.with (text: how it's written), and that with each of q.lines on top. q.plain: without the base's own line
  local calc, head, r = build.calcsTab:GetMiscCalculator(), bare(q.base, not q.plain), {}
  for _, l in ipairs(q.with or {}) do head = head .. "\n" .. l end
  local function try(text)
    local it = dressed(text, q.slot)
    return valid(it, q.slot) and tried(calc, q.slot, it) or false
  end
  for i, l in ipairs(q.lines or {}) do r[i] = try(head .. "\n" .. l) end
  return { now = try(head), each = r, text = head }
end
function do_.try(q)
  -- items for one place, each as the player would wear it
  local calc, base = build.calcsTab:GetMiscCalculator()
  local r, old = {}, worn(q.slot)
  for i, text in ipairs(q.items) do
    local it = dressed(text, q.slot)
    r[i] = valid(it, q.slot) and { new = tried(calc, q.slot, it), left = unread(it, old), lost = taken(old, it), hand = goes(it, q.slot),
      raw = it:BuildRaw(), name = it.name, base = it.baseName } or false
  end
  return { now = numbers(base), each = r }
end
-- ---- which stats bring the plus or the minus (poe2_why)
local function swapped(q) if q.dress then return dressed(q.text, q.slot) end return item_of(q.text) end
local LINES = { "enchantModLines", "runeModLines", "implicitModLines", "explicitModLines" }
local function by_line(it)                     -- its lines, where each stands, and which of them count: a unique can have lines of its other versions
  local r = {}
  it = item_of(it:BuildRaw()) or it            -- read once more, as do_.without does: that can put a unique's lines in another order
  for _, kind in ipairs(LINES) do
    for i, l in ipairs(it[kind] or {}) do
      if not l.disabled and it:CheckModLineVariant(l) then r[#r + 1] = { kind = kind, at = i, line = said(l), extra = l.extra and true or false, off = waits(l.modList) } end
    end
  end
  return { base = it.baseName, lines = r }
end
function do_.parts(q)
  -- the item worn in this place and the new one, line by line. q.dress: the new one as the player would wear it
  local it, old = swapped(q), worn(q.slot)
  if not valid(it, q.slot) then return { new = false } end
  local calc, base = build.calcsTab:GetMiscCalculator()
  return { now = numbers(base), with = tried(calc, q.slot, it), new = by_line(it), old = old and by_line(old) or false, hand = goes(it, q.slot) }
end
function do_.without(q)
  -- the numbers with one of the two (one.new: the new one) changed: without its lines one.drop ({kind, number}), with the lines one.add of the other one. The lines
  -- themselves are moved, not their text: a rune's line would come back from the rune's name, and it counts more on an item that makes runes stronger
  local calc, r, raw = build.calcsTab:GetMiscCalculator(), {}, {}
  local it, old = swapped(q), worn(q.slot)
  raw[true], raw[false] = it and it:BuildRaw(), old and old:BuildRaw()
  for i, one in ipairs(q.each) do
    local x, from = raw[one.new] and item_of(raw[one.new]), #one.add > 0 and raw[not one.new] and item_of(raw[not one.new])
    if x then
      local strong, runes, more = false, {}, {}          -- one that makes others stronger goes or comes: its strength is on the other lines, so what is there then is read again
      for _, d in ipairs(one.drop) do x[d[1]][d[2]].gone = true; if d[1] == "runeModLines" then runes[#runes + 1] = d[2] end end
      for _, m in ipairs(x.modMagnitudeMods or {}) do strong = strong or m.sourceLine and m.sourceLine.gone end
      for _, kind in ipairs(LINES) do
        for n = #(x[kind] or {}), 1, -1 do if x[kind][n].gone then table.remove(x[kind], n) end end
      end
      for _, d in ipairs(from and one.add or {}) do
        local l = from[d[1]][d[2]]
        l.variantList, l.versionList, l.variantGroupList, l.baseVariantList = nil, nil, nil, nil
        if d[1] == "runeModLines" then more[#more + 1] = l else table.insert(x[d[1]], l) end
        for _, m in ipairs(from.modMagnitudeMods or {}) do strong = strong or m.sourceLine == l end
      end
      if strong then                           -- a rune's line comes back with the rune's name then: off again
        x:BuildAndParseRaw(); table.sort(runes, function(a, b) return a > b end)
        for _, n in ipairs(runes) do table.remove(x.runeModLines, n) end
      end
      for _, l in ipairs(more) do table.insert(x.runeModLines, l) end          -- the other one's runes only now: reading it again goes by this one's rune names
      x:BuildModList()
      if x.type == "Jewel" then x.raw = x:BuildRaw() end
    end
    r[i] = x and tried(calc, q.slot, x) or false
  end
  return { each = r }
end
function do_.switch(q)
  -- an item with q.n attribute passives changed from one attribute to another; afterwards they are as before
  local ids = {}
  for id, node in pairs(build.spec.allocNodes) do if #ids < q.n and attribute(node) == q.from then ids[#ids + 1] = id end end
  if #ids < q.n then return { few = true } end
  local function set(to)
    for _, id in ipairs(ids) do build.spec:SwitchAttributeNode(id, ATTRIBUTE[to]) end
    build.spec:BuildAllDependsAndPaths(); build.buildFlag = true; settle()
  end
  set(q.to)
  local it = dressed(q.text, q.slot)
  local new = it and tried(build.calcsTab:GetMiscCalculator(), q.slot, it)
  set(q.from)
  return { new = new }
end
function do_.raise(q)
  -- where more of a resistance's maximum comes from: what goes into sockets, and the passives that are the fewest points away
  local want, all = "to maximum " .. q.kind:lower() .. " resistance", q.kind ~= "Chaos" and "to all maximum elemental resistances" or "to all maximum resistances"
  local function fits(l) l = l:lower(); return l:sub(1, 1) ~= "-" and (l:find(want, 1, true) or l:find(all, 1, true)) and not l:find("minion") and not l:find("totem") and not l:find("allies") end
  local sockets, passives = {}, {}
  for name, kinds in pairs(data.itemMods.Runes) do
    for place, mod in pairs(kinds) do
      for _, l in ipairs(type(mod) == "table" and mod or {}) do if type(l) == "string" and fits(l) then sockets[#sockets + 1] = { name = name, place = place, line = l } end end
    end
  end
  for _, node in pairs(build.spec.nodes) do
    if not node.alloc and node.pathDist and node.pathDist < 25 and (not node.ascendancyName or node.ascendancyName == build.spec.curAscendClassName) then
      for i, l in ipairs(node.sd or {}) do
        if fits(l) then
          local more = node.sd[i + 1] or ""                         -- a long line goes on in the next one
          passives[#passives + 1] = { name = node.dn, line = l .. (more:match("^%l") and " " .. more or ""), points = node.pathDist }; break
        end
      end
    end
  end
  table.sort(passives, function(a, b) return a.points < b.points end)
  table.sort(sockets, function(a, b) return a.name .. a.place < b.name .. b.place end)
  for i = #passives, 5, -1 do passives[i] = nil end
  return { sockets = sockets, passives = passives }
end
function do_.raw(q)                            -- a copied item the way Path of Building writes it into a build
  local it = item_of(q.text)
  return it and { raw = it:BuildRaw(), name = it.name, base = it.baseName, type = it.type } or {}
end
-- ---- more ways to get better (poe2_checks)
local function main_skill() return build.calcsTab.mainEnv.player.mainSkill end
local function levels()                        -- the level the skill he casts has in the calculator's last answer, or in the build itself
  local n = nil
  for _, kind in ipairs({ "CALCULATOR", "MAIN" }) do
    local one = GlobalCache.cachedData[kind][source or cacheSkillUUID(main_skill(), build.calcsTab.mainEnv)]
    n = n or one and one.ActiveSkill.activeEffect.level
  end
  return n
end
function do_.points()
  -- passive points he hasn't spent, as if every one of the campaign was earned: normal ones, and how many more a weapon set could have
  local used, asc, _, _, one, two, three = build.spec:CountAllocNodes()
  local all, most = build.calcsTab.mainOutput, math.max(one, two, three)
  local quests = build.maxWeaponSets or 24
  local free = build.characterLevel - 1 + quests + (all.ExtraPoints or 0) - (used - (one + two + three - most))
  local top = quests + (all.PassivePointsToWeaponSetPoints or 0)
  local function set(n) return math.max(0, math.min(top - n, math.max(0, free) + most - n)) end
  return { free = free, ascendancy = 8 - asc, sets = { set(one), set(two) }, used = { one, two }, campaign = quests }
end
function do_.sets()
  -- the main skill cast from each weapon set it may be used in. Empty: it is only for one
  local g, r, n = build.skillsTab.socketGroupList[build.mainSocketGroup], {}, build.itemsTab:GetWeaponSetCount()
  local was, may = { g.set1, g.set2, g.set3 }, 0
  for i = 1, n do if was[i] ~= false then may = may + 1 end end
  if may < 2 then return { sets = r } end
  local flags = {}
  for _, x in ipairs(build.skillsTab.socketGroupList) do flags[x] = { x.set1, x.set2, x.set3 } end
  for i = 1, n do
    if was[i] ~= false then
      for k = 1, 3 do g["set" .. k] = k == i end
      again()
      local hand = function(name) return build.itemsTab.items[build.itemsTab.slots[weaponSetSlotName(name, i)].selItemId] end
      local one = hand("Weapon 1")
      if (one or hand("Weapon 2")) and g["set" .. i] and weapons() == i then r[#r + 1] = { set = i, now = numbers(build.calcsTab.mainOutput), weapon = one and (one.title or one.name) or nil } end
      for x, f in pairs(flags) do x.set1, x.set2, x.set3 = f[1], f[2], f[3] end
    end
  end
  again(); source = main_skill().skillData.triggerSourceUUID
  return { sets = r }
end
function do_.spirit()
  -- what each skill he keeps up takes of his Spirit, and what those that are switched off in the build would take
  local list = build.skillsTab.socketGroupList
  local function taken_(want)
    local r, at = {}, {}
    for _, skill in ipairs(build.calcsTab.mainEnv.player.activeSkillList) do
      local g, n = skill.socketGroup, skill.skillData.SpiritReservedBase
      if g and want(g) and whole(n) and n > 0 then
        if not at[g] then at[g] = { name = StripEscapes(g.displayLabel or skill.activeEffect.grantedEffect.name), spirit = 0 }; r[#r + 1] = at[g] end
        at[g].spirit = at[g].spirit + n
      end
    end
    return r
  end
  local now, on, off, more = build.calcsTab.mainOutput, taken_(function() return true end), {}, {}
  for _, g in ipairs(list) do if not g.enabled and #(g.gemList or {}) > 0 then off[#off + 1] = g; off[g] = true; g.enabled = true end end
  local r = { total = now.Spirit or 0, free = now.SpiritUnreserved or 0, on = on }
  if #off > 0 then
    again(); more = taken_(function(g) return off[g] end)
    for _, g in ipairs(off) do g.enabled = false end
    again()
  end
  r.off = more
  return r
end
function do_.passives()
  -- each passive with everything that hangs on it taken out once. moves: another number than damage and survivability changes
  local calc, r = build.calcsTab:GetMiscCalculator(), {}
  local _, base = build.calcsTab:GetMiscCalculator()
  local set = weapons()
  local function idle_set(node) local m = node.allocMode or 0; return m ~= 0 and m ~= set end          -- only counts with the other weapon set
  local others = 0
  for _, node in pairs(build.spec.allocNodes) do if idle_set(node) then others = others + 1 end end
  for _, node in pairs(build.spec.allocNodes) do
    if not idle_set(node) and (node.type == "Normal" or node.type == "Notable" or node.type == "Keystone" or node.type == "Socket") and not node.isQuestReward and not node.isFreeAllocate then
      local out, names, ids, n, odd, plain, lines, off, other = {}, {}, { node.id }, 0, false, 0, {}, {}, false
      for _, d in ipairs(node.depends or { node }) do
        if d.alloc and not out[d] then
          out[d] = true; n = n + 1; other = other or idle_set(d)
          if d ~= node then names[#names + 1] = d.dn; ids[#ids + 1] = d.id end
          for i, m in ipairs(d.mods or {}) do
            odd = odd or m.extra and true or false
            if waits(m.list) then off[#off + 1] = d.sd and d.sd[i] or d.dn end
          end
          if d.isAttribute then plain = plain + 1 else for _, l in ipairs(d.sd or {}) do lines[#lines + 1] = l end end
        end
      end
      out[node] = true; fresh()
      local ok, o = pcall(calc, { removeNodes = out }, parts ~= nil)
      if ok then
        r[#r + 1] = { id = node.id, name = node.dn, type = node.type, lines = node.sd, attribute = node.isAttribute and true or false, points = math.max(1, n), with = names, ids = ids, odd = odd, plain = plain, all = lines, off = off, other = other,
          set = node.allocMode or 0, ascendancy = node.ascendancyName, new = numbers(o) }
      end
    end
  end
  return { now = numbers(base), each = r, set = set, others = others }
end
function do_.anoints(q)
  -- the notables an amulet can be anointed with, q.n of them from number q.from on: the numbers with his amulet and that one in place of the one it has
  local all = {}
  for _, node in pairs(build.spec.nodes) do if node.recipe and #node.recipe > 0 and node.type == "Notable" and not node.ascendancyName then all[#all + 1] = node end end
  table.sort(all, function(a, b) return a.id < b.id end)
  local old = worn("Amulet")
  if not old then return { of = #all, each = {}, none = true } end
  local bare_, had = item_of(old:BuildRaw()), anointed(old.enchantModLines)
  for i = #bare_.enchantModLines, 1, -1 do if bare_.enchantModLines[i].line:find("^Allocates ") then table.remove(bare_.enchantModLines, i) end end
  bare_:BuildAndParseRaw()
  local calc, r = build.calcsTab:GetMiscCalculator(), {}
  fresh()
  local without = numbers(calc({ repSlotName = "Amulet", repItem = bare_ }, parts ~= nil))
  for i = q.from, math.min(#all, q.from + q.n - 1) do
    local node = all[i]
    local mine = false
    for _, l in ipairs(had) do mine = mine or l.line:find("Allocates " .. node.dn, 1, true) and #l.line == #("Allocates " .. node.dn) end
    local one = { name = node.dn, lines = node.sd, emotions = node.recipe, mine = mine or nil, has = node.alloc and not mine or nil }
    if not one.has then
      fresh()
      local ok, o = pcall(calc, { repSlotName = "Amulet", repItem = bare_, addNodes = { [node] = true } }, parts ~= nil)
      if ok then one.new = numbers(o) end
    end
    r[#r + 1] = one
  end
  local _, base = build.calcsTab:GetMiscCalculator()
  return { now = numbers(base), without = without, of = #all, each = r, corrupted = old.corrupted and true or false, has = had[1] and said(had[1]) or nil }
end
function do_.plus(q)
  -- his own item in this place (nothing there: a bare one of q.base) with each of q.lines on top, and the level the skill he casts has then
  local calc, old, r = build.calcsTab:GetMiscCalculator(), worn(q.slot), {}
  local raw = old and old:BuildRaw() or q.base and bare(q.base, true)
  if not raw then return { each = r, none = true } end
  local base = tried(calc, q.slot, item_of(raw))
  local level = levels()
  for i, line in ipairs(q.lines) do
    local it = item_of(raw)
    for l in line:gmatch("[^\n]+") do local list, extra = modLib.parseMod(l); it.explicitModLines[#it.explicitModLines + 1] = { line = l, modList = list or {}, extra = extra } end
    it:BuildModList()
    r[i] = { new = tried(calc, q.slot, it), level = levels() }
  end
  return { now = base, level = level, each = r }
end
function do_.level()                           -- the level of the skill he casts, of its gem, and how many more still count: each skill has a table of levels, and what's above it adds nothing
  fresh()
  local one, left = GlobalCache.cachedData.MAIN[source or cacheSkillUUID(main_skill(), build.calcsTab.mainEnv)], nil
  local gem = one and one.ActiveSkill.activeEffect.srcInstance
  for _, skill in ipairs({ one and one.ActiveSkill, main_skill() }) do
    local e = skill and skill.activeEffect
    if e and e.level and #(e.grantedEffect.levels or {}) > 1 then left = math.min(left or 1000, math.max(0, #e.grantedEffect.levels - e.level)) end
  end
  gem = gem and not gem.fromItem and gem.gemData and gem or nil
  local can, later = nil, nil                  -- the highest level of this gem that his character can use, and the next one: { its level, the character's level for it }
  for i = 1, gem and gem.gemData.naturalMaxLevel or 0 do
    local row = gem.gemData.grantedEffect.levels[i]
    local from = row and row.levelRequirement
    if from and from <= build.characterLevel then can = i elseif from and not later then later = { i, from } end
  end
  return { level = levels(), left = left, gem = gem and gem.level, can = can, later = later }
end
function do_.quality(q)
  -- jewellery: from which quality on a line about levels of skills gives one more, for the catalyst that makes it stronger
  local calc, old, r = build.calcsTab:GetMiscCalculator(), worn(q.slot), {}
  if not old or not (old.type == "Amulet" or old.type == "Ring") then return { steps = r } end
  local function number(it) local n = 0; for _, l in ipairs(it.explicitModLines) do local t = itemLib.applyRange(l.line, l.range or 1, l.valueScalar) or l.line; if t:find(" to Level of ") then n = n + (tonumber(t:match("%+(%d+)")) or 0) end end return n end
  local kinds = { "Flesh", "Neural", "Carapace", "Uul-Netol's", "Xoph's", "Tul's", "Esh's", "Chayula's", "Reaver", "Sibilant", "Skittering", "Adaptive", "Necrotic" }
  local function plain(l) return (l:gsub("%(.-%)", "#"):gsub("%d+", "#"):gsub("^%+", "")) end
  local tags = {}                              -- a copied item doesn't say which catalyst its lines go with: Path of Building's list of modifiers does
  for _, m in pairs(data.itemMods.Item) do
    if #(m.modTags or {}) > 0 and #m == 1 and m[1]:find(" to Level of ") then tags[plain(m[1])] = tags[plain(m[1])] or m.modTags end         -- a modifier with Mana as well goes with another one
  end
  local function with(kind, quality)
    local it = item_of(old:BuildRaw())
    for _, l in ipairs(it.explicitModLines) do if #(l.modTags or {}) == 0 then l.modTags = tags[plain(l.line)] or l.modTags end end
    it.catalyst, it.catalystQuality = kind, quality; it:BuildAndParseRaw(); return it
  end
  for i, name in ipairs(kinds) do
    local was = number(with(i, 0))
    if was > 0 then
      for quality = 1, 40 do
        local it = with(i, quality)
        if number(it) > was then
          r[#r + 1] = { catalyst = name .. " Catalyst", quality = quality, from = was, to = number(it), new = tried(calc, q.slot, it) }; was = number(it)
        end
      end
    end
  end
  local _, base = build.calcsTab:GetMiscCalculator()
  return { now = numbers(base), steps = r, corrupted = old.corrupted and true or false, quality = old.catalystQuality or 0, kind = old.catalyst and kinds[old.catalyst] or nil, name = old.title or old.name }
end
function do_.sockets()
  -- the runes in what he wears, and what else could go there
  local r = {}
  for _, name in ipairs(GEAR) do
    local it = worn(name)
    if it and (it.itemSocketCount or 0) > 0 then
      local can, runes = {}, {}
      for _, x in ipairs(build.itemsTab:GetValidRunesForItem(it)) do if x.name ~= "None" and not x.isSocketBound then can[#can + 1] = { name = x.name, lines = x.lines, level = x.req or 0, limit = x.limit, type = x.type } end end
      for i = 1, it.itemSocketCount do runes[i] = it.runes[i] or "None" end
      r[#r + 1] = { slot = name, name = it.title or it.name, base = it.baseName, type = it.type, runes = runes, can = can, corrupted = it.corrupted and true or false }
    end
  end
  return { items = r }
end
local function runed(it, runes)                -- a copy of an item with these runes in it
  local x = item_of(it:BuildRaw())
  for i = 1, x.itemSocketCount do x.runes[i] = runes[i] or "None" end
  x:UpdateRunes(); x:BuildModList()
  return x
end
function do_.runes(q)
  -- his item in this place with each of these sets of runes
  local calc, it, r = build.calcsTab:GetMiscCalculator(), worn(q.slot), {}
  if not it then return { each = r } end
  for i, some in ipairs(q.sets) do r[i] = tried(calc, q.slot, runed(it, some)) end
  local _, base = build.calcsTab:GetMiscCalculator()
  return { now = numbers(base), each = r, raw = q.raw and runed(it, q.sets[1]):BuildRaw() or nil }
end
function do_.jewels()
  -- the jewel sockets of his passive tree and what is in them
  local r = {}
  for id, slot in pairs(build.itemsTab.sockets or {}) do
    if build.spec.allocNodes[id] then
      local it = build.itemsTab.items[slot.selItemId or 0]
      r[#r + 1] = { slot = slot.slotName, name = it and (it.title or it.name) or nil, base = it and it.baseName or nil, rarity = it and it.rarity or nil }
    end
  end
  table.sort(r, function(a, b) return a.slot < b.slot end)
  return { sockets = r }
end
function do_.emotions()
  -- what each Liquid Emotion puts on a jewel: {name, base, side, line}
  local r = {}
  for _, e in pairs(data.emotions) do
    for base, sides in pairs(e.mods or {}) do
      for side, id in pairs(sides) do
        local m = data.itemMods.Jewel[id]
        if m and not e.radiusJewel then r[#r + 1] = { name = e.name, base = base, side = side:lower(), line = table.concat(m, "\n"), group = m.group } end
      end
    end
  end
  table.sort(r, function(a, b) return a.name .. a.base .. a.side < b.name .. b.base .. b.side end)
  return { each = r }
end
function do_.unique(q)
  -- a unique by its name, the version of today, its lowest rolls. q.slot: with each random line at its lowest and its highest there, and each corruption it can have
  local found = nil
  for _, it in pairs(main.uniqueDB.list) do if it.title == q.name and (not q.base or it.baseName == q.base or not found) then found = it end end
  if not found then return { unknown = true } end
  local it = item_of(found:BuildRaw())
  local function to(x, at) for _, kind in ipairs({ "implicitModLines", "explicitModLines" }) do for _, l in ipairs(x[kind]) do if l.range then l.range = at end end end x:BuildAndParseRaw(); return x end
  to(it, 0)
  local r = { name = it.title, base = it.baseName, raw = it:BuildRaw(), random = {}, corruptions = {}, variants = it.variantList }
  if not q.slot or not valid(it, q.slot) then return r end
  local calc = build.calcsTab:GetMiscCalculator()
  r.low = tried(calc, q.slot, it)
  for _, kind in ipairs({ "implicitModLines", "explicitModLines" }) do
    for i, l in ipairs(it[kind]) do
      if l.range and l.line:find("%(%-?[%d.]+%-%-?[%d.]+%)") and it:CheckModLineVariant(l) then
        local x = item_of(it:BuildRaw()); x[kind][i].range = 1; x:BuildAndParseRaw()
        r.random[#r.random + 1] = { line = StripEscapes(l.line), low = said(l), high = said(x[kind][i]), new = tried(calc, q.slot, x) }
      end
    end
  end
  for i, line in ipairs(q.add or {}) do                            -- what a Vaal Orb can put on it
    local x = item_of(it:BuildRaw())
    for l in line:gmatch("[^\n]+") do local list, extra = modLib.parseMod(l); x.enchantModLines[#x.enchantModLines + 1] = { line = l, modList = list or {}, extra = extra } end
    x:BuildModList()
    r.corruptions[i] = tried(calc, q.slot, x)
  end
  return r
end
local on, hand, charms, limit, sets = {}, nil, nil, nil, nil
local function wear(want)                      -- what a budget plan has bought so far, place -> text: on for this question, off again for the next one without it
  local tab, other = build.itemsTab, false
  for name, o in pairs(on) do other = other or want[name] ~= o.text end
  for name in pairs(want) do other = other or not on[name] end
  if not other then return end
  if not charms then                           -- as it is on him: a belt with fewer charm slots makes Path of Building take some off, a weapon that a skill can't use sends it to the other set
    charms, limit, sets = {}, tab.activeItemSet.charmLimit, {}
    for _, g in ipairs(build.skillsTab.socketGroupList) do sets[g] = { g.set1, g.set2, g.set3 } end
    for i = 1, 6 do local s = tab.slots["Charm " .. i]; if s then charms[#charms + 1] = { slot = s, id = s.selItemId, active = s.active } end end
  end
  if hand then hand.slot:SetSelItemId(hand.was); hand = nil end
  for name, o in pairs(on) do
    if want[name] ~= o.text then o.slot:SetSelItemId(o.was); tab:DeleteItem(o.item, true); on[name] = nil end
  end
  for name, text in pairs(want) do
    local slot, it = tab.slots[real(name)], not on[name] and item_of(text)
    if slot and it then
      tab:AddItem(it, true); on[name] = { text = text, slot = slot, was = slot.selItemId, item = it }; slot:SetSelItemId(it.id)
    end
  end
  for _, c in ipairs(charms) do
    c.slot:SetSelItemId(c.id); c.slot.active = c.active; tab.activeItemSet[c.slot.slotName].active = c.active
    if c.slot.controls.activate then c.slot.controls.activate.state = c.active end
  end
  tab.activeItemSet.charmLimit = limit
  for g, s in pairs(sets) do g.set1, g.set2, g.set3 = s[1], s[2], s[3] end
  if goes(worn("Weapon 1"), "Weapon 1") then                                      -- it takes both hands: the other one is empty
    hand = { slot = tab.slots[real("Weapon 2")] }; hand.was = hand.slot.selItemId; hand.slot:SetSelItemId(0)
  end
  again()
  local main = build.calcsTab.mainEnv.player.mainSkill
  source = main and main.skillData.triggerSourceUUID or nil
end
return function(what, q)
  if what == "load" then on, hand, charms = {}, nil, nil else wear(q.worn or {}) end
  if what == "skill" then charms = nil end     -- another skill can change them, too: from here on that is how it is
  return do_[what](q)
end
'''


def _reader(z, names):
    def read(name):
        name = (name.decode("utf-8", "replace") if isinstance(name, bytes) else str(name)).replace("\\", "/").lstrip("./")
        if name.lower().endswith(PICTURES):
            return b""                                    # the numbers don't need them, only that they are there
        if name in names:
            return z.read(name)
        return LEFT_OUT.get(name)
    return read


def _plain(v, lua_type):
    """A Lua table as Python's own lists and dictionaries."""
    if isinstance(v, bytes):
        return v.decode("utf-8", "replace")
    if lua_type(v) != "table":
        return v
    d = {k.decode() if isinstance(k, bytes) else k: _plain(x, lua_type) for k, x in v.items()}
    return [d[i] for i in range(1, len(d) + 1)] if all(isinstance(k, int) for k in d) else d              # an empty one: a list


def _shut(_obj, name, _setting):
    raise AttributeError(f"{name}: closed")


def closed(lj, read):
    """A Lua that can calculate and nothing else (WALLS). read(name) gives it its own files; what a Python function has inside is closed, too."""
    lua = lj.LuaRuntime(encoding=None, unpack_returned_tuples=True, register_eval=False, register_builtins=False, attribute_filter=_shut)
    lua.execute(WALLS.encode())
    lua.execute(FILES.encode(), read)
    return lua


def start_engine(path=FILE):
    """(ask function, version). ask("item", {...}) -> the answer as Python values. Raises when the engine or the library isn't there."""
    import lupa.luajit21 as lj
    z = zipfile.ZipFile(path)
    about = json.loads(z.read("engine.json"))
    lua = closed(lj, _reader(z, set(z.namelist())))
    call = lua.execute(LUA.encode())

    def table(v):
        if isinstance(v, str):
            return v.encode("utf-8", "replace")
        if isinstance(v, dict):
            return lua.table_from({k.encode(): table(x) for k, x in v.items()})
        if isinstance(v, (list, tuple)):
            return lua.table_from([table(x) for x in v])
        return v
    return lambda what, q: _plain(call(what.encode(), table(q)), lj.lua_type), about["version"]


class Gone(Exception):
    """The window closed: nobody is there for the answer."""


def serve(inp=None, out=None):
    """The engine's process: one question per line, one answer per line. It ends when the window does, quietly, whatever it was doing."""
    try:
        _serve(inp or os.fdopen(os.dup(0), "rb"), out or os.fdopen(os.dup(1), "wb", 0))
    except Gone:
        pass


def _temple():
    """Only for tools/try_engine.py, before a release: does the Temple page's planner work in the packed program, too? It is its example, planned."""
    import poe2_temple as TP
    got, old = {}, threading.stack_size(TP.STACK)           # as on the page: the planner calls itself often, and a program's first thread has 1 MB of stack on Windows

    def work():
        try:
            planner = TP.Planner()
            planner.load("")
            got.update(steps=[b["text"] for b in planner.act("load:demo")["blocks"] if b["k"] == "step"], fast=planner.lua is not None)
        except Exception as e:
            got.update(error=f"{type(e).__name__}: {e}"[:300])
    t = threading.Thread(target=work)
    try:
        t.start()
    finally:
        threading.stack_size(old)
    t.join()
    return got


def _serve(inp, out):
    def say(d):
        line = memoryview(json.dumps(d).encode() + b"\n")
        try:
            while line:
                line = line[out.write(line) or 0:]
            out.flush()
        except (OSError, ValueError):
            raise Gone from None
    try:
        ask, version = start_engine()
    except Exception as e:
        say({"id": 0, "error": f"{type(e).__name__}: {e}"[:400]})
        return
    say({"id": 0, "version": version})
    for line in inp:
        q = {}
        try:
            q = json.loads(line)
            t = time.time()
            say({"id": q["id"], "answer": _temple() if q["do"] == "temple" else ask(q["do"], q.get("with") or {}), "seconds": round(time.time() - t, 3)})
        except Gone:
            raise
        except Exception as e:
            say({"id": q.get("id"), "error": re.sub(r"\^(x[0-9A-Fa-f]{6}|\d)", "", f"{e}").strip()[:400]})


# ---------------------------------------------------------------------------------------------------------------
# the window's side
# ---------------------------------------------------------------------------------------------------------------
def missing():
    """What the check needs and isn't there: "library", "file" or ""."""
    import importlib.util
    if not getattr(sys, "frozen", False) and importlib.util.find_spec("lupa") is None:
        return "library"
    return "" if os.path.exists(FILE) else "file"


def command():
    if getattr(sys, "frozen", False):
        return [sys.executable, FLAG]
    return [sys.executable, os.path.join(HERE, "poe2_engine.py")]


class Engine:
    """Starts the engine's process for the first question and stops it when nobody asked for a while. Every answer comes to then(answer, error) on
    a thread of its own: the window passes it on to itself. The build is given once and again after a new start."""
    IDLE = 300                            # seconds without a question, then the memory is free again
    PATIENCE = 15                         # seconds it gets to end by itself. A packed app unpacks itself into a folder of 42 MB in the
                                          # temporary files and removes it at its end: killed, it leaves the folder behind, every time

    def __init__(self, cmd=None):
        self.cmd = cmd or command()
        self.q, self.p, self.version = queue.Queue(), None, ""
        self.build = None                 # the question that loads the build, asked again after a new start
        self.skill = None
        self.every = (None, None)         # every skill's damage, and the build it is of
        threading.Thread(target=self._run, daemon=True).start()

    def load(self, xml, then, saved=None, change=None, skill="", rewards=()):
        """saved: the numbers that came with the code (poe2_build.Build.stats). change(xml): the build is calculated with what this makes of it (the
        guide's enemy and charges, poe2_upgrades.same_fight); the answer's "own" then has the numbers without the change. skill: the one the player picked
        last, by name. If he has it and it isn't the build's main one, the answer's "picked" has its numbers, and every question from then on is for it. Without such a pick
        it is another one than the build's main one only when that one is far behind (best_skill); "picked" then has "instead": the label and the damage of the build's own.
        rewards: names of rewards from the Logbooks he says he has. They only count for a code that says nothing about the campaign's rewards: then the answer's "asks" lists them all."""
        self.q.put(("load", {"xml": xml, "saved": saved or {}, "change": change, "skill": skill, "rewards": list(rewards)}, then, True))

    def look(self, xml, then, saved=None, skill="", mine=(), far=False):
        """Another build's numbers, once (the guide's): then the player's own is loaded again. skill: whose damage; mine: the player's skills, his main one
        first, when he hasn't picked any: then it's the other build's main skill if he has it, or his. A build without that skill: its main one.
        far: the other build can be an import from the game, too: its strong skill counts as its main one (best_skill), unless a skill is named. That takes a few seconds.
        The answer: "now", "label" (the skill), "skills" (all their names) and "worn" ({place: the item with its text})."""
        self.q.put(("look", {"xml": xml, "saved": saved or {}, "skill": skill, "mine": list(mine), "far": far}, then, False))

    def pick_skill(self, index, then):
        self.skill = ("skill", {"index": index})
        self.q.put((*self.skill, then, False))

    def ask(self, what, with_, then):
        self.q.put((what, with_, then, False))

    def close(self):
        self.q.put(None)

    def _stop(self):
        p, self.p = self.p, None
        if p is not None:
            try:
                p.stdin.close()                   # no more questions: it ends by itself
            except Exception:
                pass
            try:
                p.wait(self.PATIENCE)
            except Exception:
                p.kill()

    def _start(self):
        flags = {"creationflags": 0x08000000 | 0x00004000} if sys.platform.startswith("win") else {}      # no window, below normal priority
        env = {k: v for k, v in os.environ.items() if not k.startswith(("_PYI", "_MEI"))}
        self.p = subprocess.Popen(self.cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, **flags)
        hello = self._hear(0)
        self.version = hello.get("version", "")

    def _hear(self, number):
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("the engine stopped")
            d = json.loads(line)
            if d.get("id") == number:
                if d.get("error"):
                    raise ValueError(d["error"])
                return d

    def _one(self, n, what, with_):
        self.p.stdin.write(json.dumps({"id": n, "do": what, "with": with_}).encode() + b"\n")
        self.p.stdin.flush()
        answer = self._hear(n)["answer"]
        if what == "load":
            answer["slots"] = answer["slots"] or {}        # Lua has one kind of table: an empty one arrives as a list
        return answer

    def _load(self, n, xml, saved, mine=None):
        """The build as it is, or with the campaign's rewards when that comes closer to the numbers it brought along. Without any numbers: with them
        from level 60, when the campaign is over. mine: the names of rewards from the Logbooks the player has (None: another one's build)."""
        self.build, self.skill = ("load", {"xml": xml}), None
        first = self._one(n, *self.build)
        apart = check(saved, first["now"])
        if first["quests"] or not apart[1] and (apart[0] or first["level"] < 60):
            return first
        self.build = ("load", {"xml": carry_over(xml, quests())})
        second = self._one(n, *self.build)
        if len(check(saved, second["now"])[1]) <= len(apart[1]):
            asks = first.get("rewards") or [] if mine is not None else []
            have = [["", l] for r in asks if r["name"] in mine for l in r["lines"]]
            if have:
                self.build = ("load", {"xml": carry_over(xml, quests() + have)})
                second = dict(self._one(n, *self.build), own=second["now"])
            return dict(second, asks=asks)
        self.build = ("load", {"xml": xml})
        return self._one(n, *self.build)

    def _changed(self, n, answer, change):
        """The same build in another fight. One that can't be changed stays as it is."""
        plain = self.build
        try:
            self.build = ("load", {"xml": change(plain[1]["xml"]), "changed": True})
            return dict(self._one(n, *self.build), own=answer.get("own") or answer["now"], asks=answer.get("asks") or [])
        except ValueError:
            self.build = plain
            return dict(self._one(n, *plain), own=answer.get("own") or answer["now"], asks=answer.get("asks") or [])

    def _picked(self, n, answer, label):
        """The skill he picked, or the one that counts in place of a build's small main one, in one go with the load: nothing that's already waiting is answered for the
        build's main one."""
        all_, instead = self._one(n, "skills", {"names": True}), None
        i = next((s["index"] for s in all_["skills"] if s["label"] == label), None) if label else None
        if i is None and any(s["index"] != all_["main"] for s in all_["skills"]):
            all_ = self._all(n)
            best = best_skill(all_)
            if best:
                i, label = best["index"], best["label"]
                own = next((s for s in all_["skills"] if s["index"] == all_["main"]), None)
                instead = {"label": own["label"], "damage": damage(own["now"])} if own else {"label": "", "damage": 0}
        if i is None or i == all_["main"]:
            return answer
        self.skill = ("skill", {"index": i})
        return dict(answer, picked=dict(self._one(n, *self.skill), label=label, **({"instead": instead} if instead else {})))

    def _all(self, n):
        """Every skill with its numbers, worked out once for a build: that takes a few seconds."""
        if self.every[0] is not self.build:
            self.every = self.build, self._one(n, "skills", {})
        return self.every[1]

    def _look(self, n, with_):
        mine, skill = self.build, self.skill
        try:
            r = self._load(n, with_["xml"], with_["saved"])
            all_ = self._one(n, "skills", {"names": True})["skills"]
            main = next((s["label"] for s in all_ if s["index"] == r["main"]), "")
            best = best_skill(self._one(n, "skills", {})) if with_.get("far") and not with_["skill"] else None
            its = best["label"] if best else main
            want = with_["skill"] or (its if its in with_["mine"] or not with_["mine"] else with_["mine"][0])
            i = next((s["index"] for s in all_ if s["label"] == want), None) if want != main else None
            if i is not None:
                r.update(self._one(n, "skill", {"index": i}))
            r.update(skills=[s["label"] for s in all_], label=main if i is None else want, worn=self._one(n, "gear", {})["slots"], spirit=self._one(n, "spirit", {}))
            return r
        finally:
            self.build, self.skill = mine, skill
            for q in (mine, skill):
                if q:
                    self._one(n, *q)

    def _why(self, n, with_):
        """What each stat of a new item brings, and each one that goes (poe2_why.answer): the engine's questions "parts" and "without"."""
        import poe2_why                                    # it needs this module: not at the top
        try:
            return poe2_why.answer(lambda what, q: self._one(n, what, q), with_)
        except (KeyError, IndexError, TypeError, AttributeError) as e:                             # an odd item isn't a reason to start the engine again
            raise ValueError(f"{type(e).__name__}: {e}")

    def _run(self):
        n = 0
        while True:
            try:
                job = self.q.get(timeout=self.IDLE if self.p is not None else None)
            except queue.Empty:
                self._stop()
                continue
            if job is None:
                self._stop()
                return
            what, with_, then, is_build = job
            answer, error = None, ""
            for again in (False, True):
                try:
                    if self.p is None:
                        self._start()
                        if self.build and not is_build:
                            n += 1
                            self._one(n, *self.build)
                            if self.skill and what != "skill":
                                n += 1
                                self._one(n, *self.skill)
                    n += 1
                    if is_build:
                        answer = self._load(n, with_["xml"], with_["saved"], with_.get("rewards") or [])
                        if with_.get("change"):
                            answer = self._changed(n, answer, with_["change"])
                        answer = self._picked(n, answer, with_.get("skill"))
                    else:
                        answer = self._look(n, with_) if what == "look" else self._why(n, with_) if what == "why" else \
                            self._all(n) if what == "skills" and not with_ and self.build else self._one(n, what, with_)
                    error = ""
                    break
                except ValueError as e:                    # the engine's own answer: asking again won't change it
                    error = str(e)
                    break
                except Exception as e:                     # its process is gone: once more with a new one
                    error = f"{type(e).__name__}: {e}"
                    self._stop()
            try:
                then(answer, error)
            except Exception:
                pass


# ---------------------------------------------------------------------------------------------------------------
# the build's code
# ---------------------------------------------------------------------------------------------------------------
def quests(path=FILE):
    with zipfile.ZipFile(path) as z:
        return json.loads(z.read("engine.json"))["quests"]


def tree(xml):
    """The build's XML as a tree. A line break inside a setting (a reward of two lines) stays one: XML readers make a space of it, Path of Building doesn't."""
    from poe2_build import xml_tree
    return xml_tree(re.sub(r'="[^"<>]*"', lambda m: m.group(0).replace("\r", "").replace("\n", "&#10;").replace("\t", "&#9;"), xml))


def carry_over(xml, rewards):
    """The build with the campaign's rewards the way 0.27 takes them. Every reward counted in the old version unless its box was cleared; where the player picks one, the pick is in the settings."""
    root = tree(xml)
    cfg = root.find("Config")
    if cfg is None:
        return xml
    for part in [cfg] + cfg.findall("ConfigSet"):
        if part is cfg and cfg.find("ConfigSet") is not None:
            continue
        mine, lines = {i.get("name"): i for i in part.findall("Input")}, []
        for key, line in rewards:
            i = mine.get(key)
            if line:
                lines += [line] if i is None or i.get("boolean") != "false" else []
            elif i is not None and i.get("string") not in (None, "", "None"):
                lines += [x.strip() for x in re.split(r"[\r\n\t]+", i.get("string")) if x.strip()]
        block = ET.SubElement(part, "CustomModifierBlock", {"title": "Campaign", "enabled": "true"})
        block.text = "\n".join(lines)
    return ET.tostring(root, encoding="unicode")


def middle(text):
    """A mod's text with the middle of its ranges, one line for each stat: "+(100-119) to maximum Life" -> "+110 to maximum Life"."""
    def mid(m):
        a, b = float(m.group(1)), float(m.group(2))
        decimals = max(len(x.split(".")[1]) if "." in x else 0 for x in m.groups())
        return f"{round((a + b) / 2, decimals):g}" if decimals else str(int((a + b) / 2 + 0.5))
    return "\n".join(re.sub(r"\((-?[\d.]+)-(-?[\d.]+)\)", mid, text).split(" / "))


def stats_for(pool, names):
    """[(side, family, mod id, text)]: the best tier of every stat this base can roll at the pool's item level. names: {mod id: (name, text, ...)}"""
    out = []
    for side in ("prefix", "suffix"):
        best = {}
        for m in pool.base.get(side, []):
            if m[3] > 0 and m[1] in names and m[2] >= best.get(m[0], (0,))[0]:
                best[m[0]] = (m[2], m[1])
        out += [(side, fam, mid, names[mid][1]) for fam, (_lvl, mid) in best.items()]
    return out


def ranking(now, worth, stats, which, least=0.1):
    """[(gain in %, side, family, mod id, text)], best first. which: 0 damage, 1 survivability. A line the engine can't read is left out."""
    out = []
    for new, s in zip(worth, stats):
        p = verdict(now, new)[which] if new else None
        if p is not None and p >= least:
            out.append((p, *s))
    return sorted(out, key=lambda x: -x[0])


SAME = ("Life", "Spirit", "EnergyShield", "FireResist", "ColdResist", "LightningResist", "ChaosResist", "Evasion", "TotalEHP")


def check(saved, now):
    """(numbers compared, [(name, in the code, the engine's)] that are more than 1% apart). saved: the numbers Path of Building put in the code."""
    both = [(k, saved[k], now[k]) for k in SAME if saved.get(k) is not None and now.get(k) is not None]
    return len(both), [(k, a, b) for k, a, b in both if abs(a - b) > max(abs(a) * 0.01, 1)]


# ---------------------------------------------------------------------------------------------------------------
# the numbers in the player's words
# ---------------------------------------------------------------------------------------------------------------
def damage(n):
    """The one damage number: what the skill does per second with everything that burns, bleeds or poisons, all explosions of it added up; a minion
    build's minions; for a skill without a rate the average hit."""
    for k in ("AllDPS", "MinionDPS", "CombinedDPS", "TotalDPS", "AverageDamage", "AverageHit"):
        if (n.get(k) or 0) > 0:
            return n[k]
    return 0.0


FAR = 3                   # so many times the damage of the build's main skill


def best_skill(all_):
    """The skill that counts when nobody picked one and the build's main one is far behind: an import from the game makes the first skill on the list the main one, whatever it is (a player's bow
    character, 1 Jan 2027: 301 damage a second from a unique in the second weapon set, where his Ice Shot had 35,050; the page looked for bows for the wrong one). all_: the engine's answer to
    "skills", with the numbers. None: the build's main one stays: when it isn't the first on the list (then somebody picked it), and when it's a minion's (the number can be that of one of many).
    Left out are skills with a number that nobody reaches, because they need corpses or a full charge ("cond"). Hits aren't compared with damage a second. The weapon's basic attack ("basic") only
    counts when nothing else has damage. A main skill that isn't on the list is switched off, or Path of Building doesn't know it: then another one counts in any case."""
    skills, much = all_["skills"], lambda s: damage(s["now"])
    own = next((s for s in skills if s["index"] == all_["main"]), None)
    if own and (own is not skills[0] or own["now"].get("MinionDPS")):
        return None
    real = [s for s in skills if much(s) > 0 and not s.get("basic")] or skills
    best = max([s for s in real if s is not own and not s["average"] and not s.get("cond") and much(s) > 0], key=much, default=None)
    if own is None:
        return best or max(real, key=much, default=None)
    has = much(own)
    return best if best and (has <= 0 or not own["average"] and much(best) > FAR * has) else None


def change(new, old):
    """In percent; None without something to compare with."""
    return (new / old - 1) * 100 if old else None


def verdict(now, new):
    """(damage in %, survivability in %): None where the build has none."""
    return change(damage(new), damage(now)), change(new.get("TotalEHP") or 0, now.get("TotalEHP") or 0)


ROWS = (("Life", "Life", ""), ("EnergyShield", "Energy shield", ""), ("Mana", "Mana", ""), ("Armour", "Armour", ""), ("Evasion", "Evasion", ""),
        ("FireResist", "Fire resistance", "%"), ("ColdResist", "Cold resistance", "%"), ("LightningResist", "Lightning resistance", "%"), ("ChaosResist", "Chaos resistance", "%"),
        ("Str", "Strength", ""), ("Dex", "Dexterity", ""), ("Int", "Intelligence", ""), ("SpiritUnreserved", "Free Spirit", ""),
        ("LifeCost", "Life a cast costs", ""), ("ManaCost", "Mana a cast costs", ""), ("LifeOnKill", "Life on kill", ""), ("ManaOnKill", "Mana on kill", ""))
# what else of the engine's numbers a stat can move: none of it is in damage or survivability
ELSE = tuple((k, name[:1].lower() + name[1:] if not name.startswith(("Str", "Dex", "Int", "Life", "Mana")) else name) for k, name, _unit in ROWS) + (
    ("EffectiveMovementSpeedMod", "movement speed"), ("CastSpeed", "casts a second"), ("Speed", "how often the skill is used"), ("Spirit", "Spirit"), ("ManaRegenRecovery", "Mana regeneration"),
    ("LifeRegenRecovery", "Life regeneration"), ("StunThreshold", "stun threshold"), ("AilmentThreshold", "ailment threshold"), ("EffectiveLootRarityMod", "rarity of items found"),
    ("AreaOfEffectRadiusMetres", "area of effect"), ("Duration", "how long the skill lasts"), ("LifeLeechGainRate", "Life leech"), ("ManaLeechGainRate", "Mana leech"),
    ("EnergyShieldRechargeDelay", "when energy shield starts to recharge"), ("EnergyShieldRecharge", "energy shield recharge"), ("PresenceRadiusMetres", "presence"), ("ActionSpeedMod", "action speed"),
    ("LifeRecoveryRateMod", "Life recovery"), ("LightRadiusMod", "light radius"), ("CritChance", "critical hit chance"), ("FireResistTotal", "fire resistance over the cap"),
    ("ColdResistTotal", "cold resistance over the cap"), ("LightningResistTotal", "lightning resistance over the cap"), ("ChaosResistTotal", "chaos resistance over the cap"))


def elsewhere(now, new):
    """What a stat that changes neither damage nor survivability does change, in words: ["movement speed"]. []: no number of the engine moves. That can be because it does nothing for this
    build, or because Path of Building doesn't know that it does."""
    out = []
    for k, name in ELSE:
        a, b = now.get(k) or 0, new.get(k) or 0
        if abs(a - b) > 1e-6 * max(1, abs(a)) and name not in out and not (k.endswith("ResistTotal") and any(k[:-11] in (x or "").title() for x in out)):
            out.append(name)
    return [x for x in out if x != "free Spirit" or "Spirit" not in out]


def notes(now, new):
    """What gets worse without a percentage saying so, and that doesn't break the build: a cast that takes much more Life, or more mana than there is."""
    out, a, b, life = [], now.get("LifeCost") or 0, new.get("LifeCost") or 0, new.get("Life") or 0
    if b > a * 1.1 and b > 0.15 * life:
        out.append(f"A cast would cost about {b:,.0f} of your {life:,.0f} Life" + (f", {a:,.0f} before." if a else ". Now it costs none."))
    a, b, mana = now.get("ManaCost") or 0, new.get("ManaCost") or 0, new.get("ManaUnreserved", new.get("Mana")) or 0
    if b > mana and not (a > (now.get("ManaUnreserved", now.get("Mana")) or 0)):
        out.append(f"A cast would cost about {b:,.0f} mana, and you'd have only {mana:,.0f}.")
    return out


def rows(now, new):
    """[(name, before, after, unit)] of what changes, whole numbers."""
    out = []
    for k, name, unit in ROWS:
        a, b = round(now.get(k) or 0), round(new.get(k) or 0)
        if a != b:
            out.append((name, a, b, unit))
    a, b = (round(((n.get("EffectiveMovementSpeedMod") or 1) - 1) * 100) for n in (now, new))
    return out + ([("Movement speed", a, b, "%")] if a != b else [])


def highest(n, kind):
    """The maximum of a resistance: 75% for most builds, up to 90% with the right gear and passives."""
    return (n.get(kind + "Resist") or 0) + (n.get(f"Missing{kind}Resist") or 0)


def warnings(now, new, goals=None):
    """What the player loses that a percentage hides. goals: what he wants to have at least (poe2_upgrades): {"Fire": 82, "Str": 200, "Spirit": 30} and
    "spare", the percent over it that all three elements keep. Without one the build's own maximum counts, the one it has now, and what gear and gems need."""
    goals, out = goals or {}, []
    for k, name in (("Fire", "fire"), ("Cold", "cold"), ("Lightning", "lightning"), ("Chaos", "chaos")):
        if k == "Chaos" and goals.get(k) is None:
            continue
        aim, r, was, top = goals.get(k), new.get(k + "Resist") or 0, now.get(k + "Resist") or 0, highest(new, k)
        want = top if aim is None else aim
        total, spare = new.get(k + "ResistTotal"), 0 if k == "Chaos" else goals.get("spare") or 0
        if round(r) < want and r < was:
            out.append(f"Your {name} resistance falls to {r:.0f}% ({want - r:.0f}% under {'the cap' if aim is None else 'your goal'}).")
        elif aim is None and round(r) < round(was) and round(top) < round(highest(now, k)):
            out.append(f"Your {name} resistance falls from {was:.0f}% to {r:.0f}%: its maximum gets lower.")
        elif spare and total is not None and round(total) < want + spare and total < (now.get(k + "ResistTotal") or 0):
            out.append(f"Only {total - want:.0f}% spare {name} resistance is left, you want {spare}%.")
    for k, name in (("Str", "Strength"), ("Dex", "Dexterity"), ("Int", "Intelligence")):
        need = lambda n: max(n.get("Req" + k) or 0, goals.get(k) or 0) - (n.get(k) or 0)
        short, for_gear = need(new), (new.get("Req" + k) or 0) > (new.get(k) or 0)
        if short > 0 and short > need(now):
            out.append(f"You'd be {(new.get('Req' + k) or 0) - (new.get(k) or 0):.0f} {name} short for your gear or gems." if for_gear else
                       f"You'd be {short:.0f} {name} under your goal of {goals[k]}.")
    free, was, want = new.get("SpiritUnreserved") or 0, now.get("SpiritUnreserved") or 0, goals.get("Spirit") or 0
    if free < want and free < was:
        out.append(f"You'd be {-free:.0f} Spirit short: something you keep up would switch off." if free < 0 else f"Only {free:.0f} Spirit is left free, you want {want}.")
    return out


def percent(p):
    """"+4.2%", "no change", "unknown"."""
    if p is None:
        return "unknown"
    return "no change" if abs(p) < 0.05 else f"{p:+.1f}%" if abs(p) < 100 else f"{p:+,.0f}%"


if __name__ == "__main__":
    serve()
