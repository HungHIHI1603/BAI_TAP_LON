ĐỒ ÁN: TỐI ƯU HÓA QUẢN LÝ HÀNG TỒN KHO
================================================
1. CHỨC NĂNG
- Quản lý sản phẩm, tồn kho, giá nhập và chi phí.
- Ghi nhận bán hàng, lưu lịch sử và trừ tồn kho.
- Random Forest Regression dự báo nhu cầu tiêu thụ.
- EOQ tính lượng đặt hàng kinh tế tham khảo.
- Linear Programming phân bổ ngân sách nhập hàng.
- Lưu và xem lịch sử các lần tối ưu.

2. CẤU TRÚC
app.py: điều khiển Flask, nhận form, gọi thuật toán và hiển thị kết quả.
database.py: tạo bảng SQLite và dữ liệu mẫu.
forecasting.py: xử lý lịch sử bán hàng, huấn luyện Random Forest.
optimizer.py: công thức EOQ và bộ giải Linear Programming.
templates/: các trang HTML.
static/: CSS và JavaScript.
inventory.db: tự sinh khi chạy lần đầu.

3. CÀI ĐẶT WINDOWS
Mở terminal tại thư mục dự án:
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Nếu PowerShell chặn:
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
Sau đó chạy lại lệnh Activate.ps1.
Nếu không kích hoạt được:
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py

4. CHẠY
python app.py
Mở http://127.0.0.1:5000
Dừng bằng Ctrl+C.

5. CÁCH DÙNG
- Lần đầu ứng dụng tự tạo 5 sản phẩm mẫu và 18 tháng dữ liệu bán hàng giả lập.
- Thêm sản phẩm hoặc ghi nhận bán hàng ở trang Tổng quan.
- Nhập ngân sách rồi nhấn Phân tích & tối ưu.
- Xem dự báo, EOQ, lượng thiếu, số lượng nhập đề xuất và chi phí.
- Vào Lịch sử tối ưu để xem lại các lần chạy.

6. CÔNG THỨC VÀ MÔ HÌNH
Random Forest Regression:
Đầu vào gồm chỉ số thời gian, tháng, sin/cos mùa vụ, doanh số tháng trước (lag 1, lag 2).
Đầu ra là nhu cầu bán hàng dự báo. Mô hình dùng 120 cây, max_depth=5, random_state=42.
Đây là học máy có giám sát, không phải thuật toán tối ưu hóa.

EOQ = sqrt((2*D*S)/H)
D: nhu cầu năm (đơn vị/năm).
S: chi phí mỗi lần đặt hàng (VNĐ/lần).
H: chi phí lưu kho một đơn vị trong một năm (VNĐ/đơn vị/năm).

Trong phiên bản này, tồn kho mục tiêu = nhu cầu dự báo 1 tháng làm tròn lên.
shortage = max(0, tồn kho mục tiêu - tồn kho hiện tại).

Linear Programming:
Biến x_i: số lượng nhập thêm của sản phẩm i.
Max Z = SUM(priority_i * x_i)
Ràng buộc SUM(unit_cost_i * x_i) <= Budget.
0 <= x_i <= shortage_i.
Code dùng scipy.optimize.linprog (bài toán MIN), đổi dấu hệ số mục tiêu để biểu diễn MAX.
Mục tiêu là tối đa hóa số đơn vị thiếu được đáp ứng theo trọng số ưu tiên trong ngân sách.

7. GIẢI THÍCH THÔNG SỐ
stock: số lượng đang có.
unit_cost: giá nhập một đơn vị.
order_cost: chi phí cho mỗi lần đặt hàng.
holding_cost: chi phí lưu kho một đơn vị trong một năm.
priority: trọng số ưu tiên.
budget: ngân sách lần tối ưu.
forecast_monthly: nhu cầu dự báo trung bình mỗi tháng.
annual_demand = forecast_monthly * 12.
eoq: lượng đặt hàng kinh tế tham khảo.
shortage: lượng thiếu so với mục tiêu một tháng.
recommended_order: lượng nhập do LP đề xuất.
purchase_cost = recommended_order * unit_cost.

8. LƯU Ý HỌC THUẬT
- Random Forest là phần dự báo, không phải phần tối ưu.
- Linear Programming là bài toán tối ưu hóa; EOQ là công thức lượng đặt hàng kinh tế.
- Dữ liệu mẫu chỉ để minh họa; cần thay bằng dữ liệu thật khi đánh giá.
- Phiên bản này chưa có chia tập test và chưa tính MAE/RMSE.
- Mô hình LP chưa xét chi phí đặt hàng cố định theo số lần đặt, sức chứa kho, thời gian giao hàng hoặc tồn kho an toàn.
- Chưa tự động gửi đơn đặt hàng tới nhà cung cấp.


10. THỬ NGHIỆM SIÊU THAM SỐ THỦ CÔNG
Mở menu 'Thử nghiệm tham số'. Chọn sản phẩm, nhập n_estimators, max_depth (số nguyên hoặc None), min_samples_split, min_samples_leaf rồi nhấn chạy. Mỗi lần chạy được lưu vào bảng hyperparameter_trials trong inventory.db. Bảng lịch sử sắp xếp MAE tăng dần để dễ nhận biết bộ đang tốt nhất. Mỗi lần chạy dùng cùng phép chia dữ liệu theo thời gian 80/20. Cần tối thiểu 9 tháng dữ liệu bán hàng.
Baseline 1 Mean và Baseline 2 Naive được tính trên cùng tập test để đối chiếu. MAE/RMSE/MAPE và runtime được lưu cho Random Forest; baseline lưu MAE để so sánh.
