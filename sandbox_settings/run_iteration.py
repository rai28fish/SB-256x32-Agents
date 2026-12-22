"""Send one message (the prompt, or your feedback) and record everything until the answer.

    python sandbox_settings/run_iteration.py claude 28 1

Started from the Actions tab on GitHub (.github/workflows/iteration.yml). Any seed
with a research_experimentation/prompts/seedNN.txt can be used; a new seed needs nothing else here.

Iteration 1 sends prompts/seedNN.txt and starts a new conversation. Iteration N
sends the feedback.txt you wrote in iteration N-1's folder, word for word, and
continues the same conversation. Between the two, only the model's shell tool
(Claude's bash, GPT's shell; see sandbox.py) runs automatically.

Saved in research_experimentation/conversations/256x32_seedNN/<MODEL>/iter_NN/:
    conversation.md    readable version: message, tool calls, final answer
    transcript.jsonl   the evidence: every raw API request and response, in order
    summary.json       status, settings, tokens, cost, file hashes
    feedback.txt       written by you afterwards
"""

import datetime
import hashlib
import importlib.metadata
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from providers import CONTINUE, PROVIDERS, replay
from sandbox import Sandbox

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
RESEARCH = ROOT / "research_experimentation"
CONFIG = json.loads((RESEARCH / "config.json").read_text(encoding="utf-8"))

## helper functions
def now(): 
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds")


def file_sha(path): ## file's "fingerprint"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, text): ## saves text with consistent line endings
    path.write_text(text, encoding="utf-8", newline="\n")


def fenced(text, lang=""): 
    longest = max([2, *map(len, re.findall(r"`+", text))])
    fence = "`" * (longest + 1)
    return f"{fence}{lang}\n{text.rstrip()}\n{fence}\n"


def shown(label, text, lang="", fold_over=15):
    """Short text as a code block; long text folded so the page stays readable."""
    n = text.rstrip().count("\n") + 1
    if n <= fold_over:
        return f"{label}:\n\n{fenced(text, lang)}"
    return f"<details>\n<summary>{label} ({n:,} lines, click to open)</summary>\n\n{fenced(text, lang)}\n</details>\n"


def load_prompt(seed): ## reads the prompt & verifies that limits match config.json
    path = RESEARCH / "prompts" / f"seed{seed}.txt"
    text, lim = path.read_text(encoding="utf-8"), CONFIG["limits"]
    # the limits the prompt promises must be the ones that are enforced
    promised = (f"You have {CONFIG['iterations']} attempts",
                f"{lim['tool_calls_per_iteration']} tool calls, {lim['seconds_per_tool_call']} seconds per call, "
                f"{lim['tool_seconds_per_iteration'] // 60} minutes of",
                f"longer than {lim['tool_output_chars']:,} characters",
                *{f"at most {m['max_output_tokens']:,} tokens long" for m in CONFIG["models"].values()})
    for words in promised:
        if words not in text:
            sys.exit(f"{path.name} and config.json disagree: {words!r} is not in the prompt")
    return text


