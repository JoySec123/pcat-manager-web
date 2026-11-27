import io
import os

from PIL import Image

import pcat_config


BACKGROUND_PATH = "/etc/pcat-manager-web/background.png"
MAX_BACKGROUND_BYTES = 5 * 1024 * 1024
DEFAULT_OPACITY = 35
OPACITY_KEY = "ui_background_opacity"
COMPONENT_KEY = "ui_component_opacity"
DEFAULT_COMPONENT_OPACITY = 88


def parse_opacity(value):
    try:
        opacity = int(value)
    except (TypeError, ValueError):
        raise ValueError("invalid opacity")
    if opacity < 0 or opacity > 100:
        raise ValueError("invalid opacity")
    return opacity


def save_background(data):
    if len(data) > MAX_BACKGROUND_BYTES:
        raise ValueError("image too large")
    try:
        with Image.open(io.BytesIO(data)) as image:
            image.load()
            converted = image.convert("RGBA")
            converted.save(BACKGROUND_PATH, format="PNG")
    except Exception as exc:
        raise ValueError("invalid image") from exc


def delete_background():
    try:
        os.remove(BACKGROUND_PATH)
    except FileNotFoundError:
        pass
    pcat_config.set_user_config_key(OPACITY_KEY, DEFAULT_OPACITY)
    pcat_config.set_user_config_key(COMPONENT_KEY, DEFAULT_COMPONENT_OPACITY)


def background_url():
    if not os.path.isfile(BACKGROUND_PATH):
        return ""
    return "/api/v1/background-image?v=" + str(os.path.getmtime(BACKGROUND_PATH))


def background_opacity():
    try:
        return parse_opacity(pcat_config.get_user_config_key(OPACITY_KEY, DEFAULT_OPACITY))
    except ValueError:
        return DEFAULT_OPACITY


def set_background_opacity(value):
    opacity = parse_opacity(value)
    pcat_config.set_user_config_key(OPACITY_KEY, opacity)
    return opacity


def component_opacity():
    try:
        return parse_opacity(pcat_config.get_user_config_key(COMPONENT_KEY, DEFAULT_COMPONENT_OPACITY))
    except ValueError:
        return DEFAULT_COMPONENT_OPACITY


def set_component_opacity(value):
    opacity = parse_opacity(value)
    pcat_config.set_user_config_key(COMPONENT_KEY, opacity)
    return opacity
