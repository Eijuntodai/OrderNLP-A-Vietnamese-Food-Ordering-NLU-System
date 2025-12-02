# model/semantic.py

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional, Dict, Any
import re

from .menu_db import MENU, find_item_by_name, list_menu_items, add_to_order, get_current_order
# (nếu chỗ nào không dùng thì có thể xoá import đi, để lại những gì cần thiết)


# ===== 1. DATA CLASSES =====

# =========================
# PARSE TREE STRUCT & S-EXPR PARSER
# =========================

@dataclass
class ParseNode:
    label: str
    children: List[Union["ParseNode", str]]  # str = terminal


def tokenize_sexpr(s: str) -> List[str]:
    """
    Tách chuỗi cây cú pháp thành token: (, ), từ.
    Không dùng dấu " trong output hiện tại, nên đơn giản.
    """
    tokens: List[str] = []
    i = 0
    while i < len(s):
        c = s[i]
        if c.isspace():
            i += 1
            continue
        if c in "()":
            tokens.append(c)
            i += 1
        else:
            buf = []
            while i < len(s) and (not s[i].isspace()) and s[i] not in "()":
                buf.append(s[i])
                i += 1
            tokens.append("".join(buf))
    return tokens


def parse_sexpr(tokens: List[str], pos: int = 0) -> tuple[ParseNode, int]:
    assert tokens[pos] == "(", f"Expected '(', got {tokens[pos]}"
    pos += 1
    label = tokens[pos]
    pos += 1
    children: List[Union[ParseNode, str]] = []

    while pos < len(tokens) and tokens[pos] != ")":
        tok = tokens[pos]
        if tok == "(":
            child, pos = parse_sexpr(tokens, pos)
            children.append(child)
        else:
            children.append(tok)
            pos += 1

    assert tokens[pos] == ")", f"Expected ')', got {tokens[pos]}"
    pos += 1
    return ParseNode(label=label, children=children), pos


def parse_tree_from_string(s: str) -> Optional[ParseNode]:
    s = s.strip()
    if not s:
        return None
    tokens = tokenize_sexpr(s)
    node, pos = parse_sexpr(tokens, 0)
    return node

def read_parse_trees(path: str) -> List[Optional[ParseNode]]:
    """
    Đọc file parse-results.txt có format:
    ======================================================================
    The sentence: ...
    Parsed rule:
    (S
      ...
    )
    ======================================================================
    Trả về danh sách ParseNode (hoặc None nếu không có).
    """
    trees: List[Optional[ParseNode]] = []
    with open(path, "r", encoding="utf-8") as f:
        in_rule = False
        buf: List[str] = []
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("Parsed rule:"):
                in_rule = True
                buf = []
                continue
            if line.startswith("===="):
                # kết thúc 1 block
                if in_rule and buf:
                    sexpr = " ".join(l.strip() for l in buf)
                    trees.append(parse_tree_from_string(sexpr))
                in_rule = False
                buf = []
                continue
            if in_rule:
                if line.strip():
                    buf.append(line)
        # flush nếu file không kết thúc bằng =====
        if in_rule and buf:
            sexpr = " ".join(l.strip() for l in buf)
            trees.append(parse_tree_from_string(sexpr))
    return trees

def find_first(node: ParseNode, label: str) -> Optional[ParseNode]:
    if node.label == label:
        return node
    for ch in node.children:
        if isinstance(ch, ParseNode):
            found = find_first(ch, label)
            if found:
                return found
    return None


def collect_terminals(node: ParseNode) -> List[str]:
    res: List[str] = []
    for ch in node.children:
        if isinstance(ch, ParseNode):
            res.extend(collect_terminals(ch))
        else:
            res.append(ch)
    return res


@dataclass
class SemanticFrame:
    intent: str
    sentence: str
    subject: Optional[str] = None
    item: Optional[str] = None
    quantity: Optional[int] = None
    unit: Optional[str] = None
    time_phrase: Optional[str] = None
    time_hour: Optional[int] = None
    place: Optional[str] = None


@dataclass
class DbMapping:
    frame: SemanticFrame
    item_id: Optional[int] = None
    item_category: Optional[str] = None
    item_price: Optional[int] = None
    exists_in_menu: Optional[bool] = None


@dataclass
class LogicalForm:
    frame: SemanticFrame
    db_mapping: DbMapping
    procedure: str   # GET_PRICE, ADD_TO_ORDER, ...
    args: Dict[str, Any]


# ===== 2. BƯỚC 2: BUILD SEMANTIC FRAME =====

