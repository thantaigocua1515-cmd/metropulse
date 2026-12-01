# Sprite công trình Blender

Danh mục có 27 loại công trình, 25 cấp và 4 hướng mỗi cấp. Đường được game vẽ trực tiếp; không thay sprite xem trước của đường hay huy hiệu skin.

Với Blender 4.5 LTS và Pillow, chạy từ thư mục repo:

```sh
blender -b -t 8 --python-exit-code 1 -P tools/blender-city.py -- \
  --out "$HOME/metropulse-renders" --skin default --samples 6
python -B tools/pack-blender-sprites.py --source "$HOME/metropulse-renders" \
  --out "$HOME/metropulse-stage" --skin default
```

Lặp lệnh render cho từng skin (`tet noel cyberpunk sakura desert jungle ocean steampunk`). Có thể chia việc bằng `--families`, `--levels` hoặc `--rotations` nếu mỗi tiến trình ghi vào một tập frame khác nhau. Frame PNG hoàn chỉnh được bỏ qua khi chạy tiếp; dùng thư mục mới nếu thay đổi mô hình, camera hoặc chất lượng render. Dùng `--blend` với một loại và cấp để lưu mô hình chỉnh sửa được.

Công cụ đóng gói kiểm tra đủ 2.700 frame mỗi bộ trước khi xuất WebP, giữ kích thước và điểm neo trong metadata, và tính lại độ cao marker từ alpha. Nếu xuất nhiều skin, đưa tất cả tên vào cùng một lệnh `--skin` để cập nhật chung `skin-sprites.js`. Chỉ chép bộ đã kiểm tra từ staging vào `public/`; giữ nguyên các bộ chưa triển khai.

```sh
mkdir -p "$HOME/metropulse-legacy"
git archive backup-art-4.8.4 public/js/sprites.js public/js/skin-sprites.js \
  public/img/bld public/img/skins | tar -x -C "$HOME/metropulse-legacy"
python -B tools/review-blender-sprites.py --old "$HOME/metropulse-legacy/public" \
  --new "$HOME/metropulse-stage" --out "$HOME/metropulse-review" --skin default
npm test
```

So sánh L1/L5/L10/L15/L20/L25 ở cùng tỉ lệ và điểm neo. Kiểm tra trong game trên cả desktop và mobile, cập nhật mã phiên bản cache, rồi xác minh các file production sau khi deploy.
