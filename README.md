[![CI](https://github.com/Arolexwalex/quantpulse-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/Arolexwalex/quantpulse-mcp/actions/workflows/ci.yml)

# QuantPulse MCP - Financial Market Data & Analytics Server

A Model Context Protocol (MCP) server built in Python that exposes validated market-data and return/volatility calculation tools to AI assistants and agent workflows. Designed to eliminate arithmetic guesswork, throttle repeated market-data calls via TTL caching, and reject malformed inputs before execution.

## Business Problem & Engineering Context
Financial assistants frequently introduce rounding errors, fabricate historical numbers, or repeatedly hammer upstream market endpoints when answering multi-step analytical queries. `quantpulse-mcp` isolates deterministic financial math and market data retrieval behind typed MCP tools over `stdio`.

## Key Capabilities & Guardrails
- **Deterministic Return & Risk Math:** Computes percentage returns and volatility summaries cleanly instead of relying on model token prediction.
- **Input Validation:** Rejects non-positive prices or invalid date/range parameters early with clear error responses.
- **TTL Caching:** Caches recent price series in memory to reduce redundant network requests and latency during iterative analysis.
- **Protocol Verification:** Tested end-to-end over MCP `stdio` transport alongside unit tests with `pytest`.

## Quick Start

### 1. Environment Setup
    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt

### 2. Run the Test Suite
    pytest -v

### 3. Connect an MCP Client
Point your MCP-compatible client (`stdio` transport) to the `.venv` Python interpreter and server entry script:

    {
      "mcpServers": {
        "quantpulse": {
          "command": "C:\\Users\\arole\\quantpulse-mcp\\.venv\\Scripts\\python.exe",
          "args": ["server.py"]
        }
      }
    }

## Verification Suite
- `test_percentage_return_valid`
- `test_percentage_return_rejects_zero_or_negative`
- `test_get_price_history_rejects_bad_range`
- `test_fetch_closes_uses_cache`
- `test_mcp_stdio_roundtrip`