import json
import os
import sys
import importlib
from colorama import init, Fore, Style

# Init color
init(autoreset=True)

class Colors:
    HEADER = Fore.CYAN + Style.BRIGHT
    SUCCESS = Fore.GREEN + Style.BRIGHT
    WARNING = Fore.YELLOW + Style.BRIGHT
    ERROR = Fore.RED + Style.BRIGHT
    INFO = Fore.BLUE + Style.BRIGHT

def print_success(msg): print(f"{Colors.SUCCESS}✓ {msg}")
def print_error(msg): print(f"{Colors.ERROR}✗ {msg}")
def print_warning(msg): print(f"{Colors.WARNING}⚠ {msg}")
def print_info(msg): print(f"{Colors.INFO}ℹ {msg}")

def print_header(title):
    print(f"\n{Colors.HEADER}{'='*70}")
    print(f"{title:^70}")
    print(f"{'='*70}{Style.RESET_ALL}")

# -----------------------------------------------------------
# LOAD CONFIG
# -----------------------------------------------------------

def load_config(path="configs.json"):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print_error(f"Lỗi đọc config: {e}")
        sys.exit(1)

# -----------------------------------------------------------
# LOAD JSON
# -----------------------------------------------------------

def load_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print_error(f"Lỗi đọc JSON '{path}': {e}")
        return []

# -----------------------------------------------------------
# PROCESS MODULE
# -----------------------------------------------------------

def process_with_module(data, module_name):
    print_info(f"Tải module: {module_name}")
    mod = importlib.import_module(f"clean_modules.module_{module_name}")

    cleaned = []
    removed = 0
    cfg = {}

    for row in data:
        new_row = mod.process(row, cfg)
        if new_row is None:
            removed += 1
        else:
            cleaned.append(new_row)

    print_success(f"Giữ {len(cleaned)} — Bỏ {removed}")
    return cleaned

# -----------------------------------------------------------
# SAVE OUTPUT
# -----------------------------------------------------------

def save_output(data, out_path):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print_success(f"Đã lưu: {out_path}")

# -----------------------------------------------------------
# AUTO MENU (from sheet_info)
# -----------------------------------------------------------

def auto_menu(sheet_info):
    print_header("CHỌN SHEET ĐỂ LÀM SẠCH")

    # 0 – Thoát
    print(f"{Colors.WARNING}0. Thoát chương trình{Style.RESET_ALL}")

    # 1 – Chạy tất cả
    print(f"{Colors.INFO}1. Chạy TẤT CẢ sheets{Style.RESET_ALL}")

    # Auto sinh menu theo config
    ordered_keys = sorted(sheet_info.keys(), key=lambda x: int(x))

    # Bắt đầu từ số 2
    start_index = 2
    key_map = {}

    for key in ordered_keys:
        sheet_name = sheet_info[key]["sheet_name"]
        print(f"{Colors.INFO}{start_index}. {sheet_name}{Style.RESET_ALL}")
        key_map[str(start_index)] = key
        start_index += 1

    # Input loop
    while True:
        choice = input("\nNhập số: ").strip()

        # EXIT
        if choice == "0":
            print_success("Thoát chương trình.")
            sys.exit(0)

        # RUN ALL
        if choice == "1":
            return "ALL"

        # RUN 1 sheet theo key_map
        if choice in key_map:
            return key_map[choice]

        print_warning("Sai số, nhập lại!")

# -----------------------------------------------------------
# PROCESS ONE SHEET
# -----------------------------------------------------------

def process_sheet(sheet_info_entry):
    name = sheet_info_entry["sheet_name"]
    output_file = sheet_info_entry["read_rules"]["output_file"]
    clean_file = sheet_info_entry["read_rules"]["clean_file"]

    print_header(f"ĐANG XỬ LÝ: {name}")

    raw = load_json(output_file)

    # lấy module
    module_map = sheet_info_entry["clean_config"]["module_map"]
    module_name = list(module_map.values())[0]  # luôn 1 module

    cleaned = process_with_module(raw, module_name)

    save_output(cleaned, clean_file)


# -----------------------------------------------------------
# MAIN
# -----------------------------------------------------------

def main():
    print_header("AUTO CLEAN — MULTI MODULE")

    cfg = load_config()
    sheet_info = cfg["sheet_info"]

    choice = auto_menu(sheet_info)

    if choice == "ALL":
        for key in sorted(sheet_info.keys(), key=lambda x: int(x)):
            process_sheet(sheet_info[key])
    else:
        process_sheet(sheet_info[choice])

    print_header("HOÀN TẤT")
    print_success("Dọn sạch 100% thành công!")

# -----------------------------------------------------------
# RUN
# -----------------------------------------------------------

if __name__ == "__main__":
    main()
