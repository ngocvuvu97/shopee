# Khóa học bán hàng Shopee

Trang web tĩnh liệt kê bài học từ thư mục Google Drive công khai.

- `index.html`: giao diện (video phát ngay trên trang, tìm kiếm, đánh dấu đã học)
- `data.json`: danh sách file, được tạo bằng `scripts/crawl.py`

## Cập nhật danh sách khi Drive thay đổi

```bash
python3 scripts/crawl.py            # hoặc: python3 scripts/crawl.py <FOLDER_ID>
```

Rồi deploy lại.

## Xem thử trên máy

```bash
python3 -m http.server 8000         # mở http://localhost:8000
```

## Deploy lên Vercel

```bash
npx vercel --prod
```
# shopee
