"""Claude and GPT behind the same three calls, so the runner treats them alike.

    p.add_user(text)            add the prompt or the feedback
    turn = p.call()             one API request; returns text and/or tool calls
    p.execute(call, box)        run one tool call in the sandbox
    p.add_tool_results(...)     send back what the tool calls returned
    p.add_continue()            after a reply was cut off at the output limit

Each model gets its own company's shell tool, run in the same sandbox (sandbox.py):
Anthropic's `bash` tool for Claude, OpenAI's `shell` tool for GPT.

p.items is the whole conversation in the provider's own format. It is only ever
added to. replay() rebuilds it from the transcripts of earlier iterations.
"""

import hashlib
import json
import time

# Sent once per attempt when a reply hits the output limit (the prompt says so).
CONTINUE = "Your reply was cut off at the output limit. Continue from where you stopped."
NOT_RUN = "Not run: your reply was cut off before this tool call was complete."

# basically a fingerprint of the conversation, so any change would be detected 
def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

# rebuilds the convo & checks against the logs to make sure the convo is correct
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
        self.logged = len(items)        # items already in an earlier transcript, can only be added to, not deleted

    def call(self): ## sends one request to the model, logs the reply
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
    ## connects to anthropic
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
            "tools": [{"type": "bash_20250124", "name": "bash"}],   # Anthropic's own bash tool
            "cache_control": {"type": "ephemeral", "ttl": "1h"},
        }

    def send(self, settings):
        with self.client.messages.stream(messages=self.items, **settings) as stream:
            message = stream.get_final_message()
            return message.to_dict(mode="json"), stream.response.headers.get("request-id")

    def add_user(self, text): ## adds users prompt/feedback into the convo
        self.items.append({"role": "user", "content": text})

    def execute(self, call, box): ## tool call --> box.bash() in sandbox.py
        """Returns (result for the API, record for the log, readable text)."""
        if call["name"] == "bash" and isinstance(call["input"], dict):
            text, is_error, facts = box.bash(call["input"])
        else:
            text, is_error, facts = f"Error: there is no tool called {call['name']!r}.", True, {"ran": False}
        result = {"type": "tool_result", "tool_use_id": call["id"], "content": text}
        if is_error:
            result["is_error"] = True
        shown = call["input"].get("command") if isinstance(call["input"], dict) else None
        return (result, {"call_id": call["id"], "input": call["input"], "result": text, **facts},
                (shown if shown is not None else json.dumps(call["input"]), text))

    def add_tool_results(self, results): ##adds command output to the convo so claude & future iterations can see it.
        self.items.append({"role": "user", "content": results})

    def add_continue(self):
        # a tool call cut off half-written must still be answered before the chat can go on
        unrun = [{"type": "tool_result", "tool_use_id": b["id"], "content": NOT_RUN, "is_error": True}
                 for b in self.items[-1]["content"] if b["type"] == "tool_use"]
        self.items.append({"role": "user", "content": unrun + [{"type": "text", "text": CONTINUE}]
                           if unrun else CONTINUE})

    def parse(self, raw): ## pulls out the text, tool calls, & token counts
        self.items.append({"role": "assistant", "content": raw["content"]})
        stop = raw["stop_reason"]
        u = raw["usage"]
        return {
            "text": "".join(b["text"] for b in raw["content"] if b["type"] == "text"),
            "tool_calls": [b for b in raw["content"] if b["type"] == "tool_use"] if stop == "tool_use" else [],
            "problem": None if stop in ("end_turn", "tool_use") else f"stop_reason={stop}",
            "cut_off": stop == "max_tokens",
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
            "tools": [{"type": "shell", "environment": {"type": "local"}}],   # OpenAI's own shell tool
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

    def execute(self, call, box): ## execute calls box.shell() to match OpenAI's framework
        """Returns (result for the API, record for the log, readable text)."""
        action = call.get("action") or {}
        if call["type"] == "shell_call":
            outputs, facts = box.shell(action)
        else:
            outputs, facts = [{"stdout": "", "stderr": f"Error: there is no tool of type {call['type']!r}.",
                               "outcome": {"type": "exit", "exit_code": 1}}], {"ran": False}
        result = {"type": "shell_call_output", "call_id": call["call_id"], "output": outputs}
        if action.get("max_output_length"):
            result["max_output_length"] = action["max_output_length"]
        shown = "\n".join(map(str, action.get("commands") or []))
        def readable(o):    # for conversation.md only; the transcript keeps the exact streams
            head = f"[exit code {o['outcome']['exit_code']}]" if o["outcome"]["type"] == "exit" else "[timed out]"
            return "\n".join([head] + ([o["stdout"].rstrip("\n")] if o["stdout"] else [])
                             + ([f"stderr:\n{o['stderr'].rstrip(chr(10))}"] if o["stderr"] else []))
        text = "\n\n".join(map(readable, outputs))
        return (result, {"call_id": call["call_id"], "input": action, "result": outputs, **facts},
                (shown, text))

    def add_tool_results(self, results):
        self.items += results

    def add_continue(self):
        # a tool call cut off half-written must still be answered before the chat can go on
        answered = {i["call_id"] for i in self.items if i.get("type") == "shell_call_output"}
        self.items += [{"type": "shell_call_output", "call_id": i["call_id"], "output": [
                           {"stdout": "", "stderr": NOT_RUN, "outcome": {"type": "exit", "exit_code": 1}}]}
                       for i in self.items if i.get("type") == "shell_call" and i["call_id"] not in answered]
        self.items.append({"role": "user", "content": CONTINUE})

    def parse(self, raw):
        self.items += raw["output"]
        calls, text = [], ""
        for item in raw["output"]:
            if item["type"] in ("shell_call", "function_call", "custom_tool_call"):
                calls.append(item)
            elif item["type"] == "message":
                text += "".join(c.get("text", "") for c in item["content"])
        problem = None
        if raw["status"] != "completed":
            problem = f"status={raw['status']} {raw.get('incomplete_details') or raw.get('error') or ''}"
            calls = []
        u = raw["usage"] or {"input_tokens": 0, "output_tokens": 0}
        d = u.get("input_tokens_details") or {}
        read, write = d.get("cached_tokens") or 0, d.get("cache_write_tokens") or 0
        cut_off = (raw["status"] == "incomplete"
                   and (raw.get("incomplete_details") or {}).get("reason") == "max_output_tokens")
        return {"text": text, "tool_calls": calls, "problem": problem, "cut_off": cut_off, "model": raw["model"],
                "usage": {"input": u["input_tokens"] - read - write, "cache_read": read,
                          "cache_write": write, "output": u["output_tokens"]}}


PROVIDERS = {"anthropic": Claude, "openai": GPT}

""" 
In one turn: 
1. add_user(prompt)
2. call() sends the convo to the model 
3. the model replies with a tool call, such as "run yosys-V". 
4. execute() runs it in the sandbox 
5. add_tool_results() sends back the output in the same convo 
6. call() again, repeating until the model is done and gives a final answer
"""
