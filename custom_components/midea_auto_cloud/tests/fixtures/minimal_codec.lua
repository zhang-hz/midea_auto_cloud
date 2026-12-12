-- Minimal vendor-style codec fixture for tests.
-- Mirrors the parts of the official Lua files that MideaCodec relies on:
-- local keyP + binToModel, a global dataToJson returning a status table, and
-- jsonToData for control encoding. It deliberately reports an official
-- comp_target_freq value so tests can prove extras never overwrite it.
local keyP = {}
local function binToModel(binData)
    keyP["official_zero"] = 0
    keyP["official_count"] = #binData
end

function jsonToData(jsonCmd)
    return "00"
end

function dataToJson(jsonCmd)
    keyP = {}
    binToModel({1, 2})
    return '{"status":{"power":"on","official_zero":0,"official_count":2,"official_true":true,"comp_target_freq":0}}'
end
