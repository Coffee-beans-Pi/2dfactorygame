import math
import random

from item_data import get_item_properties
from settings import (
    INITIAL_ZOOM,
    MAP_HEIGHT,
    MAP_WIDTH,
    TILE_COLORS,
    TILE_SIZE,
)

CONVEYOR_DIRECTIONS = ((1, 0), (0, 1), (-1, 0), (0, -1))


class Placeable:
    def __init__(self, x, y, kind):
        self.x = x
        self.y = y
        self.kind = kind

    def update(self, _delta_time):
        del _delta_time
        return False

    def insert_item(self, _item):
        del _item
        return False

    def get_all_items(self):
        return []

    def rotate(self):
        return False

    def peek_output(self):
        return None

    def get_output_direction(self):
        return None

    def take_output(self):
        return None

    def to_dict(self):
        return {
            "kind": self.kind,
            "x": self.x,
            "y": self.y,
        }

    def load_state(self, data):
        del data
        return None


class Tile:
    def __init__(self, x, y, kind="grass"):
        self.x = x
        self.y = y
        self.kind = kind
        self.placed_object = None

    @property
    def object_kind(self):
        if self.placed_object is None:
            return None
        return self.placed_object.kind

    @property
    def machine(self):
        if isinstance(self.placed_object, Furnace):
            return self.placed_object
        return None

    @property
    def bonsai(self):
        if isinstance(self.placed_object, Bonsai):
            return self.placed_object
        return None

    @property
    def chest(self):
        if isinstance(self.placed_object, Chest):
            return self.placed_object
        return None

    @property
    def conveyor(self):
        return (
            self.placed_object
            if isinstance(self.placed_object, Conveyor)
            else None
        )

    @property
    def color(self):
        return TILE_COLORS.get(self.kind, TILE_COLORS["grass"])