def build_semantic_frame_from_sentence(sentence: str) -> SemanticFrame:
    s = sentence.strip().lower()
    # xoá dấu ? ! . ở cuối
    s = re.sub(r"[!?\.]+$", "", s)

    # ASK_MENU_LIST
    if "menu" in s and ("món nào" in s or "những món" in s):
        return SemanticFrame(intent="ASK_MENU_LIST", sentence=sentence)

    # ASK_PRICE: "<item> giá bao nhiêu"
    if "giá bao nhiêu" in s:
        item_part = s.split("giá bao nhiêu")[0].strip()
        return SemanticFrame(intent="ASK_PRICE", sentence=sentence, item=item_part)

    # ASK_EXIST: "có món gà rán không"
    if s.startswith("có ") and (" không" in s):
        middle = s[len("có "):]
        middle = middle[: middle.rfind(" không")].strip()
        if middle.startswith("món "):
            middle = middle[len("món "):]
        return SemanticFrame(intent="ASK_EXIST", sentence=sentence, item=middle)

    # ASK_ORDER_STATUS
    if "đã đặt" in s or ("đơn hàng" in s and ("xem" in s or "kiểm tra" in s)):
        return SemanticFrame(intent="ASK_ORDER_STATUS", sentence=sentence, subject="tôi")

    # ADD_ITEM: "thêm 1 ly trà sữa (vào đơn)"
    if s.startswith("thêm "):
        rest = s[len("thêm "):].strip()
        # bỏ đuôi "vào đơn" / "vào đơn hàng"
        for tail in [" vào đơn hàng", " vào đơn"]:
            if rest.endswith(tail):
                rest = rest[:-len(tail)].strip()
                break

        tokens = rest.split()
        quantity = None
        unit = None
        item_tokens = tokens

        number_word_to_int = {
            "1": 1, "2": 2, "3": 3,
            "một": 1, "hai": 2, "ba": 3,
        }

        if tokens and tokens[0] in number_word_to_int:
            quantity = number_word_to_int[tokens[0]]
            if len(tokens) > 1 and tokens[1] in {"phần", "ly", "tô"}:
                unit = tokens[1]
                item_tokens = tokens[2:]
            else:
                item_tokens = tokens[1:]

        item_name = " ".join(item_tokens)
        return SemanticFrame(
            intent="ADD_ITEM",
            sentence=sentence,
            item=item_name if item_name else None,
            quantity=quantity,
            unit=unit,
        )

    # ORDER: "đặt 2 phần phở bò trưa nay ở nhà"
    if "đặt" in s or "gọi" in s:
        tokens = s.split()
        quantity = None
        unit = None
        item_name = None
        order_verbs = ["đặt", "gọi"]
        idx_verb = next((i for i, t in enumerate(tokens) if t in order_verbs), None)

        if idx_verb is not None:
            after = tokens[idx_verb + 1:]
            number_word_to_int = {
                "1": 1, "2": 2, "3": 3,
                "một": 1, "hai": 2, "ba": 3,
            }
            if after and after[0] in number_word_to_int:
                quantity = number_word_to_int[after[0]]
                if len(after) > 1 and after[1] in {"phần", "ly", "tô"}:
                    unit = after[1]
                    item_tokens = after[2:]
                else:
                    item_tokens = after[1:]
            else:
                item_tokens = after

            time_keywords = [
                "hôm nay", "tối nay", "trưa nay",
                "sáng mai", "trưa mai", "tối mai",
            ]
            place_keywords = ["ở nhà", "tại công ty"]

            item_str = " ".join(item_tokens)
            for kw in time_keywords + place_keywords:
                if kw in item_str:
                    item_str = item_str.split(kw)[0].strip()

            item_name = item_str if item_str else None

        return SemanticFrame(
            intent="ORDER",
            sentence=sentence,
            subject="tôi" if s.startswith(("tôi ", "em ", "anh ", "chị ", "bạn ")) else None,
            item=item_name,
            quantity=quantity,
            unit=unit,
        )

    # CANCEL
    if "hủy" in s or "bỏ" in s:
        if "đơn hàng" in s:
            return SemanticFrame(intent="CANCEL_ORDER", sentence=sentence, subject="tôi")
        tokens = s.split()
        number_word_to_int = {
            "1": 1, "2": 2, "3": 3,
            "một": 1, "hai": 2, "ba": 3,
        }
        idx_verb = next((i for i, t in enumerate(tokens) if t in {"hủy", "bỏ"}), None)
        quantity = None
        unit = None
        item_name = None
        if idx_verb is not None:
            after = tokens[idx_verb + 1:]
            if after and after[0] in number_word_to_int:
                quantity = number_word_to_int[after[0]]
                if len(after) > 1 and after[1] in {"phần", "ly", "tô"}:
                    unit = after[1]
                    item_tokens = after[2:]
                else:
                    item_tokens = after[1:]
            else:
                item_tokens = after
            item_name = " ".join(item_tokens) if item_tokens else None

        return SemanticFrame(
            intent="CANCEL_ITEM",
            sentence=sentence,
            item=item_name,
            quantity=quantity,
            unit=unit,
        )

    # SET_DELIVERY_TIME: "giao trưa mai", "ship tối nay", "giao lúc 12 giờ"
    if "giao" in s or "ship" in s:
        time_phrase = None
        for kw in ["hôm nay", "tối nay", "trưa nay", "sáng mai", "trưa mai", "tối mai"]:
            if kw in s:
                time_phrase = kw
                break
        time_hour = None
        if "lúc " in s and " giờ" in s:
            try:
                between = s.split("lúc ")[1].split(" giờ")[0].strip()
                time_hour = int(between)
            except Exception:
                pass

        return SemanticFrame(
            intent="SET_DELIVERY_TIME",
            sentence=sentence,
            time_phrase=time_phrase,
            time_hour=time_hour,
        )

    # UNKNOWN
    return SemanticFrame(intent="UNKNOWN", sentence=sentence)


