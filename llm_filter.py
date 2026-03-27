import json
from openai import OpenAI
from config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL

client = OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)

SYSTEM_PROMPT = """你是一个内容质量审核助手。
判断以下小红书帖子是否为真实考生的考研经验分享（如复习经历、备考建议、报录比分析等）。
排除：考研机构广告、培训班推广、无实质内容的水贴、与考研无关的帖子。
只输出JSON：{"is_valid": true/false, "reason": "一句话原因"}"""

def is_valid_post(title: str, desc: str, cover_url: str) -> tuple[bool, str]:
    text = f"标题：{title}\n正文：{desc[:500]}"
    content = [{"type": "text", "text": text}]

    if cover_url and cover_url.startswith("http"):
        content.append({
            "type": "image_url",
            "image_url": {"url": cover_url}
        })

    try:
        resp = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": content},
            ],
            max_tokens=128,
            temperature=0.1,
        )

        raw = resp.choices[0].message.content.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        result = json.loads(raw)
        print("result=", result)
        return result.get("is_valid", False), result.get("reason", "判断成功")

    except Exception as e:
        error_msg = str(e)[:60]
        print(f"LLM解析失败: {error_msg}")
        return False, f"模型调用失败: {error_msg}"