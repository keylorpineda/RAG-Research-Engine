"""Cache completed model calls so interrupted evaluation runs can resume."""

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from app.providers.llm import LLMProvider
from app.providers.ratelimit import TokenBudget, estimate_tokens

OUTPUT_TOKENS = 400


class CachedLLM:
    def __init__(self, inner: LLMProvider, folder: Path, budget: TokenBudget | None = None) -> None:
        self.name = inner.name
        self._inner = inner
        self._folder = folder
        self._budget = budget

    def complete(self, system: str, user: str) -> str:
        key = hashlib.sha256("\0".join((self.name, system, user)).encode("utf-8")).hexdigest()
        path = self._folder / f"{key}.json"
        try:
            cached = json.loads(path.read_text("utf-8"))
        except FileNotFoundError:
            pass
        else:
            reply = cached["reply"]
            if isinstance(reply, str):
                return reply

        if self._budget is not None:
            self._budget.acquire(estimate_tokens(system + user) + OUTPUT_TOKENS)
        reply = self._inner.complete(system, user)
        self._folder.mkdir(parents=True, exist_ok=True)
        # Publish only complete entries, even if the run stops while writing.
        with TemporaryDirectory(dir=self._folder) as directory:
            temp_path = Path(directory) / path.name
            temp_path.write_text(json.dumps({"model": self.name, "reply": reply}), "utf-8")
            temp_path.replace(path)
        return reply
