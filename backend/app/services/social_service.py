"""全服排行榜。"""

from __future__ import annotations

from app.repositories import user_repository


async def get_leaderboard(user_id: int, limit: int = 20) -> dict:
    rows = await user_repository.list_leaderboard(limit=limit)
    items = []
    for index, row in enumerate(rows, start=1):
        items.append(
            {
                "rank": index,
                "user_id": row["id"],
                "nickname": row["nickname"] or "学习者",
                "avatar_url": row.get("avatar_url") or "",
                "total_xp": int(row.get("total_xp") or 0),
                "streak_count": int(row.get("streak_count") or 0),
                "is_me": row["id"] == user_id,
            }
        )
    return {"items": items}
