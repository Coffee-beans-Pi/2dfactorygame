import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path


SAVE_FORMAT_VERSION = 1
SAVE_SLOT_COUNT = 3
DEFAULT_SAVE_DIRECTORY = Path(__file__).parent / "saves"


class SaveFormatError(ValueError):
    pass


class SaveSystem:
    def __init__(self, save_directory=DEFAULT_SAVE_DIRECTORY):
        self.save_directory = Path(save_directory)

    def save_slot(self, slot, game_data):
        path = self._slot_path(slot)
        if not isinstance(game_data, dict):
            raise ValueError("Game save data must be an object.")
        payload = {
            "version": SAVE_FORMAT_VERSION,
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "game": game_data,
        }
        serialized = json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        )
        self.save_directory.mkdir(parents=True, exist_ok=True)

        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.save_directory,
                prefix=f".slot_{slot}_",
                suffix=".tmp",
                delete=False,
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)
                temporary_file.write(serialized)
            os.replace(temporary_path, path)
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()

    def load_slot(self, slot):
        path = self._slot_path(slot)
        if not path.exists():
            return None
        payload = self._read_payload(path)
        return payload["game"]

    def get_slots(self):
        slots = []
        for slot in range(1, SAVE_SLOT_COUNT + 1):
            path = self._slot_path(slot)
            if not path.exists():
                slots.append(
                    {
                        "slot": slot,
                        "exists": False,
                        "valid": True,
                        "saved_at": None,
                        "error": None,
                    }
                )
                continue
            try:
                payload = self._read_payload(path)
            except (OSError, TypeError, ValueError) as error:
                slots.append(
                    {
                        "slot": slot,
                        "exists": True,
                        "valid": False,
                        "saved_at": None,
                        "error": str(error),
                    }
                )
                continue
            slots.append(
                {
                    "slot": slot,
                    "exists": True,
                    "valid": True,
                    "saved_at": payload["saved_at"],
                    "error": None,
                }
            )
        return slots

    def _slot_path(self, slot):
        if (
            not isinstance(slot, int)
            or isinstance(slot, bool)
            or not 1 <= slot <= SAVE_SLOT_COUNT
        ):
            raise ValueError("Save slot must be between 1 and 3.")
        return self.save_directory / f"slot_{slot}.json"

    @staticmethod
    def _read_payload(path):
        with path.open("r", encoding="utf-8") as save_file:
            payload = json.load(save_file)
        if (
            not isinstance(payload, dict)
            or payload.get("version") != SAVE_FORMAT_VERSION
            or not isinstance(payload.get("saved_at"), str)
            or not isinstance(payload.get("game"), dict)
        ):
            raise SaveFormatError("Save file has an unsupported format.")
        return payload
