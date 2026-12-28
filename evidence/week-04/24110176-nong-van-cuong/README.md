# Tuần 4 · API, website và giám sát

## Luồng dữ liệu theo mã nguồn

```mermaid
flowchart LR
    L[Script grouped] -->|TransactWriteItems| S[(Scores)]
    S --> D[DynamoDB Streams]
    D --> W[Lambda update-leaderboard]
    W -->|Scan nhất quán| S
    W -->|PutItem| G[(Leaderboard / GLOBAL)]
    P[S3 private] -->|HTML qua URL ký sẵn| B[Trình duyệt]
    B -->|GET /leaderboard mỗi giây| A[API Gateway]
    A --> R[Lambda get-leaderboard]
    R -->|GetItem nhất quán| G
    R -->|Top 10 qua API Gateway| B
    L -->|Ghi đã xác nhận| M[measure_load.py]
    B -->|CSV updateId| M
    M -->|GameLeaderboard/Week4 theo RunId| C[CloudWatch Dashboard]
    W -->|AWS/Lambda| C
    R -->|AWS/Lambda| C
```

Lambda cập nhật đọc lại Scores, xếp điểm giảm dần và dùng playerId tăng dần khi đồng điểm. Vì vậy website có thể thấy điểm vừa ghi dù Lambda vẫn đang xử lý sự kiện cũ. Đọc IteratorAge riêng với độ trễ hiển thị.

## Kịch bản cho phần Cường · khoảng 3 phút

1. **0–45 giây.** Mở sẵn trang S3 bằng URL ký sẵn. Chỉ vào thứ hạng và giờ tạo bảng. Trong Network, chọn yêu cầu GET /leaderboard, chỉ ra HTTP 200, trường topPlayers và updateId. Không quay chuỗi truy vấn có chữ ký.
2. **45–90 giây.** Ghi điểm cho người chơi thử trong cùng tài khoản với website. Để nguyên trang, đối chiếu updateId vừa ghi với phản hồi API và dòng thay đổi. Nếu Đông demo trên Lab khác, thực hiện một lượt ghi riêng ở Lab Cường.
3. **90–150 giây.** Mở dashboard theo RunId và giờ UTC. Nêu số ghi thành công trong 60 giây, số mẫu nhận được và timeout. Dùng p95 toàn lượt trong JSON. Chỉ rõ p95 trên biểu đồ tính theo từng phút. Độ tươi đo từ generatedAt đến lúc trình duyệt thấy bảng.
4. **150–180 giây.** Chuyển sang lượt thứ hai, so sánh hai cửa sổ và chỉ mốc bắt đầu dọn dữ liệu. Đọc IteratorAge lớn nhất và tổng Throttles của Lambda cập nhật. Chuyển cho Đông trình bày cảnh báo và phục hồi.

## Phạm vi minh chứng

[Kiểm tra ban đầu](public-checks.json) ngày 28/12/2026 ghi nhận GET trả 500, preflight cho phép GET từ website và không cấp quyền cho origin thử khác. S3 từ chối đọc ẩn danh với 403. Chưa thể suy ra nguyên nhân HTTP 500 hoặc xác nhận URL ký sẵn từ các phản hồi này.

[Đối chiếu ngưỡng của Đông](../24110202-luong-viet-vi-dong/02-alarms-pitr-review.md) dùng số liệu tuần 3. Tách chi phí [Lab Đông](../24110202-luong-viet-vi-dong/03-cost-cleanup-checklist.md) khỏi Lab Cường khi lập bảng chi phí nhóm.
