import asyncio
import json
from playwright.async_api import async_playwright


async def main() -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2)
        page = await context.new_page()
        await page.goto("http://127.0.0.1:3123", wait_until="domcontentloaded")
        await page.wait_for_function("() => Boolean(window.__SIM__ && window.__OS__ && window.__MOBILE_GYM_TOOLS__)", timeout=30000)
        await page.evaluate("() => window.__SIM__.waitForData?.(['wechat', 'alipay', 'taobao', 'notes', 'calendar', 'weather', 'clock'])")
        await page.evaluate("() => window.__SIM__.resetState()")

        data = {}
        data["wechat_contacts"] = await page.evaluate("() => window.__MOBILE_GYM_TOOLS__.callTool('wechat__list_recent_chats', {limit: 8})")
        data["alipay_bal"] = await page.evaluate("() => window.__MOBILE_GYM_TOOLS__.callTool('alipay__get_balance_summary', {})")
        data["alipay_bills"] = await page.evaluate("() => window.__MOBILE_GYM_TOOLS__.callTool('alipay__search_bills', {limit: 5})")
        data["alipay_contacts"] = await page.evaluate("() => window.__MOBILE_GYM_TOOLS__.callTool('alipay__search_contacts', {query: '张', limit: 5})")
        data["taobao_items"] = await page.evaluate("() => window.__MOBILE_GYM_TOOLS__.callTool('taobao__search_items', {query: '保温杯', limit: 3})")
        data["taobao_cart"] = await page.evaluate("() => window.__MOBILE_GYM_TOOLS__.callTool('taobao__get_cart', {})")
        data["notes_list"] = await page.evaluate("() => window.__MOBILE_GYM_TOOLS__.callTool('notes__list_recent_notes', {limit: 5})")
        data["calendar_tools"] = await page.evaluate("() => window.__MOBILE_GYM_TOOLS__.listTools({app: 'calendar'})")
        data["weather_tools"] = await page.evaluate("() => window.__MOBILE_GYM_TOOLS__.listTools({app: 'weather'})")
        data["clock_tools"] = await page.evaluate("() => window.__MOBILE_GYM_TOOLS__.listTools({app: 'clock'})")
        data["state_keys_sample"] = await page.evaluate("""() => {
            const s = window.__SIM__.getState();
            return {
                wechat: Object.keys(s.apps.wechat || {}),
                alipay: Object.keys(s.apps.alipay || {}),
                taobao: Object.keys(s.apps.taobao || {}),
                notes: Object.keys(s.apps.notes || {}),
                calendar: Object.keys(s.apps.calendar || {}),
                clock: Object.keys(s.apps.clock || {}),
            };
        }""")
        print(json.dumps(data, ensure_ascii=False, indent=2))
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
