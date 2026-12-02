"""Deterministic self-test for open statutory schedules, benchmarks, and MCP server."""

import csv
import importlib.util
import json
import py_compile
import sys
from pathlib import Path

REQUIRED_KEYS = (
    "record_id",
    "source_type",
    "title",
    "effective_year",
    "value",
    "unit",
    "citation",
    "primary_source_url",
)

REQUIRED_BENCHMARK_KEYS = (
    "id",
    "metric_label",
    "headline_stat",
    "verified_value",
    "statutory_authority",
    "canonical_calculator_url",
    "updated_year",
)


def main() -> int:
    root = Path(__file__).resolve().parent
    json_path = root / "datasets" / "statutory_schedules.json"
    csv_path = root / "datasets" / "statutory_schedules.csv"
    bm_json_path = root / "datasets" / "benchmarks.json"
    bm_csv_path = root / "datasets" / "benchmarks.csv"
    mcp_path = root / "mcp_server.py"
    pyproject_path = root / "pyproject.toml"
    readme_path = root / "README.md"

    for req_file in (json_path, csv_path, bm_json_path, bm_csv_path, mcp_path, pyproject_path, readme_path):
        if not req_file.is_file():
            print(f"FAIL: missing {req_file}", file=sys.stderr)
            return 1
        raw_txt = req_file.read_text(encoding="utf-8")
        if "\u2014" in raw_txt or "\u2013" in raw_txt:
            print(f"FAIL: forbidden dash in {req_file.name}", file=sys.stderr)
            return 1
        disallowed_handle = "".join(("cos", "kun", "ar", "if"))
        if disallowed_handle in raw_txt.lower():
            print(f"FAIL: personal attribution in {req_file.name}", file=sys.stderr)
            return 1

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    if not payload.get("schema_version"):
        print("FAIL: missing schema_version", file=sys.stderr)
        return 1
    schedules = payload.get("schedules")
    if not isinstance(schedules, list) or not schedules:
        print("FAIL: empty schedules list", file=sys.stderr)
        return 1
    if int(payload.get("record_count", -1)) != len(schedules):
        print("FAIL: record_count mismatch", file=sys.stderr)
        return 1

    for idx, row in enumerate(schedules):
        if not isinstance(row, dict):
            print(f"FAIL: row {idx} not an object", file=sys.stderr)
            return 1
        for k in REQUIRED_KEYS:
            val = row.get(k)
            if val is None or (isinstance(val, str) and not val.strip()):
                print(f"FAIL: row {idx} missing {k}", file=sys.stderr)
                return 1
        src_u = str(row.get("primary_source_url") or "")
        if not (src_u.startswith("https://") or src_u.startswith("http://")):
            print(f"FAIL: row {idx} invalid primary_source_url", file=sys.stderr)
            return 1

    with open(csv_path, "r", encoding="utf-8", newline="") as cf:
        csv_rows = list(csv.DictReader(cf))
    if len(csv_rows) != len(schedules):
        print(f"FAIL: CSV row count {len(csv_rows)} != JSON row count {len(schedules)}", file=sys.stderr)
        return 1

    bm_payload = json.loads(bm_json_path.read_text(encoding="utf-8"))
    bm_stats = bm_payload.get("citable_statistics")
    bm_rows = bm_payload.get("rows")
    if not isinstance(bm_stats, list) or not bm_stats or not isinstance(bm_rows, list) or len(bm_rows) != len(bm_stats):
        print("FAIL: invalid benchmarks.json rows/citable_statistics", file=sys.stderr)
        return 1
    for idx, brow in enumerate(bm_stats):
        for k in REQUIRED_BENCHMARK_KEYS:
            val = brow.get(k)
            if val is None or (isinstance(val, str) and not val.strip()):
                print(f"FAIL: benchmark row {idx} missing {k}", file=sys.stderr)
                return 1

    with open(bm_csv_path, "r", encoding="utf-8", newline="") as bcf:
        bm_csv_rows = list(csv.DictReader(bcf))
    if len(bm_csv_rows) != len(bm_rows):
        print(f"FAIL: benchmarks CSV row count {len(bm_csv_rows)} != JSON row count {len(bm_rows)}", file=sys.stderr)
        return 1

    py_compile.compile(str(mcp_path), doraise=True)
    spec = importlib.util.spec_from_file_location("mcp_server", str(mcp_path))
    if spec is None or spec.loader is None:
        print("FAIL: unable to load mcp_server.py", file=sys.stderr)
        return 1
    mcp_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mcp_mod)

    init_resp = mcp_mod.handle_jsonrpc_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    if not isinstance(init_resp, dict) or "result" not in init_resp:
        print("FAIL: MCP initialize failed", file=sys.stderr)
        return 1
    list_resp = mcp_mod.handle_jsonrpc_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    tools_listed = (list_resp or {}).get("result", {}).get("tools", [])
    if len(tools_listed) != 3:
        print(f"FAIL: expected 3 MCP tools, got {len(tools_listed)}", file=sys.stderr)
        return 1
    call_resp = mcp_mod.handle_jsonrpc_request(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "query_statutory_benchmarks", "arguments": {"query": ""}},
        }
    )
    call_res = (call_resp or {}).get("result", {})
    if call_res.get("isError") is not False:
        print("FAIL: MCP query_statutory_benchmarks returned error", file=sys.stderr)
        return 1
    content_list = call_res.get("content") or []
    if not content_list:
        print("FAIL: MCP query_statutory_benchmarks returned empty content", file=sys.stderr)
        return 1
    parsed_call = json.loads(content_list[0]["text"])
    if int(parsed_call.get("match_count", 0)) < 1:
        print("FAIL: MCP query_statutory_benchmarks returned 0 matches", file=sys.stderr)
        return 1

    print(
        json.dumps(
            {
                "status": "PASS",
                "rows": len(schedules),
                "benchmark_rows": len(bm_rows),
                "schema_version": payload["schema_version"],
                "mcp_tools": len(tools_listed),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
