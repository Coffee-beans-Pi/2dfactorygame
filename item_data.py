from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class ItemProperties:
    burnable: bool = False
    smeltable: bool = False
    smelt_result: Optional[str] = None


_ITEM_IDS = (
    "pickaxe",
    "chest",
    "dirt",
    "stone",
    "sand",
    "sapling",
    "seed",
    "twig",
    "coal_ore",
    "iron_ore",
    "copper_ore",
    "tin_ore",
    "furnace",
    "bronze_furnace",
    "bonsai_clay",
    "bonsai",
    "hemp",
    "clay",
    "glass",
    "glass_bottle",
    "glass_bottle_water",
    "glass_bottle_sap",
    "glass_bottle_rubber",
    "ingot_aluminum",
    "ingot_bronze",
    "ingot_chromium",
    "ingot_copper",
    "ingot_iron",
    "ingot_nickel",
    "ingot_tin",
    "ingot_steel",
    "iron_gear",
    "conveyor",
    "copper_powder",
    "tin_powder",
    "bronze_plate",
    "crafting_hammer",
    "crafting_mortar",
    "wrench",
    "wood",
)

ITEM_PROPERTIES = {item: ItemProperties() for item in _ITEM_IDS}
ITEM_PROPERTIES.update({
    "coal_ore": ItemProperties(burnable=True),
    "sapling": ItemProperties(burnable=True),
    "sand": ItemProperties(smeltable=True, smelt_result="glass"),
    "bonsai_clay": ItemProperties(smeltable=True, smelt_result="bonsai"),
    "iron_ore": ItemProperties(smeltable=True, smelt_result="ingot_iron"),
    "copper_ore": ItemProperties(smeltable=True, smelt_result="ingot_copper"),
    "tin_ore": ItemProperties(smeltable=True, smelt_result="ingot_tin"),
    "glass_bottle_sap": ItemProperties(
        smeltable=True,
        smelt_result="glass_bottle_rubber",
    ),
})

DEFAULT_ITEM_PROPERTIES = ItemProperties()


def get_item_properties(item):
    return ITEM_PROPERTIES.get(item, DEFAULT_ITEM_PROPERTIES)
