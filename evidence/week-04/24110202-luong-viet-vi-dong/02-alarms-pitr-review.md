# Đối chiếu alarm và kết quả phục hồi

## Ngưỡng alarm và số liệu tải tuần 4

Áp cấu hình alarm của Lab Đông lên số liệu Lambda cập nhật Top 10 của Lab Cường. Hai lượt có cửa sổ CloudWatch tách biệt và kết thúc trước lúc dọn dữ liệu. Mỗi giá trị là một kỳ 60 giây, theo thứ tự thời gian trong CSV. “Thiếu” là kỳ CSV không có điểm dữ liệu.

| Chỉ số | Ngưỡng trên Lab Đông | Lượt 1 c15bfeaf8cae | Lượt 2 aa4277e3fc1f | Đối chiếu |
| --- | --- | --- | --- | --- |
| Errors | Tổng từ 1 trong 1 kỳ | thiếu, 0, 0 | 0, 0 | thiếu, 0, 0 | 0, 0 | Các điểm quan sát đều bằng 0 |
| Throttles | Tổng từ 1 trong 1 kỳ | thiếu, 43, 8 | 71, 19 | thiếu, 43, 8 | 71, 19 | Cả hai lượt có 2 kỳ vượt ngưỡng, tổng lần lượt 51 và 90 |
| IteratorAge | Cực đại trên 5.000 ms ở 2 trong 3 kỳ | thiếu, 29.280, 60.851 | 31.546, 63.974 | thiếu, 29.280, 60.851 | 31.546, 63.974 | Cả hai lượt có 2 kỳ vượt ngưỡng trong cửa sổ 3 kỳ tương ứng |

Lượt 2 chỉ xuất 2 kỳ trong khung đo. Cả hai kỳ đều vượt ngưỡng IteratorAge, đủ 2 điểm để đối chiếu tiêu chí 2/3. Kỳ thứ ba nằm ngoài phần CSV, nên bảng chỉ kết luận theo các điểm đã quan sát. Errors và Throttles dùng `notBreaching` khi thiếu dữ liệu, IteratorAge dùng `missing`.

Kết quả cho thấy ngưỡng hiện tại nhận diện được throttling và độ trễ Streams trong hai lượt tải. Đây là đối chiếu giữa hai Lab, nên kết quả chỉ phản ánh mức vượt ngưỡng, chưa xác nhận alarm trên Lab Đông chuyển trạng thái hoặc gửi SNS trong các lượt đó. Giữ các ngưỡng hiện tại trong đề xuất, ưu tiên kiểm tra concurrency của Lambda và độ trễ Streams khi chạy lại.

[Cấu hình alarm của Đông](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/3ee02b040ebeae22c6015ffc63ef17d8be3e5a93/evidence/week-03/24110202-luong-viet-vi-dong/10-live-alarms-sns.json) · [CSV lượt 1](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/a098f10ab1ad5836284647c1c634d289fa31b030/evidence/week-04/24110176-nong-van-cuong/run1-cloudwatch.csv) · [CSV lượt 2](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/ca091b607c838cc55f5685b81c65e39fe5f4c098/evidence/week-04/24110176-nong-van-cuong/run2-cloudwatch.csv) · [Mốc dọn dữ liệu](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/c8267c968becb3d7a9941a7e96a4cb6c72c795f3/evidence/week-04/24110176-nong-van-cuong/cleanup.json)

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
