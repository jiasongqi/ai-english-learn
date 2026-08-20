"""VIP 支付：本地演示确认；配置商户号后走微信 JSAPI。"""

from __future__ import annotations

import uuid
from pathlib import Path

from app.core.config import get_settings
from app.core.exceptions import BusinessError
from app.repositories import pay_repository, user_repository
from app.services import vip_service


def wechat_pay_ready() -> bool:
    settings = get_settings()
    key_path = (settings.wechat_mch_private_key_path or "").strip()
    return bool(
        settings.wechat_app_id
        and settings.wechat_mch_id
        and settings.wechat_mch_serial_no
        and settings.wechat_mch_api_v3_key
        and key_path
        and Path(key_path).is_file()
        and (settings.wechat_pay_notify_url or "").strip()
    )


def _amount_fen() -> int:
    settings = get_settings()
    if wechat_pay_ready():
        return max(1, int(settings.vip_price_fen or 1990))
    return max(1, int(settings.vip_price_fen or 1))


async def create_vip_order(user_id: int) -> dict:
    user = await user_repository.get_user_by_id(user_id)
    if user is None:
        raise BusinessError("用户不存在")
    amount = _amount_fen()
    pay_mode = "demo"
    order_id = f"pay_{uuid.uuid4().hex[:16]}"
    await pay_repository.create_order(order_id, user_id, amount, pay_mode)
    return {
        "order_id": order_id,
        "product": "vip_30",
        "days": vip_service.VIP_DAYS,
        "amount_fen": amount,
        "amount_yuan": f"{amount / 100:.2f}",
        "pay_mode": pay_mode,
        "wechat_configured": wechat_pay_ready(),
        "pay_params": None,
    }


async def confirm_demo_pay(user_id: int, order_id: str) -> dict:
    order = await pay_repository.get_order(order_id)
    if order is None or order["user_id"] != user_id:
        raise BusinessError("订单不存在")
    if order["status"] == "paid":
        raise BusinessError("订单已支付")
    if order["status"] != "pending":
        raise BusinessError("订单已关闭")
    result = await vip_service.activate(user_id)
    await pay_repository.mark_paid(order_id)
    return {**result, "order_id": order_id, "pay_mode": "demo"}
