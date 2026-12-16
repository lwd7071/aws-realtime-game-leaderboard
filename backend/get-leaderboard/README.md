# GET /leaderboard

Lambda đọc nhất quán item có `leaderboardId = GLOBAL` từ bảng `Leaderboard` bằng một lần `GetItem`. API trả tối đa 10 người theo thứ tự đã lưu trong `topPlayers`. Lambda ghi chịu trách nhiệm tính thứ hạng.

## Phản hồi HTTP 200 khi có kết quả

```json
{
  "topPlayers": [
    {
      "rank": 1,
      "playerId": "TST012",
      "playerName": "Test Player 12",
      "score": 125,
      "updatedAt": 1797318013000,
      "updateId": "week02-fixture-012-promote"
    }
  ],
  "generatedAt": 1797318014000
}
```

`rank`, `score`, `updatedAt` và `generatedAt` là số nguyên JSON khi có giá trị. `updatedAt` là thời điểm ghi điểm của từng người chơi và trả về `null` nếu bản ghi không có thời điểm cập nhật. `generatedAt` là thời điểm tạo bảng xếp hạng. Cả hai dùng Unix epoch tính theo mili giây. `playerId`, `playerName` và `updateId` là chuỗi. Website dùng `topPlayers[].updateId` để đối chiếu lượt cập nhật điểm đã xuất hiện.

## Phản hồi HTTP 200 khi chưa có item GLOBAL

```json
{
  "topPlayers": [],
  "generatedAt": null
}
```

Nếu Lambda ghi đã tạo một bảng xếp hạng rỗng, `topPlayers` là `[]` và `generatedAt` vẫn là thời điểm tạo kết quả. Nếu đọc DynamoDB thất bại, API trả HTTP 500 với `{"message":"Unable to read leaderboard"}` và Lambda ghi nguyên nhân vào log.

## Cấu hình khi triển khai

- Runtime Python 3.13 và handler `lambda_function.lambda_handler`. AWS Lambda cung cấp sẵn Boto3. Đặt `lambda_function.py` ở gốc của gói triển khai.
- Biến môi trường `LEADERBOARD_TABLE` mặc định là `Leaderboard`. Bảng dùng khóa phân vùng `leaderboardId` kiểu String.
- Dùng `LabRole` có quyền `dynamodb:GetItem` trên bảng và quyền ghi CloudWatch Logs. Đặt reserved concurrency của Lambda đọc là `4` nếu Lab cho phép.
- Nối route `GET /leaderboard` vào Lambda qua HTTP API với tích hợp Lambda proxy, payload format `2.0`. Cấu hình CORS tại HTTP API khi có origin của website.
