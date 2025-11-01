# src/profile_manager.py
from __future__ import annotations
import json, hashlib
from pathlib import Path
from datetime import datetime

DEFAULT_PROFILE = {
    "schema_version": "1.0.0",
    "player_id": "local_default",
    "coins": 0,
    "unlocked_characters": ["char_knight"],
    "unlocked_weapons": [],
    "character_progress": {},
    "settings": {"language":"zh-cn","fullscreen":False,"music_volume":0.7,"sfx_volume":0.9,"keymap":{"up":"W","left":"A","down":"S","right":"D"}},
    "achievements": {},
    "statistics": {"total_runs":0,"best_survival_sec":0,"total_kills":0,"max_damage_one_hit":0},
    "meta_flags": {},
    "last_saved_at": None,
    "checksum": None
}

def _checksum(payload: dict) -> str:
    b = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return "sha256:" + hashlib.sha256(b).hexdigest()

class ProfileManager:
    def __init__(self, path: Path):
        self.path = path
        self.data = DEFAULT_PROFILE.copy()

    def load(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.save()  # 写入默认档
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            self.data.update(raw)
        except Exception:
            # 损坏则备份并重置
            backup = self.path.with_suffix(".broken.json")
            backup.write_text(self.path.read_text(encoding="utf-8"), encoding="utf-8")
            self.data = DEFAULT_PROFILE.copy()
            self.save()

    def save(self):
        self.data["last_saved_at"] = datetime.now().isoformat()
        self.data["checksum"] = _checksum({k:v for k,v in self.data.items() if k!="checksum"})
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")

    # 常用操作（供菜单/商店调用）
    def add_coins(self, n: int): self.data["coins"] = max(0, self.data["coins"] + n); self.save()
    def unlock_character(self, cid: str):
        s = set(self.data["unlocked_characters"]); s.add(cid); self.data["unlocked_characters"] = list(s); self.save()
    def upgrade_char(self, cid: str, stat: str, delta: int = 1):
        prog = self.data["character_progress"].setdefault(cid, {"level":0, "upgrades":{}})
        prog["upgrades"][stat] = prog["upgrades"].get(stat, 0) + delta; self.save()
