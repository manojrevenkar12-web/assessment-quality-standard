"""Console screenshots. Needs `npm run preview` running in web/."""

import asyncio
from pathlib import Path

from playwright.async_api import async_playwright

OUT = Path(__file__).parent


async def main(url: str = "http://localhost:4343/") -> None:
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await b.new_page(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
        await page.goto(url)
        await page.wait_for_selector(".ledger")
        await page.wait_for_timeout(800)
        await page.screenshot(path=OUT / "console.png", full_page=True)
        await page.locator(".ledger").screenshot(path=OUT / "ledger.png")
        await b.close()


if __name__ == "__main__":
    asyncio.run(main())