def build_semantic_frames(sentences: List[str]) -> List[SemanticFrame]:
    return [build_semantic_frame_from_sentence(s) for s in sentences]

def build_semantic_frame_from_tree(tree: ParseNode, sentence: str) -> SemanticFrame:
    """
    Dựa trên grammar:
    S -> OrderSentence | AskMenuSentence | AddSentence | CancelSentence | DeliverySentence | StatusSentence
    """
    top = tree
    # Root là S, con đầu là loại câu
    if tree.label == "S" and tree.children:
        first_child = tree.children[0]
        if isinstance(first_child, ParseNode):
            top = first_child

    label = top.label
    fr = SemanticFrame(intent="UNKNOWN", sentence=sentence)

    number_word_to_int = {
        "1": 1, "2": 2, "3": 3,
        "một": 1, "hai": 2, "ba": 3,
    }

    # ----- ORDER -----
    if label == "OrderSentence":
        fr.intent = "ORDER"

        subj_node = find_first(top, "Subject")
        if subj_node:
            st = collect_terminals(subj_node)
            if st:
                fr.subject = st[0]

        quantity_node = find_first(top, "Quantity")
        if quantity_node:
            terms = collect_terminals(quantity_node)  # ví dụ ["2","phần"]
            if terms:
                fr.quantity = number_word_to_int.get(terms[0], None)
                if len(terms) > 1:
                    fr.unit = terms[1]

        item_node = find_first(top, "Item")
        if item_node:
            fr.item = " ".join(collect_terminals(item_node))

        time_phrase_node = find_first(top, "TimePhrase")
        if time_phrase_node:
            fr.time_phrase = " ".join(collect_terminals(time_phrase_node))
        else:
            hour_node = find_first(top, "Hour")
            if hour_node:
                ts = collect_terminals(hour_node)
                if ts:
                    try:
                        fr.time_hour = int(ts[0])
                    except ValueError:
                        pass

        place_node = find_first(top, "PlacePhrase")
        if place_node:
            fr.place = " ".join(collect_terminals(place_node))

        return fr

    # ----- AskMenuSentence -----
    if label == "AskMenuSentence":
        # AskMenuSentence -> "có" Item "không" | "menu" "có" Item "không"
        item_node = find_first(top, "Item")
        if item_node:
            fr.intent = "ASK_EXIST"
            fr.item = " ".join(collect_terminals(item_node))
        else:
            fr.intent = "ASK_MENU_LIST"
        return fr

    # ----- AddSentence -----
    if label == "AddSentence":
        fr.intent = "ADD_ITEM"

        subj_node = find_first(top, "Subject")
        if subj_node:
            st = collect_terminals(subj_node)
            if st:
                fr.subject = st[0]

        quantity_node = find_first(top, "Quantity")
        if quantity_node:
            terms = collect_terminals(quantity_node)
            if terms:
                fr.quantity = number_word_to_int.get(terms[0], None)
                if len(terms) > 1:
                    fr.unit = terms[1]

        item_node = find_first(top, "Item")
        if item_node:
            fr.item = " ".join(collect_terminals(item_node))
        return fr

    # ----- CancelSentence -----
    if label == "CancelSentence":
        terms = collect_terminals(top)
        if "đơn" in terms and "hàng" in terms:
            fr.intent = "CANCEL_ORDER"
        else:
            fr.intent = "CANCEL_ITEM"
            quantity_node = find_first(top, "Quantity")
            if quantity_node:
                t = collect_terminals(quantity_node)
                if t:
                    fr.quantity = number_word_to_int.get(t[0], None)
                    if len(t) > 1:
                        fr.unit = t[1]
            item_node = find_first(top, "Item")
            if item_node:
                fr.item = " ".join(collect_terminals(item_node))
        return fr

    # ----- DeliverySentence -----
    if label == "DeliverySentence":
        fr.intent = "SET_DELIVERY_TIME"
        subj_node = find_first(top, "Subject")
        if subj_node:
            st = collect_terminals(subj_node)
            if st:
                fr.subject = st[0]
        item_node = find_first(top, "Item")
        if item_node:
            fr.item = " ".join(collect_terminals(item_node))
        time_phrase_node = find_first(top, "TimePhrase")
        if time_phrase_node:
            fr.time_phrase = " ".join(collect_terminals(time_phrase_node))
        else:
            hour_node = find_first(top, "Hour")
            if hour_node:
                ts = collect_terminals(hour_node)
                if ts:
                    try:
                        fr.time_hour = int(ts[0])
                    except ValueError:
                        pass
        return fr

    # ----- StatusSentence -----
    if label == "StatusSentence":
        fr.intent = "ASK_ORDER_STATUS"
        subj_node = find_first(top, "Subject")
        if subj_node:
            st = collect_terminals(subj_node)
            if st:
                fr.subject = st[0]
        return fr

    return fr

