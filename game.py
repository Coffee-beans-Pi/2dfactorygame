import math
import random

import pygame

from debug_items import grant_debug_items
from item_data import get_item_properties
from inventory import Hotbar, Inventory
from recipes import craft_recipe, get_craftable_recipes
from save_system import SaveSystem
from settings_menu import (
    get_button_rects,
    get_confirmation_rects,
)
from settings import (
    CAMERA_MOVE_SPEED,
    BONUS_DROPS_BY_TILE_AND_TIER,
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
    FURNACE_PANEL_HEIGHT,
    FURNACE_HOTBAR_SLOT_STEP,
    FURNACE_HOTBAR_Y,
    FURNACE_INVENTORY_ROWS,
    FURNACE_INVENTORY_Y,
    FURNACE_PANEL_WIDTH,
    INVENTORY_COLUMNS,
    INVENTORY_HOTBAR_GAP,
    INVENTORY_PANEL_PADDING,
    INVENTORY_ROWS,
    MAP_HEIGHT,
    MAP_WIDTH,
    MAX_ZOOM,
    MIN_ZOOM,
    PLACEABLE_OBJECTS,
    RESOURCE_BY_TILE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SLOT_GAP,
    SLOT_SIZE,
)
from world import Camera, World


class Game:
    def __init__(self):
        self.world = World(MAP_WIDTH, MAP_HEIGHT)
        self.world.generate()
        self.camera = Camera(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.camera.center_on_world(self.world)
        self.inventory = Inventory()
        self.hotbar = Hotbar()
        self.inventory_visible = False
        self.running = True
        self.drag_last_pos = None
        self.cursor_item = None
        self.cursor_count = 0
        self.item_effects = []
        self.machine_ui_position = None
        self.chest_ui_position = None
        self.settings_menu_open = False
        self.settings_screen = "main"
        self.settings_message = None
        self.settings_save_slots = []
        self.confirmation_action = None
        self.confirmation_slot = None
        self.save_system = SaveSystem()

    def resize_screen(self, screen_width, screen_height):
        self.camera.resize_screen(screen_width, screen_height)
        self.camera.clamp_to_world(self.world)

    def _open_settings_menu(self):
        if self.cursor_item is not None:
            self.inventory.add(self.cursor_item, self.cursor_count)
            self.cursor_item = None
            self.cursor_count = 0
        self.inventory_visible = False
        self.machine_ui_position = None
        self.chest_ui_position = None
        self.drag_last_pos = None
        self.settings_menu_open = True
        self.settings_screen = "main"
        self.settings_message = None

    def _handle_escape(self):
        if self.confirmation_action is not None:
            self.confirmation_action = None
            self.confirmation_slot = None
            return
        if not self.settings_menu_open:
            self._open_settings_menu()
            return
        if self.settings_screen != "main":
            self.settings_screen = "main"
            self.settings_message = None
            return
        self.settings_menu_open = False
        self.settings_message = None

    def _refresh_settings_save_slots(self):
        try:
            self.settings_save_slots = self.save_system.get_slots()
        except OSError as error:
            self.settings_message = f"Could not read save slots: {error}"

    def _settings_slot_info(self, slot):
        return next(
            (
                info for info in self.settings_save_slots
                if info["slot"] == slot
            ),
            None,
        )

    def _handle_settings_click(self, position):
        screen_size = (self.camera.screen_width, self.camera.screen_height)
        if self.confirmation_action is not None:
            _, buttons = get_confirmation_rects(screen_size)
            if buttons["confirm"].collidepoint(position):
                self._confirm_settings_action()
            elif buttons["cancel"].collidepoint(position):
                self.confirmation_action = None
                self.confirmation_slot = None
            return

        buttons = get_button_rects(screen_size, self.settings_screen)
        button_id = next(
            (
                name for name, rect in buttons.items()
                if rect.collidepoint(position)
            ),
            None,
        )
        if button_id is None:
            return

        if self.settings_screen == "main":
            if button_id == "resume":
                self.settings_menu_open = False
            elif button_id == "save":
                self.settings_screen = "save"
                self.settings_message = None
                self._refresh_settings_save_slots()
            elif button_id == "load":
                self.settings_screen = "load"
                self.settings_message = None
                self._refresh_settings_save_slots()
            elif button_id == "key_config":
                self.settings_screen = "key_config"
                self.settings_message = None
            return

        if button_id == "back":
            self.settings_screen = "main"
            self.settings_message = None
            return

        if self.settings_screen == "save":
            slot = int(button_id.rsplit("_", 1)[1])
            slot_info = self._settings_slot_info(slot)
            self.confirmation_action = "save"
            self.confirmation_slot = slot
            if slot_info is not None and slot_info["exists"]:
                return
            self._confirm_settings_action()
        elif self.settings_screen == "load":
            slot = int(button_id.rsplit("_", 1)[1])
            slot_info = self._settings_slot_info(slot)
            if slot_info is None or not slot_info["exists"]:
                self.settings_message = f"Slot {slot} is empty."
            elif not slot_info["valid"]:
                self.settings_message = (
                    f"Slot {slot} cannot be loaded: {slot_info['error']}"
                )
            else:
                self.confirmation_action = "load"
                self.confirmation_slot = slot

    def _confirm_settings_action(self):
        action = self.confirmation_action
        slot = self.confirmation_slot
        self.confirmation_action = None
        self.confirmation_slot = None
        if action is None or slot is None:
            return

        if action == "save":
            try:
                self.save_system.save_slot(slot, self._get_save_data())
            except (OSError, TypeError, ValueError) as error:
                self.settings_message = f"Could not save slot {slot}: {error}"
                return
            self.settings_message = f"Saved to slot {slot}."
            self._refresh_settings_save_slots()
            return

        try:
            save_data = self.save_system.load_slot(slot)
            if save_data is None:
                self.settings_message = f"Slot {slot} is empty."
                return
            self._load_save_data(save_data)
        except (OSError, TypeError, ValueError) as error:
            self.settings_message = f"Could not load slot {slot}: {error}"
            return
        self.settings_menu_open = False
        self.settings_message = None

    def _get_save_data(self):
        return {
            "world": self.world.to_dict(),
            "inventory": self.inventory.to_dict(),
            "hotbar": self.hotbar.to_dict(),
        }

    def _load_save_data(self, data):
        if not isinstance(data, dict):
            raise ValueError("Game save data is invalid.")
        world_data = data.get("world")
        inventory_data = data.get("inventory")
        hotbar_data = data.get("hotbar")
        world = World.from_dict(world_data)
        inventory = Inventory.from_dict(inventory_data)
        hotbar = Hotbar.from_dict(hotbar_data)

        self.world = world
        self.inventory = inventory
        self.hotbar = hotbar
        self.camera.center_on_world(self.world)
        self.item_effects.clear()
        self.machine_ui_position = None
        self.chest_ui_position = None
        self.inventory_visible = False
        self.cursor_item = None
        self.cursor_count = 0

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._handle_escape()
            return

        if self.settings_menu_open:
            if (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
            ):
                self._handle_settings_click(event.pos)
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_p:
            grant_debug_items(self.inventory)
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_e:
            if (
                self.machine_ui_position is not None
                or self.chest_ui_position is not None
            ):
                self.machine_ui_position = None
                self.chest_ui_position = None
            else:
                self.inventory_visible = not self.inventory_visible
            self.drag_last_pos = None
            return

        if self.machine_ui_position is not None:
            if event.type == pygame.KEYDOWN:
                self._handle_key_down(event.key)
                return
            if (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button in (1, 3)
            ):
                shift_held = bool(
                    pygame.key.get_mods() & pygame.KMOD_SHIFT
                )
                self._handle_machine_ui_click(
                    event.pos,
                    event.button,
                    shift_held,
                )
                return
            if event.type == pygame.MOUSEWHEEL:
                self._handle_mouse_wheel(event)
                return
            return

        if self.chest_ui_position is not None:
            if event.type == pygame.KEYDOWN:
                self._handle_key_down(event.key)
                return
            if (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button in (1, 3)
            ):
                shift_held = bool(
                    pygame.key.get_mods() & pygame.KMOD_SHIFT
                )
                self._handle_chest_ui_click(
                    event.pos,
                    event.button,
                    shift_held,
                )
                return
            return

        if self.inventory_visible:
            if (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button in (1, 3)
            ):
                shift_held = bool(
                    pygame.key.get_mods() & pygame.KMOD_SHIFT
                )
                self._handle_inventory_click(
                    event.pos,
                    event.button,
                    shift_held,
                )
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_world_click(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            tile = self._get_tile_at_screen_position(event.pos)
            if tile is not None and tile.conveyor is not None:
                self._handle_conveyor_right_click(tile)
            elif (
                tile is not None
                and self.hotbar.selected_item() == "wrench"
                and tile.machine is not None
            ):
                self.world.rotate_object_direction(tile.x, tile.y)
            elif tile is not None and tile.bonsai is not None:
                self._handle_bonsai_click(tile, event.pos)
            elif tile is not None and tile.chest is not None:
                self.chest_ui_position = (tile.x, tile.y)
            elif tile is not None and tile.machine is not None:
                self.machine_ui_position = (tile.x, tile.y)
            else:
                self.drag_last_pos = event.pos
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 3:
            self.drag_last_pos = None
        elif event.type == pygame.MOUSEMOTION and self.drag_last_pos is not None:
            self._handle_camera_drag(event.pos)
        elif event.type == pygame.MOUSEWHEEL:
            self._handle_mouse_wheel(event)
        elif event.type == pygame.KEYDOWN:
            self._handle_key_down(event.key)

    def _handle_world_click(self, screen_position):
        tile = self._get_tile_at_screen_position(screen_position)
        if tile is None:
            return

        selected_item = self.hotbar.selected_item()
        if tile.bonsai is not None:
            if selected_item == "wrench":
                object_kind, recovered_items = self.world.remove_object(
                    tile.x,
                    tile.y,
                )
                if object_kind is not None:
                    self.inventory.add(object_kind)
                    for item in recovered_items:
                        self.inventory.add(item)
                return
            if (
                tile.bonsai is not None
                and tile.bonsai.grown
                and selected_item == "glass_bottle"
            ):
                self._collect_bottle_liquid(
                    "glass_bottle_sap",
                    screen_position,
                )
                return
            self._handle_bonsai_click(tile, screen_position)
            return

        if tile.placed_object is not None and selected_item == "wrench":
            object_kind, recovered_items = self.world.remove_object(
                tile.x,
                tile.y,
            )
            if object_kind is not None:
                self.inventory.add(object_kind)
                for item in recovered_items:
                    self.inventory.add(item)
                self.machine_ui_position = None
                self.chest_ui_position = None
            return

        if tile.conveyor is not None:
            return

        if tile.machine is not None and selected_item != "pickaxe":
            return
        if tile.placed_object is not None:
            return

        if tile.kind == "water":
            if selected_item == "glass_bottle":
                self._collect_bottle_liquid(
                    "glass_bottle_water",
                    screen_position,
                )
            return

        object_kind = PLACEABLE_OBJECTS.get(selected_item)
        if object_kind is not None:
            if tile.kind == "water":
                return
            if self.world.place_object(
                tile.x,
                tile.y,
                object_kind,
            ):
                self.hotbar.remove_from_slot(
                    self.hotbar.selected_index,
                    1,
                )
            return

        if selected_item == "pickaxe":
            self._harvest_tile(tile.kind, screen_position)

    def _handle_conveyor_right_click(self, tile):
        selected_item = self.hotbar.selected_item()
        if selected_item == "wrench":
            self.world.rotate_object_direction(tile.x, tile.y)
            return
        if selected_item == "pickaxe":
            return
        if selected_item is None:
            for item in self.world.take_conveyor_items(tile.x, tile.y):
                self.inventory.add(item)
            return

        removed_item = self.hotbar.remove_from_slot(
            self.hotbar.selected_index,
            1,
        )
        if removed_item is not None:
            self.world.insert_conveyor_item(
                tile.x,
                tile.y,
                removed_item,
            )

    def _handle_bonsai_click(self, tile, screen_position):
        bonsai = tile.bonsai
        if bonsai is None:
            return
        if bonsai.grown:
            crop = bonsai.harvest()
            if crop is not None:
                self.inventory.add(crop, 4)
                self._spawn_item_effect(crop, screen_position, amount=4)
                self.world.render_revision += 1
            return

        selected_item = self.hotbar.selected_item()
        selected_index = self.hotbar.selected_index
        selected_count = self.hotbar.counts[selected_index]
        if not bonsai.dirt_filled and selected_item == "dirt":
            if bonsai.add_dirt(selected_count):
                self.hotbar.remove_from_slot(selected_index, bonsai.SOIL_AMOUNT)
                self.world.render_revision += 1
            return

        if bonsai.dirt_filled and selected_item in bonsai.PLANT_ITEMS:
            if bonsai.plant(selected_item):
                self.hotbar.remove_from_slot(selected_index, 1)

    def _get_tile_at_screen_position(self, screen_position):
        world_position = self.camera.screen_to_world(*screen_position)
        return self.world.get_tile_at_world_position(*world_position)

    def _handle_machine_ui_click(
        self,
        screen_position,
        button=1,
        shift_held=False,
    ):
        if self.machine_ui_position is None:
            return
        tile = self.world.get_tile(*self.machine_ui_position)
        if tile is None or tile.machine is None:
            self.machine_ui_position = None
            return

        panel = pygame.Rect(
            (self.camera.screen_width - FURNACE_PANEL_WIDTH) // 2,
            (self.camera.screen_height - FURNACE_PANEL_HEIGHT) // 2,
            FURNACE_PANEL_WIDTH,
            FURNACE_PANEL_HEIGHT,
        )
        if not panel.collidepoint(screen_position):
            self.machine_ui_position = None
            return

        inventory_x = panel.x + INVENTORY_PANEL_PADDING
        inventory_y = panel.y + FURNACE_INVENTORY_Y
        for index in range(INVENTORY_COLUMNS * FURNACE_INVENTORY_ROWS):
            row, column = divmod(index, INVENTORY_COLUMNS)
            slot_rect = pygame.Rect(
                inventory_x + column * (SLOT_SIZE + SLOT_GAP),
                inventory_y + row * (SLOT_SIZE + SLOT_GAP),
                SLOT_SIZE,
                SLOT_SIZE,
            )
            if slot_rect.collidepoint(screen_position):
                if shift_held and button == 1:
                    self._quick_move_inventory_to_furnace(tile.machine, index)
                else:
                    self._click_inventory_slot(index, button)
                return

        hotbar_width = (
            len(self.hotbar.slots) * FURNACE_HOTBAR_SLOT_STEP - SLOT_GAP
        )
        hotbar_x = panel.x + (panel.width - hotbar_width) // 2
        hotbar_y = panel.y + FURNACE_HOTBAR_Y
        for index in range(len(self.hotbar.slots)):
            slot_rect = pygame.Rect(
                hotbar_x + index * FURNACE_HOTBAR_SLOT_STEP,
                hotbar_y,
                SLOT_SIZE,
                SLOT_SIZE,
            )
            if slot_rect.collidepoint(screen_position):
                if shift_held and button == 1:
                    self._quick_move_hotbar_to_furnace(tile.machine, index)
                else:
                    self._click_hotbar_slot(index, button)
                return

        fuel_slot = pygame.Rect(
            panel.x + 55,
            panel.y + 115,
            SLOT_SIZE,
            SLOT_SIZE,
        )
        input_slot = pygame.Rect(
            panel.x + 55,
            panel.y + 55,
            SLOT_SIZE,
            SLOT_SIZE,
        )
        output_slot = pygame.Rect(
            panel.x + 420,
            panel.y + 85,
            SLOT_SIZE,
            SLOT_SIZE,
        )
        if fuel_slot.collidepoint(screen_position):
            if shift_held and button == 1:
                self._quick_move_furnace_stack(
                    tile.machine,
                    tile.machine.fuel_items,
                )
                return
            self._click_furnace_stack(
                tile.machine.fuel_items,
                button,
                "fuel",
            )
            return
        if input_slot.collidepoint(screen_position):
            if shift_held and button == 1:
                self._quick_move_furnace_stack(
                    tile.machine,
                    tile.machine.smelt_queue,
                )
                return
            self._click_furnace_stack(
                tile.machine.smelt_queue,
                button,
                "material",
            )
            return
        if output_slot.collidepoint(screen_position):
            if shift_held and button == 1:
                self._quick_move_furnace_stack(
                    tile.machine,
                    tile.machine.output_items,
                )
                return
            self._click_furnace_output(tile.machine.output_items, button)
            return

    def _handle_chest_ui_click(self, screen_position, button, shift_held):
        if self.chest_ui_position is None:
            return
        tile = self.world.get_tile(*self.chest_ui_position)
        if tile is None or tile.chest is None:
            self.chest_ui_position = None
            return

        panel = pygame.Rect(
            (self.camera.screen_width - CHEST_UI_WIDTH) // 2,
            (self.camera.screen_height - CHEST_UI_HEIGHT) // 2,
            CHEST_UI_WIDTH,
            CHEST_UI_HEIGHT,
        )
        if not panel.collidepoint(screen_position):
            self.chest_ui_position = None
            return

        slot_step = CHEST_UI_SLOT_SIZE + CHEST_UI_SLOT_GAP
        for index in range(27):
            row, column = divmod(index, 9)
            rect = pygame.Rect(
                panel.x + CHEST_UI_SLOT_X + column * slot_step,
                panel.y + CHEST_UI_CHEST_Y + row * slot_step,
                CHEST_UI_SLOT_SIZE,
                CHEST_UI_SLOT_SIZE,
            )
            if rect.collidepoint(screen_position):
                if shift_held and button == 1:
                    self._quick_move_chest_slot(tile.chest, index)
                else:
                    self._click_chest_slot(tile.chest, index, button)
                return

        for index in range(INVENTORY_COLUMNS * INVENTORY_ROWS):
            row, column = divmod(index, INVENTORY_COLUMNS)
            rect = pygame.Rect(
                panel.x + CHEST_UI_SLOT_X + column * slot_step,
                panel.y + CHEST_UI_INVENTORY_Y + row * slot_step,
                CHEST_UI_SLOT_SIZE,
                CHEST_UI_SLOT_SIZE,
            )
            if rect.collidepoint(screen_position):
                if shift_held and button == 1:
                    self._quick_move_inventory_to_chest(
                        tile.chest,
                        index,
                    )
                else:
                    self._click_inventory_slot(index, button)
                return

        for index in range(len(self.hotbar.slots)):
            rect = pygame.Rect(
                panel.x + CHEST_UI_SLOT_X + index * slot_step,
                panel.y + CHEST_UI_HOTBAR_Y,
                CHEST_UI_SLOT_SIZE,
                CHEST_UI_SLOT_SIZE,
            )
            if rect.collidepoint(screen_position):
                if shift_held and button == 1:
                    self._quick_move_hotbar_to_chest(tile.chest, index)
                else:
                    self._click_hotbar_slot(index, button)
                return

    def _click_chest_slot(self, chest, index, button):
        target = chest.slots[index]
        if self.cursor_item is None:
            if target is None:
                return
            item, count = target
            amount = count if button == 1 else (count + 1) // 2
            chest.slots[index] = (
                (item, count - amount) if count > amount else None
            )
            self.cursor_item = item
            self.cursor_count = amount
            return

        if target is None:
            amount = self.cursor_count if button == 1 else 1
            amount = min(amount, chest.STACK_LIMIT)
            chest.slots[index] = (self.cursor_item, amount)
            self._reduce_cursor_stack(amount)
            return

        item, count = target
        if item == self.cursor_item:
            amount = min(
                self.cursor_count if button == 1 else 1,
                chest.STACK_LIMIT - count,
            )
            if amount > 0:
                chest.slots[index] = (item, count + amount)
                self._reduce_cursor_stack(amount)
        elif button == 1 and self.cursor_count <= chest.STACK_LIMIT:
            chest.slots[index] = (self.cursor_item, self.cursor_count)
            self.cursor_item = item
            self.cursor_count = count

    def _quick_move_chest_slot(self, chest, index):
        stack = chest.slots[index]
        if stack is None:
            return
        item, count = stack
        if not self.hotbar.quick_add(item, count):
            self.inventory.add(item, count)
        chest.slots[index] = None

    def _quick_move_inventory_to_chest(self, chest, index):
        entries = list(self.inventory.items.items())
        if index >= len(entries):
            return
        item, count = entries[index]
        moved = self._insert_chest_stack(chest, item, count)
        if moved:
            self.inventory.remove(item, moved)

    def _quick_move_hotbar_to_chest(self, chest, index):
        item = self.hotbar.slots[index]
        count = self.hotbar.counts[index]
        if item is None:
            return
        moved = self._insert_chest_stack(chest, item, count)
        if moved:
            self.hotbar.remove_from_slot(index, moved)

    @staticmethod
    def _insert_chest_stack(chest, item, count):
        moved = 0
        for _ in range(count):
            if not chest.insert_item(item):
                break
            moved += 1
        return moved

    def _click_furnace_stack(self, items, button, slot_kind):
        if self.cursor_item is None:
            if not items:
                return
            item = items[0]
            item_count = items.count(item)
            amount = item_count if button == 1 else (item_count + 1) // 2
            self.cursor_item = item
            self.cursor_count = amount
            self._remove_items(items, item, amount)
            return

        properties = get_item_properties(self.cursor_item)
        accepted = (
            properties.burnable
            if slot_kind == "fuel"
            else properties.smeltable and properties.smelt_result is not None
        )
        if not accepted:
            return

        amount = self.cursor_count if button == 1 else 1
        items.extend([self.cursor_item] * amount)
        self._reduce_cursor_stack(amount)

    def _click_furnace_output(self, items, button):
        if self.cursor_item is not None or not items:
            return
        item = items[0]
        item_count = items.count(item)
        amount = item_count if button == 1 else (item_count + 1) // 2
        self.cursor_item = item
        self.cursor_count = amount
        self._remove_items(items, item, amount)

    @staticmethod
    def _remove_items(items, item, amount):
        remaining = amount
        for index in range(len(items) - 1, -1, -1):
            if items[index] != item:
                continue
            del items[index]
            remaining -= 1
            if remaining == 0:
                break

    def _quick_move_inventory_to_furnace(self, furnace, index):
        entries = list(self.inventory.items.items())
        if index >= len(entries):
            return
        item, count = entries[index]
        if self._insert_furnace_stack(furnace, item, count):
            self.inventory.remove(item, count)
        else:
            self._quick_move_inventory_slot(index)

    def _quick_move_hotbar_to_furnace(self, furnace, index):
        item = self.hotbar.slots[index]
        count = self.hotbar.counts[index]
        if item is None:
            return
        if self._insert_furnace_stack(furnace, item, count):
            self.hotbar.remove_from_slot(index, count)
        else:
            self._quick_move_hotbar_slot(index)

    @staticmethod
    def _insert_furnace_stack(furnace, item, count):
        properties = get_item_properties(item)
        if properties.burnable:
            furnace.fuel_items.extend([item] * count)
            furnace.burning = True
            return True
        if furnace.get_smelt_result(item) is not None:
            furnace.smelt_queue.extend([item] * count)
            return True
        return False

    def _quick_move_furnace_stack(self, furnace, items):
        if not items:
            return
        for item in items:
            self.inventory.add(item)
        items.clear()
        furnace.update(0)

    def _harvest_tile(self, tile_kind, screen_position):
        resource = RESOURCE_BY_TILE.get(tile_kind)
        if resource is None:
            return
        self._collect_resource(resource, screen_position)

        tier = self.hotbar.pickaxe_tier
        configured_tiers = [
            configured_tier
            for configured_tile, configured_tier
            in BONUS_DROPS_BY_TILE_AND_TIER
            if configured_tile == tile_kind and configured_tier <= tier
        ]
        if not configured_tiers:
            return
        rules = BONUS_DROPS_BY_TILE_AND_TIER[
            (tile_kind, max(configured_tiers))
        ]
        for rule in rules:
            for _ in range(rule.rolls):
                if random.random() < rule.chance:
                    bonus_resource = random.choice(rule.items)
                    self._collect_resource(bonus_resource, screen_position)

    def _collect_resource(self, resource, screen_position):
        self.inventory.add(resource)
        self._spawn_item_effect(resource, screen_position)

    def _collect_bottle_liquid(self, bottled_liquid, screen_position):
        selected_index = self.hotbar.selected_index
        if self.hotbar.remove_from_slot(selected_index, 1) is None:
            return
        self.inventory.add(bottled_liquid)
        self._spawn_item_effect(bottled_liquid, screen_position)

    def _handle_crafting_click(self, screen_position):
        mouse_x, mouse_y = screen_position
        recipes = get_craftable_recipes(self.inventory, self.hotbar)
        first_recipe_y = (
            self.camera.screen_height
            - CRAFTING_MARGIN
            - CRAFTING_ROW_HEIGHT
        )
        for index, recipe in enumerate(recipes):
            recipe_y = first_recipe_y - index * CRAFTING_ROW_HEIGHT
            if (
                CRAFTING_MARGIN <= mouse_x
                < CRAFTING_MARGIN + CRAFTING_ROW_WIDTH
                and recipe_y <= mouse_y < recipe_y + CRAFTING_ROW_HEIGHT
            ):
                if craft_recipe(self.inventory, recipe, self.hotbar):
                    self._spawn_item_effect(
                        recipe.result,
                        screen_position,
                        recipe.amount,
                    )
                return True
        return False

    def _spawn_item_effect(self, item, screen_position, amount=1):
        for _ in range(min(amount, 6)):
            angle = random.uniform(0, math.tau)
            speed = random.uniform(70, 150)
            self.item_effects.append({
                "item": item,
                "x": float(screen_position[0]),
                "y": float(screen_position[1]),
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed,
                "rotation": random.uniform(0, 360),
                "rotation_speed": random.choice((-1, 1))
                * random.uniform(180, 540),
                "age": 0.0,
                "lifetime": 0.55,
            })

    def _handle_inventory_click(
        self,
        screen_position,
        button,
        shift_held=False,
    ):
        if (
            button == 1
            and not shift_held
            and self._handle_crafting_click(screen_position)
        ):
            return

        slot_step = SLOT_SIZE + SLOT_GAP
        grid_x = (
            self.camera.screen_width
            - (
                INVENTORY_COLUMNS * SLOT_SIZE
                + (INVENTORY_COLUMNS - 1) * SLOT_GAP
                + INVENTORY_PANEL_PADDING * 2
            )
        ) // 2 + INVENTORY_PANEL_PADDING
        slot_rows_height = (
            INVENTORY_ROWS * SLOT_SIZE + (INVENTORY_ROWS - 1) * SLOT_GAP
        )
        grid_y = (
            self.camera.screen_height
            - (
                slot_rows_height + INVENTORY_HOTBAR_GAP + SLOT_SIZE
                + INVENTORY_PANEL_PADDING * 2
            )
        ) // 2 + INVENTORY_PANEL_PADDING

        for index in range(INVENTORY_COLUMNS * INVENTORY_ROWS):
            row, column = divmod(index, INVENTORY_COLUMNS)
            x = grid_x + column * slot_step
            y = grid_y + row * slot_step
            if pygame.Rect(x, y, SLOT_SIZE, SLOT_SIZE).collidepoint(
                screen_position
            ):
                if shift_held and button == 1:
                    self._quick_move_inventory_slot(index)
                else:
                    self._click_inventory_slot(index, button)
                return

        hotbar_y = grid_y + slot_rows_height + INVENTORY_HOTBAR_GAP
        for index in range(len(self.hotbar.slots)):
            x = grid_x + index * slot_step
            if pygame.Rect(x, hotbar_y, SLOT_SIZE, SLOT_SIZE).collidepoint(
                screen_position
            ):
                if shift_held and button == 1:
                    self._quick_move_hotbar_slot(index)
                else:
                    self._click_hotbar_slot(index, button)
                return

    def _quick_move_inventory_slot(self, index):
        items = list(self.inventory.items.items())
        if index >= len(items):
            return

        item, count = items[index]
        if item == "pickaxe":
            return
        if not self.hotbar.quick_add(item, count):
            return
        self.inventory.remove(item, count)

    def _quick_move_hotbar_slot(self, index):
        item = self.hotbar.slots[index]
        count = self.hotbar.counts[index]
        if item is None or item == "pickaxe":
            return

        self.inventory.add(item, count)
        self.hotbar.remove_from_slot(index, count)

    def _click_inventory_slot(self, index, button):
        items = list(self.inventory.items.items())
        target = items[index] if index < len(items) else None

        if self.cursor_item is None:
            if target is None or target[0] == "pickaxe":
                return
            item, count = target
            amount = count if button == 1 else (count + 1) // 2
            if amount == 0:
                return
            self.inventory.remove(item, amount)
            self.cursor_item = item
            self.cursor_count = amount
            return

        if target is not None and target[0] == "pickaxe":
            return

        if target is not None and target[0] != self.cursor_item:
            if button == 1:
                item, count = target
                self.inventory.remove(item, count)
                self.inventory.add(self.cursor_item, self.cursor_count)
                self.cursor_item = item
                self.cursor_count = count
            return

        amount = self.cursor_count if button == 1 else 1
        self.inventory.add(self.cursor_item, amount)
        self._reduce_cursor_stack(amount)

    def _click_hotbar_slot(self, index, button):
        target_item = self.hotbar.slots[index]
        target_count = self.hotbar.counts[index]

        if self.cursor_item is None:
            if target_item is None or target_item == "pickaxe":
                return
            amount = (
                target_count if button == 1 else (target_count + 1) // 2
            )
            if amount == 0:
                return
            self.hotbar.remove_from_slot(index, amount)
            self.cursor_item = target_item
            self.cursor_count = amount
            return

        if target_item == "pickaxe":
            return
        if target_item is not None and target_item != self.cursor_item:
            if button == 1:
                self.hotbar.set_slot(
                    index,
                    self.cursor_item,
                    self.cursor_count,
                )
                self.cursor_item = target_item
                self.cursor_count = target_count
            return

        amount = self.cursor_count if button == 1 else 1
        self.hotbar.add_to_slot(index, self.cursor_item, amount)
        self._reduce_cursor_stack(amount)

    def _reduce_cursor_stack(self, amount):
        self.cursor_count -= amount
        if self.cursor_count == 0:
            self.cursor_item = None

    def _handle_camera_drag(self, mouse_position):
        mouse_x, mouse_y = mouse_position
        last_x, last_y = self.drag_last_pos
        self.camera.move(
            -(mouse_x - last_x) / self.camera.zoom,
            -(mouse_y - last_y) / self.camera.zoom,
        )
        self.camera.clamp_to_world(self.world)
        self.drag_last_pos = mouse_position

    def _handle_mouse_wheel(self, event):
        if pygame.key.get_mods() & pygame.KMOD_SHIFT:
            new_zoom = max(
                MIN_ZOOM,
                min(MAX_ZOOM, self.camera.zoom + event.y * 0.1),
            )
            if new_zoom != self.camera.zoom:
                self.camera.zoom_at(*pygame.mouse.get_pos(), new_zoom)
        elif self.hotbar.slots:
            self.hotbar.select(
                (self.hotbar.selected_index - event.y)
                % len(self.hotbar.slots)
            )

    def _handle_key_down(self, key):
        if pygame.K_1 <= key <= pygame.K_9:
            self.hotbar.select(key - pygame.K_1)

    def update(self, keys, delta_time=1 / 60):
        if self.settings_menu_open:
            return
        self.world.update_placeables(delta_time)

        active_effects = []
        for effect in self.item_effects:
            previous_age = effect["age"]
            effect["age"] += delta_time
            if effect["age"] >= effect["lifetime"]:
                continue
            progress = (
                previous_age + effect["age"]
            ) / (2 * effect["lifetime"])
            speed_factor = max(0, 1 - progress)
            effect["x"] += effect["vx"] * delta_time * speed_factor
            effect["y"] += effect["vy"] * delta_time * speed_factor
            effect["rotation"] = (
                effect["rotation"]
                + effect["rotation_speed"] * delta_time * speed_factor
            ) % 360
            active_effects.append(effect)
        self.item_effects = active_effects

        if self.inventory_visible:
            return

        dx = 0
        dy = 0
        if keys[pygame.K_a]:
            dx -= CAMERA_MOVE_SPEED
        if keys[pygame.K_d]:
            dx += CAMERA_MOVE_SPEED
        if keys[pygame.K_w]:
            dy -= CAMERA_MOVE_SPEED
        if keys[pygame.K_s]:
            dy += CAMERA_MOVE_SPEED

        self.camera.move(dx, dy)
        self.camera.clamp_to_world(self.world)
