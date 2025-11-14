import json
import os
from typing import Set, Union, List, Dict, Any


def get_tenant_devices(file_path: str) -> Set[int]:
    """
    Đọc file tenant.cleaned.json và trả về SET các devices (unique, int)
    """
    
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File không tồn tại: {file_path}")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    devices = set()
    for item in data:
        for dev in item.get("devices", []):
            cleaned = ''.join(ch for ch in str(dev) if ch.isdigit())
            if cleaned:
                devices.add(int(cleaned))
    return devices


def get_buyer_devices(file_path: str) -> Set[int]:
    """
    Đọc file buyer.cleaned.json và trả về SET các devices (unique, int)
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File không tồn tại: {file_path}")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    devices = set()
    for item in data:
        for dev in item.get("devices", []):
            cleaned = ''.join(ch for ch in str(dev) if ch.isdigit())
            if cleaned:
                devices.add(int(cleaned))
    return devices


def get_exist_device(file_path: str) -> Set[int]:
    """
    Đọc file device.cleaned.json và trả về SET các device_id (unique, int)
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File không tồn tại: {file_path}")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    devices = set()
    for item in data:
        device_id = str(item.get("device", "")).strip() 
        cleaned = ''.join(ch for ch in device_id if ch.isdigit()) 
        if cleaned and len(cleaned) >= 3:
            devices.add(int(cleaned))
    return devices


def get_all_devices(tenant_file: str, buyer_file: str, device_file: str) -> Dict[str, Set[int]]:
    """
    Lấy tất cả devices từ cả 3 nguồn dữ liệu
    Trả về dict chứa các set device IDs từ từng nguồn và tổng hợp
    """
    result = {
        'tenant_devices': set(),
        'buyer_devices': set(),
        'exist_devices': set(),
        'all_devices': set()
    }
    
    try:
        result['tenant_devices'] = get_tenant_devices(tenant_file)
        result['buyer_devices'] = get_buyer_devices(buyer_file)
        result['exist_devices'] = get_exist_device(device_file)
        
        # Tổng hợp tất cả devices
        result['all_devices'] = (
            result['tenant_devices'] | 
            result['buyer_devices'] | 
            result['exist_devices']
        )
    except Exception as e:
        print(f"Lỗi khi đọc dữ liệu: {e}")
    
    return result


def create_device_login_list(tenant_file: str, buyer_file: str, output_path: str) -> None:
    """
    Tạo file danh sách đăng nhập thiết bị với mật khẩu tương ứng
    """
    
    def load_devices_with_password(file_path: str) -> Dict[int, str]:
        """Đọc file và trả về dict {device_id: password}"""
        if not os.path.exists(file_path):
            print(f"Warning: File không tồn tại: {file_path}")
            return {}
            
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        result = {}
        for item in data:
            password = str(item.get("password", "")).strip()
            for dev in item.get("devices", []):
                cleaned = ''.join(ch for ch in str(dev) if ch.isdigit())
                if cleaned:
                    device_id = int(cleaned)
                    result[device_id] = password
        return result

    # Tạo thư mục nếu chưa tồn tại
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Lấy dữ liệu từ cả hai nguồn
    tenant_devices = load_devices_with_password(tenant_file)
    buyer_devices = load_devices_with_password(buyer_file)
    
    # Kết hợp dữ liệu, ưu tiên mật khẩu từ buyer nếu trùng
    all_devices = {**tenant_devices, **buyer_devices}
    
    # Sắp xếp theo device_id
    sorted_devices = dict(sorted(all_devices.items()))
    
    # Tạo danh sách kết quả
    result = [{"device": str(dev), "password": pwd} for dev, pwd in sorted_devices.items()]
    
    # Lưu vào file
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print(f"Đã lưu thông tin đăng nhập cho {len(result)} thiết bị vào {output_path}")


def save_to_json(data: set, output_path: str) -> None:
    """Lưu dữ liệu dạng set vào file JSON"""
    # Tạo thư mục nếu chưa tồn tại
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Chuyển set sang list để có thể lưu dưới dạng JSON
    data_list = sorted(list(data))
    
    # Lưu vào file
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data_list, f, indent=2, ensure_ascii=False)
    print(f"Đã lưu {len(data_list)} thiết bị vào {output_path}")