def build_semantic_frames_hybrid(
    sentences: List[str],
    trees: List[Optional[ParseNode]],
) -> List[SemanticFrame]:
    frames: List[SemanticFrame] = []
    for sent, tree in zip(sentences, trees):
        if tree is not None:
            fr = build_semantic_frame_from_tree(tree, sent)
            if fr.intent == "UNKNOWN":
                fr = build_semantic_frame_from_sentence(sent)
        else:
            fr = build_semantic_frame_from_sentence(sent)
        frames.append(fr)
    return frames


# ===== 3. BƯỚC 3: MAP SANG DB =====

def map_to_db(frame: SemanticFrame) -> DbMapping:
    item_id = None
    item_category = None
    item_price = None
    exists = None

    if frame.item:
        item = find_item_by_name(frame.item)
        if item:
            item_id = item["id"]
            item_category = item["category"]
            item_price = item["price"]
            exists = True
        else:
            exists = False

    return DbMapping(
        frame=frame,
        item_id=item_id,
        item_category=item_category,
        item_price=item_price,
        exists_in_menu=exists,
    )


def map_frames_to_db(frames: List[SemanticFrame]) -> List[DbMapping]:
    return [map_to_db(fr) for fr in frames]


# ===== 4. BƯỚC 4: BUILD LOGICAL FORM =====

def build_logical_form(mapping: DbMapping) -> LogicalForm:
    intent = mapping.frame.intent
    proc = "UNKNOWN"
    args: Dict[str, Any] = {}

    if intent == "ASK_MENU_LIST":
        proc = "GET_MENU_LIST"

    elif intent == "ASK_PRICE":
        proc = "GET_PRICE"
        args["item_id"] = mapping.item_id

    elif intent == "ASK_EXIST":
        proc = "CHECK_EXIST"
        args["item_id"] = mapping.item_id

    elif intent == "ASK_ORDER_STATUS":
        proc = "GET_ORDER_STATUS"

    elif intent in {"ORDER", "ADD_ITEM"}:
        proc = "ADD_TO_ORDER"
        args["item_id"] = mapping.item_id
        args["quantity"] = mapping.frame.quantity or 1

    elif intent == "CANCEL_ITEM":
        proc = "REMOVE_FROM_ORDER"
        args["item_id"] = mapping.item_id
        args["quantity"] = mapping.frame.quantity or 1

    elif intent == "CANCEL_ORDER":
        proc = "CLEAR_ORDER"

    elif intent == "SET_DELIVERY_TIME":
        if mapping.frame.time_hour is not None:
            proc = "SET_DELIVERY_TIME_HOUR"
            args["hour"] = mapping.frame.time_hour
        else:
            proc = "SET_DELIVERY_TIME"
            args["time"] = mapping.frame.time_phrase or ""

    return LogicalForm(
        frame=mapping.frame,
        db_mapping=mapping,
        procedure=proc,
        args=args,
    )


def build_logical_forms(mappings: List[DbMapping]) -> List[LogicalForm]:
    return [build_logical_form(m) for m in mappings]
