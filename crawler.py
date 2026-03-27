from urllib.parse import quote

from playwright.sync_api import sync_playwright
from config import XHS_COOKIE, MAX_POSTS

def _parse_cookies(cookie_str: str) -> list[dict]:
    cookies = []
    for item in cookie_str.split("; "):
        if "=" not in item:
            continue
        name, _, value = item.strip().partition("=")
        cookies.append({
            "name":   name,
            "value":  value,
            "domain": ".xiaohongshu.com",
            "path":   "/",
        })
    return cookies

def search_posts(keyword: str, max_posts: int = MAX_POSTS) -> list[dict]:
    collected: list[dict] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36"
        )
        context.add_cookies(_parse_cookies(XHS_COOKIE))
        page = context.new_page()

        def on_response(response):
            if "search/notes" in response.url and response.status == 200:
                try:
                    data = response.json()
                    items = data.get("data", {}).get("items", [])
                    for item in items:
                        if len(collected) >= max_posts:
                            return
                        note = item.get("note_card", {})
                        collected.append({
                            "post_id":   item.get("id", ""),
                            "title":     note.get("title", ""),
                            "desc":      note.get("desc", ""),
                            "cover_url": note.get("cover", {}).get("url_default", ""),
                            "likes":     note.get("interact_info", {}).get("liked_count", 0),
                            "comments":  [],
                        })
                except Exception:
                    pass
        page.on("response", on_response)

        url = f"https://www.xiaohongshu.com/search_result?keyword={quote(keyword)}&sort=latest"
        page.goto(url, wait_until="load", timeout=30000)
        page.wait_for_timeout(2000)

        for _ in range(2):
            page.mouse.wheel(0, 1000)
            page.wait_for_timeout(1500)

        browser.close()
    return collected[:max_posts]

def get_comments_batch(post_ids: list[str]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {pid: [] for pid in post_ids}

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
        )
        print(f"浏览器类型: {browser.browser_type.name} | 版本: {browser.version}")
        context = browser.new_context()
        context.add_cookies(_parse_cookies(XHS_COOKIE))

        for pid in post_ids:
            page = context.new_page()

            def on_response(response, pid=pid):
                if "comment/page" in response.url and response.status == 200:
                    try:
                        data = response.json()
                        items = data.get("data", {}).get("comments", [])
                        result[pid].extend(c.get("content", "") for c in items)
                    except Exception:
                        pass

            page.on("response", on_response)
            try:
                page.goto(
                    f"https://www.xiaohongshu.com/explore/{pid}",
                    wait_until="load",
                    timeout=20000,
                )
                page.wait_for_timeout(2000)
            except Exception:
                pass
            page.close()
        browser.close()
    return result

def get_comments(post_id: str) -> list[str]:
    return get_comments_batch([post_id]).get(post_id, [])
