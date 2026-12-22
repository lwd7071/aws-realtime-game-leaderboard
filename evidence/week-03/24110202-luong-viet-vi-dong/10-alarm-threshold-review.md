# Đối chiếu ngưỡng alarm với lượt thử tải

Ngưỡng lấy từ [cấu hình alarm trên Lab Đông](03-alarms-sns.json). Số liệu tải lấy từ [CSV lượt 1](../24110176-nong-van-cuong/run1-cloudwatch.csv) và [CSV lượt 2](../24110176-nong-van-cuong/run2-cloudwatch.csv) trên Lab Cường.

| Chỉ số Lambda ghi | Ngưỡng trên Lab Đông | Lượt 1 trên Lab Cường | Lượt 2 trên Lab Cường |
| --- | --- | ---: | ---: |
| Errors | Tổng từ 1 trong một kỳ 60 giây | 0 trong cả ba kỳ | 0 trong cả ba kỳ |
| Throttles | Tổng từ 1 trong một kỳ 60 giây | 80, 59, 78 | 78, 43, 85 |
| IteratorAge | Cực đại trên 5.000 ms ở 2 trong 3 kỳ 60 giây | 16.486, 51.719, 104.288 ms | 104.288, 152.574, 205.546 ms |

Nếu áp ngưỡng này lên số liệu của Cường, Throttles và IteratorAge đủ điều kiện vượt ngưỡng ở cả hai cửa sổ. Đây là đối chiếu số liệu giữa hai Lab. Lịch sử gửi trên Lab Đông được lưu riêng ở [ca thử chuyển trạng thái](05-alarm-delivery.json) và [ca Errors tự động](08-automatic-error-alarm.json).

Giữ ngưỡng hiện tại cho đến khi có lượt đo tách biệt. Hai cửa sổ có một phút trùng nhau và bao gồm hoạt động dọn dữ liệu. Khi đo lại, đối chiếu Throttles với Invocation, IteratorAge với p95 hiển thị và ghi riêng số liệu lúc dọn dữ liệu.
