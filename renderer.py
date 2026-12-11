from datetime import datetime
from pathlib import Path

import pygame

from settings import (
    BACKGROUND_COLOR,
    CHEST_UI_CHEST_Y,
    CHEST_UI_HEIGHT,
    CHEST_UI_HOTBAR_Y,
    CHEST_UI_INVENTORY_Y,
    CHEST_UI_SLOT_GAP,
    CHEST_UI_SLOT_SIZE,
    CHEST_UI_SLOT_X,
    CHEST_UI_WIDTH,
    CRAFTING_MARGIN,
    CRAFTING_ROW_HEIGHT,
    CRAFTING_ROW_WIDTH,
    CRAFTING_SLOT_GAP,
    CRAFTING_SLOT_SIZE,
    GRID_COLOR,
    HOVER_COLOR,
    FURNACE_PANEL_HEIGHT,
    FURNACE_PANEL_WIDTH,
    FURNACE_HOTBAR_SLOT_STEP,
    FURNACE_HOTBAR_Y,
    FURNACE_INVENTORY_ROWS,
    FURNACE_INVENTORY_Y,
    INVENTORY_COLUMNS,
    INVENTORY_HOTBAR_GAP,
    INVENTORY_PANEL_BORDER_COLOR,
    INVENTORY_PANEL_COLOR,
    INVENTORY_PANEL_PADDING,
    INVENTORY_ROWS,
    INVENTORY_VEIL_COLOR,
    PLACEABLE_OBJECTS,
    SLOT_GAP,
    SLOT_SIZE,
    TILE_SIZE,
    UI_BORDER_COLOR,
    UI_SLOT_COLOR,
)
from recipes import ITEM_NAMES, get_craftable_recipes
from save_system import SAVE_SLOT_COUNT
from settings_menu import (
    get_button_rects,
    get_confirmation_rects,
    get_panel_rect,
)


