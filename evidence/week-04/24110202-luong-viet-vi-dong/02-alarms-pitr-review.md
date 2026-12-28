# Đối chiếu alarm và kết quả phục hồi

## Ngưỡng alarm

Đối chiếu cấu hình trên Lab Đông với hai lượt tải đã có trên Lab Cường. Mỗi ô ghi ba điểm dữ liệu 60 giây của Lambda cập nhật Top 10.

| Chỉ số | Ngưỡng trên Lab Đông | Lượt 2783f3d10623 | Lượt c54f237bf8af |
| --- | --- | --- | --- |
| Errors | Tổng từ 1 trong 1 kỳ | 0, 0, 0 | 0, 0, 0 |
| Throttles | Tổng từ 1 trong 1 kỳ | 80, 59, 78 | 78, 43, 85 |
| IteratorAge | Cực đại trên 5.000 ms ở 2 trong 3 kỳ | 16.486, 51.719, 104.288 ms | 104.288, 152.574, 205.546 ms |

Nếu áp cấu hình của Đông vào các điểm trên, Throttles và IteratorAge đều vượt ngưỡng ở cả hai cửa sổ. Đây là đối chiếu giữa hai Lab. Hai cửa sổ có một phút trùng và bao gồm lúc dọn dữ liệu. Giữ cấu hình trước khi có dữ liệu từ hai lượt tuần 4 tách riêng thời gian tải và dọn. Khi đọc lại kết quả, đối chiếu IteratorAge với p95 website và số mẫu, cùng Throttles với số lượt gọi Lambda.

[Cấu hình alarm](../../week-03/24110202-luong-viet-vi-dong/03-alarms-sns.json) · [CSV lượt 1](../../week-03/24110176-nong-van-cuong/run1-cloudwatch.csv) · [CSV lượt 2](../../week-03/24110176-nong-van-cuong/run2-cloudwatch.csv)

## Phục hồi Scores bằng PITR

1. Gọi phục hồi Scores sang bảng riêng từ mốc đã chọn. Giữ luồng nguồn hoạt động trong lúc diễn tập.
2. Đợi bảng mới ACTIVE rồi đối chiếu bản ghi trước mốc phục hồi. Nối Streams với Lambda thử và bảng Leaderboard riêng.
3. Ghi một lượt điểm mới vào bảng phục hồi. Gọi HTTP API có ký IAM, xác nhận HTTP 200, đúng 10 hạng và đúng updateId mới.

| Mốc trong diễn tập tuần 3 | Giây từ lúc yêu cầu PITR |
| --- | ---: |
| Gửi yêu cầu phục hồi | 0 |
| Bảng Scores phục hồi ACTIVE | 211,742 |
| Ghi điểm thử vào bảng phục hồi | 224,243 |
| API trả đúng Top 10 và updateId mới | 294,645 |

RTO đo được là **294,645 giây**, khoảng **4 phút 55 giây**. Phép đo kết thúc ở API của luồng thử. Yêu cầu không ký nhận HTTP 403.

[Log và kết quả API](../../week-03/24110202-luong-viet-vi-dong/06-pitr-rto.json) · [Quy trình PITR](../../../docs/scores-pitr-runbook.md)
