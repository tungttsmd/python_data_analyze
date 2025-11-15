def process(row, cfg):
    """
    Làm sạch row dạng:
        [username, alias, devices, password]

    Quy tắc:
    - Nếu password là 'cho thuê', 'tự chạy', 'tụ chạy', 'cho thue' ... => password = ""
    - devices tách bằng dấu ,
    - id tự tăng
    """

    # -----------------------------
    # Chuẩn bị counter (ID)
    # -----------------------------
    if "counter" not in cfg:
        cfg["counter"] = 1

    # Row phải là list
    if not isinstance(row, list):
        return None

    # Đảm bảo đủ 4 phần tử
    while len(row) < 4:
        row.append("")

    username = (row[0] or "").strip()
    alias    = (row[1] or "").strip()
    devices  = (row[2] or "").strip()
    password = (row[3] or "").strip().lower()

    # -----------------------------
    # 1) Loại dòng trống hoàn toàn
    # -----------------------------
    if username == "" and alias == "":
        return None

    # -----------------------------
    # 2) Xử lý devices "1,2,3"
    # -----------------------------
    if devices:
        devices_list = [
            d.strip()
            for d in devices.split(",")
            if d.strip() != ""
        ]
    else:
        devices_list = []

    # -----------------------------
    # 3) Xử lý password tiếng Việt
    # -----------------------------
    pw_bad = ["tự chạy", "cho thuê", "cho thue", "tự chạy", "tụ chạy", "tự chạy", "tự chạy"]

    if password in pw_bad:
        password = ""
    else:
        password = row[3].strip()

    # -----------------------------
    # 4) ID tự tăng
    # -----------------------------
    assigned_id = cfg["counter"]
    cfg["counter"] += 1

    # -----------------------------
    # 5) Output
    # -----------------------------
    return {
        "id": assigned_id,
        "username": username or "",
        "alias": alias or "",
        "devices": devices_list,
        "password": password
    }
