"""Session-only OpenAI Chat Completions adapter for the local research desk."""
from dataclasses import dataclass, field
import hashlib
import http.client
import ipaddress
import json
from pathlib import Path
import re
import socket
import ssl
from urllib.parse import urlsplit

from .model import Ark, ArkUnavailable

ROLES = ("cio", "macro", "assets", "strategist", "risk")
STAGE_ROLES = {"plan": "cio", "report": "cio"}
MAX_RESPONSE = 2_000_000


@dataclass(frozen=True)
class Endpoint:
    provider: str
    base_url: str
    model: str
    api_key: str = field(repr=False)


def address(base_url):
    try:
        url = urlsplit(base_url)
        host = url.hostname
        if (url.scheme != "https" or not host or url.username or url.password
                or url.query or url.fragment or url.port not in (None, 443)
                or not re.fullmatch(r"[a-zA-Z0-9.-]+", host) or "." not in host
                or not re.fullmatch(r"(?:/[A-Za-z0-9_.~-]+)*/?", url.path)
                or any(part in (".", "..") for part in url.path.split("/"))
                or len(base_url) > 300):
            raise ValueError
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Use a public HTTPS API base URL without credentials, query or fragment.") from None
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
    if literal is not None and not literal.is_global:
        raise ValueError("Private or loopback API addresses are not supported.")
    return host, url.path.rstrip("/") + "/chat/completions"


def endpoint_config(raw, default=None):
    if not isinstance(raw, dict):
        raise ValueError("Invalid model settings.")
    base = raw.get("baseUrl") or (default.base_url if default else "")
    provider = raw.get("provider") or (default.provider if default else "openai")
    model = raw.get("model") or (default.model if default else "")
    key = raw.get("apiKey") or (default.api_key if default and base == default.base_url else "")
    if provider not in ("openai", "compatible"):
        raise ValueError("Choose OpenAI or OpenAI-compatible.")
    if not isinstance(base, str):
        raise ValueError("Invalid API base URL.")
    base = base.strip().rstrip("/")
    address(base)
    if provider == "openai" and base != "https://api.openai.com/v1":
        raise ValueError("OpenAI uses https://api.openai.com/v1. Choose compatible for another service.")
    if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9_./:-]{1,128}", model):
        raise ValueError("Enter a valid model identifier.")
    if not isinstance(key, str) or not re.fullmatch(r"[!-~]{8,512}", key):
        raise ValueError("Enter an API key for this endpoint.")
    if key in base or key in model:
        raise ValueError("Keep the API key in the password field only.")
    return Endpoint(provider, base, model, key)


def parse_settings(raw):
    if not isinstance(raw, dict):
        raise ValueError("Invalid model settings.")
    default = endpoint_config(raw.get("default"))
    roles = raw.get("roles", {})
    if not isinstance(roles, dict) or any(k not in ROLES for k in roles):
        raise ValueError("Invalid Agent assignment.")
    return BYOK(default, {k: endpoint_config(v, default) for k, v in roles.items()})


def post_json(config, body, timeout):
    host, path = address(config.base_url)
    conn = None
    try:
        records = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        ips = {record[4][0] for record in records}
        if not ips or any(not ipaddress.ip_address(ip).is_global for ip in ips):
            raise ArkUnavailable("API address must resolve only to public IP addresses.", retry=False)
        # Pin the verified address and keep the original host for TLS SNI and certificate checks.
        ip = sorted(ips, key=lambda item: (":" in item, item))[0]
        conn = http.client.HTTPSConnection(host, 443, timeout=timeout, context=ssl.create_default_context())
        conn._create_connection = lambda _address, *args, **kwargs: socket.create_connection((ip, 443), timeout)
        conn.request("POST", path, body=json.dumps(body).encode(), headers={
            "Authorization": "Bearer " + config.api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        })
        response = conn.getresponse()
        raw = response.read(MAX_RESPONSE + 1)
        if len(raw) > MAX_RESPONSE:
            raise ArkUnavailable("API response exceeds size limit", code="TRUNCATED_RESPONSE", retry=False)
        # Do not follow redirects or forward credentials to another host.
        if config.api_key.encode() in raw:
            raise ArkUnavailable("API returned sensitive material", code="SCHEMA_ERROR", retry=False)
        return response.status, raw
    except TimeoutError:
        raise ArkUnavailable("API request timed out", code="TIMEOUT") from None
    except (OSError, http.client.HTTPException, ValueError):
        raise ArkUnavailable("API transport or TLS failure", code="TRANSPORT_ERROR") from None
    finally:
        if conn:
            conn.close()


