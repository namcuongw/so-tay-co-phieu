# Sổ tay cổ phiếu

Trang xem giá, chỉ báo kỹ thuật và ghi danh mục cổ phiếu cá nhân. Không cần đăng nhập. Dữ liệu người xem nhập chỉ lưu trong trình duyệt của họ.

Chỉ để tham khảo, không phải khuyến nghị đầu tư.

- `web/`: trang và số liệu.
- `cong-cu/`: chương trình tính số liệu, tự chạy 16:12 và 21:12 các ngày thứ Hai đến thứ Sáu.
- Mã ngoài danh sách có sẵn: trình duyệt tự lấy giá 1 năm và khối ngoại từ CafeF rồi tính bằng `web/tinh-ma.js` (cùng công thức với `cong-cu/nccp_daily.py`, sửa một bên thì sửa cả hai). `web/ma-ck.json` là danh sách mọi cổ phiếu ba sàn, tạo lại mỗi lần chạy hằng ngày.
- Kết quả kinh doanh và nhận định thị trường: tính bằng `web/kinh-doanh.js`. `cong-cu/kinh_doanh.py` chép báo cáo quý từ CafeF vào `web/kinh-doanh.json`, mỗi ngày 40 mã lâu chưa kiểm tra nhất; mã tự thêm thì trình duyệt tự hỏi.
- Trong phiên, trình duyệt người xem hỏi giá CafeF khoảng 10 giây một lần (hàm `taiCf` trong `web/index.html`; không phải dịch vụ công bố chính thức, hỏng thì tự giãn nhịp). Dự phòng và chỉ số thị trường: "Nhịp cập nhật trong phiên" (`.github/workflows/nhip.yml`) gọi `cong-cu/lay_gia.py` khoảng 75 giây một lần, 9:16–11:31 và 13:01–14:50. Giá này nằm ở `phien.json`, chỉ có trên trang, không lưu vào kho. Nguồn từ chối (lỗi 400) thì giữ giá đang có trên trang, lượt sau lấy lại. Khung "Giá trực tiếp" ở tab Tra cứu là khung nhúng của FireAnt (fireant.vn/Widgets/Embed), không dùng số của nó để tính.

## Khi trang bị lỗi

1. **Số liệu cũ hoặc sai:** mở tab Actions, chọn "Cập nhật và đưa trang lên", bấm Run workflow.
2. **Trang hỏng sau khi sửa:** mở tab Commits, tìm bản chạy tốt gần nhất, hoàn tác (revert) các bản sau đó. Trang tự đưa lên lại sau khoảng một phút.
3. **Trong phiên giá đứng yên:** tab Actions, chọn "Nhịp cập nhật trong phiên", bấm Run workflow. Muốn dừng hẳn thì bấm Disable workflow.
