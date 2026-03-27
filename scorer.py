POS_KEYWORDS = [
    "感谢", "谢谢", "学长", "学姐", "有用", "干货", "收藏",
    "能私信吗", "求问", "请问", "有没有", "参考", "经验",
]

NEG_KEYWORDS = [
    "广告", "报班", "链接", "加微信", "V信", "私聊", "课程",
    "机构", "培训", "优惠", "招生",
]

def compute_score(comments: list[str], likes: int) -> tuple[int, dict]:
    score = 0
    features = {
        "likes":              likes,
        "comment_count":      len(comments),
        "comments":           comments,
        "pos_keywords_hit":   [],
        "neg_keywords_hit":   [],
        "score_likes":        0,
        "score_comments":     0,
        "score_pos":          0,
        "score_neg":          0,
        "score_total":        0,
    }
    if likes > 500:
        features["score_likes"] = 3
    elif likes > 100:
        features["score_likes"] = 2
    elif likes > 20:
        features["score_likes"] = 1
    score += features["score_likes"]

    if len(comments) > 50:
        features["score_comments"] = 2
    elif len(comments) > 10:
        features["score_comments"] = 1
    score += features["score_comments"]

    all_text = " ".join(comments)
    for kw in POS_KEYWORDS:
        if kw in all_text:
            features["pos_keywords_hit"].append(kw)
            features["score_pos"] += 1
    for kw in NEG_KEYWORDS:
        if kw in all_text:
            features["neg_keywords_hit"].append(kw)
            features["score_neg"] -= 2

    score += features["score_pos"] + features["score_neg"]
    features["score_total"] = score

    return score, features
