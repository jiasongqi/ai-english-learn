"""VIP 订单。"""

from __future__ import annotations

from typing import Optional

from app.core.db import get_mysql_pool


async def create_order(
    order_id: str,
    user_id: int,
    amount_fen: int,
    pay_mode: str,
    product: str = "vip_30",
) -> dict:
    pool = get_mysql_pool()
    if pool is None:
        raise RuntimeError("数据库未初始化")
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO pay_orders (order_id, user_id, product, amount_fen, status, pay_mode) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (order_id, user_id, product, amount_fen, "pending", pay_mode),
            )
    return {
        "order_id": order_id,
        "user_id": user_id,
        "product": product,
        "amount_fen": amount_fen,
        "status": "pending",
        "pay_mode": pay_mode,
    }


async def get_order(order_id: str) -> Optional[dict]:
    pool = get_mysql_pool()
    if pool is None:
        return None
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT order_id, user_id, product, amount_fen, status, pay_mode "
                "FROM pay_orders WHERE order_id = %s",
                (order_id,),
            )
            row = await cur.fetchone()
    if row is None:
        return None
    return {
        "order_id": row[0],
        "user_id": int(row[1]),
        "product": row[2],
        "amount_fen": int(row[3] or 0),
        "status": row[4],
        "pay_mode": row[5],
    }


async def mark_paid(order_id: str) -> None:
    pool = get_mysql_pool()
    if pool is None:
        return
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE pay_orders SET status = %s, paid_at = CURRENT_TIMESTAMP WHERE order_id = %s",
                ("paid", order_id),
            )
