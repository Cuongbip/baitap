import threading
import queue
import time
import random
from datetime import datetime

# Danh sách món ăn mẫu của nhà hàng Thủy Tạ
MENU = [
    "Phở Bò", "Bún Chả", "Cơm Rang Dưa Bò", "Mỳ Ý Sốt Bò Bằm",
    "Salad Nga", "Súp Kem Nấm", "Cá Hồi Áp Chảo", "Bò Bít Tết",
    "Gà Nướng Mật Ong", "Tôm Hùm Nướng Phô Mai", "Lẩu Thái Hải Sản",
    "Chả Cá Lã Vọng", "Nem Rán", "Bánh Cuốn", "Xôi Gà",
    "Canh Chua Cá", "Thịt Kho Tàu", "Rau Muống Xào Tỏi",
    "Kem Tràng Tiền", "Chè Sen Long Nhãn"
]

# Dữ liệu dùng chung
task_queue = queue.Queue()
stats_lock = threading.Lock()      # Bảo vệ stats và log
print_lock = threading.Lock()      # Tránh in chồng chéo lên nhau

stats = {}  # {chef_name: {"count": int, "total_time": float, "dishes": []}}
logs = []

def log_print(message):
    with print_lock:
        print(message)

def chef_worker(chef_id):
    chef_name = f"Đầu bếp {chef_id}"
    
    while True:
        try:
            # Lấy món từ hàng đợi, không chờ nếu hết món
            dish = task_queue.get_nowait()
        except queue.Empty:
            break  # Hết việc -> kết thúc luồng an toàn

        dish_id, dish_name, cook_time = dish
        start_time = datetime.now()
        start_ts = time.time()

        log_print(f"[{start_time.strftime('%H:%M:%S')}] {chef_name} đang nấu món {dish_id} - {dish_name} trong {cook_time} giây...")

        # QUAN TRỌNG: Không giữ Lock khi sleep
        time.sleep(cook_time)

        end_time = datetime.now()
        actual_time = time.time() - start_ts

        log_print(f"[{end_time.strftime('%H:%M:%S')}] {chef_name} đã hoàn thành món {dish_id} - {dish_name}!")

        # Cập nhật thống kê + log: phải dùng Lock
        with stats_lock:
            stats[chef_name]["count"] += 1
            stats[chef_name]["total_time"] += actual_time
            stats[chef_name]["dishes"].append(f"{dish_id}-{dish_name}")
            
            logs.append(
                f"{dish_id} | {dish_name} | {chef_name} | "
                f"Bắt đầu: {start_time.strftime('%H:%M:%S')} | "
                f"Kết thúc: {end_time.strftime('%H:%M:%S')} | "
                f"Thời gian thực tế: {actual_time:.2f}s"
            )

        task_queue.task_done()

def input_positive_int(prompt, min_val=1, max_val=100):
    while True:
        try:
            value = int(input(prompt))
            if min_val <= value <= max_val:
                return value
            print(f"Vui lòng nhập số từ {min_val} đến {max_val}!")
        except ValueError:
            print("Dữ liệu không hợp lệ! Vui lòng nhập số nguyên.")

def main():
    print("=== MÔ PHỎNG NHÀ HÀNG THỦY TẠ - ĐA LUỒNG ===\n")
    
    num_chefs = input_positive_int("Nhập số lượng đầu bếp (1-10): ", 1, 10)
    num_dishes = input_positive_int("Nhập số lượng món ăn (1-20): ", 1, 20)

    # A. Khởi tạo danh sách món ăn
    dishes = []
    selected = random.sample(MENU, num_dishes) if num_dishes <= len(MENU) else [random.choice(MENU) for _ in range(num_dishes)]
    
    for i, name in enumerate(selected, start=1):
        dish_id = f"M{i:02d}"
        cook_time = random.randint(1, 5)
        dishes.append((dish_id, name, cook_time))
        task_queue.put((dish_id, name, cook_time))  # FIFO

    print("\n--- DANH SÁCH MÓN ĂN CẦN CHẾ BIẾN ---")
    for dish_id, name, cook_time in dishes:
        print(f"{dish_id}: {name} - {cook_time} giây")

    # Khởi tạo stats
    for i in range(1, num_chefs + 1):
        stats[f"Đầu bếp {i}"] = {"count": 0, "total_time": 0.0, "dishes": []}

    print(f"\n--- BẮT ĐẦU CHẾ BIẾN VỚI {num_chefs} ĐẦU BẾP ---\n")
    start_program = time.time()

    # B. Khởi tạo và chạy các luồng đồng thời
    threads = []
    for i in range(1, num_chefs + 1):
        t = threading.Thread(target=chef_worker, args=(i,), name=f"Chef-{i}")
        threads.append(t)
        t.start()  # Start ngay, không join ở đây

    # C. Chờ tất cả luồng kết thúc
    for t in threads:
        t.join()

    total_time = time.time() - start_program
    print("\nTất cả các món ăn đã được chế biến xong!")
    print(f"Tổng thời gian thực thi: {total_time:.2f} giây")

    # F. Thống kê kết quả
    print("\n--- BẢNG THỐNG KÊ ---")
    print(f"{'Đầu bếp':<15} {'Số món':<10} {'Tổng thời gian':<18} Danh sách món")
    print("-" * 80)
    for chef_name, data in stats.items():
        dish_list = ", ".join(data["dishes"]) if data["dishes"] else "(Không có món nào)"
        print(f"{chef_name:<15} {data['count']:<10} {data['total_time']:<18.2f} {dish_list}")

    # E. Ghi log ra file
    with open("restaurant_log.txt", "w", encoding="utf-8") as f:
        f.write("NHẬT KÝ HOẠT ĐỘNG NHÀ HÀNG THỦY TẠ\n")
        f.write("=" * 80 + "\n")
        for line in sorted(logs):
            f.write(line + "\n")
    print("\nĐã ghi nhật ký vào file restaurant_log.txt")

if __name__ == "__main__":
    main()
