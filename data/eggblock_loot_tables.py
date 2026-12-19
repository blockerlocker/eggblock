import os, sys, urllib.request
from pathlib import Path

os.chdir(Path(__file__).resolve().parent.parent)
sys.path.append(str(Path.cwd()))

if not Path(Path(__file__).resolve().parent).name == "data":
    print(f"!-This module must be stored within the 'data' folder of your pack to generate correctly!")
    input("Press Enter to exit program...")
    sys.exit()

if not Path("blpack.py").is_file():
    with open("blpack.py", "w", encoding="utf-8") as blpack_main:
        blpack_main.write(urllib.request.urlopen("https://raw.githubusercontent.com/blockerlocker/blpack/main/blpack.py").read().decode('utf-8'))

import blpack

MCVERSION = blpack.import_config_version()

blpack.remove_paths([
    "data/minecraft/loot_table/gameplay/chicken_lay.json",
    "data/eggblock/loot_table/chicken_type.json"
])

item_list = blpack.get_registry_data(MCVERSION,"item")

egg_loot_table = {
    "type": "minecraft:gift",
    "pools": [
        {
            "entries": [
                {
                    "type": "minecraft:alternatives",
                    "children": []
                }
            ],
            "rolls": 1
        }
    ],
    "random_sequence": "minecraft:gameplay/chicken_lay"
}

chicken_type_loot_table = {
    "pools": [
        {
            "entries": [],
            "rolls": 1,
            "modifier": {
                "type": "minecraft:set_components",
                "components": {
                    "minecraft:equippable": {
                        "slot": "body"
                    },
                    "minecraft:enchantments": {
                        "minecraft:vanishing_curse": 1
                    }
                }
            }
        }
    ]
}

for item in item_list:
    if item != "air":
        egg_entry = {
            "type": "minecraft:item",
            "condition": {
                "type": "minecraft:entity_properties",
                "entity": "this",
                "predicate": {
                    "minecraft:equipment": {
                        "body": {
                            "items": item
                        }
                    }
                }
            },
            "name": item
        }

        egg_loot_table["pools"][0]["entries"][0]["children"].append(egg_entry)
        chicken_type_loot_table["pools"][0]["entries"].append({"type":"item","name":item})

blpack.json_to_file(egg_loot_table,"data/minecraft/loot_table/gameplay","chicken_lay")
blpack.json_to_file(chicken_type_loot_table,"data/eggblock/loot_table","chicken_type")