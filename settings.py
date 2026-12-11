from typing import NamedTuple


class BonusDropRule(NamedTuple):
    chance: float
    items: tuple
    rolls: int = 1


SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
WINDOW_TITLE = "factory_game"

TILE_SIZE = 40
MAP_WIDTH = 300
MAP_HEIGHT = 200

INITIAL_ZOOM = 1.0
MIN_ZOOM = 0.5
MAX_ZOOM = 3.0
CAMERA_MOVE_SPEED = 5
FPS = 60

TILE_COLORS = {
    "grass": (110, 170, 90),
    "water": (74, 120, 180),
    "rock": (128, 122, 112),
    "sand": (214, 194, 120),
}

RESOURCE_BY_TILE = {
    "grass": "dirt",
    "rock": "stone",
    "sand": "sand",
}

PLACEABLE_OBJECTS = {
    "chest": "chest",
    "conveyor": "conveyor",
    "furnace": "furnace",
    "bronze_furnace": "bronze_furnace",
    "bonsai": "bonsai",
}

BONUS_DROPS_BY_TILE_AND_TIER = {
    ("grass", 1): (
        BonusDropRule(0.1, ("sapling", "twig", "seed")),
    ),
    ("rock", 1): (
        BonusDropRule(
            0.3,
            ("coal_ore", "iron_ore", "copper_ore", "tin_ore"),
        ),
    ),
}

BACKGROUND_COLOR = (30, 30, 30)
GRID_COLOR = (63, 63, 63)
HOVER_COLOR = (255, 255, 255)
UI_SLOT_COLOR = (65, 65, 65)
UI_BORDER_COLOR = (130, 130, 130)
INVENTORY_VEIL_COLOR = (215, 215, 215, 105)
INVENTORY_PANEL_COLOR = (65, 65, 65, 225)
INVENTORY_PANEL_BORDER_COLOR = (238, 238, 238)
INVENTORY_COLUMNS = 9
INVENTORY_ROWS = 6
SLOT_SIZE = 50
SLOT_GAP = 4
FURNACE_PANEL_WIDTH = 540
FURNACE_PANEL_HEIGHT = 550
FURNACE_INVENTORY_ROWS = 3
FURNACE_INVENTORY_Y = 225
FURNACE_HOTBAR_Y = 450
FURNACE_HOTBAR_SLOT_STEP = SLOT_SIZE + SLOT_GAP
CHEST_UI_WIDTH = 540
CHEST_UI_HEIGHT = 575
CHEST_UI_SLOT_SIZE = 44
CHEST_UI_SLOT_GAP = 4
CHEST_UI_SLOT_X = 56
CHEST_UI_CHEST_Y = 50
CHEST_UI_INVENTORY_Y = 213
CHEST_UI_HOTBAR_Y = 520
INVENTORY_HOTBAR_GAP = 14
INVENTORY_PANEL_PADDING = 12
CRAFTING_MARGIN = 16
CRAFTING_ROW_HEIGHT = 40
CRAFTING_ROW_WIDTH = 140
CRAFTING_SLOT_SIZE = 28
CRAFTING_SLOT_GAP = 6
