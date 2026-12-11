class Inventory:
    def __init__(self):
        self.items = {}

    def to_dict(self):
        return {"items": dict(self.items)}

    @classmethod
    def from_dict(cls, data):
        if (
            not isinstance(data, dict)
            or not isinstance(data.get("items"), dict)
        ):
            raise ValueError("Inventory save data is invalid.")
        items = data["items"]
        if any(
            not isinstance(item, str)
            or not isinstance(count, int)
            or isinstance(count, bool)
            or count < 1
            for item, count in items.items()
        ):
            raise ValueError("Inventory save data has an invalid stack.")
        inventory = cls()
        inventory.items = dict(items)
        return inventory

    def add(self, item, amount=1):
        self.items[item] = self.items.get(item, 0) + amount

    def remove(self, item, amount=1):
        if self.items.get(item, 0) < amount:
            return False

        self.items[item] -= amount
        if self.items[item] == 0:
            del self.items[item]
        return True

    def count(self, item):
        return self.items.get(item, 0)


class Hotbar:
    def __init__(self):
        self.slots = [
            "pickaxe", None, None, None, None, None, None, None, None
        ]
        self.counts = [1, 0, 0, 0, 0, 0, 0, 0, 0]
        self.pickaxe_tier = 1
        self.selected_index = 0

    def to_dict(self):
        return {
            "slots": list(self.slots),
            "counts": list(self.counts),
            "pickaxe_tier": self.pickaxe_tier,
            "selected_index": self.selected_index,
        }

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("Hotbar save data is invalid.")
        slots = data.get("slots")
        counts = data.get("counts")
        pickaxe_tier = data.get("pickaxe_tier")
        selected_index = data.get("selected_index")
        if (
            not isinstance(slots, list)
            or len(slots) != 9
            or not isinstance(counts, list)
            or len(counts) != 9
            or any(
                item is not None and not isinstance(item, str)
                for item in slots
            )
            or any(
                not isinstance(count, int)
                or isinstance(count, bool)
                or count < 0
                for count in counts
            )
            or any(
                (item is None) != (count == 0)
                for item, count in zip(slots, counts)
            )
            or not isinstance(pickaxe_tier, int)
            or isinstance(pickaxe_tier, bool)
            or pickaxe_tier < 1
            or not isinstance(selected_index, int)
            or isinstance(selected_index, bool)
            or not 0 <= selected_index < 9
        ):
            raise ValueError("Hotbar save data has an invalid slot.")
        hotbar = cls()
        hotbar.slots = list(slots)
        hotbar.counts = list(counts)
        hotbar.pickaxe_tier = pickaxe_tier
        hotbar.selected_index = selected_index
        return hotbar

    def selected_item(self):
        return self.slots[self.selected_index]

    def count(self, item):
        return sum(
            count
            for slot_item, count in zip(self.slots, self.counts)
            if slot_item == item
        )

    def remove(self, item, amount=1):
        if self.count(item) < amount:
            return False

        remaining = amount
        for index, slot_item in enumerate(self.slots):
            if slot_item != item:
                continue
            removed = min(self.counts[index], remaining)
            self.remove_from_slot(index, removed)
            remaining -= removed
            if remaining == 0:
                break
        return True

    def add_to_slot(self, index, item, amount=1):
        if not 0 <= index < len(self.slots):
            return False
        if self.slots[index] not in (None, item):
            return False

        self.slots[index] = item
        self.counts[index] += amount
        return True

    def quick_add(self, item, amount):
        target_index = next(
            (
                index
                for index, slot_item in enumerate(self.slots)
                if slot_item == item
            ),
            None,
        )
        if target_index is None:
            target_index = next(
                (
                    index
                    for index, slot_item in enumerate(self.slots)
                    if slot_item is None
                ),
                None,
            )
        if target_index is None:
            return False

        self.add_to_slot(target_index, item, amount)
        return True

    def remove_from_slot(self, index, amount):
        if (
            not 0 <= index < len(self.slots)
            or self.slots[index] is None
            or self.counts[index] < amount
        ):
            return None

        item = self.slots[index]
        self.counts[index] -= amount
        if self.counts[index] == 0:
            self.slots[index] = None
        return item

    def set_slot(self, index, item, amount):
        self.slots[index] = item
        self.counts[index] = amount

    def compact(self):
        selected_index = min(
            sum(item is not None for item in self.slots[:self.selected_index]),
            len(self.slots) - 1,
        )
        stacks = [
            (item, count)
            for item, count in zip(self.slots, self.counts)
            if item is not None
        ]
        empty_slots = len(self.slots) - len(stacks)
        self.slots = [item for item, _ in stacks] + [None] * empty_slots
        self.counts = [count for _, count in stacks] + [0] * empty_slots
        self.selected_index = selected_index

    def select(self, index):
        if 0 <= index < len(self.slots):
            self.selected_index = index
