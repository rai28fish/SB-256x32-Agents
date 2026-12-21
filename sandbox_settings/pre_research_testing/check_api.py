"""A few-cent check that both API keys, both models and the sandbox work together.

    python sandbox_settings/pre_research_testing/check_api.py        # needs ANTHROPIC_API_KEY and OPENAI_API_KEY

Sends a trivial question, not the experiment's prompt, and is not part of the data.
"""

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from providers import PROVIDERS
from sandbox import Sandbox

HERE = pathlib.Path(__file__).resolve().parent
CONFIG = json.loads((HERE.parents[1] / "research_experimentation" / "config.json").read_text(encoding="utf-8"))
failed = False
with open(HERE / "check_api.jsonl", "w", encoding="utf-8", newline="\n") as f:
    for name, cfg in CONFIG["models"].items():
        def log(event, **fields):
            f.write(json.dumps({"model": name, "event": event, **fields}, ensure_ascii=False) + "\n")
        try:
            with Sandbox(CONFIG["limits"]) as box:
                p = PROVIDERS[cfg["provider"]](cfg, [], log)
                p.add_user("Use your shell tool to run: python3 -c 'print(123457 * 891)'. "
                           "Then reply with only the number it printed.")
                turn, used = p.call(), 0
                while turn["tool_calls"] and used < 3:
                    used += 1
                    p.add_tool_results([p.execute(call, box)[0] for call in turn["tool_calls"]])
                    turn = p.call()
                good = used > 0 and "110000187" in turn["text"].replace(",", "")
                print(f"{'ok  ' if good else 'FAIL'} {name}: served by {turn['model']}, effort {cfg['effort']}, "
                      f"{used} tool call(s), answered {turn['text'].strip()[:80]!r}")
                failed |= not good
        except Exception as exc:                                # noqa: BLE001
            print(f"FAIL {name}: {type(exc).__name__}: {exc}")
            failed = True
sys.exit(failed)
