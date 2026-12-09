import json
import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import server


@pytest.fixture(autouse=True)
def reset_cache():
    server.clear_price_cache()
    yield
    server.clear_price_cache()


def test_percentage_return_valid():
    result = server.percentage_return(100.0, 125.0)
    assert result["percentage_return"] == 25.0
    assert result["absolute_change"] == 25.0


def test_percentage_return_rejects_zero_or_negative():
    assert "error" in server.percentage_return(0, 100)
    assert "error" in server.percentage_return(-10, 100)


def test_get_price_history_rejects_bad_range():
    result = server.get_price_history("AAPL", "invalid_range")
    assert "error" in result


def test_fetch_closes_uses_cache(monkeypatch):
    calls = {"count": 0}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            calls["count"] += 1
            return {
                "chart": {
                    "result": [
                        {
                            "indicators": {
                                "quote": [{"close": [100.0, 105.0, 102.0]}]
                            }
                        }
                    ]
                }
            }

    class FakeClient:
        def __init__(self, timeout=10.0):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def get(self, url, params=None, headers=None):
            return FakeResponse()

    monkeypatch.setattr(server.httpx, "Client", FakeClient)

    closes_1, err_1 = server._fetch_closes("AAPL", "1mo")
    closes_2, err_2 = server._fetch_closes("AAPL", "1mo")

    assert err_1 is None and err_2 is None
    assert closes_1 == [100.0, 105.0, 102.0]
    assert closes_2 == [100.0, 105.0, 102.0]
    assert calls["count"] == 1


@pytest.mark.anyio
async def test_mcp_stdio_roundtrip():
    params = StdioServerParameters(command="python", args=["server.py"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            tool_names = {t.name for t in tools.tools}
            assert {"percentage_return", "get_price_history", "volatility_summary"} <= tool_names

            call = await session.call_tool(
                "percentage_return", {"start_price": 50, "end_price": 55}
            )
            payload = json.loads(call.content[0].text)
            assert payload["percentage_return"] == 10.0
