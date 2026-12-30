# MapPlus Windows (Python starter)

## Yêu cầu
- Windows 10 64-bit
- Python 3.10–3.12 khuyến nghị (bản PySide6 hiện tại có thể chưa hỗ trợ Python 3.14 đầy đủ)
- Kết nối Internet để tải thư viện bản đồ Leaflet và tile OpenStreetMap

## Cài đặt
Mở PowerShell tại thư mục dự án:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

Nếu máy bạn chưa có Python 3.12, cài từ https://www.python.org/downloads/

## Chức năng trong bản khởi đầu
- Giao diện desktop với thanh công cụ bên trái.
- Hiển thị bản đồ trực tuyến.
- Thêm điểm tại tâm bản đồ.
- Nhập KML/KMZ cơ bản (Point, LineString, Polygon).
- Xuất các đối tượng hiện có sang GeoJSON.
- Chọn tệp MBTiles (chức năng đọc offline chưa được triển khai ở bản này).

## Quan trọng
Đây là nền móng chạy được, chưa phải bản thay thế đầy đủ Map++.
Bản đồ trực tuyến dùng OpenStreetMap tiles; tuân thủ điều khoản sử dụng tile.
Không chứa dữ liệu bản đồ offline. Giai đoạn tiếp theo sẽ bổ sung máy chủ MBTiles cục bộ,
GPS Windows, chỉnh sửa hình học, lưu dự án và xuất KML/KMZ.


## Lưu dữ liệu KMZ/KML tự động
- Mỗi lần nhập KML/KMZ, ứng dụng lưu bản gốc vào `data/uploads/`.
- Danh sách và dữ liệu đối tượng đã đọc được lưu trong `data/projects.json`.
- Khi mở lại MapPlus, các folder được khôi phục nhưng mặc định vẫn ẩn trên bản đồ; tick folder hoặc từng đối tượng để hiển thị.
- Nút **Xóa đối tượng** sẽ hỏi xác nhận và xóa cả dữ liệu đang hiển thị lẫn dữ liệu đã lưu.
- Không xóa thư mục `data` nếu muốn giữ dữ liệu giữa các lần chạy.
