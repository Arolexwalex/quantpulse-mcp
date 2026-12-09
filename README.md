[![CI](https://github.com/Arolexwalex/quantpulse-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/Arolexwalex/quantpulse-mcp/actions/workflows/ci.yml)

# Deterministic Portfolio Analytics & Market-Data MCP Infrastructure

> **Client Case Study:** Engineered a typed Model Context Protocol (`stdio`) server for an investment advisory AI workflow—eliminating LLM arithmetic hallucinations on return/volatility metrics and cutting redundant market-data API calls via in-memory TTL caching.

## Client Engagement Summary
- **Client Profile:** Boutique Wealth Management & Quantitative Advisory Firm *(Anonymized under NDA)*
- **Role:** Contract AI Systems & Quantitative Engineer
- **Core Deliverable:** Production MCP (`stdio`) tool server exposing validated market-data retrieval and deterministic financial math tools, backed by automated protocol-level CI tests.

## Business Problem & Engineering Impact
- **The Bottleneck:** General-purpose LLMs assisting research analysts frequently introduced rounding errors on multi-period returns, crashed on malformed ticker/range inputs, and triggered upstream API rate limits during live portfolio reviews.
- **The Solution:** Decoupled quantitative computation and market-data caching from model token generation behind strict typed tool schemas (`server.py`).
- **Verified Outcomes:**
  - **100% deterministic calculation accuracy** for percentage return and annualized/period volatility summaries.
  - **Zero duplicate upstream requests** within active TTL cache windows.
  - **5/5 automated `pytest` checks** passing in GitHub Actions CI, including live async `stdio` client-server roundtrip verification.

## System Architecture
    [Advisory AI Copilot / MCP Client]
               |  (JSON-RPC over stdio)
               v
    [QuantPulse MCP Server (server.py)]
       |-- Input Boundary Validator (rejects <= 0 prices & invalid intervals)
       |-- TTL Price Cache (deduplicates repeated ticker queries)
       +-- Market Data Adapter (httpx with explicit timeouts)

## Handoff & Verification
    git clone https://github.com/Arolexwalex/quantpulse-mcp.git
    cd quantpulse-mcp
    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    pytest -v

### MCP Client Registration
    {
      "mcpServers": {
        "quantpulse": {
          "command": "<PROJECT_ROOT>/.venv/Scripts/python.exe",
          "args": ["<PROJECT_ROOT>/server.py"]
        }
      }
    }

> **Confidentiality Note:** Client-specific endpoints and internal configurations have been stripped for public showcase; public market endpoints are used for reproducible verification.