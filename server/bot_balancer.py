"""Clean-room bot match pacing & warp-in balancer for ff7fs-android."""
from dataclasses import dataclass

DEFAULT_BOT_CAP = 6
DEFAULT_WARP_COOLDOWN_S = 25.0


@dataclass
class BotSlot:
    bot_id: int
    has_primary_gun: bool
    in_waiting_room: bool = True


@dataclass
class PlayerWarpWindow:
    player_id: int
    last_warp_ts: float = -999.0
    assigned_bot_id: int | None = None


def compute_warp_out_rate(dive_rate_percent: float) -> float:
    """Return fraction of bots that warp out in WaitingBattle: clamp((100 - DiveRate) / 100, 0, 1)."""
    return max(0.0, min(1.0, (100.0 - float(dive_rate_percent)) / 100.0))


def cap_bot_population(requested_bots: int, bot_cap: int = DEFAULT_BOT_CAP) -> int:
    """Clamp active bot count to [0, bot_cap] to preserve mobile/LAN frame pacing."""
    return max(0, min(int(bot_cap), int(requested_bots)))


def select_warp_pair(
    bots: list[BotSlot],
    players: list[PlayerWarpWindow],
    now_ts: float,
    cooldown_s: float = DEFAULT_WARP_COOLDOWN_S,
) -> tuple[BotSlot, PlayerWarpWindow] | None:
    """Pick an armed waiting-room bot and an eligible player past warp cooldown."""
    eligible_bots = [b for b in bots if b.in_waiting_room and b.has_primary_gun]
    if not eligible_bots:
        return None
    eligible_players = [
        p for p in players
        if p.assigned_bot_id is None and (float(now_ts) - p.last_warp_ts) >= float(cooldown_s)
    ]
    if not eligible_players:
        return None
    eligible_players.sort(key=lambda p: p.last_warp_ts)
    return eligible_bots[0], eligible_players[0]
