# Diễn tập phục hồi bảng Scores

Môi trường diễn tập dùng AWS Learner Lab ở cùng Region với bảng nguồn. Luồng thử có bảng Scores phục hồi, bảng Leaderboard riêng, hai Lambda dùng LabRole và route GET /leaderboard yêu cầu AWS IAM. Bảng và trigger chính tiếp tục phục vụ trong suốt phép thử.

## Chuẩn bị

1. Xác nhận Account ID và Region bằng CloudShell. Kiểm tra PITR của Scores đã bật và đọc EarliestRestorableDateTime, LatestRestorableDateTime.
2. Chọn một bản ghi thử đã biết playerId, score, updatedAt và updateId. Lượt ghi phải có trước mốc phục hồi.
3. Chạy [script diễn tập](../scripts/drill_scores_pitr.py) với Account ID, Region, playerId, updateId, đường dẫn của hai file Lambda trong repo và đường dẫn JSON kết quả mới. Chạy với tham số `--help` để xem tên từng tham số.

## Xác minh và đo thời gian

- **Bắt đầu:** Kịch bản giả định mất đường đọc từ bảng nguồn, ghi mốc trước khi gọi PITR. Trong lần diễn tập, luồng chính tiếp tục chạy.
- **Bảng phục hồi:** Khi bảng mới chuyển sang ACTIVE, đối chiếu bản ghi đã chọn với dữ liệu phục hồi, gắn tag Project và Owner, bật Streams với NEW_AND_OLD_IMAGES.
- **Luồng thử:** Nối Streams của bảng mới vào Lambda ghi bảng xếp hạng riêng. Đặt batch size 10, hệ số song song 1, reserved concurrency 1 cho mỗi Lambda thử. API Gateway chỉ nối Lambda đọc của luồng thử. Xác thực yêu cầu đọc bằng IAM.
- **Kết thúc RTO:** Ghi điểm thử vào bảng phục hồi. Chờ API trả HTTP 200, đúng thứ tự Top 10 và đúng updateId vừa ghi. RTO là khoảng từ mốc bắt đầu đến lần đọc thành công, gồm thời gian tạo bảng, dựng luồng, xử lý Streams và kiểm tra API. Thời gian đến bảng ACTIVE được lưu riêng.

Nếu API chưa đọc đúng, kiểm tra trạng thái event source mapping, quyền đọc hoặc ghi của LabRole và log hai Lambda. Kiểm tra yêu cầu IAM đã được ký đúng Region. Nếu hết thời hạn thử mà chưa xác minh được API, giữ JSON đã ghi và đánh dấu RTO chưa đo xong.

## Quay lại và dọn tài nguyên

Luồng chính vẫn trỏ tới các bảng gốc. Sau thử nghiệm, giữ nguyên các tài nguyên chính và chuyển người kiểm tra về endpoint đang dùng. Kiểm tra probe diễn tập không có trong bảng nguồn và cấu hình trigger nguồn vẫn như trước.

Ghi tên bảng, tên Lambda, mã API và UUID mapping từ kết quả. Tắt mapping thử để dừng xử lý nền khi lượt thử kết thúc. Khi dọn, chỉ chọn tài nguyên có hậu tố của lượt diễn tập đã đối chiếu, gồm API, mapping, hai Lambda, hai bảng và log liên quan. Lưu JSON, ảnh và mốc thời gian trước khi xóa tài nguyên thử. Nếu dùng quy trình này cho chuyển đổi thật, giữ lại cấu hình bảng và endpoint cũ để quay lại sau khi xác minh dữ liệu.

[Tài liệu AWS về DynamoDB PITR](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/PointInTimeRecovery.Tutorial.html) · [Tài liệu AWS về IAM cho HTTP API](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-access-control-iam.html)
