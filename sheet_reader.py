import os
import sys
import csv
import json
import time
import requests
from io import StringIO
from colorama import init, Fore, Back, Style

# Khởi tạo colorama
init(autoreset=True)
CONFIGS_FILE = 'configs.json'

# Định nghĩa các màu sắc
class Colors:
    HEADER = Fore.CYAN + Style.BRIGHT
    SUCCESS = Fore.GREEN + Style.BRIGHT
    WARNING = Fore.YELLOW + Style.BRIGHT
    ERROR = Fore.RED + Style.BRIGHT
    INFO = Fore.BLUE + Style.BRIGHT
    MENU = Fore.MAGENTA + Style.BRIGHT
    RESET = Style.RESET_ALL

# Hàm in tiêu đề
def print_header(text, width=60, color=Colors.HEADER):
    print(f"\n{color}{'=' * width}")
    print(f"{text:^{width}}")
    print(f"{'=' * width}{Style.RESET_ALL}")

def print_success(msg):
    print(f"{Colors.SUCCESS}✓ {msg}{Style.RESET_ALL}")

def print_error(msg):
    print(f"{Colors.ERROR}✗ {msg}{Style.RESET_ALL}")

def print_warning(msg):
    print(f"{Colors.WARNING}⚠ {msg}{Style.RESET_ALL}")

def print_info(msg):
    print(f"{Colors.INFO}ℹ {msg}{Style.RESET_ALL}")

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

# Đọc cấu hình và sheet info từ CONFIGS_FILE
def load_configs():
    try:
        with open(CONFIGS_FILE, 'r', encoding='utf-8') as file:
            return json.load(file)
    except FileNotFoundError:
        print_error(f"Không tìm thấy file cấu hình: {CONFIGS_FILE}")
        sys.exit(1)
    except json.JSONDecodeError:
        print_error(f"Lỗi định dạng file cấu hình: {CONFIGS_FILE}")
        sys.exit(1)

# Chuyển cột A -> 0, B -> 1, C -> 2,...
def column_to_index(column_name):
    column_name = column_name.strip().upper()
    if not column_name.isalpha() or len(column_name) > 1:
        raise ValueError("Tên cột chỉ có thể là một ký tự chữ cái, ví dụ 'A', 'B', 'C'...")
    return ord(column_name) - ord('A')

# Lưu cấu hình vào file JSON
def save_configs_to_file(configs):
    with open(CONFIGS_FILE, 'w', encoding='utf-8') as file:
        json.dump(configs, file, indent=4, ensure_ascii=False)
    print(Fore.GREEN + f"Cấu hình đã được lưu vào CONFIGS_FILE")

# Hàm kiểm tra điều kiện dừng
def check_stop_condition(row, sheet_name, stop_conditions):
    for condition in stop_conditions:
        if condition == "empty_column_B":
            # Kiểm tra cột B (tức là index 1)
            if not row[1].strip():
                return True
        elif any(condition in cell for cell in row):
            return True
    return False

# Hàm xử lý dữ liệu từ sheet
def process_sheet(sheet_name, configs, choice):
    clear_screen()
    print_header(f"ĐANG XỬ LÝ SHEET: {sheet_name.upper()}")
    
    start_time = time.time()
    print_info(f"Bắt đầu xử lý dữ liệu từ sheet '{sheet_name}'...")

    # Lấy cấu hình cho sheet cần đọc
    sheet_details = configs["sheet_info"][choice]
    
    if not sheet_details:
        print(Fore.RED + "Sheet không hợp lệ!")
        return

    # Lấy read_rules từ sheet_details
    sheet_configs = sheet_details["read_rules"]
    
    # Các cột cần đọc được xác định trong `read_rules`
    start_columns = sheet_configs["start_columns"]  # Cột bắt đầu
    start_row = sheet_configs["start_row"]          # Hàng bắt đầu
    end_conditions = sheet_configs["end_conditions"]  # Điều kiện dừng
    output_file = sheet_configs["output_file"]  # Tên file xuất ra
    gid = sheet_details["gid"]
    sheet_id = sheet_details["id"]

    print_info(f"Đang kết nối tới Google Sheets...")
    print(f"   • Sheet ID: {Colors.INFO}{sheet_id}{Style.RESET_ALL}")
    print(f"   • GID: {Colors.INFO}{gid}{Style.RESET_ALL}")
    print(f"   • Cột bắt đầu: {Colors.INFO}{', '.join(start_columns)}{Style.RESET_ALL}")
    print(f"   • Hàng bắt đầu: {Colors.INFO}{start_row}{Style.RESET_ALL}")
    print(f"   • File xuất: {Colors.INFO}{output_file}{Style.RESET_ALL}")
    
    print("\n" + "-"*60)
    print_info("Đang tải dữ liệu...")

    # ---- DOWNLOAD CSV ----
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"

    response = requests.get(url)
    response.encoding = "utf-8"

    f = StringIO(response.text)
    reader = csv.reader(f)

    # Hiển thị thông tin dữ liệu
    print("\n" + "-"*60)
    print_info(f"Đã tải thành công dữ liệu từ sheet '{sheet_name}'")

    data = []
    last_valid_row = None  # Biến để lưu lại dòng hợp lệ trước khi gặp điều kiện dừng

    # Bỏ qua các dòng trước hàng bắt đầu
    for i, row in enumerate(reader):
        # Bỏ qua các hàng trước hàng bắt đầu
        if i < start_row - 1:
            continue

        # Đọc dữ liệu từ các cột cần thiết được chỉ định trong start_columns
        row_data = []
        for column in start_columns:
            column_index = column_to_index(column)  # Chuyển tên cột thành chỉ mục

            # Kiểm tra và lấy dữ liệu từ cột đó
            if column_index < len(row):
                column_data = row[column_index].strip()  # Lấy dữ liệu từ cột
            else:
                column_data = ""  # Giá trị mặc định khi thiếu dữ liệu (rỗng)

            row_data.append(column_data)

        # Nếu có dữ liệu hợp lệ, thêm vào danh sách data
        if row_data:
            last_valid_row = row_data  # Lưu lại dòng hợp lệ
            data.append(row_data)

        # Kiểm tra điều kiện dừng
        if check_stop_condition(row, sheet_name, end_conditions):
            print_warning(f"Đã gặp điều kiện dừng. Đã xử lý {len(data)} dòng dữ liệu.")
            if last_valid_row:  # Nếu có dòng hợp lệ trước đó, xóa dòng cuối cùng
                data.remove(last_valid_row)
                print_warning("Đã xóa dòng cuối cùng vì chứa điều kiện dừng.")
            break

    # Lưu dữ liệu ra file JSON
    save_json_to_file(data, output_file)
    
    # Tính thời gian thực thi
    end_time = time.time()
    execution_time = end_time - start_time
    
    print("\n" + "-"*60)
    print_success(f"Hoàn thành xử lý sheet '{sheet_name}' trong {execution_time:.2f} giây")

