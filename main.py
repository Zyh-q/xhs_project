import os
import json

from crawler    import search_posts, get_comments_batch
from llm_filter import is_valid_post
from scorer     import compute_score
from config     import KEYWORDS, SCORE_THRESHOLD, OUTPUT_FILE

DATA_DIR = "./data"

def save_post_data(post: dict, score: int, features: dict, llm_reason: str):
    os.makedirs(DATA_DIR, exist_ok=True)
    pid = post["post_id"] or "unknown"

    content = {
        "post_id":   pid,
        "title":     post["title"],
        "desc":      post["desc"],
        "cover_url": post["cover_url"],
        "link":      f"https://www.xiaohongshu.com/explore/{pid}",
        "llm_reason": llm_reason,
    }
    with open(os.path.join(DATA_DIR, f"{pid}_content.txt"), "w", encoding="utf-8") as f:
        json.dump(content, f, ensure_ascii=False, indent=2)

    with open(os.path.join(DATA_DIR, f"{pid}_posterior.txt"), "w", encoding="utf-8") as f:
        json.dump(features, f, ensure_ascii=False, indent=2)

def main():
    all_results = []

    for keyword in KEYWORDS:
        print(f"\n搜索关键词: {keyword}")
        posts = search_posts(keyword)
        print(f"  共获取 {len(posts)} 篇帖子")

        valid_posts = []
        for i, post in enumerate(posts):
            print(f"  [{i+1}/{len(posts)}] LLM 判断: {post['title'][:25]}...", end=" ")
            valid, reason = is_valid_post(post["title"], post["desc"], post["cover_url"])
            if not valid:
                print(f"过滤（{reason}）")
            else:
                print(f"通过")
                post["llm_reason"] = reason
                valid_posts.append(post)

        if not valid_posts:
            continue

        print(f"\n  正在批量获取 {len(valid_posts)} 篇帖子的评论...")
        comments_map = get_comments_batch([p["post_id"] for p in valid_posts])

        for post in valid_posts:
            comments = comments_map.get(post["post_id"], [])
            score, features = compute_score(comments, int(post.get("likes", 0)))
            print(f"  {post['title'][:30]}... 后验得分={score}")

            save_post_data(post, score, features, post["llm_reason"])

            all_results.append({
                "标题":     post["title"],
                "正文摘要": post["desc"][:200],
                "封面":     post["cover_url"],
                "点赞数":   post["likes"],
                "评论数":   len(comments),
                "后验得分": score,
                "LLM判断": post["llm_reason"],
                "链接":     f"https://www.xiaohongshu.com/explore/{post['post_id']}",
            })

    if not all_results:
        print("\n未找到有效帖子")
        return

    filtered = sorted(
        [r for r in all_results if r["后验得分"] >= SCORE_THRESHOLD],
        key=lambda x: x["后验得分"],
        reverse=True,
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(filtered, f, ensure_ascii=False, indent=2)
    print(f"\n完成！共 {len(filtered)} 条高置信度帖子 → {OUTPUT_FILE}")
    print(f"   详细数据已保存至 {DATA_DIR}/")


def main_local():
    if not os.path.isdir(DATA_DIR):
        print(f"目录 {DATA_DIR} 不存在，请先运行 main() 爬取数据")
        return

    content_files = sorted(
        f for f in os.listdir(DATA_DIR) if f.endswith("_content.txt")
    )
    if not content_files:
        print(f"{DATA_DIR} 中没有找到任何数据文件")
        return

    print(f"读取 {DATA_DIR}，共找到 {len(content_files)} 条记录\n")
    all_results = []

    for i, fname in enumerate(content_files):
        pid = fname.replace("_content.txt", "")
        content_path   = os.path.join(DATA_DIR, f"{pid}_content.txt")
        posterior_path = os.path.join(DATA_DIR, f"{pid}_posterior.txt")

        try:
            with open(content_path, encoding="utf-8") as f:
                content = json.load(f)
        except Exception as e:
            print(f"读取 {content_path} 失败: {e}")
            continue

        title = content.get("title", "")
        desc = content.get("desc", "")
        cover_url = content.get("cover_url", "")

        print(f"  [{i+1}/{len(content_files)}] LLM 判断: {title[:25]}...", end=" ")
        valid, reason = is_valid_post(title, desc, cover_url)
        if not valid:
            print(f"过滤（{reason}）")
            continue
        print(f"通过")
        saved = {}
        if os.path.exists(posterior_path):
            try:
                with open(posterior_path, encoding="utf-8") as f:
                    saved = json.load(f)
            except Exception:
                pass

        comments = saved.get("comments", [])
        likes    = saved.get("likes", 0)
        score, features = compute_score(comments, likes)
        print(f"    后验得分={score}  评论数={len(comments)}  点赞={likes}")
        content["llm_reason"] = reason
        with open(content_path, "w", encoding="utf-8") as f:
            json.dump(content, f, ensure_ascii=False, indent=2)
        with open(posterior_path, "w", encoding="utf-8") as f:
            json.dump(features, f, ensure_ascii=False, indent=2)

        all_results.append({
            "标题":     title,
            "正文摘要": desc[:200],
            "封面":     cover_url,
            "点赞数":   likes,
            "评论数":   len(comments),
            "后验得分": score,
            "LLM判断": reason,
            "链接":     content.get("link", ""),
        })

    if not all_results:
        print("\n未找到有效帖子")
        return

    filtered = sorted(
        [r for r in all_results if r["后验得分"] >= SCORE_THRESHOLD],
        key=lambda x: x["后验得分"],
        reverse=True,
    )
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(filtered, f, ensure_ascii=False, indent=2)
    print(f"\n完成！共 {len(filtered)} 条高置信度帖子 → {OUTPUT_FILE}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "local":
        main_local()
    else:
        main()
