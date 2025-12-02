# menu_db.py

# ===== MENU GIẢ LẬP DỰA TRÊN GRAMMAR =====

MENU = [
    # ---- FOOD ----
    {
        "id": 1,
        "tokens": ["phở", "bò"],
        "name": "phở bò",
        "category": "food",
        "price": 50000,
        "unit_default": "tô",
    },
    {
        "id": 2,
        "tokens": ["bún", "chả"],
        "name": "bún chả",
        "category": "food",
        "price": 45000,
        "unit_default": "phần",
    },
    {
        "id": 3,
        "tokens": ["gà", "rán"],
        "name": "gà rán",
        "category": "food",
        "price": 60000,
        "unit_default": "phần",
    },
    {
        "id": 4,
        "tokens": ["cơm", "tấm"],
        "name": "cơm tấm",
        "category": "food",
        "price": 40000,
        "unit_default": "đĩa",
    },
    {
        "id": 5,
        "tokens": ["bánh", "mì"],
        "name": "bánh mì",
        "category": "food",
        "price": 25000,
        "unit_default": "ổ",
    },
    {
        "id": 6,
        "tokens": ["mì", "cay"],
        "name": "mì cay",
        "category": "food",
        "price": 55000,
        "unit_default": "tô",
    },
    {
        "id": 7,
        "tokens": ["pizza"],
        "name": "pizza",
        "category": "food",
        "price": 120000,
        "unit_default": "cái",
    },
    {
        "id": 8,
        "tokens": ["lẩu"],
        "name": "lẩu",
        "category": "food",
        "price": 200000,
        "unit_default": "nồi",
    },

    # ---- DRINK ----
    {
        "id": 9,
        "tokens": ["trà", "sữa"],
        "name": "trà sữa",
        "category": "drink",
        "price": 30000,
        "unit_default": "ly",
    },
    {
        "id": 10,
        "tokens": ["coca"],
        "name": "coca",
        "category": "drink",
        "price": 15000,
        "unit_default": "lon",
    },
    {
        "id": 11,
        "tokens": ["pepsi"],
        "name": "pepsi",
        "category": "drink",
        "price": 15000,
        "unit_default": "lon",
    },
    {
        "id": 12,
        "tokens": ["nước", "suối"],
        "name": "nước suối",
        "category": "drink",
        "price": 10000,
        "unit_default": "chai",
    },
]

# ===== ĐƠN HÀNG HIỆN TẠI =====
CURRENT_ORDER = []  # mỗi phần tử: {"item_id": 1, "name": "phở bò", "quantity": 2}


# ===== HÀM TIỆN ÍCH =====

def list_menu_items():
    """Trả về danh sách tên món trong menu (string)."""
    return [item["name"] for item in MENU]


def find_item_by_tokens(tokens):
    """
    Tìm món theo list token từ parser.
    Ví dụ: ["phở","bò"] -> phở bò
    """
    tokens = [t.lower() for t in tokens]
    for item in MENU:
        if item["tokens"] == tokens:
            return item
    return None


def find_item_by_name(name: str):
    """Tìm món theo tên hiển thị, dùng khi xử lý string thô."""
    name = name.lower().strip()
    for item in MENU:
        if item["name"].lower() == name:
            return item
    return None


def add_to_order(item_id: int, quantity: int = 1):
    """Thêm món vào đơn hàng theo item_id."""
    # tìm thông tin món
    item = next((x for x in MENU if x["id"] == item_id), None)
    if item is None:
        return False

    # nếu món đã có trong đơn, tăng quantity
    for order_item in CURRENT_ORDER:
        if order_item["item_id"] == item_id:
            order_item["quantity"] += quantity
            return True

    # nếu chưa có, thêm mới
    CURRENT_ORDER.append({
        "item_id": item["id"],
        "name": item["name"],
        "quantity": quantity,
    })
    return True


def get_current_order():
    """Lấy danh sách món đã đặt (list dict)."""
    return CURRENT_ORDER


# Test nhanh
if __name__ == "__main__":
    print("Menu hiện có:", list_menu_items())
    pho_bo = find_item_by_tokens(["phở", "bò"])
    print("Tìm theo tokens [\"phở\",\"bò\"]:", pho_bo)

    add_to_order(1, 2)  # 2 phở bò
    add_to_order(9, 1)  # 1 trà sữa
    print("Đơn hàng hiện tại:", get_current_order())
