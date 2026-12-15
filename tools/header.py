"""Rebuilds docs/header.gif, the animated tour at the top of the README, from the page in this repo.

  python tools/header.py
Needs playwright with chromium, and Pillow.
"""
import asyncio
import os
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
INK = (19, 35, 58)
PAGE = 'docs/index.html'
STEPS = [
    ("A client's CARF go-live, from data to sign-off", []),
    ('Plan the go-live against the deadline', [('top', '#s-plan')]),
    ("Map the client's data, confirmed by a person", [('top', '#s-map')]),
    ('Find what blocks reporting, row by row', [('top', '#s-find')]),
    ('Decide go or no-go on computed gates', [('top', '#s-gates')]),
    ('Tell the client, with every number checked', [('top', '#s-note')]),
]
TO_TOP = "s => { document.querySelector(s).scrollIntoView({block: 'start'}); window.scrollBy(0, -16); }"


async def capture() -> list[Path]:
    shots = []
    scratch = Path(tempfile.mkdtemp())
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=os.getenv("CHROME") or None)
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        await page.goto((ROOT / PAGE).as_uri())
        await page.wait_for_timeout(800)
        for i, (_, actions) in enumerate(STEPS):
            for kind, arg in actions:
                if kind == "click":
                    await page.click(arg)
                elif kind == "top":
                    await page.evaluate(TO_TOP, arg)
                elif kind == "nudge":   # a sticky bar covers the heading the link scrolled to
                    await page.evaluate("y => window.scrollBy(0, y)", arg)
                elif kind == "scroll":
                    await page.evaluate("y => window.scrollTo(0, y)", arg)
                await page.wait_for_timeout(500)
            await page.wait_for_timeout(900)
            path = scratch / f"{i}.png"
            await page.screenshot(path=str(path))
            shots.append(path)
        await browser.close()
    return shots


def main() -> None:
    font = ImageFont.truetype(FONT, 24)
    frames = []
    for i, (path, (caption, _)) in enumerate(zip(asyncio.run(capture()), STEPS, strict=True)):
        image = Image.open(path).convert("RGB")
        width, height = image.size
        canvas = Image.new("RGB", (width, height + 60), INK)
        canvas.paste(image, (0, 0))
        label = caption if i == 0 else f"{i} · {caption}"
        ImageDraw.Draw(canvas).text((28, height + 16), label, font=font, fill=(255, 255, 255))
        small = canvas.resize((960, int((height + 60) * 960 / width)), Image.LANCZOS)
        frames.append(small.convert("P", palette=Image.ADAPTIVE, colors=128))
    frames[0].save(ROOT / "docs" / "header.gif", save_all=True, append_images=frames[1:],
                   duration=[3200] + [2600] * (len(frames) - 1), loop=0, optimize=True)


if __name__ == "__main__":
    main()