def contains_key(value, key):
    if isinstance(value, str):
        return key in value
    if isinstance(value, list):
        return any(contains_key(item, key) for item in value)
    if isinstance(value, dict):
        return any(contains_key(name, key) or contains_key(item, key) for name, item in value.items())
    return False


class ChatEndpoint(Ark):
    provider = "Custom API"

    def __init__(self, config):
        super().__init__()
        self.config = config

    def routes(self):
        return [(self.config.model, "custom")]

    def _ask(self, expected_model, ep, system, payload, limit, tool, timeout, schema):
        if tool:
            raise ArkUnavailable("Custom API supports the autonomous 3.0 workflow", retry=False)
        config = self.config
        request = {
            "model": config.model,
            "messages": [{"role": "system", "content": system + " Return one JSON object only."},
                         {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
            "max_completion_tokens" if config.provider == "openai" else "max_tokens": limit,
        }
        if schema and config.provider == "openai":
            request["response_format"] = {"type": "json_schema", "json_schema": {
                "name": "research_result", "strict": True, "schema": json.loads(Path(schema).read_text())
            }}
        status, raw = post_json(config, request, timeout)
        if status != 200:
            if status in (401, 403):
                raise ArkUnavailable("API key or permission rejected", permanent=True)
            if status == 429:
                quota = b"insufficient_quota" in raw
                raise ArkUnavailable("API quota exhausted" if quota else "API rate limit",
                                     code="QUOTA_EXCEEDED" if quota else "RATE_LIMIT", permanent=quota)
            if status == 400 and "response_format" in request:
                raise ArkUnavailable("API rejected strict output format", code="FORMAT_UNSUPPORTED")
            raise ArkUnavailable(f"API returned HTTP {status}", code="TRANSPORT_ERROR", retry=status >= 500)
        try:
            envelope = json.loads(raw)
            choice = envelope["choices"][0]
            if choice["finish_reason"] == "length":
                raise ArkUnavailable("API output truncated", code="TRUNCATED_RESPONSE")
            if choice["finish_reason"] != "stop" or choice["message"].get("refusal"):
                raise ArkUnavailable("API did not provide a complete research response", code="SCHEMA_ERROR", retry=False)
            content = choice["message"]["content"].strip()
            content = re.sub(r"^\s*```[a-zA-Z]*\n?|\n?```\s*$", "", content)
            result = json.loads(content)
            if not isinstance(result, dict):
                raise ValueError
            usage = envelope.get("usage") or {}
            tokens = usage.get("total_tokens")
        except (ValueError, KeyError, IndexError, AttributeError, TypeError):
            raise ArkUnavailable("Invalid model JSON response", code="INVALID_JSON") from None
        # Check decoded data as well, since JSON escaping may hide a literal key in the response bytes.
        if contains_key(result, config.api_key):
            raise ArkUnavailable("API returned sensitive material", code="SCHEMA_ERROR", retry=False)
        reported = envelope.get("model")
        reported = reported if isinstance(reported, str) and re.fullmatch(r"[A-Za-z0-9_./:-]{1,128}", reported) and config.api_key not in reported else expected_model
        return result, dict(model=reported, configuredModel=expected_model, provider=self.provider,
                            tokens=tokens if type(tokens) is int else None,
                            responseStatus="completed",
                            sha256=hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest())


class BYOK(Ark):
    provider = "Custom API"

    def __init__(self, default, assignments):
        super().__init__()
        self.default = ChatEndpoint(default)
        self.assignments = {k: ChatEndpoint(v) for k, v in assignments.items()}

    def routes(self):
        return self.default.routes()

    def for_stage(self, stage):
        return self.assignments.get(STAGE_ROLES.get(stage, stage), self.default)

    def reset_exhausted_routes(self):
        for adapter in (self.default, *self.assignments.values()):
            adapter.reset_exhausted_routes()

    def test(self, role):
        adapter = self.default if role == "default" else self.for_stage(role)
        def verify(result):
            if result != {"ok": True}:
                raise ValueError("Connection test returned an invalid result.")
            return result
        _, receipt = adapter.ask("Respond with a JSON object containing ok set to true.", {},
                                 256, stage="plan", max_attempts=1, validator=verify)
        return {"connected": True, "model": receipt["model"]}


class DisabledModel(Ark):
    provider = "No model configured"

    @staticmethod
    def routes():
        return []
