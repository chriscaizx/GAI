"""Local Ark CLI adapter. Only scrubbed synthetic evidence is permitted."""
import json,os,subprocess
from gai.desk.model import KIMI_MODEL, endpoint
from contextvars import ContextVar
receipt=ContextVar("receipt",default=None)
def ask(prompt):
    receipt.set(None)
    ep=endpoint()
    if not ep:
        raise RuntimeError("Configure GAI_KIMI_EP on the local host or choose offline research.")
    if len(prompt)>11500:
        raise RuntimeError("Context budget exceeded")
    env={k:os.environ[k] for k in ['PATH','HOME','TMPDIR','LANG'] if k in os.environ}
    env.update(VE_CALLER_TYPE='ai_agent',VE_CALLER_NAME='codex',VE_SKILL_NAME='volcengine-ark')
    try:
        r=subprocess.run(['ve','arkcli','+chat','--model',ep,'--thinking','disabled','--max-output-tokens','350','--format','json','--no-progress',prompt],env=env,capture_output=True,timeout=60)
        if r.returncode: raise ValueError
        obj=json.loads(r.stdout)
        if obj['status']!='completed' or obj['model']!=KIMI_MODEL:raise ValueError
        receipt.set(f"{obj['model']} • {int(obj['usage']['total_tokens'])} tokens")
        return obj['content']
    except Exception:
        raise RuntimeError('Ark unavailable or output incomplete') from None
