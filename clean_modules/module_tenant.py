def process(row, cfg):
    """
    Làm sạch 1 row JSON dạng:
        [username, alias, devices, password, hour, date]
    Trả về expired_at dạng:
        "2024-11-14 18:30"
    """

    # Chuẩn bị counter (ID)
    if "counter" not in cfg:
        cfg["counter"] = 1

    # Row phải là list
    if not isinstance(row, list):
        return None

    # Đảm bảo đủ 6 phần tử
    while len(row) < 6:
        row.append(None)

    username = (row[0] or "").strip()
    alias    = (row[1] or "").strip()
    devices  = (row[2] or "").strip()
    password = (row[3] or "").strip()
    hour     = (row[4] or "").strip()
    date     = (row[5] or "").strip()

    # 1) Loại dòng trống
    if username == "" and alias == "":
        return None

    # 2) Parse devices
    devices_list = [
        d.strip() for d in devices.split(",")
        if d and d.strip() != ""
    ] if devices else []

    # 3) Password rỗng => None
    if password == "":
        password = None

    # -----------------------------
    # 4) Convert expired_at
    # -----------------------------
    expired_at = None

    if hour and date:
        # date dạng "14.11" → day=14, month=11
        parts = date.split(".")
        if len(parts) == 2:
            day = parts[0].zfill(2)
            month = parts[1].zfill(2)

            year = cfg.get("default_year", "2024")  # đặt năm mặc định ở cfg

            expired_at = f"{year}-{month}-{day} {hour}"

    # -----------------------------
    # 5) Sinh ID auto tăng
    # -----------------------------
    assigned_id = cfg["counter"]
    cfg["counter"] += 1

    # -----------------------------
    # 6) Trả output sạch
    # -----------------------------
    return {
        "id": assigned_id,
        "username": username or None,
        "alias": alias or None,
        "password": password,
        "devices": devices_list,
        "expired_at": expired_at
    }
