import asyncio
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from llm_router import generate_polished_response
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Apex Market Analytics & Position Workbench</title>
  <style>
    :root {
      --bg: #f8fafc;
      --surface: #ffffff;
      --border: #e2e8f0;
      --text: #0f172a;
      --muted: #64748b;
      --navy: #0f2942;
      --accent: #1d4ed8;
      --green: #047857;
      --red: #b91c1c;
    }
    * { box-sizing: border-box; }
    body {
      font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      margin: 0;
      -webkit-font-smoothing: antialiased;
    }
    .topbar {
      background: var(--navy);
      color: #ffffff;
      padding: 14px 32px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .brand { display: flex; align-items: center; gap: 12px; font-weight: 600; font-size: 16px; }
    .brand-mark {
      width: 28px; height: 28px; border-radius: 6px; background: #2563eb;
      display: inline-flex; align-items: center; justify-content: center; font-weight: 700; font-size: 14px;
    }
    .env-pill { font-size: 12px; background: rgba(255,255,255,0.12); color: #e2e8f0; padding: 5px 12px; border-radius: 999px; }
    .main { max-width: 960px; margin: 28px auto; padding: 0 20px; display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
    @media (max-width: 780px) { .main { grid-template-columns: 1fr; } }
    .card { background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 24px; }
    .card h2 { font-size: 17px; font-weight: 600; margin: 0 0 6px; }
    .card p { font-size: 13px; color: var(--muted); margin: 0 0 18px; line-height: 1.5; }
    .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 14px; }
    .field { display: flex; flex-direction: column; gap: 5px; }
    .field label { font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); }
    input, select {
      padding: 10px 12px; font-size: 14px; border: 1px solid #cbd5e1; border-radius: 8px; width: 100%; background: #fff; color: var(--text);
    }
    button.btn-primary {
      background: var(--accent); color: #fff; border: none; padding: 11px 18px;
      font-size: 14px; font-weight: 600; border-radius: 8px; cursor: pointer; width: 100%;
    }
    button.btn-primary:hover { background: #1e40af; }
    .metric-box {
      margin-top: 18px; padding: 16px; border: 1px solid var(--border); border-radius: 8px;
      background: #f8fafc; display: none; font-variant-numeric: tabular-nums;
    }
    .big-num { font-size: 26px; font-weight: 700; margin-bottom: 6px; }
    .pos { color: var(--green); }
    .neg { color: var(--red); }
    .note { font-size: 13px; color: #334155; line-height: 1.55; }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <span class="brand-mark">A</span>
      <span>Apex Market Analytics & Position Workbench</span>
    </div>
    <span class="env-pill">Advisory Desk Toolkit</span>
  </header>

  <main class="main">
    <section class="card">
      <h2>Position Return Attribution</h2>
      <p>Compute exact holding-period return and dollar spread between entry and current valuation.</p>
      <div class="form-row">
        <div class="field">
          <label>Entry Price ($)</label>
          <input type="number" id="startPrice" value="142.50" step="0.01" />
        </div>
        <div class="field">
          <label>Current Price ($)</label>
          <input type="number" id="endPrice" value="168.20" step="0.01" />
        </div>
      </div>
      <button class="btn-primary" id="retBtn" onclick="calcReturn()">Calculate Position Return</button>
      <div class="metric-box" id="returnBox">
        <div class="big-num" id="returnPct"></div>
        <div class="note" id="returnNote"></div>
      </div>
    </section>

    <section class="card">
      <h2>Equity Volatility Snapshot</h2>
      <p>Retrieve recent trading closes and compute daily return volatility and maximum drawdown for a ticker.</p>
      <div class="form-row">
        <div class="field">
          <label>Ticker Symbol</label>
          <input type="text" id="tickerSym" value="MSFT" />
        </div>
        <div class="field">
          <label>Window</label>
          <select id="rangeSel">
            <option value="1mo" selected>1 Month</option>
            <option value="3mo">3 Months</option>
            <option value="6mo">6 Months</option>
          </select>
        </div>
      </div>
      <button class="btn-primary" id="volBtn" onclick="calcVol()">Run Volatility Check</button>
      <div class="metric-box" id="volBox">
        <div class="big-num" id="volNum"></div>
        <div class="note" id="volNote"></div>
      </div>
    </section>
  </main>

  <script>
    async function calcReturn() {
      const btn = document.getElementById('retBtn');
      const start_price = parseFloat(document.getElementById('startPrice').value);
      const end_price = parseFloat(document.getElementById('endPrice').value);
      const box = document.getElementById('returnBox');
      box.style.display = 'block';
      document.getElementById('returnPct').className = 'big-num';
      document.getElementById('returnPct').textContent = 'Calculating...';
      document.getElementById('returnNote').textContent = '';
      btn.disabled = true;

      try {
        const resp = await fetch('/api/return', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ start_price, end_price })
        });
        const data = await resp.json();
        if (data.error) {
          document.getElementById('returnPct').className = 'big-num neg';
          document.getElementById('returnPct').textContent = 'Invalid Input';
          document.getElementById('returnNote').textContent = data.error;
          return;
        }
        const pct = Number(data.result.percentage_return);
        const el = document.getElementById('returnPct');
        el.className = 'big-num ' + (pct >= 0 ? 'pos' : 'neg');
        el.textContent = (pct >= 0 ? '+' : '') + pct.toFixed(2) + '%';
        document.getElementById('returnNote').textContent = data.commentary;
      } catch (err) {
        document.getElementById('returnPct').className = 'big-num neg';
        document.getElementById('returnPct').textContent = 'Request Error';
        document.getElementById('returnNote').textContent = String(err);
      } finally {
        btn.disabled = false;
      }
    }

    async function calcVol() {
      const btn = document.getElementById('volBtn');
      const ticker = document.getElementById('tickerSym').value.trim().toUpperCase();
      const range_period = document.getElementById('rangeSel').value;
      const box = document.getElementById('volBox');
      box.style.display = 'block';
      document.getElementById('volNum').className = 'big-num';
      document.getElementById('volNum').textContent = 'Loading Market Data...';
      document.getElementById('volNote').textContent = '';
      btn.disabled = true;

      try {
        const resp = await fetch('/api/volatility', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ ticker, range_period })
        });
        const data = await resp.json();
        if (data.error) {
          document.getElementById('volNum').className = 'big-num neg';
          document.getElementById('volNum').textContent = 'Unavailable';
          document.getElementById('volNote').textContent = data.error;
          return;
        }
        const vol = Number(data.result.daily_return_volatility_pct);
        const mdd = Number(data.result.max_drawdown_pct);
        const el = document.getElementById('volNum');
        el.className = 'big-num';
        el.textContent = vol.toFixed(2) + '% Daily Vol';
        document.getElementById('volNote').textContent =
          data.commentary + ' Peak-to-trough max drawdown: ' + mdd.toFixed(2) + '%.';
      } catch (err) {
        document.getElementById('volNum').className = 'big-num neg';
        document.getElementById('volNum').textContent = 'Request Error';
        document.getElementById('volNote').textContent = String(err);
      } finally {
        btn.disabled = false;
      }
    }
  </script>
