# BÁO CÁO TIẾN ĐỘ TUẦN 4

Đề tài: Real-Time Game Leaderboard Application with DynamoDB Streams

Môn học: Cloud Computing, Đợt 2, HK1 2026-2027

Mã môn học: 261CLCO332779_04

Giảng viên hướng dẫn: Huỳnh Xuân Phụng

| Họ và tên | MSSV | Vai trò |
| --- | --- | --- |
| Lương Viết Vĩ Đông | 24110202 | Lambda cập nhật Top 10, CloudWatch alarms, SNS và phục hồi dữ liệu |
| Nông Văn Cường | 24110176 | API, website, thử tải và CloudWatch Dashboard |

## 1. LINK GITHUB CỦA NHÓM

[Repository](https://github.com/lwd7071/aws-realtime-game-leaderboard) · [Lịch sử commit](https://github.com/lwd7071/aws-realtime-game-leaderboard/commits/main/) · [Thư mục tuần 4](https://github.com/lwd7071/aws-realtime-game-leaderboard/tree/main/evidence/week-04)

## 2. MINH CHỨNG CÔNG VIỆC TUẦN 4

### 2.1. Lương Viết Vĩ Đông

- **Luồng cập nhật Top 10.** Lưu cấu hình trigger của bảng Scores và log một lượt ghi điểm kiểm tra. Đối chiếu cùng updateId trong Scores, GLOBAL và CloudWatch. Ghi lại lỗi nếu trigger bị tắt khi mở phiên Lab.
- **Giám sát và phục hồi.** Lưu bảng đối chiếu ba ngưỡng alarm với CSV của lượt tải cuối. Tổng hợp kết quả phục hồi đã đo ở tuần 3, gồm mốc yêu cầu PITR, bảng chuyển ACTIVE và API phục hồi trả đúng Top 10. [Minh chứng diễn tập tuần 3](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/281ba7f4781e2b43308578fe27cc11779564b250/evidence/week-03/24110202-luong-viet-vi-dong/06-pitr-rto.json)
- **Chi phí và dọn tài nguyên.** Lưu số liệu chi phí DynamoDB, Lambda và CloudWatch, danh sách tài nguyên phục hồi trước và sau khi dọn, cùng kết quả kiểm tra luồng chính.

[Thư mục minh chứng của Đông](https://github.com/lwd7071/aws-realtime-game-leaderboard/tree/main/evidence/week-04/24110202-luong-viet-vi-dong)

### 2.2. Nông Văn Cường

- **Thử tải trên Learner Lab.** Hai lượt grouped chạy ở hai cửa sổ tách biệt, đều ghi thành công 1.100 cập nhật trong 60 giây trên 1.000 người chơi. Cường dọn 1.000 người chơi thử sau cả hai lượt và xác nhận Top 10 ban đầu đã trở lại.

| Lượt | Ghi trong 60 giây | Mẫu hiện trên website | Timeout | Mẫu tính p95 | p95 hiển thị | Độ tươi Top 10 lớn nhất | IteratorAge lớn nhất | Throttles Lambda ghi |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| c15bfeaf8cae | 1.100 | 17/20 | 3 | 13 | 29.911 ms | 774 ms | 60.851 ms | 51 |
| aa4277e3fc1f | 1.100 | 20/20 | 0 | 15 | 5.661 ms | 587 ms | 63.974 ms | 90 |

Hai Lambda ghi nhận 0 Errors trong khung đo. Cường loại 4 mẫu ở lượt 1 và 5 mẫu ở lượt 2 do độ tươi âm. Log Lambda xác nhận 400/1.100 mã ở lượt 1 dù Streams có đủ 1.100 mã. Lượt 2 xác nhận đủ 1.100 mã trong log, trong đó mã cuối xuất hiện sau khung đo. [Tổng hợp số liệu và kịch bản của Cường](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/bbaa1191a930d25f4818669cbdf2dd37991b2ff6/evidence/week-04/24110176-nong-van-cuong/README.md)

- **API, website và chi phí.** Kiểm tra cuối xác nhận API trả đúng Top 10 sau khi dọn dữ liệu, CORS chấp nhận origin S3 đã cấu hình, truy cập S3 ẩn danh trả HTTP 403 và URL ký sẵn trả HTTP 200. Website tự làm mới khi điểm đổi. Chi phí ước tính trên Lab Cường là 0,005742 USD cho API Gateway và 0,0000603067 USD cho S3, cộng khoảng 0,0058 USD. [Kiểm tra API cuối](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/99717a6a48e06dfe0a1b3ffeb337c9e8b4abc88b/evidence/week-04/24110176-nong-van-cuong/api-final.json) · [S3 private](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/c89a16000fb3f1dbd7566656b4ae89083428cce6/evidence/week-04/24110176-nong-van-cuong/s3-private.json) · [Chi phí Cost Explorer](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/2536566323ddba0a812f6a170e8beedf3d31b52a/evidence/week-04/24110176-nong-van-cuong/costs.json)

[Thư mục minh chứng của Cường](https://github.com/lwd7071/aws-realtime-game-leaderboard/tree/main/evidence/week-04/24110176-nong-van-cuong)

### 2.3. Minh chứng chung

- Mỗi đầu việc gắn link commit và file minh chứng tương ứng. Ảnh AWS hoặc kết quả CLI có Account ID, Region và thời điểm kiểm tra.
- Hồ sơ cuối kỳ gồm báo cáo, sơ đồ kiến trúc theo bản triển khai, tổng chi phí, worklog và phần khai báo sử dụng AI. Video demo tối đa 10 phút, cả hai thành viên tham gia và trình bày hệ thống chạy trên AWS cùng phần giám sát.

## 3. BẢNG TIẾN ĐỘ TUẦN 4


### Lương Viết Vĩ Đông

| Ngày thực hiện | Công việc | Trạng thái | Thời gian thực hiện | Minh chứng |
| --- | --- | --- | ---: | --- |
| 28/12 | Kiểm tra trigger Scores khi mở Lab, xác nhận batch size 10, concurrency 1 và cấu hình SNS. Ghi thử một lượt và đối chiếu Scores, GLOBAL, CloudWatch. | Đã kiểm tra SNS và xác nhận luồng cập nhật Top 10 | 2 | [`75a3ed7`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/75a3ed743406af61a8b233d48d02870fe434b1b6), [Kết quả CLI và log](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/75a3ed743406af61a8b233d48d02870fe434b1b6/evidence/week-04/24110202-luong-viet-vi-dong/01-scores-stream-sns.json), [ảnh CloudShell](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/75a3ed743406af61a8b233d48d02870fe434b1b6/evidence/week-04/24110202-luong-viet-vi-dong/anh-thao-tac-aws/01-scores-stream-sns.jpg) |
| 28/12 | So ngưỡng Errors, Throttles và IteratorAge với lượt tải cuối. Tổng hợp RTO và quy trình phục hồi PITR. | Đã đối chiếu hai lượt tuần 4. Throttles và IteratorAge vượt ngưỡng ở cả hai lượt. Đã tổng hợp RTO PITR | 2 | [`d470fa7`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/d470fa7c4577b5d3b11eaaa28a25d39fb4fac3bb), [Bảng đối chiếu alarm tuần 4](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/d470fa7c4577b5d3b11eaaa28a25d39fb4fac3bb/evidence/week-04/24110202-luong-viet-vi-dong/02-alarms-pitr-review.md), [Cấu hình alarm của Đông](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/3ee02b040ebeae22c6015ffc63ef17d8be3e5a93/evidence/week-03/24110202-luong-viet-vi-dong/10-live-alarms-sns.json) · [CSV lượt 1](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/a098f10ab1ad5836284647c1c634d289fa31b030/evidence/week-04/24110176-nong-van-cuong/run1-cloudwatch.csv) · [CSV lượt 2](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/ca091b607c838cc55f5685b81c65e39fe5f4c098/evidence/week-04/24110176-nong-van-cuong/run2-cloudwatch.csv) · [Mốc dọn dữ liệu](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/c8267c968becb3d7a9941a7e96a4cb6c72c795f3/evidence/week-04/24110176-nong-van-cuong/cleanup.json) |
| 28/12 | Ghi nhận chi phí DynamoDB, Lambda và CloudWatch. Dọn tài nguyên PITR thử sau khi lưu minh chứng, rồi kiểm tra luồng chính. | Đã lấy chi phí và kiểm kê trước khi dọn. Chờ quay demo xong | 1 | [`8cd299c`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/8cd299c16a091f4006545854a26a4e248fa35f9f), [Chi phí và thứ tự dọn](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/8cd299c16a091f4006545854a26a4e248fa35f9f/evidence/week-04/24110202-luong-viet-vi-dong/03-cost-cleanup-checklist.md), [JSON kiểm kê](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/8cd299c16a091f4006545854a26a4e248fa35f9f/evidence/week-04/24110202-luong-viet-vi-dong/03-pitr-inventory.json), [ảnh Cost Explorer](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/8cd299c16a091f4006545854a26a4e248fa35f9f/evidence/week-04/24110202-luong-viet-vi-dong/anh-thao-tac-aws/03-aws-cost-explorer.jpg), [ảnh CloudShell](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/8cd299c16a091f4006545854a26a4e248fa35f9f/evidence/week-04/24110202-luong-viet-vi-dong/anh-thao-tac-aws/03-pitr-inventory.jpg) |
| 28/12 | Rà minh chứng, góp phần hoàn thiện báo cáo và sơ đồ. Tham gia quay demo và trình bày phần cập nhật Top 10, alarm và phục hồi. | Đã chuẩn bị phần trình bày của Đông. Chờ quay chung | 3 | [Dàn ý demo](#4-báo-cáo-và-demo) |
| | **Tổng** | | **8** | |

**Kết quả kiểm tra luồng cập nhật.** Trigger Scores bị tắt do chính sách cấp tổ chức từ chối quyền `dynamodb:DescribeStream` của phiên LabRole. Sau khi bật lại, lần ghi 257 điểm vào Scores chưa hiện trong GLOBAL trong thời gian chờ. Lần thử lại ghi 258 điểm, lên hạng 1 và có cùng updateId trong Scores, GLOBAL và log CloudWatch. Trigger kết thúc ở Enabled, batch size 10 và reserved concurrency 1. Cả ba alarm vẫn nối với SNS và có một email đã xác nhận.

### Nông Văn Cường

| Ngày thực hiện | Công việc | Trạng thái | Thời gian thực hiện | Minh chứng |
| --- | --- | --- | ---: | --- |
| 28/12 | Chạy hai lượt tải theo các cửa sổ đo tách biệt. Đối chiếu thông lượng, số mẫu, p95, độ tươi Top 10, IteratorAge và Throttles. | Đã thử hai lượt tách biệt và lưu Dashboard cho cả hai | 3 | **Lượt 1** [`c89e325`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/c89e3250634f8fdf6727b97ed8e007394c3c104a), [JSON tải](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/c89e3250634f8fdf6727b97ed8e007394c3c104a/evidence/week-04/24110176-nong-van-cuong/run1-load.json), [JSON độ trễ](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/c89e3250634f8fdf6727b97ed8e007394c3c104a/evidence/week-04/24110176-nong-van-cuong/run1-result.json), [mẫu Chrome](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/c89e3250634f8fdf6727b97ed8e007394c3c104a/evidence/week-04/24110176-nong-van-cuong/run1-browser.csv), [`a098f10`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/a098f10ab1ad5836284647c1c634d289fa31b030), [CSV CloudWatch](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/a098f10ab1ad5836284647c1c634d289fa31b030/evidence/week-04/24110176-nong-van-cuong/run1-cloudwatch.csv), [cấu hình Dashboard](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/a098f10ab1ad5836284647c1c634d289fa31b030/evidence/week-04/24110176-nong-van-cuong/run1-dashboard.json), [`593074a`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/593074ad6acd6aa106864210df89d7cbd3127e43), [ảnh Dashboard](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/593074ad6acd6aa106864210df89d7cbd3127e43/evidence/week-04/24110176-nong-van-cuong/run1-dashboard-console.jpg), [`f03e463`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/f03e463890406dde977a0c145ae41250b02a54db), [đối chiếu sự kiện](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/f03e463890406dde977a0c145ae41250b02a54db/evidence/week-04/24110176-nong-van-cuong/run1-event-audit.json), [đối chiếu Top 10](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/f03e463890406dde977a0c145ae41250b02a54db/evidence/week-04/24110176-nong-van-cuong/run1-top10.json)<br>**Lượt 2** [`6aae7d0`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/6aae7d034f35ac99e649ffc639737a192000bf44), [JSON tải](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/6aae7d034f35ac99e649ffc639737a192000bf44/evidence/week-04/24110176-nong-van-cuong/run2-load.json), [JSON độ trễ](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/6aae7d034f35ac99e649ffc639737a192000bf44/evidence/week-04/24110176-nong-van-cuong/run2-result.json), [mẫu Chrome](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/6aae7d034f35ac99e649ffc639737a192000bf44/evidence/week-04/24110176-nong-van-cuong/run2-browser.csv), [`ca091b6`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/ca091b607c838cc55f5685b81c65e39fe5f4c098), [CSV CloudWatch](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/ca091b607c838cc55f5685b81c65e39fe5f4c098/evidence/week-04/24110176-nong-van-cuong/run2-cloudwatch.csv), [cấu hình Dashboard](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/ca091b607c838cc55f5685b81c65e39fe5f4c098/evidence/week-04/24110176-nong-van-cuong/run2-dashboard.json), [`53abbf7`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/53abbf7827782ddac38f4f90054596c868e8e084), [ảnh Dashboard](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/53abbf7827782ddac38f4f90054596c868e8e084/evidence/week-04/24110176-nong-van-cuong/run2-dashboard-console.jpg), [`60d04ec`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/60d04ecab7d44a1e5c425f314ae0993cb3284300), [đối chiếu sự kiện](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/60d04ecab7d44a1e5c425f314ae0993cb3284300/evidence/week-04/24110176-nong-van-cuong/run2-stream.json), [đối chiếu Top 10](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/60d04ecab7d44a1e5c425f314ae0993cb3284300/evidence/week-04/24110176-nong-van-cuong/run2-top10.json) |
| 28/12 | Kiểm tra API, CORS, S3 private và website tự làm mới. Tổng hợp chi phí API Gateway và S3. | Đã kiểm tra API, CORS, website và chi phí sau thử tải | 2 | [`2443100`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/24431002b40d22f054594427caef51cc78137544), [API và CORS](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/24431002b40d22f054594427caef51cc78137544/evidence/week-04/24110176-nong-van-cuong/api-retest.json), [`c89a160`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/c89a16000fb3f1dbd7566656b4ae89083428cce6), [S3 private](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/c89a16000fb3f1dbd7566656b4ae89083428cce6/evidence/week-04/24110176-nong-van-cuong/s3-private.json), [ảnh website lượt 1](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/c89e3250634f8fdf6727b97ed8e007394c3c104a/evidence/week-04/24110176-nong-van-cuong/run1-after.png), [ảnh website lượt 2](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/6aae7d034f35ac99e649ffc639737a192000bf44/evidence/week-04/24110176-nong-van-cuong/run2-after.png), [`c8267c9`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/c8267c968becb3d7a9941a7e96a4cb6c72c795f3), [log dọn dữ liệu](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/c8267c968becb3d7a9941a7e96a4cb6c72c795f3/evidence/week-04/24110176-nong-van-cuong/cleanup.json), [Top 10 sau khi dọn](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/c8267c968becb3d7a9941a7e96a4cb6c72c795f3/evidence/week-04/24110176-nong-van-cuong/restored.json), [`99717a6`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/99717a6a48e06dfe0a1b3ffeb337c9e8b4abc88b), [API cuối](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/99717a6a48e06dfe0a1b3ffeb337c9e8b4abc88b/evidence/week-04/24110176-nong-van-cuong/api-final.json), [`2536566`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/2536566323ddba0a812f6a170e8beedf3d31b52a), [chi phí API Gateway và S3](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/2536566323ddba0a812f6a170e8beedf3d31b52a/evidence/week-04/24110176-nong-van-cuong/costs.json) |
| | Rà minh chứng, góp phần hoàn thiện báo cáo và sơ đồ. Tham gia quay demo và trình bày phần API, website, thử tải và Dashboard. | Đã chuẩn bị kịch bản. Chờ quay demo chung | 3 | [`8960eb3`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/8960eb3e5f5879337fe9c7a0784829299d61637f), [`bbaa119`](https://github.com/lwd7071/aws-realtime-game-leaderboard/commit/bbaa1191a930d25f4818669cbdf2dd37991b2ff6), [Tổng hợp số liệu và kịch bản của Cường](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/bbaa1191a930d25f4818669cbdf2dd37991b2ff6/evidence/week-04/24110176-nong-van-cuong/README.md) |
| | **Tổng** | | **8** | |

## 4. Báo cáo và demo


| Phần | Người trình bày | Nội dung |
| --- | --- | --- |
| Luồng ghi điểm | Đông | Ghi một lượt điểm trên Lab và đối chiếu updateId qua Scores, GLOBAL và log Lambda. |
| Website và thử tải | Cường | Mở website, cho thấy Top 10 tự làm mới và đọc throughput, p95, độ tươi Top 10 trên Dashboard. |
| Cảnh báo và phục hồi | Đông | Mở lịch sử CloudWatch và minh chứng SNS. Giải thích bản phục hồi PITR và mốc kết thúc của RTO. |

https://drive.google.com/file/d/1UiwSGv3fySuy_WSM-wxYeC5tGBZnxRPY/view?usp=drive_link

[Báo cáo tổng hợp cuối kỳ (DOCX)](https://github.com/lwd7071/aws-realtime-game-leaderboard/blob/14a23c8baa6ebe26f4d319c246cce67c147e75df/evidence/week-04/B%C3%81O%20C%C3%81O%20T%E1%BB%94NG%20H%E1%BB%A2P.docx)
