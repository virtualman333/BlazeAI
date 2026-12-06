"""产物转存：上游临时链接要被稳定地址替换，失败要原样保留。"""

import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app.services.asset_store import ASSET_ROOT, persist_asset


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.end_headers()
        self.wfile.write(b"\x89PNG\r\n\x1a\n" + b"x" * 32)

    def log_message(self, *args):
        pass


@pytest.fixture
def upstream_url():
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}/asset.png"
    server.shutdown()
    thread.join()


@pytest.mark.asyncio
async def test_persist_asset_returns_stable_url(upstream_url):
    url, meta = await persist_asset(
        upstream_url, user_id=987654, task_id="test-task", mime_type="image/png"
    )
    assert url.startswith("/api/v1/files/987654/")
    assert url.endswith(".png")
    assert meta["stored"] is True
    assert meta["source_url"] == upstream_url
    assert (ASSET_ROOT / "987654" / url.rsplit("/", 1)[-1]).exists()


@pytest.mark.asyncio
async def test_persist_asset_keeps_non_http_url():
    url, meta = await persist_asset("stub://fake.png", user_id=1, task_id="t")
    assert url == "stub://fake.png"
    assert meta == {}

def test_remove_persisted_asset_only_inside_root(tmp_path):
    from app.services.asset_store import remove_persisted_asset

    folder = ASSET_ROOT / "999999"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "cleanup.bin"
    target.write_bytes(b"data")
    remove_persisted_asset("/api/v1/files/999999/cleanup.bin")
    assert not target.exists()

    outside = ASSET_ROOT.parent / "keep-me.bin"
    outside.write_bytes(b"keep")
    remove_persisted_asset("/api/v1/files/999999/../keep-me.bin")
    assert outside.exists()
    outside.unlink()

