"""Gerçek uygulamayı başsız tarayıcıda (Chrome DevTools Protocol) üç arama türüyle dener.

Önce ayrı bir portta başlatın: .venv/bin/python -m streamlit run app.py --server.port 8599 --server.headless true
Sonra: .venv/bin/python eval/ui_test.py
"""
import asyncio
import base64
import glob
import json
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

import websockets

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "eval" / "results" / "integration" / "ui"
APP = "http://localhost:8599"
SHELL = glob.glob(str(Path.home() / "Library/Caches/ms-playwright/chromium_headless_shell-*/*/*headless*shell"))[0]
PORT = 9339


class Page:
    def __init__(self, socket):
        self.socket, self.next = socket, 0

    async def send(self, method, **params):
        self.next += 1
        await self.socket.send(json.dumps({"id": self.next, "method": method, "params": params}))
        while True:
            message = json.loads(await self.socket.recv())
            if message.get("id") == self.next:
                assert "error" not in message, message
                return message.get("result", {})

    async def js(self, code):
        return (await self.send("Runtime.evaluate", expression=code, returnByValue=True))["result"].get("value")

    async def wait(self, condition, seconds=90):
        start = time.time()
        while not await self.js(condition):
            assert time.time() - start < seconds, "zaman aşımı: " + condition
            await asyncio.sleep(0.5)
        return round(time.time() - start, 1)

    async def click_text(self, selector, text):
        await self.wait(f"[...document.querySelectorAll('{selector}')].some(e => e.innerText.includes('{text}') && !e.disabled)")
        await self.js(f"[...document.querySelectorAll('{selector}')].find(e => e.innerText.includes('{text}')).click()")
        await asyncio.sleep(1.5)

    async def upload(self, path):
        await self.wait("!!document.querySelector('input[type=file]')")
        root = (await self.send("DOM.getDocument", depth=-1, pierce=True))["root"]["nodeId"]
        node = (await self.send("DOM.querySelector", nodeId=root, selector="input[type=file]"))["nodeId"]
        await self.send("DOM.setFileInputFiles", nodeId=node, files=[str(path)])
        await self.wait("document.body.innerText.includes('Referans görsel')")

    async def type(self, text):
        await self.wait("!!document.querySelector('[data-testid=stTextInput] input')")
        await self.js("document.querySelector('[data-testid=stTextInput] input').focus()")
        await self.send("Input.insertText", text=text)
        for kind in ("keyDown", "keyUp"):
            await self.send("Input.dispatchKeyEvent", type=kind, key="Enter", code="Enter", windowsVirtualKeyCode=13)
        await asyncio.sleep(2)

    async def search(self, name):
        await self.click_text("button", "Ürünleri keşfet")
        seconds = await self.wait("document.body.innerText.includes('Senin için seçtiklerimiz') && "
                                  "document.querySelectorAll('[data-testid=stImage] img').length >= 10")
        await asyncio.sleep(2)
        state = await self.js("""JSON.stringify({
            kart: (document.body.innerText.match(/Öneri \\d\\d/g)||[]).length,
            uyari: document.body.innerText.includes('yüksek benzerlik gösteren'),
            hata: document.body.innerText.includes('hata oluştu'),
            tur: (document.body.innerText.match(/tahmin edilen ürün türü · (.*)/)||[])[1]||null})""")
        shot = await self.send("Page.captureScreenshot", captureBeyondViewport=True)
        (OUT / f"{name}.png").write_bytes(base64.b64decode(shot["data"]))
        return {**json.loads(state), "bekleme_s": seconds + 1.5}


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    profile = tempfile.mkdtemp()
    browser = subprocess.Popen([SHELL, f"--remote-debugging-port={PORT}", f"--user-data-dir={profile}",
                                "--window-size=1400,2000", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    results = {}
    try:
        for _ in range(60):
            try:
                pages = json.load(urllib.request.urlopen(f"http://localhost:{PORT}/json"))
                break
            except OSError:
                await asyncio.sleep(0.5)
        socket = await websockets.connect(next(p["webSocketDebuggerUrl"] for p in pages if p["type"] == "page"),
                                          max_size=50_000_000)
        page = Page(socket)
        image = ROOT / "test_tshirt.jpg"
        for name, mode, upload, text in (("gorsel", "Görselle Ara", image, None), ("metin", "Metinle Ara", None, "kırmızı kazak"),
                                         ("hibrit", "Görsel + Metin", image, "siyah")):
            await page.send("Page.navigate", url=APP)
            await page.wait("document.body.innerText.includes('Nasıl aramak istersin')")
            await page.click_text("label", mode)
            if upload:
                await page.upload(upload)
            if text:
                await page.type(text)
            results[name] = await page.search(name)
            print(name, results[name], flush=True)
    finally:
        browser.terminate()
    (OUT / "ui_test.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")


asyncio.run(main())
