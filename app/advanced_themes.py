import hashlib
import json
import os
import re


USER_THEME_DIR = "/etc/pcat-manager-web/advanced-themes"
MAX_THEME_BYTES = 2 * 1024 * 1024
BUILTIN_KEYS = {
    "claude_light", "claude_dark", "codex_light", "codex_dark",
    "matrix", "acid", "hud", "synthwave", "neon", "pcat_slate",
}
ELEMENT_TYPES = {
    "text", "fixed_text", "icon", "hbar", "vtext", "graph",
    "cpu_bars", "disk_bars",
}
METRIC_TYPES = {"http_poll", "command", "uci"}
DEFAULT_COLORS = {
    "primary": [54, 197, 240],
    "accent": [140, 160, 174],
    "data": [242, 246, 248],
}


def _key(filename):
    if not filename or os.path.basename(filename) != filename:
        raise ValueError("invalid filename")
    stem = os.path.splitext(filename)[0].lower()
    key = re.sub(r"[^a-z0-9_]+", "_", stem).strip("_")
    if not key:
        key = "theme_" + hashlib.sha256(filename.encode("utf-8")).hexdigest()[:8]
    if key in BUILTIN_KEYS:
        raise ValueError("theme key is reserved for a built-in theme")
    if not re.fullmatch(r"[a-z0-9_]{1,64}", key):
        raise ValueError("invalid theme key")
    return key


def migrate_location_sources(config):
    changed = False
    for source in config.get("custom_metrics", {}).get("sources", []):
        settings = source.get("config", {})
        if "ip-api.com" in settings.get("url", ""):
            settings["url"] = "https://ipinfo.io/json"
            settings["interval"] = max(900, int(settings.get("interval", 0) or 0))
            changed = True
    return changed


def _validate(config):
    if not isinstance(config, dict):
        raise ValueError("display_template.elements is required")
    template = config.get("display_template")
    if not isinstance(template, dict):
        raise ValueError("display_template.elements is required")
    elements = template.get("elements")
    if not isinstance(elements, dict) or not elements:
        raise ValueError("display_template.elements is required")
    if len(elements) > 50:
        raise ValueError("too many pages")
    for page, items in elements.items():
        if not re.fullmatch(r"page\d+", page) or not isinstance(items, list):
            raise ValueError("invalid page: " + str(page))
        if len(items) > 200:
            raise ValueError("too many elements on " + page)
        for element in items:
            if not isinstance(element, dict) or element.get("type") not in ELEMENT_TYPES:
                raise ValueError("unsupported element type on " + page)
    metrics = config.get("custom_metrics", {})
    if not isinstance(metrics, dict):
        raise ValueError("invalid custom_metrics")
    sources = metrics.get("sources", [])
    if not isinstance(sources, list):
        raise ValueError("invalid custom_metrics.sources")
    for source in sources:
        if not isinstance(source, dict) or source.get("type") not in METRIC_TYPES:
            raise ValueError("unsupported custom metric type")


def user_theme_path(key):
    if not re.fullmatch(r"[a-z0-9_]{1,64}", key) or key in BUILTIN_KEYS:
        raise ValueError("invalid theme key")
    return os.path.join(USER_THEME_DIR, key + ".json")


def _item(key, config):
    custom = config.get("custom_theme", {})
    return {
        "key": key,
        "name": str(custom.get("name") or key).strip()[:80] or key,
        "custom": True,
        "bg": config["display_template"].get("bg_color"),
        "colors": custom.get("colors") or DEFAULT_COLORS,
    }


def save_user_theme(filename, data):
    if len(data) > MAX_THEME_BYTES:
        raise ValueError("theme package is too large")
    key = _key(filename)
    try:
        config = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("invalid JSON theme package") from exc
    migrate_location_sources(config)
    _validate(config)
    path = user_theme_path(key)
    if os.path.exists(path):
        raise ValueError("a user theme with this name already exists")
    os.makedirs(USER_THEME_DIR, exist_ok=True)
    temporary = path + ".tmp"
    with open(temporary, "w", encoding="utf-8") as output:
        json.dump(config, output, ensure_ascii=False, separators=(",", ":"))
    os.replace(temporary, path)
    return _item(key, config)


def list_user_themes():
    if not os.path.isdir(USER_THEME_DIR):
        return []
    items = []
    for filename in sorted(os.listdir(USER_THEME_DIR)):
        if not filename.endswith(".json"):
            continue
        key = filename[:-5]
        try:
            items.append(_item(key, get_user_theme(key)))
        except (ValueError, OSError, json.JSONDecodeError):
            continue
    return items


def get_user_theme(key):
    with open(user_theme_path(key), encoding="utf-8") as source:
        config = json.load(source)
    _validate(config)
    return config


def delete_user_theme(key):
    if key in BUILTIN_KEYS:
        raise ValueError("built-in themes cannot be deleted")
    os.remove(user_theme_path(key))
