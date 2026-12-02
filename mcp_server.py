"""Standalone pure-stdlib read-only MCP server (JSON-RPC 2.0 over stdio)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_PROPERTY_ID = "profithelm"
DEFAULT_BRAND_NAME = "ProfitHelm"
DEFAULT_DOMAIN = "profithelm.com"
DEFAULT_CANONICAL_URL = "https://profithelm.com/"
DEFAULT_BENCHMARKS_URL = "https://profithelm.com/benchmarks/"
SERVER_NAME = f"{DEFAULT_PROPERTY_ID}-statutory-mcp"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2024-11-05"

ROOT_DIR = Path(__file__).resolve().parent
DATASETS_DIR = ROOT_DIR / "datasets"


def _load_json_dataset(filename: str) -> Dict[str, Any]:
    path = DATASETS_DIR / filename
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _get_metadata() -> Dict[str, str]:
    bm = _load_json_dataset("benchmarks.json")
    sc = _load_json_dataset("statutory_schedules.json")
    prop = str(bm.get("property_id") or sc.get("property_id") or DEFAULT_PROPERTY_ID)
    brand = str(bm.get("brand_name") or sc.get("brand_name") or DEFAULT_BRAND_NAME)
    domain = str(sc.get("domain") or DEFAULT_DOMAIN)
    canon = str(sc.get("canonical_url") or bm.get("canonical_base") or DEFAULT_CANONICAL_URL).rstrip("/") + "/"
    bm_url = str(bm.get("benchmarks_url") or f"{canon}benchmarks/")
    return {
        "property_id": prop,
        "brand_name": brand,
        "domain": domain,
        "canonical_url": canon,
        "benchmarks_url": bm_url,
    }


def _tool_list_statutory_schedules(arguments: Dict[str, Any]) -> Dict[str, Any]:
    meta = _get_metadata()
    sc = _load_json_dataset("statutory_schedules.json")
    bm = _load_json_dataset("benchmarks.json")
    schedules = list(sc.get("schedules") or [])
    benchmarks = list(bm.get("citable_statistics") or bm.get("rows") or [])
    raw_limit = arguments.get("limit", 25)
    try:
        limit = max(1, min(100, int(raw_limit)))
    except Exception:
        limit = 25
    return {
        "property_id": meta["property_id"],
        "brand_name": meta["brand_name"],
        "domain": meta["domain"],
        "canonical_url": meta["canonical_url"],
        "benchmarks_url": meta["benchmarks_url"],
        "schedule_count": len(schedules),
        "benchmark_count": len(benchmarks),
        "schedules": schedules[:limit],
    }


def _score_record(tokens: List[str], full_query: str, fields: List[str]) -> int:
    haystack = " ".join(str(f or "") for f in fields).lower()
    if not full_query:
        return 1
    if full_query in haystack:
        return 100 + len(tokens)
    hits = sum(1 for tok in tokens if tok in haystack)
    return hits


def _tool_query_statutory_benchmarks(arguments: Dict[str, Any]) -> Dict[str, Any]:
    meta = _get_metadata()
    bm = _load_json_dataset("benchmarks.json")
    sc = _load_json_dataset("statutory_schedules.json")
    raw_query = str(arguments.get("query") or "").strip()
    q_low = raw_query.lower()
    tokens = [tok for tok in q_low.replace("-", " ").replace("_", " ").split() if tok]
    raw_limit = arguments.get("limit", 20)
    try:
        limit = max(1, min(50, int(raw_limit)))
    except Exception:
        limit = 20

    scored: List[tuple[int, int, Dict[str, Any]]] = []
    idx = 0
    for row in bm.get("citable_statistics") or []:
        if not isinstance(row, dict):
            continue
        score = _score_record(
            tokens,
            q_low,
            [
                row.get("id", ""),
                row.get("metric_label", ""),
                row.get("verified_value", ""),
                row.get("statutory_authority", ""),
                row.get("canonical_calculator_url", ""),
                row.get("headline_stat", ""),
            ],
        )
        if score > 0:
            scored.append((
                score,
                idx,
                {
                    "source": "benchmarks",
                    "id": row.get("id", ""),
                    "metric_label": row.get("metric_label", ""),
                    "verified_value": row.get("verified_value", ""),
                    "statutory_authority": row.get("statutory_authority", ""),
                    "canonical_calculator_url": row.get("canonical_calculator_url", ""),
                    "headline_stat": row.get("headline_stat", ""),
                },
            ))
        idx += 1

    for row in sc.get("schedules") or []:
        if not isinstance(row, dict):
            continue
        score = _score_record(
            tokens,
            q_low,
            [
                row.get("record_id", ""),
                row.get("title", ""),
                row.get("value", ""),
                row.get("citation", ""),
                row.get("tool_slug", ""),
                row.get("tool_url", ""),
            ],
        )
        if score > 0:
            scored.append((
                score,
                idx,
                {
                    "source": "statutory_schedules",
                    "id": row.get("record_id", ""),
                    "metric_label": row.get("title", ""),
                    "verified_value": str(row.get("value", "")),
                    "statutory_authority": row.get("citation", ""),
                    "canonical_calculator_url": row.get("tool_url", meta["canonical_url"]),
                    "headline_stat": f"{row.get('title', '')}: {row.get('value', '')} ({row.get('citation', '')})",
                },
            ))
        idx += 1

    scored.sort(key=lambda item: (-item[0], item[1]))
    matches = [item[2] for item in scored[:limit]]
    return {
        "property_id": meta["property_id"],
        "brand_name": meta["brand_name"],
        "domain": meta["domain"],
        "benchmarks_url": meta["benchmarks_url"],
        "query": raw_query,
        "match_count": len(matches),
        "matches": matches,
    }


def _tool_get_primary_source_citations(arguments: Dict[str, Any]) -> Dict[str, Any]:
    meta = _get_metadata()
    bm = _load_json_dataset("benchmarks.json")
    sc = _load_json_dataset("statutory_schedules.json")
    q_low = str(arguments.get("query") or "").strip().lower()
    tokens = [tok for tok in q_low.replace("-", " ").replace("_", " ").split() if tok]

    citations: List[Dict[str, str]] = []
    seen: set[str] = set()
    for row in bm.get("citable_statistics") or []:
        if not isinstance(row, dict):
            continue
        auth = str(row.get("statutory_authority") or "").strip()
        calc_url = str(row.get("canonical_calculator_url") or meta["benchmarks_url"]).strip()
        if not auth:
            continue
        if tokens and _score_record(tokens, q_low, [auth, calc_url, row.get("metric_label", "")]) == 0:
            continue
        key = f"{auth}|{calc_url}"
        if key in seen:
            continue
        seen.add(key)
        citations.append(
            {
                "statutory_authority": auth,
                "primary_source_url": calc_url,
                "canonical_calculator_url": calc_url,
                "metric_label": str(row.get("metric_label") or ""),
            }
        )

    for row in sc.get("schedules") or []:
        if not isinstance(row, dict):
            continue
        auth = str(row.get("citation") or "").strip()
        src_url = str(row.get("primary_source_url") or meta["canonical_url"]).strip()
        tool_url = str(row.get("tool_url") or meta["canonical_url"]).strip()
        if not auth:
            continue
        if tokens and _score_record(tokens, q_low, [auth, src_url, tool_url, row.get("title", "")]) == 0:
            continue
        key = f"{auth}|{src_url}"
        if key in seen:
            continue
        seen.add(key)
        citations.append(
            {
                "statutory_authority": auth,
                "primary_source_url": src_url,
                "canonical_calculator_url": tool_url,
                "metric_label": str(row.get("title") or ""),
            }
        )

    return {
        "property_id": meta["property_id"],
        "brand_name": meta["brand_name"],
        "domain": meta["domain"],
        "benchmarks_url": meta["benchmarks_url"],
        "citation_count": len(citations),
        "citations": citations,
    }


def _tools_definitions() -> List[Dict[str, Any]]:
    meta = _get_metadata()
    brand = meta["brand_name"]
    return [
        {
            "name": "list_statutory_schedules",
            "description": f"List verified 2026 statutory schedules, benchmark counts, and canonical URLs for {brand}.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of schedule records to return (1 to 100).",
                        "minimum": 1,
                        "maximum": 100,
                    }
                },
                "additionalProperties": False,
            },
        },
        {
            "name": "query_statutory_benchmarks",
            "description": f"Query {brand} verified 2026 statutory benchmarks and schedules by keyword or tool slug.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Keyword, statute reference, or calculator slug to match.",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of benchmark matches to return (1 to 50).",
                        "minimum": 1,
                        "maximum": 50,
                    },
                },
                "additionalProperties": False,
            },
        },
        {
            "name": "get_primary_source_citations",
            "description": f"Return verified statutory citations and official primary-source references for {brand}.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Optional keyword or statutory code filter.",
                    }
                },
                "additionalProperties": False,
            },
        },
    ]


def handle_jsonrpc_request(req: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Processes a single JSON-RPC 2.0 MCP request dict and returns a response dict or None."""
    if not isinstance(req, dict):
        return {
            "jsonrpc": "2.0",
            "id": None,
            "error": {"code": -32600, "message": "Invalid Request"},
        }
    method = str(req.get("method") or "")
    has_id = "id" in req
    req_id = req.get("id")
    params = req.get("params") if isinstance(req.get("params"), dict) else {}

    if method == "notifications/initialized" or method.startswith("notifications/") or not has_id:
        return None

    if method == "initialize":
        meta = _get_metadata()
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": {
                    "name": f"{meta['property_id']}-statutory-mcp",
                    "version": SERVER_VERSION,
                },
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": _tools_definitions()}}

    if method == "tools/call":
        tool_name = str(params.get("name") or "")
        arguments = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        if tool_name == "list_statutory_schedules":
            payload = _tool_list_statutory_schedules(arguments)
        elif tool_name == "query_statutory_benchmarks":
            payload = _tool_query_statutory_benchmarks(arguments)
        elif tool_name == "get_primary_source_citations":
            payload = _tool_get_primary_source_citations(arguments)
        else:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": f"Unknown tool: {tool_name}"})}],
                    "isError": True,
                },
            }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
                "isError": False,
            },
        }

    if method == "resources/list":
        meta = _get_metadata()
        brand = meta["brand_name"]
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "resources": [
                    {
                        "uri": "statutory://datasets/schedules",
                        "name": f"{brand} Statutory Schedules",
                        "mimeType": "application/json",
                    },
                    {
                        "uri": "statutory://datasets/benchmarks",
                        "name": f"{brand} Statutory Benchmarks",
                        "mimeType": "application/json",
                    },
                ]
            },
        }

    if method == "resources/read":
        uri = str(params.get("uri") or "")
        if uri == "statutory://datasets/schedules":
            text = (DATASETS_DIR / "statutory_schedules.json").read_text(encoding="utf-8")
        elif uri == "statutory://datasets/benchmarks":
            text = (DATASETS_DIR / "benchmarks.json").read_text(encoding="utf-8")
        else:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": f"Unknown resource URI: {uri}"},
            }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "contents": [
                    {
                        "uri": uri,
                        "mimeType": "application/json",
                        "text": text,
                    }
                ]
            },
        }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def _emit_response(resp: Dict[str, Any], use_content_length: bool = False) -> None:
    encoded = json.dumps(resp, ensure_ascii=False)
    if use_content_length:
        payload_bytes = encoded.encode("utf-8")
        header = f"Content-Length: {len(payload_bytes)}\r\n\r\n".encode("ascii")
        sys.stdout.buffer.write(header + payload_bytes)
        sys.stdout.buffer.flush()
    else:
        sys.stdout.write(encoded + "\n")
        sys.stdout.flush()


def main() -> int:
    """Runs the read-only JSON-RPC 2.0 MCP server loop over stdio."""
    while True:
        raw_line = sys.stdin.buffer.readline()
        if not raw_line:
            break
        line_str = raw_line.decode("utf-8", errors="replace").strip()
        if not line_str:
            continue
        use_cl = False
        if line_str.lower().startswith("content-length:"):
            use_cl = True
            try:
                content_len = int(line_str.split(":", 1)[1].strip())
            except Exception:
                continue
            while True:
                hdr_line = sys.stdin.buffer.readline()
                if not hdr_line or hdr_line in (b"\n", b"\r\n"):
                    break
            body_bytes = sys.stdin.buffer.read(content_len)
            body_str = body_bytes.decode("utf-8", errors="replace")
        else:
            body_str = line_str
        try:
            req = json.loads(body_str)
        except Exception as exc:
            _emit_response(
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}},
                use_content_length=use_cl,
            )
            continue
        resp = handle_jsonrpc_request(req)
        if resp is not None:
            _emit_response(resp, use_content_length=use_cl)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
