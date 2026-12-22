# Danh sách dọn tài nguyên diễn tập PITR

Theo [log diễn tập đã lưu](06-pitr-rto.json), trigger thử đã ở trạng thái Disabled và trigger nguồn Enabled khi kết thúc thử nghiệm. Danh sách dưới đây lấy từ log đó và cần đối chiếu trạng thái hiện tại trên Lab trước khi dọn.

| Thứ tự | Tài nguyên diễn tập | Tên hoặc mã |
| --- | --- | --- |
| 1 | HTTP API dùng IAM | qgbifsvr62 |
| 2 | Event source mapping của bảng phục hồi | 88bd1929-2602-4454-b37b-7a68835cb045 |
| 3 | Alarm thử tự động đã tắt hành động gửi | Xem trường alarm trong [log ca thử](08-automatic-error-alarm.json) |
| 4 | Hai Lambda diễn tập | update-leaderboard-pitr-1221-153235 và get-leaderboard-pitr-1221-153235 |
| 5 | Hai bảng diễn tập | Scores-pitr-1221-153235 và Leaderboard-pitr-1221-153235 |
| 6 | Nhóm log của hai Lambda diễn tập, nếu còn | Kiểm tra tên theo từng Lambda trước khi dọn |

Lưu minh chứng trước khi dọn. Đối chiếu Account ID, Region và tên tài nguyên với log gốc. Gỡ API và mapping trước khi xóa Lambda hay bảng. Giữ các bảng Scores, Leaderboard, trigger nguồn và topic SNS đang dùng. Sau khi dọn, kiểm tra lại trigger nguồn và API của luồng chính. [Quy trình PITR](../../../docs/scores-pitr-runbook.md)
