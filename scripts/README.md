# Giả lập cập nhật điểm

Script `simulate_scores.py` ghi vào bảng DynamoDB `Scores` bằng thông tin xác thực AWS của phiên hiện tại. Cần Python 3, Boto3 và quyền `dynamodb:UpdateItem` trên bảng. AWS CloudShell trong Learner Lab có sẵn Python và Boto3.

Chạy từ thư mục gốc của repo để gửi 1.000 lượt, mỗi người một lượt, với tốc độ mục tiêu 20 lượt/giây.

```bash
python3 scripts/simulate_scores.py --rate 20 --player-prefix W2-CUONG-SIM
```

Chạy thử với 20 lượt trên nhóm 1.000 người chơi và lưu thống kê JSON.

```bash
python3 scripts/simulate_scores.py --rate 5 --updates 20 --player-prefix W2-CUONG-SMOKE > simulation-summary.json
```

| Tham số | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `--players` | `1000` | Số người chơi trong nhóm giả lập. |
| `--updates` | Bằng `--players` | Tổng lượt gửi. Sau một vòng, script quay lại cập nhật người chơi đầu tiên. |
| `--rate` | `10` | Tốc độ mục tiêu theo lượt/giây, chấp nhận số thập phân. Tốc độ thực tế phụ thuộc thời gian phản hồi của DynamoDB. |
| `--workers` | `8` | Số lượt ghi tối đa đang chờ phản hồi. `--rate` vẫn áp dụng cho tổng số lượt gửi của cả script. |
| `--player-prefix` | `SIM` | Tiền tố của `playerId`, ví dụ `SIM-0001`. Dùng lại tiền tố sẽ cập nhật những người chơi đã tạo trong lần chạy trước. |
| `--region` | `us-east-1` | Vùng AWS của bảng. |
| `--table` | `Scores` | Tên bảng có khóa phân vùng `playerId` kiểu String. |

Mỗi lượt ghi dùng một `UpdateItem` để lưu `playerName`, điểm tuyệt đối `score`, `updatedAt` theo Unix epoch mili giây và `updateId` duy nhất. Script gửi một lượt cho mỗi người chơi trong vòng đầu. Các lượt của những người chơi khác nhau có thể cùng chờ phản hồi. Script chờ vòng hiện tại hoàn tất trước khi gửi lượt tiếp theo cho cùng người chơi. [Tài liệu DynamoDB UpdateItem](https://docs.aws.amazon.com/boto3/latest/reference/services/dynamodb/client/update_item.html)

Kết quả JSON có `attempted`, `succeeded`, `failed`, `playersWithSuccessfulUpdates` và `errorsByCode`. `succeeded` chỉ tăng sau khi SDK xác nhận lượt ghi. Các lần SDK thử lại dùng cùng `updateId` và được tính chung trong lượt ghi đó. Nếu có lượt lỗi, script vẫn in thống kê và thoát với mã `1`.

Chạy lại bộ kiểm thử local từ thư mục gốc sau khi cài Boto3.

```bash
python -m unittest discover -s scripts
```
