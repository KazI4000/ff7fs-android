"""Clean-room settings.ini parser & match parameter resolver for ff7fs-android."""
import configparser
import os

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_INI_PATH = os.path.join(ROOT_DIR, "settings.ini")

def load_match_settings(ini_path: str = DEFAULT_INI_PATH) -> dict:
    """Read [Gameplay] match parameters from settings.ini with safe bounds."""
    cfg = configparser.ConfigParser()
    if os.path.exists(ini_path):
        cfg.read(ini_path, encoding="utf-8")

    bot_level = cfg.get("Gameplay", "bot_level", fallback="original").strip().lower()
    if bot_level not in ("original", "hard"):
        bot_level = "original"

    try:
        bot_cap = max(0, min(24, cfg.getint("Gameplay", "bot_cap", fallback=6)))
    except ValueError:
        bot_cap = 6

    try:
        phase_seconds = max(0, min(600, cfg.getint("Gameplay", "phase_seconds", fallback=0)))
    except ValueError:
        phase_seconds = 0

    hazard_zone_type = cfg.get("Gameplay", "hazard_zone_type", fallback="normal").strip().lower()
    if hazard_zone_type not in ("normal", "double", "disable"):
        hazard_zone_type = "normal"

    try:
        monster_density = max(0.0, min(2.0, cfg.getfloat("Gameplay", "monster_density", fallback=1.0)))
    except ValueError:
        monster_density = 1.0

    return {
        "bot_level": bot_level,
        "bot_cap": bot_cap,
        "phase_seconds": phase_seconds,
        "hazard_zone_type": hazard_zone_type,
        "monster_density": round(monster_density, 2),
    }