class World:
    def __init__(self, width=MAP_WIDTH, height=MAP_HEIGHT):
        self.width = width
        self.height = height
        self.placeables = []
        self.render_revision = 0
        self.warning_message = None
        self.warning_timer = 0.0
        self.conveyor_interval = 0.35
        self._conveyor_warning_pairs = set()
        self.tiles = [
            [Tile(x, y) for x in range(width)]
            for y in range(height)
        ]

    def set_kind(self, x, y, kind):
        tile = self.get_tile(x, y)
        if tile is not None and tile.kind != kind:
            tile.kind = kind
            self.render_revision += 1

    def place_object(self, x, y, object_kind, conveyor_direction=1):
        tile = self.get_tile(x, y)
        if tile is None or tile.placed_object is not None:
            return False
        placeable = create_placeable(
            object_kind,
            x,
            y,
            conveyor_direction,
        )
        if placeable is None:
            return False
        tile.placed_object = placeable
        self.placeables.append(placeable)
        self.render_revision += 1
        return True

    def update_placeables(self, delta_time):
        for placeable in self.placeables:
            if placeable.update(delta_time):
                self.render_revision += 1
            self._try_auto_output(placeable)
        self.update_conveyors(delta_time)

    def _try_auto_output(self, source):
        item = source.peek_output()
        if item is None:
            return
        direction = source.get_output_direction()
        if direction is None:
            return
        dx, dy = CONVEYOR_DIRECTIONS[direction]
        target = self.get_tile(source.x + dx, source.y + dy)
        if target is None:
            return

        if target.placed_object is None or not target.placed_object.insert_item(
            item
        ):
            return
        source.take_output()
        self.render_revision += 1

    def rotate_object_direction(self, x, y):
        tile = self.get_tile(x, y)
        if tile is None or tile.placed_object is None:
            return False
        if not tile.placed_object.rotate():
            return False
        self.render_revision += 1
        return True

    def insert_conveyor_item(self, x, y, item):
        tile = self.get_tile(x, y)
        if tile is None or tile.conveyor is None:
            return False
        if not tile.conveyor.insert_item(item):
            return False
        self.render_revision += 1
        return True

    def take_conveyor_items(self, x, y):
        tile = self.get_tile(x, y)
        if tile is None or tile.conveyor is None:
            return []
        if not tile.conveyor.items:
            return []
        items = tile.conveyor.get_all_items()
        self.render_revision += 1
        return items

    def update_conveyors(self, delta_time):
        if self.warning_timer > 0:
            self.warning_timer = max(0.0, self.warning_timer - delta_time)
            if self.warning_timer == 0:
                self.warning_message = None
                self._conveyor_warning_pairs.clear()

        ready = []
        for conveyor in self.placeables:
            if not isinstance(conveyor, Conveyor):
                continue
            if not conveyor.items:
                conveyor.timer = 0.0
                continue
            conveyor.timer += delta_time
            if conveyor.timer >= self.conveyor_interval:
                conveyor.timer %= self.conveyor_interval
                ready.append(conveyor)

        for conveyor in ready:
            self._move_conveyor_item(conveyor)

    def _move_conveyor_item(self, conveyor):
        if not conveyor.items:
            return
        dx, dy = CONVEYOR_DIRECTIONS[conveyor.direction]
        target = self.get_tile(conveyor.x + dx, conveyor.y + dy)
        if target is None or target.placed_object is None:
            return

        if target.conveyor is not None:
            if target.conveyor.direction == (conveyor.direction + 2) % 4:
                pair = frozenset((conveyor, target.conveyor))
                if pair not in self._conveyor_warning_pairs:
                    self.warning_message = (
                        "Warning: conveyors are facing each other"
                    )
                    self.warning_timer = 3.0
                    self._conveyor_warning_pairs.add(pair)
                return
        if not target.placed_object.insert_item(conveyor.items[0]):
            return

        conveyor.items.pop(0)
        self.render_revision += 1

    def insert_item(self, x, y, item):
        tile = self.get_tile(x, y)
        if tile is None or tile.placed_object is None:
            return False
        return tile.placed_object.insert_item(item)

    def take_machine_output(self, x, y):
        tile = self.get_tile(x, y)
        if tile is None or tile.machine is None:
            return None
        return tile.machine.take_output()

    def remove_object(self, x, y):
        tile = self.get_tile(x, y)
        if tile is None or tile.placed_object is None:
            return None, []

        placeable = tile.placed_object
        object_kind = placeable.kind
        recovered_items = placeable.get_all_items()
        self.placeables.remove(placeable)
        tile.placed_object = None
        self.render_revision += 1
        return object_kind, recovered_items

    def get_tile(self, x, y):
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.tiles[y][x]
        return None

    def get_tile_at_world_position(self, world_x, world_y):
        tile_x = int(world_x // TILE_SIZE)
        tile_y = int(world_y // TILE_SIZE)
        return self.get_tile(tile_x, tile_y)

    def generate(self):
        for y in range(self.height):
            for x in range(self.width):
                if (x * 3 + y) % 11 == 0:
                    self.set_kind(x, y, "rock")
                elif (x + y * 2) % 7 == 0:
                    self.set_kind(x, y, "sand")

        for y in range(self.height):
            for x in range(self.width):
                if random.random() < 0.0025:
                    radius_x = random.uniform(5, 8)
                    radius_y = random.uniform(5, 8)
                    angle = random.uniform(0, 2 * math.pi)
                    distortion = random.uniform(0.7, 1.3)

                    for dy in range(-10, 11):
                        for dx in range(-10, 11):
                            rx = dx * math.cos(angle) - dy * math.sin(angle)
                            ry = dx * math.sin(angle) + dy * math.cos(angle)
                            distance = (
                                (rx / radius_x) ** 2
                                + (ry / radius_y) ** 2
                            )
                            local_distortion = (
                                distortion + random.uniform(-0.2, 0.2)
                            )
                            if distance < local_distortion:
                                self.set_kind(x + dx, y + dy, "water")

    def to_dict(self):
        return {
            "width": self.width,
            "height": self.height,
            "tile_kinds": [
                [tile.kind for tile in row]
                for row in self.tiles
            ],
            "placeables": [
                placeable.to_dict()
                for placeable in self.placeables
            ],
        }

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("World save data must be an object.")

        width = data.get("width")
        height = data.get("height")
        if (
            not isinstance(width, int)
            or isinstance(width, bool)
            or not isinstance(height, int)
            or isinstance(height, bool)
            or width < 1
            or height < 1
            or width * height > 1_000_000
        ):
            raise ValueError("World save dimensions are invalid.")

        tile_kinds = data.get("tile_kinds")
        if (
            not isinstance(tile_kinds, list)
            or len(tile_kinds) != height
            or any(
                not isinstance(row, list) or len(row) != width
                for row in tile_kinds
            )
        ):
            raise ValueError("World tile data is invalid.")

        world = cls(width, height)
        for y, row in enumerate(tile_kinds):
            for x, kind in enumerate(row):
                if not isinstance(kind, str) or kind not in TILE_COLORS:
                    raise ValueError(f"Unknown terrain type: {kind!r}.")
                world.tiles[y][x].kind = kind

        placeable_data = data.get("placeables")
        if not isinstance(placeable_data, list):
            raise ValueError("World placeable data is invalid.")
        for saved_placeable in placeable_data:
            if not isinstance(saved_placeable, dict):
                raise ValueError("A saved placeable is invalid.")
            kind = saved_placeable.get("kind")
            x = saved_placeable.get("x")
            y = saved_placeable.get("y")
            direction = saved_placeable.get("direction", 1)
            if (
                not isinstance(kind, str)
                or not isinstance(x, int)
                or isinstance(x, bool)
                or not isinstance(y, int)
                or isinstance(y, bool)
                or not isinstance(direction, int)
                or isinstance(direction, bool)
                or direction not in range(4)
            ):
                raise ValueError("A saved placeable has invalid coordinates.")
            tile = world.get_tile(x, y)
            if tile is None or tile.placed_object is not None:
                raise ValueError("A saved placeable has an invalid location.")
            placeable = create_placeable(kind, x, y, direction)
            if placeable is None:
                raise ValueError(f"Unknown placeable type: {kind!r}.")
            placeable.load_state(saved_placeable)
            tile.placed_object = placeable
            world.placeables.append(placeable)

        return world


class Chest(Placeable):
    SLOT_COUNT = 27
    STACK_LIMIT = 64

    def __init__(self, x, y):
        super().__init__(x, y, "chest")
        self.slots = [None] * self.SLOT_COUNT

    def insert_item(self, item):
        for index, stack in enumerate(self.slots):
            if stack is not None and stack[0] == item:
                if stack[1] < self.STACK_LIMIT:
                    self.slots[index] = (item, stack[1] + 1)
                    return True
        for index, stack in enumerate(self.slots):
            if stack is None:
                self.slots[index] = (item, 1)
                return True
        return False

    def get_all_items(self):
        items = []
        for stack in self.slots:
            if stack is not None:
                item, count = stack
                items.extend([item] * count)
        self.slots = [None] * self.SLOT_COUNT
        return items

    def to_dict(self):
        data = super().to_dict()
        data["slots"] = [
            list(stack) if stack is not None else None
            for stack in self.slots
        ]
        return data

    def load_state(self, data):
        slots = data.get("slots")
        if not isinstance(slots, list) or len(slots) != self.SLOT_COUNT:
            raise ValueError("Chest save data has invalid slots.")
        restored_slots = []
        for stack in slots:
            if stack is None:
                restored_slots.append(None)
                continue
            if (
                not isinstance(stack, list)
                or len(stack) != 2
                or not isinstance(stack[0], str)
                or not isinstance(stack[1], int)
                or isinstance(stack[1], bool)
                or not 1 <= stack[1] <= self.STACK_LIMIT
            ):
                raise ValueError("Chest save data has an invalid stack.")
            restored_slots.append((stack[0], stack[1]))
        self.slots = restored_slots


class Conveyor(Placeable):
    def __init__(self, x, y, direction=1):
        super().__init__(x, y, "conveyor")
        self.direction = direction % len(CONVEYOR_DIRECTIONS)
        self.items = []
        self.timer = 0.0
        self.animation_frame = 1
        self.animation_timer = 0.0

    def update(self, delta_time):
        if not self.items:
            self.animation_timer = 0.0
            if self.animation_frame != 1:
                self.animation_frame = 1
                return True
            return False

        self.animation_timer += delta_time
        elapsed_frames = int(self.animation_timer / 0.2)
        if not elapsed_frames:
            return False
        self.animation_timer %= 0.2
        self.animation_frame = (
            (self.animation_frame - 1 + elapsed_frames) % 4
        ) + 1
        return True

    def insert_item(self, item):
        self.items.append(item)
        return True

    def get_all_items(self):
        items = self.items
        self.items = []
        self.animation_frame = 1
        self.animation_timer = 0.0
        return items

    def rotate(self):
        self.direction = (self.direction - 1) % len(CONVEYOR_DIRECTIONS)
        return True

    def to_dict(self):
        data = super().to_dict()
        data.update(
            {
                "direction": self.direction,
                "items": list(self.items),
                "timer": self.timer,
                "animation_frame": self.animation_frame,
                "animation_timer": self.animation_timer,
            }
        )
        return data

    def load_state(self, data):
        items = data.get("items")
        if not isinstance(items, list) or any(
            not isinstance(item, str) for item in items
        ):
            raise ValueError("Conveyor save data has invalid items.")
        timer = data.get("timer", 0.0)
        animation_timer = data.get("animation_timer", 0.0)
        animation_frame = data.get("animation_frame", 1)
        if (
            not _is_nonnegative_number(timer)
            or not _is_nonnegative_number(animation_timer)
            or not isinstance(animation_frame, int)
            or isinstance(animation_frame, bool)
            or animation_frame not in range(1, 5)
        ):
            raise ValueError("Conveyor save data has invalid animation state.")
        self.items = items
        self.timer = timer
        self.animation_frame = animation_frame
        self.animation_timer = animation_timer


class Furnace(Placeable):
    def __init__(self, bronze=False, x=0, y=0):
        kind = "bronze_furnace" if bronze else "furnace"
        super().__init__(x, y, kind)
        self.fuel_items = []
        self.smelt_queue = []
        self.output_items = []
        self.smelt_timer = 0.0
        self.burning = False
        self.bronze = bronze
        self.output_direction = 1

    def get_smelt_result(self, item):
        if self.bronze and item == "ingot_iron":
            return "ingot_steel"
        return get_item_properties(item).smelt_result

    def insert_item(self, item):
        properties = get_item_properties(item)
        if properties.burnable:
            self.fuel_items.append(item)
            self.burning = True
            return True
        if self.get_smelt_result(item) is not None:
            self.smelt_queue.append(item)
            return True
        return False

    def update(self, delta_time):
        was_burning = self.burning
        output_blocked = False
        if self.fuel_items and self.smelt_queue:
            self.burning = True
            next_result = self.get_smelt_result(self.smelt_queue[0])
            output_accepts_result = (
                not self.output_items
                or all(item == next_result for item in self.output_items)
            )
            output_blocked = not output_accepts_result
            if output_accepts_result:
                self.smelt_timer += delta_time

            while (
                output_accepts_result
                and self.smelt_timer >= 1
                and self.fuel_items
                and self.smelt_queue
            ):
                item = self.smelt_queue[0]
                result = self.get_smelt_result(item)
                if self.output_items and any(
                    output != result for output in self.output_items
                ):
                    output_blocked = True
                    break

                self.smelt_timer -= 1
                self.fuel_items.pop(0)
                self.smelt_queue.pop(0)
                if result is not None:
                    self.output_items.append(result)

        self.burning = bool(self.fuel_items) and not output_blocked
        if not self.fuel_items or not self.smelt_queue:
            self.smelt_timer = 0.0
        return self.burning != was_burning

    def rotate(self):
        self.output_direction = (self.output_direction - 1) % 4
        return True

    def peek_output(self):
        if not self.output_items:
            return None
        return self.output_items[0]

    def get_output_direction(self):
        return self.output_direction

    def take_output(self):
        if not self.output_items:
            return None
        return self.output_items.pop(0)

    def insert_fuel(self, item):
        if not get_item_properties(item).burnable:
            return False
        self.fuel_items.append(item)
        self.burning = True
        return True

    def insert_material(self, item):
        if self.get_smelt_result(item) is None:
            return False
        self.smelt_queue.append(item)
        return True

    def get_all_items(self):
        items = self.fuel_items + self.smelt_queue + self.output_items
        self.fuel_items = []
        self.smelt_queue = []
        self.output_items = []
        self.smelt_timer = 0.0
        self.burning = False
        return items

    def to_dict(self):
        data = super().to_dict()
        data.update(
            {
                "fuel_items": list(self.fuel_items),
                "smelt_queue": list(self.smelt_queue),
                "output_items": list(self.output_items),
                "smelt_timer": self.smelt_timer,
                "burning": self.burning,
                "output_direction": self.output_direction,
            }
        )
        return data

    def load_state(self, data):
        fuel_items = data.get("fuel_items")
        smelt_queue = data.get("smelt_queue")
        output_items = data.get("output_items")
        if any(
            not isinstance(items, list)
            or any(not isinstance(item, str) for item in items)
            for items in (fuel_items, smelt_queue, output_items)
        ):
            raise ValueError("Furnace save data has invalid items.")
        smelt_timer = data.get("smelt_timer", 0.0)
        burning = data.get("burning", False)
        output_direction = data.get("output_direction", 1)
        if (
            not _is_nonnegative_number(smelt_timer)
            or not isinstance(burning, bool)
            or not isinstance(output_direction, int)
            or isinstance(output_direction, bool)
            or output_direction not in range(4)
        ):
            raise ValueError("Furnace save data has invalid machine state.")
        self.fuel_items = fuel_items
        self.smelt_queue = smelt_queue
        self.output_items = output_items
        self.smelt_timer = smelt_timer
        self.burning = burning
        self.output_direction = output_direction


class Bonsai(Placeable):
    GROWTH_TIME = 30.0
    SOIL_AMOUNT = 8
    PLANT_YIELDS = {
        "seed": "hemp",
        "sapling": "wood",
    }
    PLANT_ITEMS = tuple(PLANT_YIELDS)

    def __init__(self, x, y):
        super().__init__(x, y, "bonsai")
        self.dirt_filled = False
        self.planted_item = None
        self.growth_timer = 0.0
        self.grown = False

    def add_dirt(self, amount):
        if self.dirt_filled or amount < self.SOIL_AMOUNT:
            return False
        self.dirt_filled = True
        return True

    def plant(self, item):
        if (
            not self.dirt_filled
            or self.planted_item is not None
            or self.grown
            or item not in self.PLANT_ITEMS
        ):
            return False
        self.planted_item = item
        self.growth_timer = 0.0
        return True

    def update(self, delta_time):
        if self.planted_item is None or self.grown:
            return False
        self.growth_timer += delta_time
        if self.growth_timer < self.GROWTH_TIME:
            return False
        self.grown = True
        return True

    def harvest(self):
        if not self.grown or self.planted_item is None:
            return None
        yield_item = self.PLANT_YIELDS[self.planted_item]
        self.planted_item = None
        self.growth_timer = 0.0
        self.grown = False
        return yield_item

    def get_all_items(self):
        if not self.dirt_filled:
            return []
        self.dirt_filled = False
        return ["dirt"] * self.SOIL_AMOUNT

    def to_dict(self):
        data = super().to_dict()
        data.update(
            {
                "dirt_filled": self.dirt_filled,
                "planted_item": self.planted_item,
                "growth_timer": self.growth_timer,
                "grown": self.grown,
            }
        )
        return data

    def load_state(self, data):
        dirt_filled = data.get("dirt_filled", False)
        planted_item = data.get("planted_item")
        growth_timer = data.get("growth_timer", 0.0)
        grown = data.get("grown", False)
        if (
            not isinstance(dirt_filled, bool)
            or planted_item is not None
            and planted_item not in self.PLANT_ITEMS
            or not _is_nonnegative_number(growth_timer)
            or not isinstance(grown, bool)
        ):
            raise ValueError("Bonsai save data is invalid.")
        self.dirt_filled = dirt_filled
        self.planted_item = planted_item
        self.growth_timer = growth_timer
        self.grown = grown


PLACEABLE_FACTORIES = {
    "furnace": lambda x, y: Furnace(x=x, y=y),
    "bronze_furnace": lambda x, y: Furnace(bronze=True, x=x, y=y),
    "bonsai": Bonsai,
    "chest": Chest,
}


def _is_nonnegative_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0
    )


def create_placeable(object_kind, x, y, direction=1):
    if object_kind == "conveyor":
        return Conveyor(x, y, direction)
    factory = PLACEABLE_FACTORIES.get(object_kind)
    if factory is None:
        return None
    return factory(x, y)


class Camera:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.x = screen_width / 2
        self.y = screen_height / 2
        self.zoom = INITIAL_ZOOM

    def screen_to_world(self, screen_x, screen_y):
        world_x = self.x + (screen_x - self.screen_width / 2) / self.zoom
        world_y = self.y + (screen_y - self.screen_height / 2) / self.zoom
        return world_x, world_y

    def world_to_screen(self, world_x, world_y):
        screen_x = (world_x - self.x) * self.zoom + self.screen_width / 2
        screen_y = (world_y - self.y) * self.zoom + self.screen_height / 2
        return int(screen_x), int(screen_y)

    def move(self, dx, dy):
        self.x += dx
        self.y += dy

    def resize_screen(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height

    def center_on_world(self, world):
        self.x = world.width * TILE_SIZE / 2
        self.y = world.height * TILE_SIZE / 2
        self.clamp_to_world(world)

    def zoom_at(self, screen_x, screen_y, new_zoom):
        world_x, world_y = self.screen_to_world(screen_x, screen_y)
        self.zoom = new_zoom
        self.x = world_x - (screen_x - self.screen_width / 2) / self.zoom
        self.y = world_y - (screen_y - self.screen_height / 2) / self.zoom

    def clamp_to_world(self, world):
        world_width = world.width * TILE_SIZE
        world_height = world.height * TILE_SIZE
        self.x = max(0, min(world_width, self.x))
        self.y = max(0, min(world_height, self.y))
