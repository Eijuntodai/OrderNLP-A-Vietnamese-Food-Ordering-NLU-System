# model/executor.py

from __future__ import annotations
from typing import List

from .menu_db import MENU, list_menu_items, add_to_order, get_current_order
from .semantic import LogicalForm


def execute_logical_form(lf: LogicalForm) -> str:
    intent = lf.frame.intent
    proc = lf.procedure
    args = lf.args

    # ASK_MENU_LIST
    if proc == "GET_MENU_LIST":
        items = list_menu_items()
        if not items:
            return "Hiện menu đang trống."
        return "Hiện trong menu có: " + ", ".join(items) + "."

    # GET_PRICE
    if proc == "GET_PRICE":
        item_id = args.get("item_id")
        if item_id is None:
            return "Xin lỗi, tôi không tìm thấy món bạn hỏi."
        item = next((x for x in MENU if x["id"] == item_id), None)
        if not item:
            return "Xin lỗi, hiện quán không có món này trong menu."
        return f'{item["name"].capitalize()} có giá {item["price"]:,} VND.'.replace(",", ".")

    # CHECK_EXIST
    if proc == "CHECK_EXIST":
        item_id = args.get("item_id")
        if item_id is None:
            return "Hiện quán không có món này trong menu."
        item = next((x for x in MENU if x["id"] == item_id), None)
        if item:
            return f'Có, quán hiện có món {item["name"]}.'
        else:
            return "Hiện quán không có món này trong menu."

    # GET_ORDER_STATUS
    if proc == "GET_ORDER_STATUS":
        order = get_current_order()
        if not order:
            return "Hiện bạn chưa đặt món nào."
        parts = [f'{it["quantity"]} {it["name"]}' for it in order]
        return "Bạn đã đặt: " + ", ".join(parts) + "."

    # ADD_TO_ORDER
    if proc == "ADD_TO_ORDER":
        item_id = args.get("item_id")
        quantity = args.get("quantity", 1)
        item = next((x for x in MENU if x["id"] == item_id), None)
        if not item:
            return "Xin lỗi, hiện quán không có món này nên không thể thêm vào đơn."
        add_to_order(item_id, quantity)
        unit = item.get("unit_default", "phần")
        return f'Đã thêm {quantity} {unit} {item["name"]} vào đơn hàng của bạn.'

    # REMOVE_FROM_ORDER
    if proc == "REMOVE_FROM_ORDER":
        item_id = args.get("item_id")
        quantity = args.get("quantity", 1)
        order = get_current_order()
        target = next((it for it in order if it["item_id"] == item_id), None)
        if not target:
            return "Trong đơn hàng của bạn hiện không có món này."
        if target["quantity"] <= quantity:
            order.remove(target)
        else:
            target["quantity"] -= quantity
        item = next((x for x in MENU if x["id"] == item_id), None)
        if item:
            return f'Đã hủy {quantity} {item.get("unit_default", "phần")} {item["name"]} khỏi đơn hàng của bạn.'
        return "Đã cập nhật lại đơn hàng của bạn."

    # CLEAR_ORDER
    if proc == "CLEAR_ORDER":
        order = get_current_order()
        order.clear()
        return "Đã hủy toàn bộ đơn hàng của bạn."

    # SET_DELIVERY_TIME
    if proc == "SET_DELIVERY_TIME":
        time = args.get("time", "")
        if time:
            return f"Thời gian giao hàng của bạn đã được đặt vào {time}."
        return "Thời gian giao hàng của bạn đã được cập nhật."

    # SET_DELIVERY_TIME_HOUR
    if proc == "SET_DELIVERY_TIME_HOUR":
        hour = args.get("hour")
        if hour is not None:
            return f"Thời gian giao hàng của bạn đã được đặt vào lúc {hour} giờ."
        return "Thời gian giao hàng của bạn đã được cập nhật."

    # UNKNOWN
    return "Xin lỗi, tôi chưa hiểu yêu cầu của bạn."


def execute_logical_forms(logical_forms: List[LogicalForm]) -> List[str]:
    return [execute_logical_form(lf) for lf in logical_forms]