# Hàm lưu dữ liệu ra file JSON
def save_json_to_file(data, filename="output.json"):
    try:
        # Tạo thư mục nếu chưa tồn tại
        os.makedirs(os.path.dirname(os.path.abspath(filename)), exist_ok=True)
        
        # Lưu dữ liệu vào file
        with open(filename, 'w', encoding='utf-8') as file:
            json.dump(data, file, indent=4, ensure_ascii=False)
            
        # Lấy thông tin file
        file_size = os.path.getsize(filename) / 1024  # Kích thước file tính bằng KB
        file_path = os.path.abspath(filename)
        
        print_success(f"Đã lưu thành công dữ liệu vào file:")
        print(f"   • Đường dẫn: {Colors.INFO}{file_path}{Style.RESET_ALL}")
        print(f"   • Kích thước: {Colors.INFO}{file_size:.2f} KB{Style.RESET_ALL}")
        print(f"   • Số bản ghi: {Colors.INFO}{len(data)}{Style.RESET_ALL}")
        
    except Exception as e:
        print_error(f"Lỗi khi lưu file: {str(e)}")
        sys.exit(1)

def show_sheet_menu(sheet_info):
    clear_screen()
    print_header("TRÌNH ĐỌC DỮ LIỆU TỪ GOOGLE SHEETS")
    
    print(f"{Colors.MENU}Danh sách sheet có sẵn:{Style.RESET_ALL}")
    
    # Hiển thị danh sách sheet từ 'sheet_info'
    for key, sheet in sheet_info.items():
        print(f"  {Colors.INFO}[{key}]{Style.RESET_ALL} {sheet['sheet_name']}")
    
    print(f"  {Colors.INFO}[0]{Style.RESET_ALL} Thoát chương trình")
    print(f"{'-'*60}")
    
    while True:
        choice = input(f"{Colors.MENU}Lựa chọn: {Style.RESET_ALL}").strip()
        
        if choice == '0':
            print("\n" + " "*15 + "Cảm ơn bạn đã sử dụng chương trình!")
            print(" "*20 + "Chương trình đã được đóng." + "\n")
            sys.exit(0)
        elif choice in sheet_info:
            return choice
        else:
            print_error("Lựa chọn không hợp lệ. Vui lòng thử lại!")
            time.sleep(1)
            clear_screen()
            show_sheet_menu(sheet_info)

# Hàm chính để gọi các hàm trên
def main():
    try:
        # Đọc cấu hình từ CONFIGS_FILE
        configs = load_configs()
        sheet_info = configs.get("sheet_info", {})
        
        if not sheet_info:
            print_error("Không tìm thấy thông tin sheet trong cấu hình!")
            sys.exit(1)
            
        # Hiển thị menu và chọn sheet
        choice = show_sheet_menu(sheet_info)
        
        # Xử lý sheet được chọn
        sheet_name = sheet_info[choice]['sheet_name']
        process_sheet(sheet_name, configs, choice)
        
    except KeyboardInterrupt:
        print("\n\n" + " "*15 + "Chương trình đã bị dừng bởi người dùng.")
        sys.exit(0)
    except Exception as e:
        print_error(f"Đã xảy ra lỗi không mong muốn: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