def run(model, seed, iteration, conversations):
    cfg, limits = CONFIG["models"][model], CONFIG["limits"]
    base = conversations / f"256x32_seed{seed}" / cfg["folder"]
    folder = {n: base / f"iter_{n:02d}" for n in range(1, iteration + 1)}
    out = folder[iteration]
    if out.exists():
        sys.exit(f"{out} already exists -- an iteration is never run twice")
    if iteration == 1:
        message, items = load_prompt(seed), []
    else:
        feedback = folder[iteration - 1] / "feedback.txt"
        if not feedback.exists():
            sys.exit(f"write your feedback first: {feedback}")
        message = feedback.read_text(encoding="utf-8")
        if not message.strip():
            sys.exit(f"{feedback} is empty")
        if re.search(r"accepted[^\n]*\[\s*\d+\s*,", message):
            sys.exit(f"{feedback} contains the accepted bid list -- remove it")
        items = replay([folder[n] / "transcript.jsonl" for n in range(1, iteration)])

    out.mkdir(parents=True)
    log_file = open(out / "transcript.jsonl", "w", encoding="utf-8", newline="\n")
    page = [f"# {cfg['folder']}, seed {seed}, iteration {iteration}\n",
            "## Message sent to the model\n", shown("Message", message, "text", fold_over=40)]

    def log(event, **fields):
        log_file.write(json.dumps({"time": now(), "event": event, **fields}, ensure_ascii=False) + "\n")
        log_file.flush()

    in_actions = os.environ.get("GITHUB_ACTIONS") == "true"
    summary = {
        "requested_model": cfg["model"], "effort": cfg["effort"], "seed": seed, "iteration": iteration,
        "started": now(), "ran_on_github": in_actions,
        "github": {k: os.environ.get(f"GITHUB_{k.upper()}") for k in
                   ("repository", "sha", "run_id", "run_number", "run_attempt")} if in_actions else None,
        "message_sha256": hashlib.sha256(message.encode("utf-8")).hexdigest(),
        "config_sha256": file_sha(RESEARCH / "config.json"),
        "sdk": {p: importlib.metadata.version(p) for p in ("anthropic", "openai")},
        "limits": limits,
    }
    usage = dict.fromkeys(("input", "cache_read", "cache_write", "output"), 0)
    served, status, detail, box = set(), "infrastructure_error", None, None
    try:
        provider = PROVIDERS[cfg["provider"]](cfg, items, log)
        box = Sandbox(limits)
        summary["sandbox_image"] = box.image_id()
        log("start", summary=dict(summary))
        provider.add_user(message)
        # a few requests beyond the tool limit, so a model told "limit reached"
        # still gets to answer, but one that never stops asking does not loop
        # (+1 more for the one continuation after a cut-off reply)
        continued = summary["continued_after_cut_off"] = False
        for _ in range(limits["tool_calls_per_iteration"] + 6):
            turn = provider.call()
            served.add(turn["model"])
            for k in usage:
                usage[k] += turn["usage"][k]
            print(f"  reply: {turn['usage']['output']:,} output tokens, "
                  f"{len(turn['tool_calls'])} tool call(s)", flush=True)
            if turn["cut_off"] and not continued:
                # once per attempt: same attempt, same folder, the prompt says so
                continued = summary["continued_after_cut_off"] = True
                if turn["text"]:
                    page += [turn["text"], ""]
                log("continued", message=CONTINUE)
                page += [f"**Reply cut off at the {cfg['max_output_tokens']:,}-token limit. "
                         f"Sent automatically:** {CONTINUE}", ""]
                provider.add_continue()
                continue
            if turn["problem"] or not turn["tool_calls"]:
                status, detail = ("no_answer", turn["problem"]) if turn["problem"] else ("answered", None)
                if turn["cut_off"]:
                    detail = f"cut off again after the one continuation ({turn['problem']})"
                page += ["## Final answer\n", turn["text"] or "(empty)", ""]
                break
            if turn["text"]:
                page += [turn["text"], ""]
            results = []
            for call in turn["tool_calls"]:
                result, record, (command, output) = provider.execute(call, box)
                log("tool_call", **record)
                print(f"    tool call: {dict((k, v) for k, v in record.items() if k not in ('input', 'result'))}", flush=True)
                page += [f"### Tool call {box.calls}\n", fenced(command, "bash"),
                         shown("Output", output, "text")]
                results.append(result)
            provider.add_tool_results(results)
        else:
            status, detail = "no_answer", "kept calling the tool after the limit"
    except Exception as exc:                                    # noqa: BLE001
        detail = f"{type(exc).__name__}: {exc}"
    finally:
        if box:
            summary["tool_calls"], summary["tool_seconds"] = box.calls, round(box.seconds, 1)
            box.close()

    price = cfg["usd_per_mtok"]
    summary.update(
        finished=now(), status=status, detail=detail, served_model=sorted(served), tokens=usage,
        estimated_usd=round(sum(usage[k] * price[k] for k in usage) / 1e6, 2))
    log("end", status=status, detail=detail)
    log_file.close()
    if detail:
        page += [f"**Stopped: {status}: {detail}**", ""]
    at_a_glance = (f"**Status:** {status} · **Tool calls:** {summary.get('tool_calls', 0)} of "
                   f"{limits['tool_calls_per_iteration']} · **Tool time:** "
                   f"{summary.get('tool_seconds', 0) / 60:.0f} of {limits['tool_seconds_per_iteration'] // 60} min"
                   f" · **Output tokens:** {usage['output']:,}")
    if status == "answered":
        at_a_glance += " · [Jump to the final answer](#final-answer)"
    page[1:1] = [at_a_glance + "\n"]
    write(out / "conversation.md", "\n".join(page))
    summary["files_sha256"] = {p.name: file_sha(p) for p in sorted(out.iterdir())}
    write(out / "summary.json", json.dumps(summary, indent=2, ensure_ascii=False) + "\n")

    if status == "infrastructure_error":
        # Not the model's fault (network, billing, Docker), so this iteration may be
        # run again. The failed try is kept and published, never deleted.
        tag = os.environ.get("GITHUB_RUN_ID") or datetime.datetime.now().strftime("%Y%m%d%H%M%S%f")
        out = out.rename(base / f"iter_{iteration:02d}_infra_error_{tag}")
    if os.environ.get("GITHUB_OUTPUT"):                 # tells the workflow what to sign
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"folder={out.relative_to(ROOT).as_posix()}\n")
    print(f"{status}{': ' + detail if detail else ''}\nsaved to {out}\n"
          f"about ${summary['estimated_usd']}, {summary.get('tool_calls', 0)} tool calls")
    return status, out

## verifies config.json, seed & iteration count, prompt file, and running on GitHub before calling run()
if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in CONFIG["models"] or not sys.argv[2].isdigit() \
            or not sys.argv[3].isdigit() \
            or not 1 <= int(sys.argv[3]) <= CONFIG["iterations"] \
            or not (RESEARCH / "prompts" / f"seed{sys.argv[2]}.txt").exists():
        sys.exit(__doc__)
    if os.environ.get("GITHUB_ACTIONS") != "true":
        sys.exit("Real iterations only run on GitHub, so that they can be signed.")
    result, _ = run(sys.argv[1], sys.argv[2], int(sys.argv[3]), RESEARCH / "conversations")
    sys.exit(1 if result == "infrastructure_error" else 0)
