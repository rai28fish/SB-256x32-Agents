"""Claude and GPT behind the same three calls, so the runner treats them alike.

    p.add_user(text)            add the prompt or the feedback
    turn = p.call()             one API request; returns text and/or tool calls
    p.add_tool_results(...)     what run_python returned

p.items is the whole conversation in the provider's own format. It is only ever
added to. replay() rebuilds it from the transcripts of earlier iterations.
"""

import hashlib
import json
import time

TOOL_NAME = "run_python"
TOOL_DESCRIPTION = ("Run a Python 3.12 script in an isolated Linux sandbox. Returns the exit "
                    "code and everything the script printed (stdout and stderr).")
TOOL_SCHEMA = {
    "type": "object",
    "properties": {"code": {"type": "string", "description": "The complete script to run."}},
    "required": ["code"],
    "additionalProperties": False,
}


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def replay(transcripts):
    """The conversation so far, rebuilt from the transcripts and checked against them."""
    items = []
    for path in transcripts:
        for line in path.read_text(encoding="utf-8").splitlines():
            e = json.loads(line)
            if e["event"] == "api_request":
                items += e["new_items"]
                if digest(items) != e["all_items_sha256"]:
                    raise ValueError(f"{path} does not match the conversation it recorded")
            elif e["event"] == "api_response":
                raw = e["response"]
                items += (raw["output"] if "output" in raw else
                          [{"role": "assistant", "content": raw["content"]}])
    return items


class StreamDropped(Exception):
    pass


class Provider:
    def __init__(self, cfg, items, log):
        self.cfg, self.items, self.log = cfg, items, log
        self.logged = len(items)        # items already in an earlier transcript

    def call(self):
        settings = self.settings()
        new, self.logged = self.items[self.logged:], len(self.items)
        self.log("api_request", settings=settings, new_items=new,
                 total_items=len(self.items), all_items_sha256=digest(self.items))
        for attempt in range(1, 5):
            t0 = time.monotonic()
            try:
                raw, request_id = self.send(settings)
                break
            except self.transient as exc:
                # the connection dropped or the server was busy: same request again
                self.log("api_error", attempt=attempt, error=f"{type(exc).__name__}: {exc}",
                         request_id=getattr(exc, "request_id", None))
                if attempt == 4 or getattr(exc, "status_code", 500) in (400, 401, 403, 404, 422):
                    raise
                time.sleep(15 * attempt)
        self.log("api_response", request_id=request_id, seconds=round(time.monotonic() - t0, 1),
                 response=raw)
        turn = self.parse(raw)
        self.logged = len(self.items)   # the reply is logged above, in full
        return turn


class Claude(Provider):
    def __init__(self, *args):
        super().__init__(*args)
        import anthropic
        self.client = anthropic.Anthropic(max_retries=0, timeout=3600)
        self.transient = (anthropic.APIError,)

    def settings(self):
        # No fallback model: if Claude declines, that is recorded, not hidden.
        return {
            "model": self.cfg["model"],
            "max_tokens": self.cfg["max_output_tokens"],
            "thinking": {"type": "adaptive", "display": "summarized"},
            "output_config": {"effort": self.cfg["effort"]},
            "tools": [{"name": TOOL_NAME, "description": TOOL_DESCRIPTION,
                       "input_schema": TOOL_SCHEMA, "strict": True}],
            "cache_control": {"type": "ephemeral", "ttl": "1h"},
        }

    def send(self, settings):
        with self.client.messages.stream(messages=self.items, **settings) as stream:
            message = stream.get_final_message()
            return message.to_dict(mode="json"), stream.response.headers.get("request-id")

    def add_user(self, text):
        self.items.append({"role": "user", "content": text})

    def add_tool_results(self, results):
        self.items.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": i, "content": text} for i, text in results]})

    def parse(self, raw):
        self.items.append({"role": "assistant", "content": raw["content"]})
        stop = raw["stop_reason"]
        u = raw["usage"]
        return {
            "text": "".join(b["text"] for b in raw["content"] if b["type"] == "text"),
            "tool_calls": [(b["id"], b["input"].get("code")) for b in raw["content"]
                           if b["type"] == "tool_use"] if stop == "tool_use" else [],
            "problem": None if stop in ("end_turn", "tool_use") else f"stop_reason={stop}",
            "model": raw["model"],
            "usage": {"input": u["input_tokens"],
                      "cache_read": u.get("cache_read_input_tokens") or 0,
                      "cache_write": u.get("cache_creation_input_tokens") or 0,
                      "output": u["output_tokens"]},
        }


class GPT(Provider):
    def __init__(self, *args):
        super().__init__(*args)
        import openai
        self.client = openai.OpenAI(max_retries=0, timeout=3600)
        self.transient = (openai.APIError, StreamDropped)

    def settings(self):
        # store=True: OpenAI keeps its own copy of every response for 30+ days.
        return {
            "model": self.cfg["model"],
            "max_output_tokens": self.cfg["max_output_tokens"],
            "reasoning": {"effort": self.cfg["effort"], "summary": "auto"},
            "tools": [{"type": "function", "name": TOOL_NAME, "description": TOOL_DESCRIPTION,
                       "parameters": TOOL_SCHEMA, "strict": True}],
            "store": True,
            "include": ["reasoning.encrypted_content"],
        }

    def send(self, settings):
        final = None
        with self.client.responses.create(input=self.items, stream=True, **settings) as stream:
            request_id = stream.response.headers.get("x-request-id")
            for event in stream:
                if event.type in ("response.completed", "response.incomplete", "response.failed"):
                    final = event.response
        if final is None:
            raise StreamDropped("the stream ended before the response finished")
        return final.to_dict(mode="json"), request_id

    def add_user(self, text):
        self.items.append({"role": "user", "content": text})

    def add_tool_results(self, results):
        self.items += [{"type": "function_call_output", "call_id": i, "output": text}
                       for i, text in results]

    def parse(self, raw):
        self.items += raw["output"]
        calls, text = [], ""
        for item in raw["output"]:
            if item["type"] == "function_call":
                try:
                    code = json.loads(item["arguments"]).get("code")
                except (json.JSONDecodeError, AttributeError):
                    code = None
                calls.append((item["call_id"], code))
            elif item["type"] == "message":
                text += "".join(c.get("text", "") for c in item["content"])
        problem = None
        if raw["status"] != "completed":
            problem = f"status={raw['status']} {raw.get('incomplete_details') or raw.get('error') or ''}"
            calls = []
        u = raw["usage"] or {"input_tokens": 0, "output_tokens": 0}
        d = u.get("input_tokens_details") or {}
        read, write = d.get("cached_tokens") or 0, d.get("cache_write_tokens") or 0
        return {"text": text, "tool_calls": calls, "problem": problem, "model": raw["model"],
                "usage": {"input": u["input_tokens"] - read - write, "cache_read": read,
                          "cache_write": write, "output": u["output_tokens"]}}


PROVIDERS = {"anthropic": Claude, "openai": GPT}
