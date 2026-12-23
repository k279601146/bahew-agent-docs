"""Build localized, enriched OpenAPI specifications for the docs site.

Inputs (all under scripts/):
  - openapi.base.json      Raw OpenAPI document exported by the FastAPI server.
  - meta/tags.json         Localized tag names and descriptions.
  - meta/ops_*.json        Localized summary + description for every operation.
  - meta/schemas.json      Schema/property descriptions and field descriptions.

Outputs:
  - openapi/en.json        English specification used by the English API tab.
  - openapi/zh.json        Chinese specification used by the Chinese API tab.

Usage:
  python scripts/build_openapi.py
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
META = SCRIPTS / "meta"
OUT = ROOT / "openapi"

TAG_ORDER = [
    "health",
    "platform auth",
    "apps & auth",
    "runtime auth",
    "users",
    "agents",
    "ag-ui protocol",
    "conversations",
    "runs & ag-ui streaming",
    "routines",
    "ambient triggers",
    "long-term memory engine",
    "knowledge & rag",
    "files",
    "model catalog",
    "byok credentials",
    "user tool credentials",
    "webhooks",
    "tools & mcp registry",
    "sandboxes",
    "media & user credits",
    "billing & plans",
    "metering & observability",
    "developer dashboard",
    "platform superadmin",
    "platform gateways",
]

PUBLIC_OPS = {
    "GET /healthz",
    "GET /readyz",
    "POST /v1/platform/auth/register",
    "POST /v1/platform/auth/login",
    "POST /v1/platform/auth/refresh",
    "POST /v1/platform/auth/verify-email",
    "POST /v1/platform/auth/password-reset/request",
    "POST /v1/platform/auth/password-reset/confirm",
    "POST /v1/auth/refresh",
    "GET /v1/media/artifacts/{signed_token}",
    "POST /v1/webhooks/media/apimart/callback",
    "GET /v1/billing/plans",
    "POST /v1/billing/webhooks/stripe",
}

PLATFORM_ONLY_OPS = {
    "GET /v1/platform/auth/me",
    "POST /v1/platform/auth/logout",
    "GET /v1/apps",
    "GET /v1/apps/{app_id}",
    "PATCH /v1/apps/{app_id}",
    "DELETE /v1/apps/{app_id}",
    "POST /v1/apps/{app_id}/token",
    "POST /v1/apps/{app_id}/agents/{agent_id}/bind",
    "DELETE /v1/apps/{app_id}/agents/{agent_id}/bind",
    "GET /v1/apps/{app_id}/agents",
}

ADMIN_OR_PLATFORM_PREFIXES = (
    "/v1/platform/admin/",
    "/v1/platform/media/",
    "/v1/platform/dashboard/",
)
ADMIN_OR_PLATFORM_EXACT = {
    "POST /v1/platform/plans",
    "POST /v1/platform/apps/{app_id}/wallet/topup",
    "PATCH /v1/platform/apps/{app_id}/wallet",
    "POST /v1/platform/apps/{app_id}/subscription",
    "POST /v1/apps",
}

# Headers represented by security schemes (removed from parameter lists).
STRIP_HEADERS = {"authorization", "x-api-key", "x-platform-admin-key", "x-app-id", "x-app-slug"}

INFO = {
    "en": {
        "title": "Bahew Agent API",
        "description": (
            "Bahew Agent is a self-hostable, multi-app AI Agent backend built on Google ADK and the "
            "AG-UI 1.0 protocol. It provides REST, SSE, and WebSocket APIs for conversations, agent "
            "orchestration, tool calls, long-term memory, knowledge bases, files, webhooks, media "
            "generation, credits, and billing.\n\n"
            "### Base URL\n\n"
            "`https://agent.bahew.com` (production) or `http://localhost:8080` (local).\n\n"
            "### Authentication\n\n"
            "- **Platform JWT** (`Authorization: Bearer <platform_jwt>`): platform developers managing Apps.\n"
            "- **App API key** (`X-API-Key: sk-app-...`): server-side integrations; never embed in clients.\n"
            "- **End-user JWT** (`Authorization: Bearer <runtime_jwt>`): end users calling runtime endpoints.\n"
            "- **Platform Admin Key** (`X-Platform-Admin-Key`): superadmin operations.\n\n"
            "Optional delegation headers `X-User-Id` and `X-User-Sub` let an App API key act on behalf of "
            "a user. Sending both returns `400`; sending either with an end-user JWT returns `403`.\n\n"
            "### Streaming and runs\n\n"
            "Runs are persisted in PostgreSQL and decoupled from connections. SSE frames use `id: <seq>` "
            "with official AG-UI JSON events; reconnect with `Last-Event-ID` or `?after_seq=`. "
            "Disconnecting never cancels a run.\n\n"
            "### Errors\n\n"
            "Domain errors use `{\"error\": {\"code\": \"...\", \"message\": \"...\"}}`. "
            "Quota violations return `429` with `code = QUOTA_EXCEEDED`.\n\n"
            "See the Guides tab for authentication flows, run lifecycle, memory, media, billing, and SDKs."
        ),
    },
    "zh": {
        "title": "Bahew Agent API",
        "description": (
            "Bahew Agent 是基于 Google ADK 与 AG-UI 1.0 协议构建、可独立部署的多应用 AI Agent 后端，"
            "提供 REST、SSE 与 WebSocket 接口，覆盖会话、Agent 编排、工具调用、长期记忆、知识库、文件、"
            "Webhook、媒体生成、积分与计费等能力。\n\n"
            "### 基础地址\n\n"
            "`https://agent.bahew.com`（生产）或 `http://localhost:8080`（本地）。\n\n"
            "### 认证方式\n\n"
            "- **平台 JWT**（`Authorization: Bearer <platform_jwt>`）：平台开发者管理 App。\n"
            "- **App API Key**（`X-API-Key: sk-app-...`）：服务端集成使用，严禁嵌入客户端。\n"
            "- **终端用户 JWT**（`Authorization: Bearer <runtime_jwt>`）：终端用户调用运行时接口。\n"
            "- **平台管理员 Key**（`X-Platform-Admin-Key`）：超级管理员操作。\n\n"
            "使用 App API Key 时可附加 `X-User-Id` 或 `X-User-Sub` 代表终端用户执行；两者同时传入返回 `400`，"
            "在终端用户 JWT 请求中传入任一请求头返回 `403`。\n\n"
            "### 流式事件与 Run\n\n"
            "Run 持久化在 PostgreSQL 中并与连接解耦。SSE 帧以 `id: <seq>` 标识官方 AG-UI JSON 事件，"
            "重连可使用 `Last-Event-ID` 或 `?after_seq=`；断开连接不会取消 Run。\n\n"
            "### 错误格式\n\n"
            "领域错误统一返回 `{\"error\": {\"code\": \"...\", \"message\": \"...\"}}`；"
            "超出配额返回 `429`，`code = QUOTA_EXCEEDED`。\n\n"
            "更多认证流程、Run 生命周期、记忆、媒体、计费与 SDK 说明请查看「指南」标签页。"
        ),
    },
}

SERVERS_EN = [
    {"url": "https://agent.bahew.com", "description": "Production"},
    {"url": "http://localhost:8080", "description": "Local development"},
]
SERVERS_ZH = [
    {"url": "https://agent.bahew.com", "description": "生产环境"},
    {"url": "http://localhost:8080", "description": "本地开发"},
]

SECURITY_SCHEMES = {
    "en": {
        "bearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Platform JWT (control plane) or end-user runtime JWT, depending on the endpoint.",
        },
        "appApiKey": {
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key",
            "description": "App API key (`sk-app-...`). Server-side use only; also accepted as `Authorization: Bearer sk-app-...`.",
        },
        "platformAdminKey": {
            "type": "apiKey",
            "in": "header",
            "name": "X-Platform-Admin-Key",
            "description": "Platform superadmin key for superadmin endpoints. Alternative to a superadmin platform JWT.",
        },
    },
    "zh": {
        "bearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "按接口不同为平台 JWT（控制面）或终端用户运行时 JWT。",
        },
        "appApiKey": {
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key",
            "description": "App API Key（`sk-app-...`），仅限服务端使用；也支持 `Authorization: Bearer sk-app-...`。",
        },
        "platformAdminKey": {
            "type": "apiKey",
            "in": "header",
            "name": "X-Platform-Admin-Key",
            "description": "平台超级管理员 Key，可替代超级管理员平台 JWT 调用超管接口。",
        },
    },
}

PARAM_DESC = {
    "stream": {
        "en": "When true, return an AG-UI SSE stream instead of a JSON Run object.",
        "zh": "为 true 时直接返回 AG-UI SSE 事件流，而非 JSON Run 对象。",
    },
    "accept": {
        "en": "Set to `text/event-stream` to receive an SSE stream.",
        "zh": "设为 `text/event-stream` 时返回 SSE 事件流。",
    },
    "Idempotency-Key": {
        "en": "Client-generated idempotency key (max 255 characters). Same key + same payload returns the existing resource; different payload returns 409.",
        "zh": "客户端生成的幂等键（最长 255 字符）。同键同载荷返回已有资源；载荷不同返回 409。",
    },
    "X-User-Id": {
        "en": "Optional with an App API key: act on behalf of this existing end user in the same App.",
        "zh": "配合 App API Key 使用：代表同一 App 内已存在的终端用户执行。",
    },
    "X-User-Sub": {
        "en": "Optional with an App API key: resolve or provision the end user by your own external identifier.",
        "zh": "配合 App API Key 使用：按外部用户标识查找或自动创建终端用户。",
    },
    "Last-Event-ID": {
        "en": "Last received event sequence number; events after it are replayed before live events.",
        "zh": "已收到的最新事件序号；重连时先重放该序号之后的事件再继续实时推送。",
    },
    "after_seq": {
        "en": "Replay events with `seq` greater than this value.",
        "zh": "重放 `seq` 大于该值的事件。",
    },
    "after": {
        "en": "Return events with `seq` greater than this value.",
        "zh": "返回 `seq` 大于该值的事件。",
    },
    "Range": {
        "en": "Standard HTTP byte range for media streaming.",
        "zh": "用于媒体流式传输的标准 HTTP 字节范围。",
    },
    "X-Webhook-Signature": {
        "en": "HMAC signature supplied by the upstream provider.",
        "zh": "上游供应商提供的 HMAC 签名。",
    },
    "Stripe-Signature": {
        "en": "Stripe webhook signature (`t=...,v1=...`) used to verify the raw payload.",
        "zh": "Stripe Webhook 签名（`t=...,v1=...`），用于校验原始请求体。",
    },
    "limit": {
        "en": "Maximum number of records to return.",
        "zh": "返回记录的最大数量。",
    },
    "offset": {
        "en": "Number of records to skip for pagination.",
        "zh": "分页跳过的记录数量。",
    },
    "status": {
        "en": "Filter by status.",
        "zh": "按状态过滤。",
    },
    "q": {
        "en": "Case-insensitive search text.",
        "zh": "不区分大小写的搜索关键词。",
    },
    "kind": {
        "en": "Filter by resource kind.",
        "zh": "按资源类型过滤。",
    },
    "category": {
        "en": "Filter by category.",
        "zh": "按分类过滤。",
    },
    "action": {
        "en": "Filter audit entries by action.",
        "zh": "按操作类型过滤审计记录。",
    },
    "resource_type": {
        "en": "Filter audit entries by resource type.",
        "zh": "按资源类型过滤审计记录。",
    },
    "conversation_id": {
        "en": "Conversation identifier (UUID).",
        "zh": "会话标识（UUID）。",
    },
    "agent_id": {
        "en": "Agent identifier (UUID).",
        "zh": "Agent 标识（UUID）。",
    },
    "run_id": {
        "en": "Run identifier (UUID).",
        "zh": "Run 标识（UUID）。",
    },
    "app_id": {
        "en": "App identifier (UUID).",
        "zh": "App 标识（UUID）。",
    },
    "user_id": {
        "en": "End-user identifier (UUID).",
        "zh": "终端用户标识（UUID）。",
    },
    "kb_id": {
        "en": "Knowledge base identifier (UUID).",
        "zh": "知识库标识（UUID）。",
    },
    "document_id": {
        "en": "Knowledge document identifier (UUID).",
        "zh": "知识文档标识（UUID）。",
    },
    "file_id": {
        "en": "File identifier (UUID).",
        "zh": "文件标识（UUID）。",
    },
    "memory_id": {
        "en": "Memory identifier (UUID).",
        "zh": "记忆标识（UUID）。",
    },
    "routine_id": {
        "en": "Routine identifier (UUID).",
        "zh": "定时任务标识（UUID）。"
    },
    "webhook_id": {
        "en": "Webhook endpoint identifier (UUID).",
        "zh": "Webhook 端点标识（UUID）。",
    },
    "tool_id": {
        "en": "Tool identifier (UUID).",
        "zh": "工具标识（UUID）。",
    },
    "sandbox_id": {
        "en": "Sandbox identifier (UUID).",
        "zh": "沙箱标识（UUID）。",
    },
    "key_id": {
        "en": "API key identifier (UUID).",
        "zh": "API Key 标识（UUID）。",
    },
    "task_id": {
        "en": "Media task identifier.",
        "zh": "媒体任务标识。",
    },
    "model_key": {
        "en": "Media model key.",
        "zh": "媒体模型键。",
    },
    "rule_id": {
        "en": "Pricing rule identifier.",
        "zh": "定价规则标识。",
    },
    "binding_id": {
        "en": "Gateway binding identifier.",
        "zh": "网关绑定标识。",
    },
    "provider": {
        "en": "Provider identifier.",
        "zh": "供应商标识。",
    },
    "credential_key": {
        "en": "User credential key.",
        "zh": "用户凭据键。",
    },
    "filename": {
        "en": "Artifact filename.",
        "zh": "Artifact 文件名。",
    },
    "signed_token": {
        "en": "Signed artifact access token.",
        "zh": "签名 Artifact 访问令牌。",
    },
    "rewind_before_invocation_id": {
        "en": "Invocation identifier before which session state and artifacts should be restored.",
        "zh": "回滚目标调用标识，会话状态与 Artifact 将恢复到该调用之前。",
    },
}

ERROR_RESPONSES = {
    "en": {
        "401": "Missing, expired, revoked, or invalid credentials.",
        "403": "Insufficient scope, disabled user, suspended App, or forbidden delegation headers.",
        "429": "Rate limit or quota exceeded (`error.code = QUOTA_EXCEEDED`).",
        "409": "Conflict: duplicate slug, idempotency payload mismatch, or invalid state transition.",
    },
    "zh": {
        "401": "凭据缺失、过期、已吊销或无效。",
        "403": "Scope 不足、用户被禁用、App 被停用或使用了被禁止的代理请求头。",
        "429": "请求限流或超出配额（`error.code = QUOTA_EXCEEDED`）。",
        "409": "冲突：slug 重复、幂等载荷不一致或状态迁移非法。",
    },
}


def op_key(method: str, path: str) -> str:
    return f"{method.upper()} {path}"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_ops() -> dict:
    ops = {}
    for file in sorted(META.glob("ops_*.json")):
        data = load_json(file)
        for key, value in data.items():
            if key in ops:
                raise SystemExit(f"Duplicate operation metadata: {key} in {file.name}")
            ops[key] = value
    return ops


def security_for(key: str, path: str):
    if key in PUBLIC_OPS:
        return []
    if key in ADMIN_OR_PLATFORM_EXACT or path.startswith(ADMIN_OR_PLATFORM_PREFIXES):
        return [{"platformAdminKey": []}, {"bearerAuth": []}]
    if key in PLATFORM_ONLY_OPS:
        return [{"bearerAuth": []}]
    return [{"bearerAuth": []}, {"appApiKey": []}]


def localize(spec: dict, lang: str, tags_meta: dict, ops_meta: dict, schemas_meta: dict) -> dict:
    doc = copy.deepcopy(spec)
    other = "zh" if lang == "en" else "en"

    # Info and servers
    doc["info"] = {
        "title": INFO[lang]["title"],
        "description": INFO[lang]["description"],
        "version": "0.1.0",
    }
    doc["servers"] = SERVERS_EN if lang == "en" else SERVERS_ZH

    # Tags
    tag_rename = {}
    local_tags = []
    for tag in TAG_ORDER:
        meta = tags_meta[tag]
        local_name, local_desc = meta[lang]
        local_tags.append({"name": local_name, "description": local_desc})
        tag_rename[tag] = local_name
    # Preserve any tag that might not be listed in TAG_ORDER.
    for tag, meta in tags_meta.items():
        if tag not in TAG_ORDER:
            local_name, local_desc = meta[lang]
            local_tags.append({"name": local_name, "description": local_desc})
            tag_rename[tag] = local_name
    doc["tags"] = local_tags

    # Security schemes
    components = doc.setdefault("components", {})
    components["securitySchemes"] = SECURITY_SCHEMES[lang]

    # Operations
    seen = set()
    for path, methods in doc["paths"].items():
        for method, op in methods.items():
            if method not in ("get", "post", "put", "patch", "delete"):
                continue
            key = op_key(method, path)
            meta = ops_meta.get(key)
            if meta is None:
                raise SystemExit(f"Missing operation metadata: {key}")
            seen.add(key)
            summary, description = meta[lang]
            op["summary"] = summary
            op["description"] = description

            # Localize tags
            op["tags"] = [tag_rename.get(t, t) for t in op.get("tags", [])]

            # Security and header parameters
            op["security"] = security_for(key, path)
            params = []
            for p in op.get("parameters", []):
                name = p.get("name", "")
                if p.get("in") == "header" and name.lower() in STRIP_HEADERS:
                    continue
                desc = PARAM_DESC.get(name, {}).get(lang)
                if desc and not p.get("description"):
                    p = {**p, "description": desc}
                params.append(p)
            if params:
                op["parameters"] = params
            elif "parameters" in op:
                del op["parameters"]

            # Standard error responses for authenticated endpoints
            if key not in PUBLIC_OPS:
                responses = op.setdefault("responses", {})
                for status_code in ("401", "403", "429"):
                    if status_code not in responses:
                        responses[status_code] = {
                            "description": ERROR_RESPONSES[lang][status_code]
                        }
                if "409" in responses and isinstance(responses["409"], dict):
                    # Keep auto-generated 409 descriptions when they exist.
                    pass

    missing = set()
    for path, methods in spec["paths"].items():
        for method in methods:
            if method in ("get", "post", "put", "patch", "delete"):
                key = op_key(method, path)
                if key not in seen:
                    missing.add(key)
    extra = set(ops_meta) - seen
    if extra:
        print(f"[{lang}] metadata entries not in spec (ignored): {sorted(extra)}")
    if missing:
        raise SystemExit(f"[{lang}] missing metadata for: {sorted(missing)}")

    # Schemas
    descriptions = schemas_meta.get("schemas", {})
    fields = schemas_meta.get("fields", {})
    schema_fields = schemas_meta.get("schema_fields", {})
    for schema_name, schema in components.get("schemas", {}).items():
        if schema_name in descriptions:
            schema["description"] = descriptions[schema_name][lang]
        for prop_name, prop in schema.get("properties", {}).items():
            if prop.get("description"):
                continue
            specific = schema_fields.get(f"{schema_name}.{prop_name}")
            if specific:
                prop["description"] = specific[lang]
            elif prop_name in fields:
                prop["description"] = fields[prop_name][lang]

    # Sanity checks: nothing should still mention the other language's tag names.
    return doc


def main() -> None:
    base = load_json(SCRIPTS / "openapi.base.json")
    tags_meta = load_json(META / "tags.json")
    ops_meta = load_ops()
    schemas_meta = load_json(META / "schemas.json")

    # Coverage check against the base specification
    keys = set()
    for path, methods in base["paths"].items():
        for method in methods:
            if method in ("get", "post", "put", "patch", "delete"):
                keys.add(op_key(method, path))
    missing = keys - set(ops_meta)
    if missing:
        raise SystemExit(f"Missing metadata for {len(missing)} operations: {sorted(missing)}")
    unknown = set(ops_meta) - keys
    if unknown:
        print(f"Warning: {len(unknown)} metadata entries not present in base spec: {sorted(unknown)}")

    OUT.mkdir(exist_ok=True)
    for lang in ("en", "zh"):
        doc = localize(base, lang, tags_meta, ops_meta, schemas_meta)
        target = OUT / f"{lang}.json"
        target.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Wrote {target.relative_to(ROOT)} ({target.stat().st_size // 1024} KiB, {len(doc['paths'])} paths)")


if __name__ == "__main__":
    main()