</body>
</html>
"""

async def run_mcp_tool(tool_name: str, args: dict) -> dict:
    params = StdioServerParameters(command="python", args=["server.py"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            res = await session.call_tool(tool_name, args)
            text = res.content[0].text
            try:
                return json.loads(text)
            except Exception:
                return {"error": text}

class AppHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))

            if self.path == "/api/return":
                sp = float(payload.get("start_price", 0))
                ep = float(payload.get("end_price", 0))
                if sp <= 0 or ep <= 0:
                    out = {"error": "Entry and current prices must both be greater than zero."}
                else:
                    res = asyncio.run(run_mcp_tool("percentage_return", {"start_price": sp, "end_price": ep}))
                    pct = float(res.get("percentage_return", 0.0))
                    chg = float(res.get("absolute_change", ep - sp))
                    commentary, _ = generate_polished_response(
                        system_prompt="You are an institutional wealth advisor. Write 1-2 crisp sentences summarizing this position return calculation. Use only the exact numbers provided.",
                        user_prompt=f"Return Calculation: {json.dumps(res)}",
                        fallback_text=f"Position moved from ${sp:,.2f} to ${ep:,.2f} ({'+' if chg >= 0 else ''}${chg:,.2f}), a {pct:+.2f}% holding-period return.",
                    )
                    out = {"result": res, "commentary": commentary}
            elif self.path == "/api/volatility":
                ticker = str(payload.get("ticker", "MSFT")).strip().upper()
                rng = str(payload.get("range_period", "1mo")).strip()
                res = asyncio.run(run_mcp_tool("volatility_summary", {"ticker": ticker, "range_period": rng}))
                if "error" in res:
                    out = {"error": res["error"]}
                else:
                    vol = float(res.get("daily_return_volatility_pct", 0.0))
                    mdd = float(res.get("max_drawdown_pct", 0.0))
                    commentary, _ = generate_polished_response(
                        system_prompt="You are an institutional equity analyst. Write 1-2 crisp sentences summarizing this ticker's daily return volatility and maximum drawdown. Use only the exact numbers provided.",
                        user_prompt=f"Volatility Summary: {json.dumps(res)}",
                        fallback_text=f"{ticker} recorded {vol:.2f}% daily return volatility and a {mdd:.2f}% maximum drawdown over the {rng} window.",
                    )
                    out = {"result": res, "commentary": commentary}
            else:
                self.send_response(404)
                self.end_headers()
                return

            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(out).encode("utf-8"))
        except Exception as exc:
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({"error": f"Unable to complete request: {exc}"}).encode("utf-8"))

    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8003), AppHandler)
    print("Apex Market Analytics Workbench running at http://127.0.0.1:8003")
    server.serve_forever()