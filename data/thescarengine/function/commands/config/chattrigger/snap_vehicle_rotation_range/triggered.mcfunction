#data modify storage thescarengine:temp p.rules.kill_near_distance set from storage thescarengine:temp data.config.input.content.pages[0].raw
#data modify storage thescarengine:temp p.rules.kill_near_distance set from storage thescarengine:temp data.config.input.content.pages[0].raw
scoreboard players set .internal.config.temp1.is_success datapack.temp.thecarengine.main 0
function thescarengine:commands/config/chattrigger/snap_vehicle_rotation_range/check with storage thescarengine:temp data.config.input.content.pages[0]
function thescarengine:commands/config/refreshconfig
execute if score .internal.config.temp1.is_success datapack.temp.thecarengine.main matches 0 run tellraw @s [{text:"§cInvaild positive number: '"},{storage:"thescarengine:temp",nbt:"data.config.input.content.pages[0].raw",color:"red"},{text:"'",color:"red"}]
tag @s remove datapack.thescarengine.commands.config.set.snap_vehicle_rotation_range