class Renderer:
    def __init__(self, screen):
        self.screen = screen
        asset_dir = Path(__file__).parent / "assets"
        item_dir = asset_dir / "spr_items"
        item_sprite_names = {
            "pickaxe": "pickaxe_stone",
            "dirt": "dirt",
            "stone": "rock",
            "sand": "sand",
            "sapling": "sapring",
            "seed": "seed",
            "twig": "stick",
            "clay": "clay",
            "bonsai": "bonsai",
            "bonsai_clay": "bonsai_clay",
            "glass": "glass",
            "glass_bottle": "glass_bottle",
            "glass_bottle_water": "glass_bottle_water",
            "glass_bottle_sap": "glass_bottle_sap",
            "conveyor": "conveyor",
            "iron_ore": "raw_iron",
            "copper_ore": "raw_copper",
            "tin_ore": "raw_tin",
            "ingot_aluminum": "ingot_aluminum",
            "ingot_bronze": "ingot_bronze",
            "ingot_chromium": "ingot_chromium",
            "ingot_copper": "ingot_copper",
            "ingot_iron": "ingot_iron",
            "ingot_nickel": "ingot_nickel",
            "ingot_tin": "ingot_tin",
            "furnace": "furnace",
            "crafting_hammer": "hammer",
            "wrench": "wrench",
        }
        self.item_images = {
            item: pygame.transform.scale_by(
                pygame.image.load(
                    item_dir / f"item_{sprite_name}.png"
                ).convert_alpha(),
                2,
            )
            for item, sprite_name in item_sprite_names.items()
        }
        self.item_images["bronze_furnace"] = self.item_images["furnace"]
        block_dir = asset_dir / "spr_blocks"
        block_sprite_names = {
            "grass": "grass",
            "rock": "stone",
            "sand": "sand",
            "water": "water",
            "dirt": "dirt",
        }
        self.block_images = {
            kind: pygame.image.load(
                block_dir / f"spr_block_{sprite_name}.png"
            ).convert_alpha()
            for kind, sprite_name in block_sprite_names.items()
        }
        self.bonsai_images = {
            "empty": self.item_images["bonsai"],
            "dirt_filled": pygame.transform.scale_by(
                pygame.image.load(
                    item_dir / "item_bonsai_dirtfilled.png"
                ).convert_alpha(),
                2,
            ),
            "planted": pygame.transform.scale_by(
                pygame.image.load(
                    item_dir / "item_bonsai_sapling.png"
                ).convert_alpha(),
                2,
            ),
            "grown": pygame.transform.scale_by(
                pygame.image.load(
                    item_dir / "item_bonsai_woodmatured.png"
                ).convert_alpha(),
                2,
            ),
        }
        furnace_burning_path = block_dir / "spr_block_furnace_burning.png"
        self.burning_furnace_image = (
            pygame.image.load(furnace_burning_path).convert_alpha()
            if furnace_burning_path.is_file()
            else None
        )
        self.object_images = {
            object_kind: pygame.image.load(
                block_dir / f"spr_block_{object_kind}.png"
            ).convert_alpha()
            for object_kind in PLACEABLE_OBJECTS.values()
            if (block_dir / f"spr_block_{object_kind}.png").is_file()
        }
        if "furnace" in self.object_images:
            self.object_images["bronze_furnace"] = self.object_images["furnace"]
        self.conveyor_images = {
            frame: pygame.image.load(
                block_dir / f"spr_block_conveyor_{frame}.png"
            ).convert_alpha()
            for frame in range(1, 5)
        }
        self.scaled_block_images = {}
        self.scaled_object_images = {}
        self.world_surface = None
        self.world_surface_key = None
        self.count_font = pygame.font.Font(None, 24)
        self.icon_fonts = {}

    def draw(self, game):
        self.screen.fill(BACKGROUND_COLOR)
        self._draw_world(game.world, game.camera)
        if game.inventory_visible:
            self._draw_inventory_overlay(game)
        else:
            self._draw_hovered_tile(game.world, game.camera)
            self._draw_hotbar(game.hotbar)
            self._draw_wrench_direction_hint(game)
        if game.machine_ui_position is not None:
            tile = game.world.get_tile(*game.machine_ui_position)
            if tile is not None and tile.machine is not None:
                self._draw_furnace_ui(tile.machine, game)
        if game.chest_ui_position is not None:
            tile = game.world.get_tile(*game.chest_ui_position)
            if tile is not None and tile.chest is not None:
                self._draw_chest_ui(tile.chest, game)
        if game.world.warning_message is not None:
            self._draw_warning(game.world.warning_message)
        if game.cursor_item is not None:
            self._draw_cursor_item(game.cursor_item, game.cursor_count)
        self._draw_item_effects(game.item_effects)
        if game.settings_menu_open:
            self._draw_settings_menu(game)
        pygame.display.flip()

    def _draw_settings_menu(self, game):
        screen_size = self.screen.get_size()
        veil = pygame.Surface(screen_size, pygame.SRCALPHA)
        veil.fill((0, 0, 0, 185))
        self.screen.blit(veil, (0, 0))

        panel = get_panel_rect(screen_size)
        pygame.draw.rect(self.screen, INVENTORY_PANEL_COLOR, panel)
        pygame.draw.rect(
            self.screen,
            INVENTORY_PANEL_BORDER_COLOR,
            panel,
            2,
        )
        title_by_screen = {
            "main": "Settings",
            "save": "Save Game",
            "load": "Load Game",
            "key_config": "Key Configuration",
        }
        title = self.count_font.render(
            title_by_screen[game.settings_screen],
            True,
            HOVER_COLOR,
        )
        self.screen.blit(
            title,
            (panel.centerx - title.get_width() // 2, panel.y + 24),
        )

        if game.settings_screen == "key_config":
            placeholder = self.count_font.render(
                "Key configuration is not available yet.",
                True,
                HOVER_COLOR,
            )
            self.screen.blit(
                placeholder,
                (
                    panel.centerx - placeholder.get_width() // 2,
                    panel.y + 170,
                ),
            )

        labels = {
            "resume": "Resume",
            "save": "Save",
            "load": "Load",
            "key_config": "Key Configuration",
            "back": "Back",
        }
        if game.settings_screen in ("save", "load"):
            for slot in range(1, SAVE_SLOT_COUNT + 1):
                info = game._settings_slot_info(slot)
                labels[f"slot_{slot}"] = self._get_save_slot_label(info, slot)

        mouse_position = pygame.mouse.get_pos()
        for button_id, rect in get_button_rects(
            screen_size,
            game.settings_screen,
        ).items():
            hovered = rect.collidepoint(mouse_position)
            button_color = (90, 90, 90) if hovered else UI_SLOT_COLOR
            pygame.draw.rect(self.screen, button_color, rect)
            pygame.draw.rect(self.screen, UI_BORDER_COLOR, rect, 1)
            label = self.count_font.render(
                labels[button_id],
                True,
                HOVER_COLOR,
            )
            self.screen.blit(
                label,
                (
                    rect.centerx - label.get_width() // 2,
                    rect.centery - label.get_height() // 2,
                ),
            )

        if game.settings_message:
            message = self.count_font.render(
                game.settings_message,
                True,
                HOVER_COLOR,
            )
            message_rect = message.get_rect(
                center=(panel.centerx, panel.bottom - 24)
            )
            self.screen.blit(message, message_rect)

        if game.confirmation_action is not None:
            self._draw_settings_confirmation(game, screen_size)

    @staticmethod
    def _get_save_slot_label(info, slot):
        if info is None or not info["exists"]:
            return f"Slot {slot} - Empty"
        if not info["valid"]:
            return f"Slot {slot} - Invalid save"
        try:
            saved_at = datetime.fromisoformat(info["saved_at"])
            date_label = saved_at.astimezone().strftime("%Y-%m-%d %H:%M")
        except ValueError:
            date_label = "Date unavailable"
        return f"Slot {slot} - {date_label}"

    def _draw_settings_confirmation(self, game, screen_size):
        veil = pygame.Surface(screen_size, pygame.SRCALPHA)
        veil.fill((0, 0, 0, 175))
        self.screen.blit(veil, (0, 0))
        panel, buttons = get_confirmation_rects(screen_size)
        pygame.draw.rect(self.screen, INVENTORY_PANEL_COLOR, panel)
        pygame.draw.rect(
            self.screen,
            INVENTORY_PANEL_BORDER_COLOR,
            panel,
            2,
        )
        slot = game.confirmation_slot
        if game.confirmation_action == "save":
            lines = (f"Overwrite save slot {slot}?",)
        else:
            lines = (
                f"Load save slot {slot}?",
                "Unsaved progress will be lost.",
            )
        for index, line in enumerate(lines):
            text = self.count_font.render(line, True, HOVER_COLOR)
            self.screen.blit(
                text,
                (
                    panel.centerx - text.get_width() // 2,
                    panel.y + 42 + index * 30,
                ),
            )

        mouse_position = pygame.mouse.get_pos()
        for button_id, rect in buttons.items():
            color = (
                (90, 90, 90)
                if rect.collidepoint(mouse_position)
                else UI_SLOT_COLOR
            )
            pygame.draw.rect(self.screen, color, rect)
            pygame.draw.rect(self.screen, UI_BORDER_COLOR, rect, 1)
            label = self.count_font.render(
                "Confirm" if button_id == "confirm" else "Cancel",
                True,
                HOVER_COLOR,
            )
            self.screen.blit(
                label,
                (
                    rect.centerx - label.get_width() // 2,
                    rect.centery - label.get_height() // 2,
                ),
            )

    def _draw_world(self, world, camera):
        screen_size = self.screen.get_size()
        cache_key = (
            id(world),
            screen_size,
            camera.x,
            camera.y,
            camera.zoom,
            world.render_revision,
            tuple(
                (
                    placeable.kind,
                    getattr(placeable, "burning", False),
                    getattr(placeable, "dirt_filled", False),
                    getattr(placeable, "planted_item", None),
                    getattr(placeable, "grown", False),
                    getattr(placeable, "animation_frame", None),
                )
                for placeable in world.placeables
            ),
        )
        if cache_key != self.world_surface_key:
            self.world_surface = pygame.Surface(
                screen_size,
                pygame.SRCALPHA,
            )
            self._render_world(world, camera, self.world_surface)
            self.world_surface_key = cache_key

        self.screen.blit(self.world_surface, (0, 0))

    def _render_world(self, world, camera, target):
        tile_pixels = max(1, int(TILE_SIZE * camera.zoom))
        screen_width, screen_height = target.get_size()
        left_world = camera.x - screen_width / (2 * camera.zoom)
        top_world = camera.y - screen_height / (2 * camera.zoom)
        right_world = camera.x + screen_width / (2 * camera.zoom)
        bottom_world = camera.y + screen_height / (2 * camera.zoom)
        start_column = max(0, int(left_world // TILE_SIZE) - 1)
        end_column = min(world.width, int(right_world // TILE_SIZE) + 2)
        start_row = max(0, int(top_world // TILE_SIZE) - 1)
        end_row = min(world.height, int(bottom_world // TILE_SIZE) + 2)

        for row in world.tiles[start_row:end_row]:
            for tile in row[start_column:end_column]:
                screen_x, screen_y = camera.world_to_screen(
                    tile.x * TILE_SIZE,
                    tile.y * TILE_SIZE,
                )
                block_image = self.block_images.get(
                    tile.kind,
                    self.block_images["grass"],
                )
                block_cache_key = (tile.kind, tile_pixels)
                scaled_block = self.scaled_block_images.get(block_cache_key)
                if scaled_block is None:
                    scaled_block = pygame.transform.scale(
                        block_image,
                        (tile_pixels, tile_pixels),
                    )
                    self.scaled_block_images[block_cache_key] = scaled_block
                target.blit(scaled_block, (screen_x, screen_y))
                pygame.draw.line(
                    target, GRID_COLOR,
                    (screen_x, screen_y),
                    (screen_x + tile_pixels, screen_y),
                    1,
                )
                pygame.draw.line(
                    target, GRID_COLOR,
                    (screen_x, screen_y),
                    (screen_x, screen_y + tile_pixels),
                    1,
                )
                pygame.draw.line(
                    target, GRID_COLOR,
                    (screen_x + tile_pixels, screen_y),
                    (screen_x + tile_pixels, screen_y + tile_pixels),
                    1,
                )
                pygame.draw.line(
                    target, GRID_COLOR,
                    (screen_x, screen_y + tile_pixels),
                    (screen_x + tile_pixels, screen_y + tile_pixels),
                    1,
                )
                object_image = None
                if tile.conveyor is not None:
                    object_image = self.conveyor_images[
                        tile.conveyor.animation_frame
                    ]
                if tile.machine is not None and tile.machine.burning:
                    object_image = self.burning_furnace_image
                if tile.bonsai is not None:
                    bonsai = tile.bonsai
                    if bonsai.grown:
                        bonsai_state = "grown"
                    elif bonsai.planted_item is not None:
                        bonsai_state = "planted"
                    elif bonsai.dirt_filled:
                        bonsai_state = "dirt_filled"
                    else:
                        bonsai_state = "empty"
                    object_image = self.bonsai_images[bonsai_state]
                if object_image is None:
                    object_image = self.object_images.get(tile.object_kind)
                if object_image is not None:
                    object_size = (tile_pixels, tile_pixels)
                    direction = (
                        tile.conveyor.direction
                        if tile.conveyor is not None
                        else None
                    )
                    object_cache_key = (
                        tile.object_kind,
                        direction,
                        id(object_image),
                        object_size,
                    )
                    scaled_object = self.scaled_object_images.get(
                        object_cache_key
                    )
                    if scaled_object is None:
                        scaled_object = (
                            object_image
                            if object_size == object_image.get_size()
                            else pygame.transform.scale(
                                object_image,
                                object_size,
                            )
                        )
                        if direction is not None:
                            scaled_object = pygame.transform.rotate(
                                scaled_object,
                                90 * (1 - direction),
                            )
                        self.scaled_object_images[object_cache_key] = (
                            scaled_object
                        )
                    target.blit(scaled_object, (screen_x, screen_y))
                if tile.chest is not None:
                    chest_rect = pygame.Rect(
                        screen_x + tile_pixels // 6,
                        screen_y + tile_pixels // 4,
                        tile_pixels * 2 // 3,
                        tile_pixels // 2,
                    )
                    pygame.draw.rect(target, (145, 91, 42), chest_rect)
                    pygame.draw.rect(target, (65, 42, 24), chest_rect, 2)
                    pygame.draw.line(
                        target,
                        (215, 169, 79),
                        (chest_rect.left, chest_rect.centery),
                        (chest_rect.right, chest_rect.centery),
                        2,
                    )
                if tile.conveyor is not None:
                    if tile.conveyor.items:
                        item = tile.conveyor.items[0]
                        item_size = max(8, tile_pixels // 3)
                        self._draw_item_icon(
                            item,
                            screen_x + (tile_pixels - item_size) // 2,
                            screen_y + (tile_pixels - item_size) // 2,
                            item_size,
                            target=target,
                        )

    @staticmethod
    def _draw_conveyor_direction(target, x, y, tile_pixels, direction):
        center = (x + tile_pixels // 2, y + tile_pixels // 2)
        offsets = ((1, 0), (0, 1), (-1, 0), (0, -1))
        dx, dy = offsets[direction]
        tip = (
            center[0] + dx * tile_pixels // 3,
            center[1] + dy * tile_pixels // 3,
        )
        base = (
            center[0] - dx * tile_pixels // 6,
            center[1] - dy * tile_pixels // 6,
        )
        perpendicular = (-dy, dx)
        points = (
            tip,
            (
                base[0] + perpendicular[0] * tile_pixels // 6,
                base[1] + perpendicular[1] * tile_pixels // 6,
            ),
            (
                base[0] - perpendicular[0] * tile_pixels // 6,
                base[1] - perpendicular[1] * tile_pixels // 6,
            ),
        )
        pygame.draw.polygon(target, (255, 230, 120), points)

    def _draw_chest_ui(self, chest, game):
        screen_width, screen_height = self.screen.get_size()
        mouse_position = pygame.mouse.get_pos()
        hovered_item = None
        panel = pygame.Rect(
            (screen_width - CHEST_UI_WIDTH) // 2,
            (screen_height - CHEST_UI_HEIGHT) // 2,
            CHEST_UI_WIDTH,
            CHEST_UI_HEIGHT,
        )
        veil = pygame.Surface((screen_width, screen_height), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 130))
        self.screen.blit(veil, (0, 0))
        pygame.draw.rect(self.screen, INVENTORY_PANEL_COLOR, panel)
        pygame.draw.rect(
            self.screen,
            INVENTORY_PANEL_BORDER_COLOR,
            panel,
            2,
        )
        self.screen.blit(
            self.count_font.render("Chest", True, HOVER_COLOR),
            (panel.x + 16, panel.y + 12),
        )
        slot_step = CHEST_UI_SLOT_SIZE + CHEST_UI_SLOT_GAP
        self._draw_container_label(
            "Storage",
            panel.x + CHEST_UI_SLOT_X,
            panel.y + 30,
        )
        for index, stack in enumerate(chest.slots):
            row, column = divmod(index, 9)
            x = panel.x + CHEST_UI_SLOT_X + column * slot_step
            y = panel.y + CHEST_UI_CHEST_Y + row * slot_step
            slot_rect = pygame.Rect(
                x,
                y,
                CHEST_UI_SLOT_SIZE,
                CHEST_UI_SLOT_SIZE,
            )
            self._draw_slot(x, y, CHEST_UI_SLOT_SIZE)
            if stack is not None:
                item, count = stack
                self._draw_item_icon(item, x, y, CHEST_UI_SLOT_SIZE)
                self._draw_stack_count(count, x, y)
                if slot_rect.collidepoint(mouse_position):
                    hovered_item = item

        self._draw_container_label(
            "Inventory",
            panel.x + CHEST_UI_SLOT_X,
            panel.y + CHEST_UI_INVENTORY_Y - 20,
        )
        inventory_items = list(game.inventory.items.items())
        for index in range(INVENTORY_COLUMNS * INVENTORY_ROWS):
            row, column = divmod(index, INVENTORY_COLUMNS)
            x = panel.x + CHEST_UI_SLOT_X + column * slot_step
            y = panel.y + CHEST_UI_INVENTORY_Y + row * slot_step
            slot_rect = pygame.Rect(
                x,
                y,
                CHEST_UI_SLOT_SIZE,
                CHEST_UI_SLOT_SIZE,
            )
            self._draw_slot(x, y, CHEST_UI_SLOT_SIZE)
            if index < len(inventory_items):
                item, count = inventory_items[index]
                self._draw_item_icon(item, x, y, CHEST_UI_SLOT_SIZE)
                self._draw_stack_count(count, x, y)
                if slot_rect.collidepoint(mouse_position):
                    hovered_item = item

        self._draw_container_label(
            "Hotbar",
            panel.x + CHEST_UI_SLOT_X,
            panel.y + CHEST_UI_HOTBAR_Y - 20,
        )
        for index, item in enumerate(game.hotbar.slots):
            x = panel.x + CHEST_UI_SLOT_X + index * slot_step
            y = panel.y + CHEST_UI_HOTBAR_Y
            slot_rect = pygame.Rect(
                x,
                y,
                CHEST_UI_SLOT_SIZE,
                CHEST_UI_SLOT_SIZE,
            )
            self._draw_slot(x, y, CHEST_UI_SLOT_SIZE)
            if item is not None and slot_rect.collidepoint(mouse_position):
                hovered_item = item
            if index == game.hotbar.selected_index:
                pygame.draw.rect(
                    self.screen,
                    HOVER_COLOR,
                    (x, y, CHEST_UI_SLOT_SIZE, CHEST_UI_SLOT_SIZE),
                    2,
                )
            if item is not None:
                self._draw_item_icon(item, x, y, CHEST_UI_SLOT_SIZE)
                self._draw_stack_count(game.hotbar.counts[index], x, y)
        if hovered_item is not None:
            self._draw_item_tooltip(hovered_item, mouse_position)

    def _draw_container_label(self, label, x, y):
        self.screen.blit(
            self.count_font.render(label, True, HOVER_COLOR),
            (x, y),
        )

    def _draw_wrench_direction_hint(self, game):
        if game.hotbar.selected_item() != "wrench":
            return
        mouse_x, mouse_y = pygame.mouse.get_pos()
        world_x, world_y = game.camera.screen_to_world(mouse_x, mouse_y)
        tile = game.world.get_tile_at_world_position(world_x, world_y)
        if tile is None or tile.machine is None:
            return

        tile_pixels = max(1, int(TILE_SIZE * game.camera.zoom))
        screen_x, screen_y = game.camera.world_to_screen(
            tile.x * TILE_SIZE,
            tile.y * TILE_SIZE,
        )
        popup_size = max(24, tile_pixels // 2)
        popup_rect = pygame.Rect(
            screen_x + (tile_pixels - popup_size) // 2,
            screen_y - popup_size - 4,
            popup_size,
            popup_size,
        )
        popup_rect.clamp_ip(self.screen.get_rect())
        popup = pygame.Surface(
            (popup_size, popup_size),
            pygame.SRCALPHA,
        )
        popup.fill((25, 25, 25, 210))
        self.screen.blit(popup, popup_rect)
        pygame.draw.rect(self.screen, HOVER_COLOR, popup_rect, 1)
        self._draw_conveyor_direction(
            self.screen,
            popup_rect.x,
            popup_rect.y,
            popup_size,
            tile.machine.output_direction,
        )

    def _draw_warning(self, message):
        text = self.count_font.render(message, True, HOVER_COLOR)
        panel = pygame.Rect(
            (self.screen.get_width() - text.get_width() - 24) // 2,
            12,
            text.get_width() + 24,
            text.get_height() + 12,
        )
        pygame.draw.rect(self.screen, (150, 45, 38), panel)
        pygame.draw.rect(self.screen, HOVER_COLOR, panel, 1)
        self.screen.blit(text, (panel.x + 12, panel.y + 6))

    def _draw_hovered_tile(self, world, camera):
        mouse_x, mouse_y = pygame.mouse.get_pos()
        world_x, world_y = camera.screen_to_world(mouse_x, mouse_y)
        tile = world.get_tile_at_world_position(world_x, world_y)
        if tile is None:
            return

        tile_pixels = max(1, int(TILE_SIZE * camera.zoom))
        screen_x, screen_y = camera.world_to_screen(
            tile.x * TILE_SIZE,
            tile.y * TILE_SIZE,
        )
        pygame.draw.rect(
            self.screen,
            HOVER_COLOR,
            (screen_x, screen_y, tile_pixels, tile_pixels),
            1,
        )

    def _draw_hotbar(self, hotbar):
        total_width = len(hotbar.slots) * (SLOT_SIZE + SLOT_GAP) - SLOT_GAP
        screen_width, screen_height = self.screen.get_size()
        start_x = (screen_width - total_width) // 2
        y = screen_height - SLOT_SIZE - 15

        for index, item in enumerate(hotbar.slots):
            x = start_x + index * (SLOT_SIZE + SLOT_GAP)
            self._draw_slot(x, y, SLOT_SIZE)
            border_color = (
                HOVER_COLOR if index == hotbar.selected_index
                else UI_BORDER_COLOR
            )
            border_width = 3 if index == hotbar.selected_index else 1
            pygame.draw.rect(
                self.screen,
                border_color,
                (x, y, SLOT_SIZE, SLOT_SIZE),
                border_width,
            )
            if item is not None:
                self._draw_item_icon(item, x, y, SLOT_SIZE)
                self._draw_stack_count(
                    hotbar.counts[index],
                    x,
                    y,
                )

    def _draw_inventory_overlay(self, game):
        screen_width, screen_height = self.screen.get_size()
        veil = pygame.Surface((screen_width, screen_height), pygame.SRCALPHA)
        veil.fill(INVENTORY_VEIL_COLOR)
        self.screen.blit(veil, (0, 0))

        slot_rows_height = (
            INVENTORY_ROWS * SLOT_SIZE + (INVENTORY_ROWS - 1) * SLOT_GAP
        )
        panel_width = (
            INVENTORY_COLUMNS * SLOT_SIZE
            + (INVENTORY_COLUMNS - 1) * SLOT_GAP
            + INVENTORY_PANEL_PADDING * 2
        )
        panel_height = (
            slot_rows_height + INVENTORY_HOTBAR_GAP + SLOT_SIZE
            + INVENTORY_PANEL_PADDING * 2
        )
        panel_x = (screen_width - panel_width) // 2
        panel_y = (screen_height - panel_height) // 2

        panel = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
        panel.fill(INVENTORY_PANEL_COLOR)
        self.screen.blit(panel, (panel_x, panel_y))
        pygame.draw.rect(
            self.screen,
            INVENTORY_PANEL_BORDER_COLOR,
            (panel_x, panel_y, panel_width, panel_height),
            1,
        )

        grid_x = panel_x + INVENTORY_PANEL_PADDING
        grid_y = panel_y + INVENTORY_PANEL_PADDING
        items = list(game.inventory.items.items())
        slot_count = INVENTORY_COLUMNS * INVENTORY_ROWS
        mouse_position = pygame.mouse.get_pos()
        hovered_item = None

        for index in range(slot_count):
            row, column = divmod(index, INVENTORY_COLUMNS)
            x = grid_x + column * (SLOT_SIZE + SLOT_GAP)
            y = grid_y + row * (SLOT_SIZE + SLOT_GAP)
            self._draw_slot(x, y, SLOT_SIZE)
            if index < len(items):
                item_name = self._draw_inventory_item(x, y, items[index])
                if pygame.Rect(x, y, SLOT_SIZE, SLOT_SIZE).collidepoint(
                    mouse_position
                ):
                    hovered_item = item_name

        hotbar_y = grid_y + slot_rows_height + INVENTORY_HOTBAR_GAP
        for index, item in enumerate(game.hotbar.slots):
            x = grid_x + index * (SLOT_SIZE + SLOT_GAP)
            self._draw_slot(x, hotbar_y, SLOT_SIZE)
            if pygame.Rect(x, hotbar_y, SLOT_SIZE, SLOT_SIZE).collidepoint(
                mouse_position
            ):
                hovered_item = item
            if index == game.hotbar.selected_index:
                pygame.draw.rect(
                    self.screen,
                    INVENTORY_PANEL_BORDER_COLOR,
                    (x, hotbar_y, SLOT_SIZE, SLOT_SIZE),
                    2,
                )
            if item is not None:
                self._draw_item_icon(item, x, hotbar_y, SLOT_SIZE)
                self._draw_stack_count(
                    game.hotbar.counts[index],
                    x,
                    hotbar_y,
                )

        crafting_hover = self._draw_crafting_list(game, mouse_position)
        if crafting_hover is not None:
            hovered_item = crafting_hover
        if hovered_item is not None:
            self._draw_item_tooltip(hovered_item, mouse_position)

    def _draw_furnace_ui(self, furnace, game):
        hotbar = game.hotbar
        mouse_position = pygame.mouse.get_pos()
        hovered_item = None
        screen_width, screen_height = self.screen.get_size()
        panel = pygame.Rect(
            (screen_width - FURNACE_PANEL_WIDTH) // 2,
            (screen_height - FURNACE_PANEL_HEIGHT) // 2,
            FURNACE_PANEL_WIDTH,
            FURNACE_PANEL_HEIGHT,
        )
        veil = pygame.Surface((screen_width, screen_height), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 130))
        self.screen.blit(veil, (0, 0))
        pygame.draw.rect(self.screen, INVENTORY_PANEL_COLOR, panel)
        pygame.draw.rect(
            self.screen,
            INVENTORY_PANEL_BORDER_COLOR,
            panel,
            2,
        )

        title = self.count_font.render("Furnace", True, HOVER_COLOR)
        self.screen.blit(title, (panel.x + 18, panel.y + 14))
        labels = (
            ("INPUT", panel.x + 55, panel.y + 39),
            ("OUTPUT", panel.x + 420, panel.y + 69),
        )
        for label, x, y in labels:
            text = self.count_font.render(label, True, HOVER_COLOR)
            self.screen.blit(text, (x, y))

        input_position = (panel.x + 55, panel.y + 55)
        fuel_position = (panel.x + 55, panel.y + 115)
        output_position = (panel.x + 420, panel.y + 85)
        for position in (input_position, fuel_position, output_position):
            self._draw_slot(*position, SLOT_SIZE)
        input_rect = pygame.Rect(*input_position, SLOT_SIZE, SLOT_SIZE)
        fuel_rect = pygame.Rect(*fuel_position, SLOT_SIZE, SLOT_SIZE)
        output_rect = pygame.Rect(*output_position, SLOT_SIZE, SLOT_SIZE)

        self._draw_machine_stack(furnace.smelt_queue, *input_position)
        self._draw_machine_stack(furnace.fuel_items, *fuel_position)
        self._draw_machine_stack(furnace.output_items, *output_position)
        if input_rect.collidepoint(mouse_position) and furnace.smelt_queue:
            hovered_item = furnace.smelt_queue[0]
        elif fuel_rect.collidepoint(mouse_position) and furnace.fuel_items:
            hovered_item = furnace.fuel_items[0]
        elif output_rect.collidepoint(mouse_position) and furnace.output_items:
            hovered_item = furnace.output_items[0]
        fuel_label = self.count_font.render("FUEL", True, HOVER_COLOR)
        self.screen.blit(fuel_label, (fuel_position[0], fuel_position[1] + 52))

        arrow_rect = pygame.Rect(panel.x + 180, panel.y + 95, 160, 22)
        pygame.draw.rect(self.screen, UI_SLOT_COLOR, arrow_rect)
        if furnace.burning:
            progress = min(1.0, furnace.smelt_timer)
            fill_rect = pygame.Rect(
                arrow_rect.x,
                arrow_rect.y,
                round(arrow_rect.width * progress),
                arrow_rect.height,
            )
            pygame.draw.rect(self.screen, (218, 132, 45), fill_rect)
        pygame.draw.rect(self.screen, UI_BORDER_COLOR, arrow_rect, 1)

        if furnace.burning:
            state_text = self.count_font.render("Burning", True, HOVER_COLOR)
            self.screen.blit(state_text, (panel.x + 180, panel.y + 125))

        hotbar_width = (
            len(hotbar.slots) * FURNACE_HOTBAR_SLOT_STEP - SLOT_GAP
        )
        hotbar_x = panel.x + (panel.width - hotbar_width) // 2
        inventory_label = self.count_font.render(
            "Inventory",
            True,
            HOVER_COLOR,
        )
        self.screen.blit(
            inventory_label,
            (hotbar_x, panel.y + FURNACE_INVENTORY_Y - 30),
        )
        inventory_x = hotbar_x
        inventory_y = panel.y + FURNACE_INVENTORY_Y
        inventory_items = list(game.inventory.items.items())
        for index in range(INVENTORY_COLUMNS * FURNACE_INVENTORY_ROWS):
            row, column = divmod(index, INVENTORY_COLUMNS)
            x = inventory_x + column * (SLOT_SIZE + SLOT_GAP)
            y = inventory_y + row * (SLOT_SIZE + SLOT_GAP)
            self._draw_slot(x, y, SLOT_SIZE)
            if index < len(inventory_items):
                item, count = inventory_items[index]
                self._draw_item_icon(item, x, y, SLOT_SIZE)
                self._draw_stack_count(count, x, y)
                if pygame.Rect(x, y, SLOT_SIZE, SLOT_SIZE).collidepoint(
                    mouse_position
                ):
                    hovered_item = item

        hotbar_label = self.count_font.render("Hotbar", True, HOVER_COLOR)
        self.screen.blit(
            hotbar_label,
            (hotbar_x, panel.y + FURNACE_HOTBAR_Y - 30),
        )
        hotbar_y = panel.y + FURNACE_HOTBAR_Y
        for index, item in enumerate(hotbar.slots):
            x = hotbar_x + index * FURNACE_HOTBAR_SLOT_STEP
            self._draw_slot(x, hotbar_y, SLOT_SIZE)
            if index == hotbar.selected_index:
                pygame.draw.rect(
                    self.screen,
                    HOVER_COLOR,
                    (x, hotbar_y, SLOT_SIZE, SLOT_SIZE),
                    3,
                )
            if item is not None:
                self._draw_item_icon(item, x, hotbar_y, SLOT_SIZE)
                self._draw_stack_count(hotbar.counts[index], x, hotbar_y)
                if pygame.Rect(x, hotbar_y, SLOT_SIZE, SLOT_SIZE).collidepoint(
                    mouse_position
                ):
                    hovered_item = item

        if hovered_item is not None:
            self._draw_item_tooltip(hovered_item, mouse_position)

    def _draw_machine_stack(self, items, x, y):
        if not items:
            return
        item = items[0]
        self._draw_item_icon(item, x, y, SLOT_SIZE)
        self._draw_stack_count(items.count(item), x, y)

    def _draw_crafting_list(self, game, mouse_position):
        recipes = get_craftable_recipes(game.inventory, game.hotbar)
        if not recipes:
            return None

        screen_height = self.screen.get_height()
        first_recipe_y = (
            screen_height - CRAFTING_MARGIN - CRAFTING_ROW_HEIGHT
        )
        hovered_item = None

        for index, recipe in enumerate(recipes):
            recipe_y = first_recipe_y - index * CRAFTING_ROW_HEIGHT
            recipe_rect = pygame.Rect(
                CRAFTING_MARGIN,
                recipe_y,
                CRAFTING_ROW_WIDTH,
                CRAFTING_ROW_HEIGHT,
            )
            pygame.draw.rect(self.screen, INVENTORY_PANEL_COLOR, recipe_rect)
            pygame.draw.rect(
                self.screen,
                INVENTORY_PANEL_BORDER_COLOR,
                recipe_rect,
                1,
            )
            self._draw_slot(
                CRAFTING_MARGIN + 5,
                recipe_y + 6,
                CRAFTING_SLOT_SIZE,
            )
            self._draw_item_icon(
                recipe.result,
                CRAFTING_MARGIN + 5,
                recipe_y + 6,
                CRAFTING_SLOT_SIZE,
            )
            name = ITEM_NAMES.get(recipe.result, recipe.result.title())
            text = self.count_font.render(name, True, HOVER_COLOR)
            self.screen.blit(text, (CRAFTING_MARGIN + 40, recipe_y + 11))

            ingredients_x = (
                CRAFTING_MARGIN
                + CRAFTING_ROW_WIDTH
                + CRAFTING_SLOT_GAP
            )
            ingredients_rect = self._recipe_ingredients_rect(
                recipe,
                ingredients_x,
                recipe_y,
            )
            if (
                recipe_rect.collidepoint(mouse_position)
                or ingredients_rect.collidepoint(mouse_position)
            ):
                if recipe_rect.collidepoint(mouse_position):
                    hovered_item = recipe.result
                ingredient_hover = self._draw_recipe_ingredients(
                    recipe,
                    ingredients_x,
                    recipe_y,
                    mouse_position,
                )
                if ingredient_hover is not None:
                    hovered_item = ingredient_hover

        return hovered_item

    def _draw_recipe_ingredients(
        self,
        recipe,
        panel_x,
        panel_y,
        mouse_position,
    ):
        cell_width = 92
        panel_rect = self._recipe_ingredients_rect(recipe, panel_x, panel_y)
        panel_x = panel_rect.x
        pygame.draw.rect(self.screen, INVENTORY_PANEL_COLOR, panel_rect)
        pygame.draw.rect(
            self.screen,
            INVENTORY_PANEL_BORDER_COLOR,
            panel_rect,
            1,
        )
        hovered_item = None
        display_items = [
            (item, amount, False)
            for item, amount in recipe.ingredients
        ] + [
            (tool, 1, True)
            for tool in recipe.required_tools
        ]
        for index, (item, amount, is_tool) in enumerate(display_items):
            x = panel_x + INVENTORY_PANEL_PADDING + index * cell_width
            y = panel_y + (panel_rect.height - CRAFTING_SLOT_SIZE) // 2
            self._draw_slot(x, y, CRAFTING_SLOT_SIZE)
            self._draw_item_icon(item, x, y, CRAFTING_SLOT_SIZE)
            item_name = ITEM_NAMES.get(item, item.title())
            label = "Tool" if is_tool else f"{item_name[:1]} x{amount}"
            text = self.count_font.render(label, True, HOVER_COLOR)
            self.screen.blit(
                text,
                (x + CRAFTING_SLOT_SIZE + 4, panel_y + 11),
            )
            ingredient_rect = pygame.Rect(
                x,
                y,
                CRAFTING_SLOT_SIZE,
                CRAFTING_SLOT_SIZE,
            )
            if ingredient_rect.collidepoint(mouse_position):
                hovered_item = item

        return hovered_item

    def _recipe_ingredients_rect(self, recipe, panel_x, panel_y):
        panel_width = (
            (
                len(recipe.ingredients) + len(recipe.required_tools)
            ) * 92 + INVENTORY_PANEL_PADDING * 2
        )
        panel_x = min(panel_x, self.screen.get_width() - panel_width)
        return pygame.Rect(
            panel_x,
            panel_y,
            panel_width,
            CRAFTING_ROW_HEIGHT,
        )

    def _draw_item_tooltip(self, item, mouse_position):
        name = ITEM_NAMES.get(item, item.title())
        text = self.count_font.render(name, True, HOVER_COLOR)
        padding = 5
        tooltip = pygame.Rect(
            mouse_position[0] + 14,
            mouse_position[1] + 14,
            text.get_width() + padding * 2,
            text.get_height() + padding * 2,
        )
        tooltip.clamp_ip(self.screen.get_rect())
        pygame.draw.rect(self.screen, INVENTORY_PANEL_COLOR, tooltip)
        pygame.draw.rect(
            self.screen,
            INVENTORY_PANEL_BORDER_COLOR,
            tooltip,
            1,
        )
        self.screen.blit(text, (tooltip.x + padding, tooltip.y + padding))

    def _draw_inventory_item(self, x, y, inventory_item):
        item, count = inventory_item
        self._draw_item_icon(item, x, y, SLOT_SIZE)

        count_surface = self.count_font.render(str(count), True, HOVER_COLOR)
        count_rect = count_surface.get_rect(
            bottomright=(x + SLOT_SIZE - 5, y + SLOT_SIZE - 5)
        )
        self.screen.blit(count_surface, count_rect)
        return item

    def _draw_stack_count(self, count, x, y):
        if count <= 1:
            return
        count_surface = self.count_font.render(str(count), True, HOVER_COLOR)
        count_rect = count_surface.get_rect(
            bottomright=(x + SLOT_SIZE - 5, y + SLOT_SIZE - 5)
        )
        self.screen.blit(count_surface, count_rect)

    def _draw_cursor_item(self, item, count):
        mouse_x, mouse_y = pygame.mouse.get_pos()
        x = mouse_x - SLOT_SIZE // 2
        y = mouse_y - SLOT_SIZE // 2
        self._draw_item_icon(item, x, y, SLOT_SIZE)
        self._draw_stack_count(count, x, y)

    def _draw_item_effects(self, effects):
        icon_size = 24
        for effect in effects:
            progress = effect["age"] / effect["lifetime"]
            opacity = max(0, round(255 * (1 - progress)))
            icon = pygame.Surface(
                (icon_size, icon_size),
                pygame.SRCALPHA,
            )
            self._draw_item_icon(
                effect["item"],
                0,
                0,
                icon_size,
                target=icon,
                opacity=opacity,
            )
            icon = pygame.transform.rotate(icon, effect["rotation"])
            icon_rect = icon.get_rect(
                center=(round(effect["x"]), round(effect["y"]))
            )
            self.screen.blit(
                icon,
                icon_rect,
            )

    def _draw_item_icon(self, item, x, y, size, target=None, opacity=255):
        if target is None:
            target = self.screen
        image = self.item_images.get(item)
        if image is not None:
            width, height = image.get_size()
            scale = min(1, size / max(width, height))
            icon_size = (max(1, round(width * scale)), max(1, round(height * scale)))
            if icon_size != image.get_size():
                image = pygame.transform.smoothscale(image, icon_size)
            if opacity < 255:
                image = image.copy()
                image.set_alpha(opacity)
            image_rect = image.get_rect(center=(x + size // 2, y + size // 2))
            target.blit(image, image_rect)
            return

        font_size = max(12, round(size * 0.55))
        if font_size not in self.icon_fonts:
            self.icon_fonts[font_size] = pygame.font.Font(None, font_size)
        icon_labels = {
            "coal_ore": "Co",
            "copper_ore": "Cu",
            "hemp": "He",
            "iron_ore": "Fe",
            "sapling": "Sa",
            "seed": "Se",
            "tin_ore": "Sn",
            "twig": "Tw",
            "wood": "Wo",
        }
        label = icon_labels.get(item, ITEM_NAMES.get(item, item.title())[:2])
        text = self.icon_fonts[font_size].render(label, True, HOVER_COLOR)
        if opacity < 255:
            text.set_alpha(opacity)
        target.blit(
            text,
            text.get_rect(center=(x + size // 2, y + size // 2)),
        )

    def _draw_slot(self, x, y, size):
        pygame.draw.rect(
            self.screen,
            UI_SLOT_COLOR,
            (x, y, size, size),
        )
        pygame.draw.rect(
            self.screen,
            UI_BORDER_COLOR,
            (x, y, size, size),
            1,
        )
