# Chi phí và kiểm kê tài nguyên

Cost Explorer của Lab Đông, Account ID 975050045618, hiển thị chi phí tháng 12/2026 theo dịch vụ với phép tổng hợp Net unblended costs.

| Khoản | USD hiển thị |
| --- | ---: |
| CloudWatch | 0,08 |
| DynamoDB | 0,00 |
| Lambda | 0,00 |
| Tổng tài khoản Lab Đông | 0,08 |

Đây là số ước tính của kỳ đang mở, áp dụng cho tài khoản Lab Đông. Tổng cuối kỳ của nhóm cần đối chiếu thêm Lab Cường. [Ảnh Cost Explorer](anh-thao-tac-aws/03-aws-cost-explorer.jpg)

Kiểm kê ở us-east-1 xác nhận hai bảng và hai Lambda thử còn hoạt động, HTTP API thử còn truy vấn được, trigger thử Disabled và trigger nguồn Enabled.

| Thứ tự dọn sau demo | Tài nguyên |
| --- | --- |
| 1 | HTTP API thử qgbifsvr62 |
| 2 | Mapping thử 88bd1929-2602-4454-b37b-7a68835cb045 |
| 3 | Alarm Errors dùng riêng cho ca diễn tập, đối chiếu tên trong log |
| 4 | update-leaderboard-pitr-1221-153235 và get-leaderboard-pitr-1221-153235 |
| 5 | Scores-pitr-1221-153235 và Leaderboard-pitr-1221-153235 |
| 6 | Nhóm log của hai Lambda thử nếu còn, sau khi lưu minh chứng cần thiết |

Mới kiểm kê trước khi dọn. Sau demo, rà lại các tên trên Lab, lưu trạng thái sau khi dọn và kiểm tra trigger nguồn cùng một lượt ghi điểm lên GLOBAL. [Kết quả kiểm kê](03-pitr-inventory.json) · [Ảnh CloudShell](anh-thao-tac-aws/03-pitr-inventory.jpg) · [Log alarm thử](../../week-03/24110202-luong-viet-vi-dong/08-automatic-error-alarm.json)
