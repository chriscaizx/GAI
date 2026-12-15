import json, os, re, hashlib, subprocess

class Ark:
    def ask(self, system, payload, limit, tool=None):
        env = {k: os.environ[k] for k in ("PATH","HOME","TMPDIR","LANG") if k in os.environ}
        env.update(VE_CALLER_TYPE="ai_agent", VE_CALLER_NAME="codex", VE_SKILL_NAME="volcengine-ark")
        cmd = ["arkcli","+chat","--model",env.get("GAI_DEEPSEEK_EP","") or os.environ.get("GAI_DEEPSEEK_EP",""),
               "--instructions",system,"--thinking","disabled","--max-output-tokens",str(limit),
               "--format","json","--no-progress","--",json.dumps(payload,ensure_ascii=False)]
        if not re.fullmatch(r"ep-[a-z0-9-]+", cmd[3] or ""):
            raise RuntimeError("invalid endpoint")
        try:
            if tool:
                cmd[cmd.index("--"):cmd.index("--")] = ["--tools-file",str(tool),"--tool-choice","required"]
            p = subprocess.run(["ve"]+cmd, capture_output=True, text=True, timeout=120, env=env, shell=False)
        except Exception as e:
            raise RuntimeError("ark invocation failed") from None
        if p.returncode != 0:
            raise RuntimeError("ark cli error")
        try:
            out = json.loads(p.stdout)
        except Exception:
            raise RuntimeError("invalid ark output") from None
        model = out.get("model","")
        if not model.startswith("deepseek-") or out.get("status") != "completed":
            raise RuntimeError("bad ark response")
        usage = out.get("usage") or {}
        tokens = usage.get("total_tokens")
        if tokens is None:
            raise RuntimeError("missing tokens")
        if tool:
            calls=out.get('function_calls',[])
            if not calls or any(c['name']!='lookup' for c in calls):raise RuntimeError('Missing lookup')
            content={'codes':list(dict.fromkeys(k for call in calls for k in json.loads(call['arguments'])['codes']))}
        else:content = out.get("content")
        if isinstance(content, str):
            s = content.strip()
            if s.startswith("```"):
                s = re.sub(r"^```[a-zA-Z]*\n?","",s)
                s = re.sub(r"\n?```$","",s).strip()
            try:
                parsed = json.loads(s)
            except Exception:
                raise RuntimeError("content not json") from None
        elif isinstance(content, dict):
            parsed = content
        else:
            raise RuntimeError("bad content")
        if not isinstance(parsed, dict):
            raise RuntimeError("content not object")
        receipt = {"model": model, "tokens": tokens,
                   "sha256": hashlib.sha256(json.dumps(parsed,sort_keys=True).encode()).hexdigest()}
        return parsed, receipt
