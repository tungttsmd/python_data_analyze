import re

def process(row, cfg):

    # ===== Chuẩn bị counter =====
    # Nếu chưa có counter, khởi tạo
    if "counter" not in cfg:
        cfg["counter"] = 1

    # ===== 1) Kiểm tra input =====
    if not isinstance(row, list) or len(row) < 2:
        return None

    raw_device = str(row[0]).strip()   # đây mới là số máy thật
    desc       = str(row[1]).strip()

    if not raw_device or not desc:
        return None

    # ===== 2) Sinh ID tự tăng =====
    current_id = cfg["counter"]
    cfg["counter"] += 1

    # ===== 3) Chuẩn hóa text =====
    text = desc.lower()
    text = re.sub(r"\s+", " ", text)

    # Chuẩn Unicode
    text = (text.replace("nguồn", "nguon")
                 .replace("nguồn", "nguon")
                 .replace("ngùồn", "nguon")
                 .replace("cỏ", "co"))
    # -----------------------------------------
    # MAINBOARD (LOGIC CHUẨN)
    # -----------------------------------------
    m_main = None

    # List các model hợp lệ
    KNOWN_MODELS = [
        "tf", "tfq", "f8d", "bd4", "oem", "16d",
        "x99", "x10", "x10x99", "x99-16d"
    ]

    # Regex lấy phần sau chữ "main"
    mm = re.search(r"\bmain\s+([^,]+)", text, flags=re.I)
    if mm:
        found = mm.group(1).strip().lower()

        # Kiểm tra xem found có chứa model hay không
        found_compact = found.replace(" ", "")
        has_model = any(model in found_compact for model in KNOWN_MODELS)

        # CASE: "main đơn + không có model" => HD4
        if (found in ["don", "đơn"]) and not has_model:
            m_main = "hd4"

        # CASE: "main đơn tfq" => lấy tfq, không HD4
        elif found.startswith(("don ", "đơn ")):
            # Lấy phần model sau chữ "đơn"
            parts = found.split(" ", 1)
            if len(parts) > 1:
                m_main = parts[1].strip()
            else:
                m_main = "hd4"  # fallback

        # CASE: main + model rõ ràng
        else:
            m_main = found

    else:
        # Không detect được "main ..." thì m_main giữ nguyên = None
        m_main = None



    # -----------------------------------------
    # CHIP
    # -----------------------------------------
    m_chip = None
    mm = re.search(r"\bchip\s+([^,]+)", text, flags=re.I)
    if mm:
        m_chip = mm.group(1)

    # -----------------------------------------
    # VGA
    # -----------------------------------------
    m_vga = None
    mm = re.search(r"\bvga\s+([^,]+)", text, flags=re.I)
    if mm:
        m_vga = mm.group(1).replace("g ", "g").strip()

    # -----------------------------------------
    # RAM
    # -----------------------------------------
    m_ram = None
    m_ram_detail = None

    mm = re.search(r"ram\s*([0-9]+)\s*\(([^)]*)\)", text)
    if mm:
        m_ram = mm.group(1)
        m_ram_detail = mm.group(2).strip()
    else:
        mm2 = re.search(r"ram\s*([0-9]+)", text)
        if mm2:
            m_ram = mm2.group(1)

    # -----------------------------------------
    # DISK
    # -----------------------------------------
    m_disk = None
    mm = re.search(r"\bdisk\s+([^,]+)", text, flags=re.I)
    if mm:
        m_disk = mm.group(1).replace("tb", "t")

    # -----------------------------------------
    # PSU
    # -----------------------------------------
    m_psu = None
    mm = re.search(r"\bnguon\s+([^,]+)", text, flags=re.I)
    if mm:
        m_psu = mm.group(1).strip()

    # ===== TRẢ KẾT QUẢ =====
    return {
        "id": current_id,      # id = counter
        "device": raw_device,  # device = row[0] thật

        "main": normalize_main(m_main),
        "chip": m_chip,
        "vga": m_vga,
        "ram": m_ram,
        "ram_detail": m_ram_detail,
        "disk": m_disk,
        "psu": m_psu,

        "desc_raw": desc
    }
def normalize_main(name: str) -> str:
    if not name:
        return None
    
    t = name.lower().strip()

    # Remove extra spaces
    t = t.replace("  ", " ").replace("   ", " ")
    t = t.replace("_", " ")

    # --- GOM NHÓM X10 X99-16D ---
    # Các dạng như: x10x99-16d, x10 x99 16d, x10x99 16d, x10 x99-16d
    if "x10" in t and ("x99" in t):
        return "x10x99-16d"

    # --- GOM NHÓM X99 F8D ---
    if "f8d" in t or "f 8 d" in t.replace("-", " "):
        return "f8d"

    # --- GOM NHÓM X99 OEM ---
    if "oem" in t:
        return "oem"

    # --- GOM HD4 ---
    if "hd4" in t or t == "h d 4".replace(" ", ""):
        return "hd4"

    # --- GOM H81 ---
    if "h81" in t:
        return "h81"

    # Nếu không match gì → trả lại nguyên bản
    return name

def normalize_main(name: str) -> str:
    if not name:
        return None
    
    t = name.lower().strip()
    t = t.replace("  ", " ").replace("   ", " ")
    t = t.replace("_", " ")

    # --- X10 X99-16D ---
    if "x10" in t and ("x99" in t):
        return "x10x99-16d"

    # --- X99 F8D ---
    if "f8d" in t:
        return "f8d"

    # --- X99 TF / TFQ ---
    if t in ["tf", "tfq"]:
        return t           # giữ nguyên tf / tfq

    # --- X99 OEM ---
    if "oem" in t:
        return "oem"

    # --- HD4 ---
    if "hd4" in t:
        return "hd4"

    # --- H81 ---
    if "h81" in t:
        return "h81"

    return name
