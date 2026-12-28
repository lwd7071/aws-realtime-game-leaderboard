# Tuần 4 · API, website và giám sát

## Kết quả trên Learner Lab ngày 28/12/2026

Tài khoản 992382616879, Region us-east-1. Cả hai lượt đạt mục tiêu ít nhất 1.000 cập nhật trong 60 giây. Mỗi lượt gửi 110 giao dịch, mỗi giao dịch ghi 10 cập nhật cho tập 1.000 người chơi. Không có lượt ghi lỗi, trễ hạn hoặc chưa gửi.

| Chỉ số | Lượt 1 | Lượt 2 |
| --- | ---: | ---: |
| RunId | c15bfeaf8cae | aa4277e3fc1f |
| Khung CloudWatch (UTC, không gồm mốc cuối) | 13:52–13:55 | 14:01–14:03 |
| Ghi thành công trong 60 giây | 1.100 | 1.100 |
| Thời gian gửi (giây) | 57,742 | 57,752 |
| Thông lượng trung bình trên 60 giây (ghi/giây) | 18,33 | 18,33 |
| Số ghi theo từng phút có dữ liệu | 120 + 980 | 790 + 310 |
| Mẫu xuất hiện trên website | 17/20 | 20/20 |
| Timeout sau 30 giây | 3 | 0 |
| Mẫu bị loại vì độ tươi âm | 4 | 5 |
| Mẫu dùng tính p95 | 13 | 15 |
| p95 từ lúc bắt đầu ghi đến khi hiển thị (ms) | 29.911 | 5.661 |
| Độ tươi Top 10 cực đại trong mẫu hợp lệ (ms) | 774 | 587 |
| IteratorAge cực đại trong khung đo (ms) | 60.851 | 63.974 |
| Throttles của Lambda cập nhật | 51 | 90 |
| Errors của cả hai Lambda | 0 | 0 |

**Cách đọc số liệu.** Bộ đo ghép updateId từ giao dịch với lần đầu Chrome thấy dòng tương ứng. CSV lượt 2 có thêm 9 mã còn hiển thị từ lượt 1. Chỉ 20 mã khớp RunId lượt 2 được đưa vào phân tích. Độ tươi bằng thời điểm trình duyệt quan sát trừ generatedAt do Lambda tạo. Hai nguồn dùng đồng hồ khác nhau. Có 9 mẫu cho độ tươi âm, bộ đo loại cả 9 khỏi p95 và độ tươi. p95 dùng nearest rank trên các mẫu hợp lệ của từng lượt. Với 13 và 15 mẫu, p95 là giá trị lớn nhất trong mỗi tập. Dashboard tính p95 theo từng phút. Không gộp các giá trị đó để tính p95 toàn lượt.

**Đối chiếu sự kiện.** Trước khi đo, [trigger Scores](stream.json) ở trạng thái Disabled sau lỗi DescribeStream. Trigger đã được bật lại. [Kiểm tra lượt 1](run1-event-audit.json) tìm thấy đủ 1.100 mã trong Streams nhưng chỉ xác nhận được 400 mã trong log Lambda. Chưa xác định nguyên nhân thiếu log cho 700 mã. [Log lượt 2](run2-stream.json) xác nhận đủ 1.100 mã, mã cuối lúc 14:03:27 UTC, sau khi khung đo kết thúc. IteratorAge và Throttles chỉ phản ánh hai khung trong bảng. Lambda quét Scores hiện tại nên Top 10 có thể đã đúng khi log vẫn chưa đủ.

**Đối chiếu dữ liệu.** Top 10 từ Scores khớp GLOBAL và API sau [lượt 1](run1-top10.json) và [lượt 2](run2-top10.json). [Dọn dữ liệu](cleanup.json) bắt đầu lúc 14:03:56 UTC, sau cả hai khung đo. Đã xóa đúng 1.000 người chơi thử. [Đối chiếu sau khi dọn](restored.json) xác nhận còn 1.020 bản ghi và [API cuối](api-final.json) trả đúng 10 người chơi ban đầu.

**API và website.** [Lần đầu](public-checks.json) GET trả 500. [Sau khi mở Lab](api-retest.json) GET trả 200 trước khi bật lại trigger. Chưa có căn cứ kết luận nguyên nhân 500. Hai phép thử này dùng index.html để kiểm tra ẩn danh. [Kiểm tra trên đúng tệp week-02/top10.html](s3-private.json) xác nhận cả bốn tùy chọn Block Public Access đang bật, truy cập ẩn danh trả 403 và URL ký sẵn trả 200. Preflight trả 204, cho phép GET từ origin S3 và không cấp quyền cho origin thử khác. Trình duyệt tự đổi dòng dẫn đầu từ 30.019 lên 40.119 rồi 40.219 điểm.

**Chi phí.** [Cost Explorer](costs.json) ước tính NetUnblendedCost từ 01/12 đến hết 28/12 trên toàn bộ Region của tài khoản Cường. API Gateway 0,005742 USD, S3 0,0000603067 USD, cộng 0,0058023067 USD. Số liệu được lấy khi kỳ tính phí còn mở, có thể chưa phản ánh toàn bộ lượt chạy mới. Tách riêng [chi phí Lab Đông](../24110202-luong-viet-vi-dong/03-cost-cleanup-checklist.md).

### Minh chứng theo lượt

Ảnh biểu đồ bên dưới ghép sáu widget lấy từ cấu hình dashboard trên AWS bằng GetDashboard và GetMetricWidgetImage. Không phải ảnh chụp giao diện Console.

- **Lượt 1** · [Giao dịch](run1-load.json) · [Website trước](run1-before.png) · [Website sau](run1-after.png) · [Mẫu Chrome](run1-browser.csv) · [Độ trễ](run1-result.json) · [Dashboard](run1-dashboard.json) · [CSV CloudWatch](run1-cloudwatch.csv) · [Ảnh biểu đồ](run1-metrics.png)
- **Lượt 2** · [Giao dịch](run2-load.json) · [Website trước](run2-before.png) · [Website sau](run2-after.png) · [Mẫu Chrome](run2-browser.csv) · [Độ trễ](run2-result.json) · [Dashboard](run2-dashboard.json) · [CSV CloudWatch](run2-cloudwatch.csv) · [Ảnh biểu đồ](run2-metrics.png)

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
