#this message shows up when player uses tce:info while tce:on


tellraw @s ["",{text:"--------------[",color:"gray"},{text:" T",color:"#01BABA"},{text:"C",color:"#54DCDC"},{text:"E ",color:"#A6FDFD"},{text:"]--------------",color:"gray"},{text:"\n"}]

tellraw @s [{text:"  Datapack Version: ",color:"#A6FDFD"},{text:"26.4 (data pack format 129)",color:"#54DCDC"}]
tellraw @s [{text:"  Resource Pack Version: ",color:"#A6FDFD"},{translate:"datapack.thecarengine.rs_version",fallback:"§cNULL",color:"#54DCDC"},{translate:"datapack.thecarengine.rs_active",fallback:"\n  [Download TCE Resource Pack]",color:"blue",with:[""],hover_event:{action:"show_text",value:"Click to go to download page."},click_event:{action:"open_url",url:"https://github.com/PotatoSheesh94/thecarengine-optimized-updated/releases"}}]

tellraw @s [{text:"\n"},{text:"----------------------------------",color:"gray"}]

