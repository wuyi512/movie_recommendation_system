"""基于标签/关键词的混合召回层：先做中文→英文 tag 硬匹配，不足再用向量召回补齐。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from sqlalchemy import func, select, text

from config import SessionLocal, logger
from schemas import Movie, MovieTag, Tag

# =============================================================================
# 中文词/同义词 / 近义词 -> 命中的英文 tag 名列表
# 只要 query 中包含左边的中文词（子串匹配即可）就给相关 tag 加权。
# 约定：权重 ≥ 0.5 的 tag 用于 tag 硬过滤子集；< 0.5 的只加分不做过滤。
# =============================================================================
_ZH_KEYWORDS: list[tuple[list[str], str, float]] = [
    # —— 科幻（Sci-Fi 家族） ——
    (["科幻", "未来科技", "赛博朋克", "机器人", "太空"], "Sci-Fi", 1.0),
    (["太空歌剧", "星际", "银河帝国"], "Space Sci-Fi", 1.0),
    (["赛博朋克", "黑客"], "Cyberpunk", 1.0),
    (["赛博", "网络安全", "黑客悬疑"], "Cyber Thriller", 0.8),
    (["怪兽", "哥吉拉", "哥斯拉", "金刚"], "Kaiju", 1.0),
    (["机甲", "高达", "机械"], "Mecha", 1.0),
    (["蒸汽朋克"], "Steampunk", 1.0),
    (["外星人", "外星入侵", "飞碟", "独立日"], "Alien Invasion", 1.0),
    (["人工智能", "AI", "机器人觉醒"], "Artificial Intelligence", 1.0),
    (["时空", "穿越", "回到未来", "时间机器"], "Time Travel", 1.0),
    (["末世", "反乌托邦", "饥饿游戏", "移动迷宫"], "Dystopian Sci-Fi", 0.9),
    (["史诗科幻"], "Sci-Fi Epic", 1.0),

    # —— 动作/冒险 / 武侠 / 黑帮 ——
    (["动作"], "Action", 1.0),
    (["冒险"], "Adventure", 1.0),
    (["史诗动作"], "Action Epic", 0.9),
    (["史诗冒险"], "Adventure Epic", 0.9),
    (["武侠", "功夫"], "Wuxia", 1.0),
    (["功夫", "少林", "叶问"], "Kung Fu", 1.0),
    (["格斗", "武道", "空手道"], "Martial Arts", 0.9),
    (["武士", "浪客", "浪人剑心"], "Samurai", 1.0),
    (["黑帮", "黑社会", "教父"], "Gangster", 1.0),
    (["犯罪"], "Crime", 1.0),
    (["悬疑"], "Mystery", 1.0),
    (["推理", "本格推理", "密室"], "Suspense Mystery", 0.9),
    (["暴风雪山庄", "剧本杀", "谁是凶手"], "Whodunnit", 1.0),
    (["警匪", "警察", "刑侦", "CSI"], "Police Procedural", 0.9),
    (["警察故事", "警探"], "Cop Drama", 0.9),
    (["谍战", "间谍", "007", "碟中谍"], "Spy", 1.0),
    (["政治惊悚", "阴谋"], "Political Thriller", 0.9),
    (["阴谋论"], "Conspiracy Thriller", 0.9),
    (["心理惊悚", "烧脑"], "Psychological Thriller", 1.0),
    (["惊悚"], "Thriller", 0.8),
    (["飞车", "赛车", "速度与激情"], "Car Action", 1.0),
    (["赛车", "F1"], "Motorsport", 1.0),
    (["剑与魔法", "魔幻冒险"], "Sword & Sorcery", 1.0),
    (["古装", "宫延", "戏说"], "Period Drama", 1.0),
    (["古装史诗", "特洛伊"], "Epic", 0.9),
    (["历史史诗"], "Historical Epic", 1.0),
    (["战争史诗"], "War Epic", 1.0),
    (["西部", "镖客", "牛仔"], "Western", 1.0),
    (["沙漠西部", "黄金三镖客"], "Spaghetti Western", 1.0),
    (["夺宝", "探险", "古墓丽影"], "Adventure", 0.9),
    (["海洋", "海盗"], "Sea Adventure", 1.0),
    (["剑客", "角斗士"], "Sword & Sandal", 1.0),
    (["跑酷", "极限运动"], "Extreme Sport", 0.9),
    (["足球", "世界杯"], "Football", 1.0),
    (["棒球"], "Baseball", 1.0),
    (["拳击"], "Boxing", 1.0),
    (["体育", "运动", "热血运动"], "Sport", 0.8),
    (["荒岛", "雪山", "极限生存"], "Survival", 1.0),

    # —— 喜剧 / 爱情 / 青春 ——
    (["喜剧", "搞笑", "爆笑"], "Comedy", 1.0),
    (["浪漫喜剧", "爱情喜剧", "甜宠喜剧"], "Romantic Comedy", 1.0),
    (["爱情", "言情"], "Romance", 1.0),
    (["青春", "校园", "高校"], "Teen Drama", 0.9),
    (["青春喜剧", "校园喜剧"], "Teen Comedy", 1.0),
    (["青春冒险"], "Teen Adventure", 1.0),
    (["青春幻想"], "Teen Fantasy", 1.0),
    (["青春恐怖"], "Teen Horror", 1.0),
    (["青春爱情"], "Teen Romance", 1.0),
    (["公路", "自驾"], "Road Trip", 1.0),
    (["治愈", "温暖", "疗愈"], "Iyashikei", 1.0),
    (["治愈", "日常"], "Slice of Life", 0.9),
    (["成人童话"], "Fairy Tale", 1.0),
    (["恶搞", "无厘头", "死侍"], "Parody", 1.0),
    (["闹剧"], "Farce", 1.0),
    (["恶搞短片"], "Sketch Comedy", 1.0),
    (["肢体喜剧", "默剧"], "Slapstick", 1.0),
    (["冷幽默", "黑色幽默"], "Dark Comedy", 1.0),
    (["另类喜剧"], "Quirky Comedy", 1.0),
    (["脱线喜剧"], "Screwball Comedy", 1.0),
    (["低俗喜剧", "下流喜剧"], "Raunchy Comedy", 1.0),
    (["脑洞大开", "新奇概念"], "High-Concept Comedy", 1.0),
    ([" buddy ", "兄弟喜剧", "警探搭档"], "Buddy Comedy", 1.0),

    # —— 剧情 / 传记 / 社会 ——
    (["剧情", "故事片"], "Drama", 0.6),
    (["传记", "人物传记", "真实事件改编"], "Biography", 1.0),
    (["历史"], "History", 1.0),
    (["古装剧", "历史剧"], "Costume Drama", 1.0),
    (["心理剧"], "Psychological Drama", 1.0),
    (["音乐"], "Music", 1.0),
    (["歌舞", "音乐剧"], "Musical", 1.0),
    (["法庭", "律师", "辩护"], "Legal Drama", 1.0),
    (["医疗", "医生", "医院"], "Medical Drama", 1.0),
    (["政治剧", "白宫", "纸牌屋"], "Political Drama", 1.0),
    (["职场", "办公", "升职记"], "Workplace Drama", 1.0),
    (["成长"], "Coming-of-Age", 1.0),
    (["金融", "商战", "华尔街"], "Financial Drama", 1.0),
    (["纪实", "纪录片风格"], "Docudrama", 1.0),
    (["真实罪案"], "True Crime", 1.0),
    (["黑帮电影"], "Gangster", 1.0),
    (["节假", "节日", "圣诞", "贺岁"], "Holiday", 0.9),
    (["春节电影", "合家欢"], "Holiday Family", 1.0),

    # —— 家庭 / 动画 / 奇幻 ——
    (["家庭", "全家", "亲子"], "Family", 1.0),
    (["动画"], "Animation", 1.0),
    (["二维动画", "手绘动画"], "Hand-Drawn Animation", 1.0),
    (["定格动画"], "Stop Motion Animation", 1.0),
    (["三维", "CG动画", "皮克斯风格"], "Computer Animation", 1.0),
    (["日漫", "日本动画"], "Anime", 1.0),
    (["少年漫", "少年JUMP"], "Shōnen", 1.0),
    (["少女漫"], "Shōjo", 1.0),
    (["青年漫"], "Seinen", 1.0),
    (["成人动画"], "Adult Animation", 1.0),
    (["奇幻", "魔法"], "Fantasy", 1.0),
    (["暗黑奇幻"], "Dark Fantasy", 1.0),
    (["奇幻史诗"], "Fantasy Epic", 1.0),
    (["超自然奇幻", "东方奇幻"], "Supernatural Fantasy", 1.0),
    (["超人", "超级英雄", "漫威", "DC"], "Superhero", 1.0),
    (["都市冒险", "城市冒险"], "Urban Adventure", 1.0),
    (["环球冒险", "跨国"], "Globetrotting Adventure", 1.0),
    (["沙漠冒险", "沙丘"], "Desert Adventure", 1.0),
    (["恐龙", "侏罗纪"], "Dinosaur Adventure", 1.0),
    (["丛林冒险"], "Jungle Adventure", 1.0),
    (["高山冒险", "攀登"], "Mountain Adventure", 1.0),
    (["海上冒险", "航海"], "Sea Adventure", 0.9),
    (["动物", "忠犬", "宠物电影"], "Animal Adventure", 1.0),
    (["寻宝", "探索旅程"], "Quest", 1.0),

    # —— 恐怖 / 惊悚 ——
    (["恐怖", "吓人"], "Horror", 1.0),
    (["丧尸", "活死人", "行尸走肉"], "Zombie Horror", 1.0),
    (["吸血鬼", "德古拉"], "Vampire Horror", 1.0),
    (["巫婆", "女巫"], "Witch Horror", 1.0),
    (["心理恐怖"], "Psychological Horror", 1.0),
    (["超自然恐怖", "鬼屋"], "Supernatural Horror", 1.0),
    (["怪物", "哥斯拉", "异形"], "Monster Horror", 1.0),
    (["血浆", "残虐"], "Splatter Horror", 1.0),
    (["砍杀", "月光光"], "Slasher Horror", 1.0),
    (["B级恐怖"], "B-Horror", 1.0),
    (["身体恐怖", "变异"], "Body Horror", 1.0),
    (["民间怪谈", "乡野传说"], "Folk Horror", 1.0),
    (["身体互换", "灵魂交换"], "Body Swap Comedy", 1.0),
    (["连环杀手"], "Serial Killer", 1.0),

    # —— 音乐 / 其它 ——
    (["音乐纪录片", "演唱会"], "Concert", 1.0),
    (["经典歌舞"], "Classic Musical", 1.0),
    (["流行歌舞"], "Pop Musical", 1.0),
    (["摇滚歌舞"], "Rock Musical", 1.0),
    (["点唱机式歌舞"], "Jukebox Musical", 1.0),
    (["悲剧"], "Tragedy", 1.0),
    (["战争"], "War", 1.0),
    (["悲剧爱情"], "Tragic Romance", 1.0),
    (["黑暗爱情", "虐恋"], "Dark Romance", 1.0),
    (["蒸汽爱情"], "Steamy Romance", 1.0),
    (["假日爱情"], "Holiday Romance", 1.0),
    (["爱情史诗"], "Romantic Epic", 1.0),
    (["温暖浪漫"], "Feel-Good Romance", 1.0),
]


@dataclass
class KeywordBoost:
    """一次 query 匹配出来的「中文词→英文 tag」匹配结果。"""
    tag_weights: dict[str, float]  # tag_name → 权重(0-1]
    matched_keywords: list[str]    # 命中的中文关键字（调试日志）

    @property
    def strong_tags(self) -> list[str]:
        """硬过滤使用的 tag：权重 ≥ 0.8"""
        return [t for t, w in self.tag_weights.items() if w >= 0.8]


def analyze_keywords(query: str) -> KeywordBoost:
    """子串匹配 query 中的中文/英文关键字，给出加权 tag 列表。"""
    q = (query or "").lower()
    weights: dict[str, float] = {}
    matched: list[str] = []
    for zh_words, tag_name, weight in _ZH_KEYWORDS:
        for kw in zh_words:
            if kw.lower() in q:
                weights[tag_name] = max(weights.get(tag_name, 0.0), weight)
                matched.append(kw)
                break
    return KeywordBoost(tag_weights=weights, matched_keywords=matched)


def filter_movies_by_tags(tag_names: Iterable[str], limit: int | None) -> list[int]:
    """按 tag 名称做 OR 硬过滤，返回匹配到的 movie id 列表。"""
    names = [t for t in (tag_names or []) if t]
    if not names:
        return []
    with SessionLocal() as session:
        param_dict = {f"n{i}": name for i, name in enumerate(names)}
        placeholders = ",".join([f":n{i}" for i in range(len(names))])
        limit_clause = f"LIMIT {int(limit)}" if limit else ""
        sql = f"""
            SELECT DISTINCT m.id
            FROM movies m
            JOIN movie_tags mt ON mt.movie_id = m.id
            JOIN tags t ON t.id = mt.tag_id
            WHERE t.name IN ({placeholders})
            GROUP BY m.id
            ORDER BY COUNT(DISTINCT t.id) DESC
            {limit_clause}
        """
        rows = session.execute(text(sql), param_dict).all() # type: ignore
    return [r[0] for r in rows]