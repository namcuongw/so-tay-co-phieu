# Sổ tay cổ phiếu

Trang xem giá, chỉ báo kỹ thuật và ghi danh mục cổ phiếu cá nhân. Không cần đăng nhập. Dữ liệu người xem nhập chỉ lưu trong trình duyệt của họ.

Chỉ để tham khảo, không phải khuyến nghị đầu tư.

- `web/`: trang và số liệu.
- `cong-cu/`: chương trình tính số liệu, tự chạy 16:12 và 21:12 các ngày thứ Hai đến thứ Sáu.
- Trong phiên: "Nhịp cập nhật trong phiên" (`.github/workflows/nhip.yml`) gọi `cong-cu/lay_gia.py` khoảng 2 phút một lần, 9:16–11:31 và 13:01–14:50. Giá này nằm ở `phien.json`, chỉ có trên trang, không lưu vào kho.

## Khi trang bị lỗi

1. **Số liệu cũ hoặc sai:** mở tab Actions, chọn "Cập nhật và đưa trang lên", bấm Run workflow.
2. **Trang hỏng sau khi sửa:** mở tab Commits, tìm bản chạy tốt gần nhất, hoàn tác (revert) các bản sau đó. Trang tự đưa lên lại sau khoảng một phút.
3. **Trong phiên giá đứng yên:** tab Actions, chọn "Nhịp cập nhật trong phiên", bấm Run workflow. Muốn dừng hẳn thì bấm Disable workflow.
