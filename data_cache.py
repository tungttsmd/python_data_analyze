import redis
import json
import os
import subprocess
import time
import sys
from colorama import init, Fore, Style, Back
import glob
from redis.exceptions import ConnectionError

# Initialize colorama
init()

# Đọc cấu hình từ file config.json
def load_config():
    with open("configs.json", "r", encoding="utf-8") as file:
        return json.load(file)

# Cấu hình Redis từ file config
config = load_config()
REDIS_CONFIG = config["redis"]["redis_config"]
PREFIX_CACHE_KEY_NAME = config["redis"]["prefix_cache_key_name"]
CACHE_FILES = config["redis"]["file_paths"]
REDIS_SERVER_PATH = config["redis"]["redis_server_path"]

# Kiểm tra và kết nối tới Redis
def connect_to_redis():
    try:
        r = redis.Redis(
            host=REDIS_CONFIG["host"],
            port=REDIS_CONFIG["port"],
            db=REDIS_CONFIG["db"],
            password=REDIS_CONFIG["password"]
        )
        r.ping()
        print_success("Kết nối Redis thành công!")
        return r
    except ConnectionError:
        print_error("Không thể kết nối tới Redis. Thử khởi động redis...")
        return None

# Hàm khởi động Redis nếu chưa bật
def start_redis():
    try:
        print(f"{Fore.YELLOW}Đang khởi động Redis (ẩn nền)...{Style.RESET_ALL}")

        redis_exe = f'"{REDIS_SERVER_PATH}.exe"'

        # Chạy Redis ở chế độ không cửa sổ + tách tiến trình
        cmd = f'powershell -WindowStyle Hidden -Command "Start-Process {redis_exe} -WindowStyle Hidden"'

        os.system(cmd)

        print_success("Redis đã được khởi động ẩn hoàn toàn!")
        return True
    except Exception as e:
        print_error(f"Lỗi khi khởi động Redis: {e}")
        return False

# Hàm làm sạch dữ liệu trong Redis
def clean_redis_data(redis_client):
    try:
        redis_client.flushdb()
        print_success("Đã xóa toàn bộ dữ liệu trong Redis!")
    except Exception as e:
        print_error(f"Đã xảy ra lỗi khi làm sạch Redis: {e}")

# Hàm đẩy dữ liệu vào Redis với TTL tùy chỉnh
def push_data_to_redis(redis_client, data, key, ttl=60):
    try:
        redis_client.setex(key, ttl, json.dumps(data))
        print_success("Đã đẩy dữ liệu vào Redis")
        print(f"   • Key: {Fore.CYAN}{key}{Style.RESET_ALL}")
        print(f"   • TTL: {Fore.YELLOW}{ttl} giây{Style.RESET_ALL}")
    except Exception as e:
        print_error(f"Đã xảy ra lỗi khi đẩy dữ liệu vào Redis: {e}")

# Hàm đọc và xử lý dữ liệu từ các file
def process_files_and_push_to_redis(file_paths, redis_client, prefix_key_name, ttl=60):
    for file_path in file_paths:
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
                dir_path = os.path.dirname(file_path)
                key = f"{prefix_key_name}:{dir_path}:{os.path.basename(file_path).replace(".", "_")}"
                push_data_to_redis(redis_client, data, key, ttl)
        else:
            print_error(f"Không tìm thấy file: {file_path}")

# Lấy các file cần xử lý từ cấu hình
def get_files_to_process(cache_files):
    import glob
    file_paths = []
    
    for file_pattern in cache_files:
        # Handle wildcard patterns
        if '*' in file_pattern or '?' in file_pattern:
            matched_files = glob.glob(file_pattern)
            if not matched_files:
                print_warning(f"No files found matching pattern: {file_pattern}")
            file_paths.extend(matched_files)
        else:
            # Regular file path
            if os.path.exists(file_pattern):
                file_paths.append(file_pattern)
            else:
                print_warning(f"File not found: {file_pattern}")
    
    # Remove duplicates while preserving order
    seen = set()
    unique_file_paths = []
    for path in file_paths:
        if path not in seen:
            seen.add(path)
            unique_file_paths.append(path)
    
    return unique_file_paths

def print_header(text, width=50, color=Fore.CYAN):
    """Print a formatted header with centered text"""
    print(f"\n{color}{'━' * width}")
    print(f"{text:^{width}}")
    print(f"{'━' * width}{Style.RESET_ALL}")

def print_menu_item(number, text, color=Fore.WHITE):
    """Print a menu item with consistent formatting"""
    print(f"{Fore.YELLOW}[{number}]{Style.RESET_ALL} {color}{text}{Style.RESET_ALL}")

def print_success(msg):
    """Print a success message"""
    print(f"{Fore.GREEN}✓ {msg}{Style.RESET_ALL}")

def print_error(msg):
    """Print an error message"""
    print(f"{Fore.RED}Error: {msg}{Style.RESET_ALL}")

def print_warning(msg):
    """Print a warning message"""
    print(f"{Fore.YELLOW}Warning: {msg}{Style.RESET_ALL}")

# Menu để lựa chọn các chức năng
def show_menu():
    # Clear screen
    os.system('cls' if os.name == 'nt' else 'clear')
    
    # Print header with app name
    print_header(f"{Fore.CYAN}QUẢN LÝ CACHE REDIS{Style.RESET_ALL}", 50, Fore.CYAN)
    
    # Print menu options
    print_menu_item("1", "Đẩy cache")
    print_menu_item("2", "Xoá toàn bộ cache")
    print_menu_item("3", "Đẩy cache với TTL tùy chỉnh")
    print_menu_item("0", "Thoát")
    
    # Print footer
    print(f"\n{Fore.LIGHTBLACK_EX}{'─' * 50}{Style.RESET_ALL}")
    
    # Get user input with styling
    choice = input(f"{Fore.YELLOW}Lựa chọn: {Style.RESET_ALL}")
    return choice

# Main function
def main():
    while True:
        choice = show_menu()
        
        if choice == '0':
            print("\n" + " "*10 + "Cảm ơn bạn đã sử dụng dịch vụ!")
            print(" "*15 + "Chương trình đã được đóng." + "\n")
            break

        # Kiểm tra và kết nối Redis nếu chưa kết nối
        redis_client = connect_to_redis()
        if redis_client is None:
            if not start_redis():
                print_error("Không thể khởi động Redis. Kết thúc chương trình.")
                break
            time.sleep(5)  # Chờ Redis khởi động hoàn toàn

        redis_client = connect_to_redis()

        # Chức năng 1: Đẩy cache
        if choice == '1':
            file_paths = get_files_to_process(CACHE_FILES)
            process_files_and_push_to_redis(file_paths, redis_client, PREFIX_CACHE_KEY_NAME)
        
        # Chức năng 2: Xoá cache
        elif choice == '2':
            clean_redis_data(redis_client)
        
        # Chức năng 3: Đẩy cache với TTL tùy chỉnh
        elif choice == '3':
            ttl = input("Nhập TTL (giây): ")
            try:
                ttl = int(ttl)
                file_paths = get_files_to_process(CACHE_FILES)
                process_files_and_push_to_redis(file_paths, redis_client, PREFIX_CACHE_KEY_NAME, ttl)
            except ValueError:
                print_error("Lỗi: TTL phải là một số nguyên dương.")

        # Nếu chọn lựa chọn không hợp lệ
        else:
            print_error("Lựa chọn không hợp lệ, vui lòng thử lại!")
            time.sleep(1)  # Pause to let user read the error message

if __name__ == "__main__":
    main()