def analyze_device_states(exist_devices: Set[int], 
                        tenant_devices: Set[int], 
                        buyer_devices: Set[int]) -> Dict[str, List[int]]:
    """
    Phân loại trạng thái thiết bị dựa trên danh sách tenant và buyer
    
    Args:
        exist_devices: Tập hợp các ID thiết bị cần phân loại
        tenant_devices: Tập hợp các ID thiết bị từ tenant (đang cho thuê)
        buyer_devices: Tập hợp các ID thiết bị từ buyer (đã bán)
        
    Returns:
        Dict chứa danh sách ID thiết bị theo từng trạng thái:
        - owned: Thiết bị đã bán (có trong buyer)
        - leased: Thiết bị đang cho thuê (có trong tenant)
        - available: Thiết bị sẵn sàng (có trong device nhưng không có trong tenant và buyer)
        - invalid: Thiết bị không hợp lệ (không có trong danh sách device)
        - conflict: Thiết bị có trong cả tenant và buyer
    """
    result = {
        'owned': [],
        'leased': [],
        'available': [],
        'invalid': [],
        'conflict': []
    }
    
    # Tạo set chứa tất cả các device hợp lệ
    valid_devices = set(exist_devices)
    
    # Kiểm tra từng thiết bị
    all_devices = tenant_devices.union(buyer_devices).union(exist_devices)
    
    for device in sorted(all_devices):
        if device not in valid_devices:
            result['invalid'].append(device)
        elif device in buyer_devices:
            result['owned'].append(device)
        elif device in tenant_devices:
            result['leased'].append(device)
        elif device in buyer_devices and device in tenant_devices:
            result['conflict'].append(device)
        else:
            result['available'].append(device)
            
    return result


if __name__ == "__main__":
    # Đường dẫn tới các file dữ liệu
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    
    # Đường dẫn input
    tenant_file = os.path.join(BASE_DIR, "clean_done", "tenant.cleaned.json")
    buyer_file = os.path.join(BASE_DIR, "clean_done", "buyer.cleaned.json")
    device_file = os.path.join(BASE_DIR, "clean_done", "device.cleaned.json")
    
    # Đường dẫn output
    output_dir = os.path.join(BASE_DIR, "list_data")
    tenant_output = os.path.join(output_dir, "tenant.list.json")
    buyer_output = os.path.join(output_dir, "buyer.list.json")
    device_output = os.path.join(output_dir, "device.list.json")
    device_login_output = os.path.join(output_dir, "device_login.list.json")
    
    # Lấy dữ liệu
    devices_data = get_all_devices(tenant_file, buyer_file, device_file)
    tenant_devices = devices_data['tenant_devices']
    buyer_devices = devices_data['buyer_devices']
    exist_devices = devices_data['exist_devices']
    
    # Tạo và lưu danh sách đăng nhập thiết bị trước
    print("\nĐang tạo danh sách đăng nhập thiết bị...")
    try:
        create_device_login_list(tenant_file, buyer_file, device_login_output)
        print(f"Đã tạo file đăng nhập tại: {device_login_output}")
    except Exception as e:
        print(f"Lỗi khi tạo danh sách đăng nhập: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # Lưu các file dữ liệu khác
    save_to_json(tenant_devices, tenant_output)
    save_to_json(buyer_devices, buyer_output)
    save_to_json(exist_devices, device_output)
    
    # Phân tích trạng thái thiết bị
    device_states = analyze_device_states(exist_devices, tenant_devices, buyer_devices)
    
    # Lưu kết quả phân tích
    states_output = os.path.join(output_dir, "device_states.list.json")
    with open(states_output, 'w', encoding='utf-8') as f:
        json.dump(device_states, f, indent=2, ensure_ascii=False)
    
    # In thông tin thống kê
    print("\n===== THỐNG KÊ THIẾT BỊ =====")
    print(f"Tổng số thiết bị duy nhất: {len(exist_devices)}")
    print(f"- Đang cho thuê (leased): {len(device_states['leased'])}")
    print(f"- Đã bán (owned): {len(device_states['owned'])}")
    print(f"- Có sẵn (available): {len(device_states['available'])}")
    print(f"- Không hợp lệ (invalid): {len(device_states['invalid'])}")
    
    # In danh sách chi tiết
    print("\n===== CHI TIẾT TRẠNG THÁI THIẾT BỊ =====")
    for state, devices in device_states.items():
        if devices:  # Chỉ in nếu có thiết bị trong danh sách
            print(f"\n{state.upper()} ({len(devices)}):")
            print(", ".join(map(str, devices[:10])), end="")
            if len(devices) > 10:
                print(f", ... (và {len(devices) - 10} thiết bị khác)")
            else:
                print()
    
    # In đường dẫn file output
    print("\n===== ĐƯỜNG DẪN FILE =====")
    print(f"- Danh sách thiết bị đang cho thuê: {tenant_output}")
    print(f"- Danh sách thiết bị đã bán: {buyer_output}")
    print(f"- Danh sách tất cả thiết bị: {device_output}")
    print(f"- Chi tiết trạng thái thiết bị: {states_output}")
    print(f"- Danh sách đăng nhập thiết bị: {device_login_output}")

