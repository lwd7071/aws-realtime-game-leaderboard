# BÁO CÁO TIẾN ĐỘ TUẦN 2

Đề tài: Real-Time Game Leaderboard Application with DynamoDB Streams

Môn học: Cloud Computing, Đợt 2, HK1 2026-2027

Mã môn học: 261CLCO332779\_04

Giảng viên hướng dẫn: Huỳnh Xuân Phụng

Thời gian tuần 2: 12/12 đến 18/12/2026

| Họ và tên | MSSV | Vai trò tuần 2 |
| --- | --- | --- |
| Lương Viết Vĩ Đông | 24110202 | Hoàn thiện mô hình dữ liệu, triển khai Lambda tính Top 10 và kiểm thử xử lý điểm. |
| Nông Văn Cường | 24110176 | Viết script giả lập, triển khai API đọc Top 10 và website, kiểm thử hiển thị. |

## 1. LINK GITHUB CỦA NHÓM

[Repository của nhóm](https://github.com/lwd7071/aws-realtime-game-leaderboard) · [Lịch sử commit](https://github.com/lwd7071/aws-realtime-game-leaderboard/commits/main/) · [Minh chứng tuần 2](https://github.com/lwd7071/aws-realtime-game-leaderboard/tree/main/evidence/week-02)

## 2. MỤC TIÊU VÀ MINH CHỨNG TUẦN 2

Mục tiêu là chạy được luồng ghi điểm vào DynamoDB, xử lý qua DynamoDB Streams và Lambda, đọc Top 10 qua API Gateway, rồi hiển thị trên website lưu ở S3. Nhóm dự kiến dùng Lab của Đông tại `us-east-1` để tích hợp. Hai thành viên dùng `LabRole` có sẵn, gắn tag `Project` và `Owner` cho tài nguyên hỗ trợ tag. Sau mỗi buổi, lưu minh chứng trước khi dọn tài nguyên thử đã dùng xong.

### 2.1. Lương Viết Vĩ Đông

Lưu ảnh hoặc kết quả CLI xác nhận khóa bảng, stream và cấu hình Lambda. Lưu dữ liệu kiểm thử, kết quả xếp hạng với các trường hợp đồng điểm và sự kiện lặp, cùng log JSON mẫu cho một batch xử lý.
[Thư mục minh chứng của Đông](https://github.com/lwd7071/aws-realtime-game-leaderboard/tree/main/evidence/week-02/24110202-luong-viet-vi-dong)

### 2.2. Nông Văn Cường

Lưu ảnh hoặc log triển khai Lambda đọc, route API và trang S3. Lưu phản hồi API, ảnh website hiển thị điểm mới và thống kê chạy script giả lập.
[Thư mục minh chứng của Cường](https://github.com/lwd7071/aws-realtime-game-leaderboard/tree/main/evidence/week-02/24110176-nong-van-cuong)

### 2.3. Mã nguồn cần bàn giao

| Người phụ trách | Thư mục | Mã nguồn cần commit |
| --- | --- | --- |
| Đông | `backend/update-leaderboard/` | Hàm nhận batch từ Streams, tính Top 10, ghi vào bảng `Leaderboard` và ghi log xử lý. |
| Cường | `backend/get-leaderboard/` | Hàm đọc item `GLOBAL` và trả JSON cho `GET /leaderboard`. |
| Cường | `scripts/` | Script tạo 1.000 người chơi, gửi cập nhật điểm theo tốc độ cài đặt và đếm lượt ghi thành công. |
| Cường | `frontend/` | Trang `index.html` và JavaScript gọi API, hiển thị Top 10 và tự làm mới. |

Commit mã nguồn, cấu hình triển khai và hướng dẫn chạy lên GitHub. Khi có kết quả, điền link commit và file minh chứng vào đúng dòng trong bảng tiến độ. Ảnh Console hoặc CLI cần thể hiện Account ID, Region và ngày giờ. Lưu log và ảnh trong thư mục minh chứng của từng người, kiểm tra và loại thông tin xác thực trước khi đưa lên GitHub.

## 3. BẢNG TIẾN ĐỘ TUẦN 2

Lịch làm việc tập trung vào ba ngày 14, 15 và 16/12/2026. Giờ thực tế và trạng thái được cập nhật theo kết quả từng buổi.

### Lương Viết Vĩ Đông

| Ngày | Công việc dự kiến | Trạng thái | Giờ dự kiến | Giờ thực tế | Minh chứng cần lưu |
| --- | --- | --- | ---: | ---: | --- |
| 14/12 | Viết Lambda tính Top 10. Đọc nhất quán đủ các trang của `Scores`, xếp điểm giảm dần rồi `playerId` tăng dần khi đồng điểm. Chuẩn bị logic ghi item `GLOBAL` và log JSON theo batch. | Dự kiến | 3,0 | | Commit Lambda và kết quả thử logic xếp hạng. |
| 15/12 | Kiểm tra hai bảng DynamoDB, Streams và `LabRole`. Chuẩn bị 12 bản ghi mẫu để thử đồng điểm ở hạng 10 và thử đổi hạng sau khi cập nhật điểm. | Đã kiểm tra cấu hình và chuẩn bị dữ liệu | 1,5 | | [Hai bảng DynamoDB](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/main/evidence/week-02/24110202-luong-viet-vi-dong/anh-thao-tac-aws/01-dynamodb-tables.png), [Streams của Scores](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/main/evidence/week-02/24110202-luong-viet-vi-dong/anh-thao-tac-aws/02-scores-stream.png), [`LabRole`](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/main/evidence/week-02/24110202-luong-viet-vi-dong/anh-thao-tac-aws/03-labrole.png), [Dữ liệu mẫu](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/main/evidence/week-02/24110202-luong-viet-vi-dong/ranking-fixture.json). |
| 15/12 | Triển khai Lambda cập nhật với `LabRole` và nối Streams. Đặt batch size 10, cửa sổ gom batch 1 giây, hệ số xử lý song song 1 và reserved concurrency 1. Ghi thử một điểm và đọc lại item `GLOBAL`. | Dự kiến | 2,5 | | Ảnh hoặc CLI xác nhận trigger, batch size, reserved concurrency và kết quả đọc `GLOBAL`. Lưu lỗi quyền nếu có. |
| 16/12 | Kiểm thử đồng điểm, sự kiện lặp và nhiều lượt ghi liên tiếp. Khi stream xử lý hết, đối chiếu Top 10 với bảng `Scores`. | Dự kiến | 3,0 | | Dữ liệu đầu vào, thứ tự Top 10 mong đợi và thực tế, log JSON theo batch. |
| 16/12 | Kiểm tra log xử lý và chỉ số CloudWatch sau khi thử cập nhật điểm. | Dự kiến | 2,0 | | Log theo batch và biểu đồ `Errors`, `Throttles`, `IteratorAge`. |
| | **Tổng** | | **12,0** | | |

Kết quả ngày 15/12. Hai bảng đều Active ở `us-east-1`. Khóa chính của `Scores` là `playerId` và của `Leaderboard` là `leaderboardId`, cả hai kiểu String. Streams của `Scores` đang bật với `NEW_AND_OLD_IMAGES`. Trust policy của `LabRole` cho phép dịch vụ Lambda đảm nhận role. Quyền `iam:PassRole` của phiên Lab và quyền đọc stream khi chạy Lambda sẽ được kiểm tra ở bước triển khai. Dữ liệu mẫu được lưu trên GitHub để dùng trong buổi kiểm thử Lambda.

### Nông Văn Cường

| Ngày | Công việc dự kiến | Trạng thái | Giờ dự kiến | Giờ thực tế | Minh chứng cần lưu |
| --- | --- | --- | ---: | ---: | --- |
| 14/12 | Chốt cấu trúc JSON của API và kiểm tra quyền sử dụng Lambda, API Gateway và S3. | Dự kiến | 1,5 | | Mẫu JSON có `topPlayers` và `generatedAt`, kèm kết quả kiểm tra quyền. |
| 14/12 | Viết Lambda đọc nhất quán item `GLOBAL`. Trả danh sách rỗng và `generatedAt: null` nếu chưa có kết quả. | Dự kiến | 1,5 | | Commit Lambda và hai mẫu phản hồi JSON. |
| 15/12 | Triển khai route `GET /leaderboard` qua HTTP API, đặt reserved concurrency 4 cho Lambda đọc và gọi thử API. | Dự kiến | 1,5 | | Ảnh hoặc CLI xác nhận route, reserved concurrency và phản hồi API. Lưu lỗi quyền nếu có. |
| 15/12 | Viết script giả lập 1.000 người chơi, cho phép đặt tốc độ gửi và đếm riêng số lượt cập nhật thành công. | Dự kiến | 1,5 | | Commit script, lệnh chạy và log kiểm thử. |
| 15/12 | Viết `index.html` và JavaScript để hiển thị Top 10, gọi API mỗi giây và nhận biết `updateId` mới. | Dự kiến | 2,0 | | Commit mã trang web và ảnh hiển thị thử. |
| 16/12 | Đưa trang lên S3 private, mở bằng URL ký sẵn và cấu hình CORS theo origin. Kiểm tra website trước và sau một lượt cập nhật điểm. | Dự kiến | 2,0 | | Ảnh cấu hình S3 và ảnh website trước, sau khi điểm đổi. |
| 16/12 | Chạy thử tải ngắn và đo độ trễ từ lúc gửi cập nhật đến lúc website hiển thị. | Dự kiến | 2,0 | | Lệnh chạy, số lượt ghi thành công, số mẫu đo, số lượt hết thời gian chờ và p95 nếu đủ mẫu. |
| | **Tổng** | | **12,0** | | |

### Tiêu chí kiểm tra cuối tuần

1. Một lượt ghi đủ điểm vào Top 10 đi qua Streams và Lambda. API và website hiển thị đúng `updateId` của lượt ghi đó.
2. Trường hợp đồng điểm trả đúng thứ tự. Sau một loạt cập nhật và khi stream xử lý hết, Top 10 khớp với dữ liệu trong `Scores`.
3. Có minh chứng batch size tối đa 10 và tổng reserved concurrency của hai Lambda là 5, trong giới hạn 10. Nếu Lab từ chối đặt giới hạn, ghi rõ phần cấu hình chưa xác minh và đính kèm thông báo lỗi.
4. Sau khi luồng chính chạy ổn định, thử gửi khoảng 1.100 lượt cập nhật trong 60 giây với 1.000 người chơi giả lập. Ghi số lượt ghi thành công, số mẫu thấy đúng `updateId`, số mẫu hết thời gian chờ và p95 nếu có đủ dữ liệu. Đây là lần đo thử trước bài kiểm thử tải chính thức.

## 4. KẾ HOẠCH DỰ KIẾN TUẦN 3

| Thành viên | Công việc dự kiến |
| --- | --- |
| Lương Viết Vĩ Đông | Hoàn thiện log JSON và chỉ số độ tươi của Top 10. Tạo CloudWatch alarms cho lỗi Lambda, throttling và stream lag, rồi kiểm tra SNS gửi thông báo. Chuẩn bị PITR trên bảng `Scores`. |
| Nông Văn Cường | Hoàn thiện script đo độ trễ từ lúc ghi điểm tới lúc website hiển thị, tích hợp số lượt ghi thành công và p95 vào CloudWatch Dashboard. Rà quyền truy cập website và API, bổ sung hướng dẫn triển khai và dọn tài nguyên. |

Tuần 4 sẽ chạy phép thử chính thức với ít nhất 1.000 lượt cập nhật thành công mỗi phút, lưu chỉ số CloudWatch, tiến hành một lần khôi phục từ PITR và đo RTO đến khi API trả bảng xếp hạng đúng trở lại. Nhóm tổng hợp chi phí, dọn tài nguyên và quay demo dài tối đa 10 phút.

## 5. KHAI BÁO SỬ DỤNG TRÍ TUỆ NHÂN TẠO

AI hỗ trợ soạn kế hoạch tuần 2, kiểm tra cấu hình trên Learner Lab, chụp ảnh minh chứng và chuẩn bị dữ liệu mẫu.
