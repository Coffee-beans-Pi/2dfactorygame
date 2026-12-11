import pygame

from save_system import SAVE_SLOT_COUNT


PANEL_WIDTH = 460
PANEL_HEIGHT = 400
BUTTON_WIDTH = 340
BUTTON_HEIGHT = 48
BUTTON_GAP = 12


def get_panel_rect(screen_size):
    screen_width, screen_height = screen_size
    return pygame.Rect(
        (screen_width - PANEL_WIDTH) // 2,
        (screen_height - PANEL_HEIGHT) // 2,
        PANEL_WIDTH,
        PANEL_HEIGHT,
    )


def get_button_rects(screen_size, screen):
    panel = get_panel_rect(screen_size)
    if screen == "main":
        button_ids = ("resume", "save", "load", "key_config")
    elif screen in ("save", "load"):
        button_ids = tuple(
            f"slot_{slot}" for slot in range(1, SAVE_SLOT_COUNT + 1)
        ) + ("back",)
    else:
        button_ids = ("back",)

    start_y = panel.y + 76
    return {
        button_id: pygame.Rect(
            panel.centerx - BUTTON_WIDTH // 2,
            start_y + index * (BUTTON_HEIGHT + BUTTON_GAP),
            BUTTON_WIDTH,
            BUTTON_HEIGHT,
        )
        for index, button_id in enumerate(button_ids)
    }


def get_confirmation_rects(screen_size):
    screen_width, screen_height = screen_size
    panel_width = 460
    panel_height = 220
    panel = pygame.Rect(
        (screen_width - panel_width) // 2,
        (screen_height - panel_height) // 2,
        panel_width,
        panel_height,
    )
    button_width = 150
    button_height = 44
    gap = 20
    button_y = panel.bottom - button_height - 24
    return panel, {
        "confirm": pygame.Rect(
            panel.centerx - gap // 2 - button_width,
            button_y,
            button_width,
            button_height,
        ),
        "cancel": pygame.Rect(
            panel.centerx + gap // 2,
            button_y,
            button_width,
            button_height,
        ),
    }
