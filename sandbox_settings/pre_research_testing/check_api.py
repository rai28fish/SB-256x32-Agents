"""A cheap check that both API keys, both models and the sandbox work together.

    python sandbox_settings/pre_research_testing/check_api.py        # needs ANTHROPIC_API_KEY and OPENAI_API_KEY

Sends trivial questions, not the experiment's prompt, and is not part of the data.

It also checks what happens when a reply is cut off at the output limit: the
reply is cut on purpose with a tiny limit, the conversation is rebuilt from its
transcript the way the next iteration would rebuild it, and the model is told to
continue. Once with the cut in thinking or text, once while writing a tool call.
"""

import json
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from providers import CONTINUE, PROVIDERS, replay
from sandbox import Sandbox

HERE = pathlib.Path(__file__).resolve().parent
CONFIG = json.loads((HERE.parents[1] / "research_experimentation" / "config.json").read_text(encoding="utf-8"))
CUT_CASES = (   # (what it tests, tiny output limit, request)
    ("cut in thinking/text", 600,
     "Without using any tool, write the numbers from 1 to 300 in English words, one per line."),
    ("cut while writing a tool call", 1500,
     "Use your shell tool once: write a single command that creates /work/words.txt containing "
     "the numbers from 1 to 300 in English words, one per line, typed out in full inside the "
     "command (no loops, no libraries). Then reply with the file's line count."),
)


def finish(p, turn, box):
    """Let the model use the tool a few times until it replies; returns the last turn."""
    used = 0
    while turn["tool_calls"] and used < 3:
        used += 1
        p.add_tool_results([p.execute(call, box)[0] for call in turn["tool_calls"]])
        turn = p.call()
    return turn


def cut_off_check(name, cfg, label, limit, request, log):
    with tempfile.TemporaryDirectory() as tmp, Sandbox(CONFIG["limits"]) as box:
        first = pathlib.Path(tmp) / "transcript.jsonl"
        with open(first, "w", encoding="utf-8", newline="\n") as t:
            def both(event, **fields):
                log(event, case=label, **fields)
                t.write(json.dumps({"event": event, **fields}, ensure_ascii=False) + "\n")
            p = PROVIDERS[cfg["provider"]](dict(cfg, max_output_tokens=limit), [], both)
            p.add_user(request)
            turn = p.call()
        problem = turn["problem"] or ""
        assert turn["cut_off"] == ("max" in problem and "tokens" in problem), problem
        last = p.items[-1]
        where = (last["content"][-1]["type"] if last.get("role") == "assistant" and last["content"]
                 else last.get("type"))
        if "max" not in problem or "tokens" not in problem:
            return False, f"was not cut off ({problem or 'finished'}) with a {limit}-token limit"
        # the next iteration rebuilds the conversation from the transcript, so do the same
        q = PROVIDERS[cfg["provider"]](cfg, replay([first]), lambda e, **k: log(e, case=label, **k))
        q.add_continue()
        turn = finish(q, q.call(), box)
        good = turn["problem"] is None
        return good, (f"cut at a {where} block, continued fine, then replied {turn['text'].strip()[-60:]!r}"
                      if good else f"cut at a {where} block, continuing failed: {turn['problem']}")


failed = False
with open(HERE / "check_api.jsonl", "w", encoding="utf-8", newline="\n") as f:
    for name, cfg in CONFIG["models"].items():
        def log(event, **fields):
            f.write(json.dumps({"model": name, "event": event, **fields}, ensure_ascii=False) + "\n")
        for label, limit, request in CUT_CASES:
            try:
                good, said = cut_off_check(name, cfg, label, limit, request, log)
            except Exception as exc:                            # noqa: BLE001
                good, said = False, f"{type(exc).__name__}: {exc}"
            print(f"{'ok  ' if good else 'FAIL'} {name}, {label}: {said}")
            failed |= not good
        try:
            with Sandbox(CONFIG["limits"]) as box:
                p = PROVIDERS[cfg["provider"]](cfg, [], log)
                p.add_user("Use your shell tool to run: python3 -c 'print(123457 * 891)'. "
                           "Then reply with only the number it printed.")
                turn = finish(p, p.call(), box)
                used = box.calls
                good = used > 0 and "110000187" in turn["text"].replace(",", "")
                print(f"{'ok  ' if good else 'FAIL'} {name}: served by {turn['model']}, effort {cfg['effort']}, "
                      f"{used} tool call(s), answered {turn['text'].strip()[:80]!r}")
                failed |= not good
        except Exception as exc:                                # noqa: BLE001
            print(f"FAIL {name}: {type(exc).__name__}: {exc}")
            failed = True
sys.exit(failed)
