import asyncio
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from llm_router import generate_polished_response
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>QuantPulse MCP — Deterministic Financial Tooling Console</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f4f6f9; color: #1e293b; margin: 0; padding: 32px 16px; }
    .container { max-width: 820px; margin: 0 auto; background: #ffffff; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.06); padding: 32px; }
    h1 { margin: 0 0 8px; font-size: 24px; color: #0f172a; }
    .subtitle { color: #475569; margin: 0 0 22px; font-size: 15px; }
    .row { display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 18px; }
    input { padding: 10px 12px; font-size: 14px; border: 1px solid #cbd5e1; border-radius: 8px; width: 140px; }
    button { background: #2563eb; color: #fff; border: none; padding: 10px 18px; font-size: 14px; font-weight: 600; border-radius: 8px; cursor: pointer; }
    .box { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 18px; display: none; margin-top: 16px; }
    .meta { font-size: 12px; font-weight: 700; color: #15803d; margin-bottom: 8px; }
    pre { background: #0f172a; color: #f8fafc; padding: 12px; border-radius: 8px; font-size: 13px; overflow-x: auto; }
  </style>
</head>
<body>
  <div class="container">
    <h1>QuantPulse MCP — Live Tooling & Market Console</h1>
    <p class="subtitle">Executes live JSON-RPC calls over MCP (stdio) to deterministic financial tools, then summarizes the verified output via Groq Primary + Gemini Backup.</p>
    <div class="row">
      <input type="number" id="startPrice" value="120" step="0.01" placeholder="Start Price" />
      <input type="number" id="endPrice" value="150" step="0.01" placeholder="End Price" />
      <button onclick="calcReturn()">Run MCP Return Tool</button>
    </div>
    <div class="box" id="resultBox">
      <div class="meta" id="metaLine"></div>
      <p id="summaryText"></p>
      <pre id="jsonOut"></pre>
    </div>
  </div>
  <script>
    async function calcReturn() {
      const start_price = parseFloat(document.getElementById('startPrice').value);
      const end_price = parseFloat(document.getElementById('endPrice').value);
      const box = document.getElementById('resultBox');
      box.style.display = 'block';
      document.getElementById('metaLine').textContent = 'Calling MCP server over stdio...';
      const resp = await fetch('/api/return', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ start_price, end_price })
      });
      const data = await resp.json();
      document.getElementById('metaLine').textContent = 'MCP Protocol Verified | ' + data.provider;
      document.getElementById('summaryText').textContent = data.explanation;
      document.getElementById('jsonOut').textContent = JSON.stringify(data.mcp_result, null, 2);
    }
  </script>
</body>
</html>
"""

async def call_mcp_return(start_price: float, end_price: float) -> dict:
    params = StdioServerParameters(command="python", args=["server.py"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            res = await session.call_tool(
                "percentage_return",
                {"start_price": start_price, "end_price": end_price},
            )
            return json.loads(res.content[0].text)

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
        if self.path == "/api/return":
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            mcp_out = asyncio.run(
                call_mcp_return(float(payload["start_price"]), float(payload["end_price"]))
            )
            explanation, provider = generate_polished_response(
                system_prompt="You are a quantitative advisor. Explain this deterministic MCP tool output in 1-2 clear sentences without changing any numbers.",
                user_prompt=f"MCP Tool Result: {json.dumps(mcp_out)}",
                fallback_text="Deterministic return computed via QuantPulse MCP server.",
            )
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({
                "mcp_result": mcp_out,
                "explanation": explanation,
                "provider": provider,
            }).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8003), AppHandler)
    print("QuantPulse MCP Web Console running at http://127.0.0.1:8003")
    server.serve_forever()