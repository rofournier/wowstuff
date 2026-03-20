from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Any, Dict, List, Optional

from ..config import bis_data_root


class WowheadBisStore:
    def __init__(self) -> None:
        self.data_root = bis_data_root()
        self._global_index: Optional[Dict[str, Any]] = None

    def _load_json(self, path: str) -> Any:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    @property
    def global_index(self) -> Dict[str, Any]:
        if self._global_index is None:
            index_path = os.path.join(self.data_root, "index.json")
            if not os.path.exists(index_path):
                raise FileNotFoundError(f"Missing dataset index: {index_path}")
            self._global_index = self._load_json(index_path)
        return self._global_index

    def list_builds(self) -> List[Dict[str, Any]]:
        return list(self.global_index.get("builds", []))

    def get_build_entry(self, class_spec_role: str) -> Optional[Dict[str, Any]]:
        for b in self.list_builds():
            if b.get("class_spec_role") == class_spec_role:
                return b
        return None

    def _build_path_from_entry(self, entry: Dict[str, Any]) -> Optional[str]:
        rel = entry.get("file")
        if not rel:
            return None
        return os.path.join(self.data_root, rel)

    @lru_cache(maxsize=64)
    def get_build_payload(self, class_spec_role: str) -> Dict[str, Any]:
        entry = self.get_build_entry(class_spec_role)
        if not entry:
            raise KeyError(f"Unknown build: {class_spec_role}")
        build_path = self._build_path_from_entry(entry)
        if not build_path or not os.path.exists(build_path):
            raise FileNotFoundError(f"Missing build JSON: {build_path}")
        return self._load_json(build_path)

