# ProfitHelm Open Statutory Schedules & Benchmarks

Canonical Source: [ProfitHelm](https://profithelm.com/)
Live Benchmarks Hub: [ProfitHelm 2026 Benchmarks](https://profithelm.com/benchmarks/)

This repository publishes versioned, deterministic statutory thresholds, verified 2026 benchmarks, and a zero-dependency read-only MCP server used by ProfitHelm calculators.

## Included Datasets

- `datasets/statutory_schedules.json` (39 verified rows)
- `datasets/statutory_schedules.csv` (tabular export of the same schedule)
- `datasets/benchmarks.json` (29 verified benchmark rows)
- `datasets/benchmarks.csv` (tabular benchmark export)
- `mcp_server.py` (standalone pure-stdlib JSON-RPC 2.0 MCP server over stdio)
- `pyproject.toml` (PEP 621 package metadata with zero external dependencies)

## Local MCP Server Configuration (Claude Desktop / Cursor)

Add this snippet to `claude_desktop_config.json` or `.cursor/mcp.json` (set `cwd` to this bundle folder):

```json
{
  "mcpServers": {
    "profithelm-statutory": {
      "command": "python3",
      "args": [
        "mcp_server.py"
      ]
    }
  }
}
```

## Official Primary-Source Citations

- **P.L. 119-21 Section 70301 (amending 26 U.S.C. 168(k))** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))
- **26 U.S.C. 1(h) / IRS Rev. Proc. 2025-32 Section 4.01** ([Primary Source](https://www.irs.gov/pub/irs-drop/rp-25-32.pdf))
- **SSA 2026 Social Security Contribution and Benefit Base** ([Primary Source](https://www.ssa.gov/news/press/factsheets/colafacts2026.pdf))
- **P.L. 119-21 Section 70431 (amending 26 U.S.C. 1202(d)(1))** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))
- **P.L. 119-21 Section 70431 (amending 26 U.S.C. 1202(b)(1))** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))
- **P.L. 119-21 Section 70431 (amending 26 U.S.C. 1202(a))** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))
- **P.L. 119-21 Section 70306 (amending 26 U.S.C. 179(b)(1))** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))
- **IRS Rev. Proc. 2025-32 Section 4.24** ([Primary Source](https://www.irs.gov/pub/irs-drop/rp-25-32.pdf))
- **P.L. 119-21 Section 70306 (amending 26 U.S.C. 179(b)(2))** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))
- **P.L. 119-21 Section 70105 / 26 U.S.C. 199A(a)** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))
- **26 U.S.C. 41(c)(4)(A) (Alternative Simplified Credit)** ([Primary Source](https://www.irs.gov/forms-pubs/about-form-6765))
- **IRS Rev. Proc. 2025-32 Section 4.14** ([Primary Source](https://www.irs.gov/pub/irs-drop/rp-25-32.pdf))
- **IRS Rev. Proc. 2026-35 / IR-2026-133** ([Primary Source](https://www.irs.gov/pub/irs-drop/rp-26-35.pdf))
- **Cal. Rev. & Tax. Code Sections 17041 & 17043** ([Primary Source](https://www.ftb.ca.gov/forms/2025/2025-540-tax-rate-schedules.pdf))
- **Mich. Comp. Laws Section 206.51** ([Primary Source](https://www.michigan.gov/taxes/iit))
- **IRS Rev. Proc. 2025-32 Section 4.01** ([Primary Source](https://www.irs.gov/pub/irs-drop/rp-25-32.pdf))
- **IRC Section 1012 and IRS Form 1099-DA Broker Regulations** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))
- **GAAP ASC 205-40 / IRC Section 174 Software Capitalization Framework** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))
- **IRC Section 1(h) and Section 1411 NIIT (P.L. 115-97)** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))
- **IRC Section 179 and Section 168(k) MACRS** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))
- **31 U.S.C. Section 3124 and IRC Section 1** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))
- **IRC Section 1031(a)(3) and Section 1250 Recapture Rules** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))
- **IRC Title 26 Statutory Schedules** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))
- **IRC Section 6621 Underpayment Interest and IRC Section 6651 Failure-to-Pay Rules** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))
- **IRC Section 1 and IRS Rev. Proc. Schedules (P.L. 115-97)** ([Primary Source](https://www.congress.gov/bill/119th-congress/house-bill/1))

## Deterministic Verification

Run the included self-test script to verify row counts, benchmark datasets, MCP round-trips, and schema validity:

```bash
python3 verify_schedules.py
```
