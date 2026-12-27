"""Any server that speaks the OpenAI chat format: llama.cpp here, but Ollama, vLLM or a hosted one works the same way."""
import json, os, time, urllib.error, urllib.request

class Garbled(Exception): pass

class Model:
    def __init__(self, url, name="local", temperature=0.0, key=None):
        self.url, self.name, self.temperature = url.rstrip("/"), name, temperature; self.key = key or os.environ.get("ROOTCAUSE_KEY", ""); self.calls = self.seconds = 0

    def chat(self, messages, tools=None, seed=0, limit=500, schema=None):
        for again in range(3):          # a garbled tool call is the model's mistake: it gets two more goes, then its turn is lost
            try: return self._chat(messages, tools, seed + again, limit, schema)
            except Garbled: pass
        return {"content": ""}

    def _chat(self, messages, tools, seed, limit, schema):
        body = {"model": self.name, "messages": messages, "temperature": self.temperature, "seed": seed, "max_tokens": limit, "chat_template_kwargs": {"enable_thinking": False}}
        if tools: body["tools"] = tools
        if schema: body["response_format"] = {"type": "json_schema", "json_schema": {"name": "answer", "schema": schema}}
        ask = urllib.request.Request(self.url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json", **({"Authorization": "Bearer " + self.key} if self.key else {})})
        start = time.time()
        for wait in (2, 8, 20, None):
            try:
                with urllib.request.urlopen(ask, timeout=900) as r: answer = json.load(r)["choices"][0]["message"]
                break
            except urllib.error.HTTPError as e:
                detail = e.read().decode(errors="replace")[:300]
                if "parse tool call" in detail: raise Garbled from None
                if e.code < 500 and e.code != 429 or wait is None: raise RuntimeError(f"{e.code} {detail}") from None
            except (urllib.error.URLError, TimeoutError):
                if wait is None: raise
            time.sleep(wait)
        self.calls += 1; self.seconds += time.time() - start
        return answer
