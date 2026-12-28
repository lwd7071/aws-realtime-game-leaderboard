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

## Tái lập thử tải tuần 3

Chạy trên AWS Learner Lab của Cường tại `us-east-1` bằng quyền của phiên CloudShell.
Kiểm tra API trả HTTP 200, website S3 mở được bằng URL ký sẵn, CORS cho phép origin S3
và bảng Top 10 tự làm mới trước khi bắt đầu đo. Lưu JSON cấu hình Lambda, trigger, S3
Block Public Access và hai mức reserved concurrency. Giữ URL ký sẵn trong phiên sử dụng.

### Gửi tải và đọc mẫu

1. Chọn một prefix riêng cho dữ liệu giả lập. Đưa cùng tập người chơi giả lập về mức điểm
   ban đầu thấp trước mỗi lượt và chờ Streams ổn định. Chọn `PROBE_SCORE` cao hơn Top 10
   ban đầu. Giữ prefix, điểm probe, số người chơi và lịch gửi giống nhau ở hai lượt chính.
2. Mở website bằng URL ký sẵn, chờ website đọc được bảng xếp hạng và chạy nội dung
   `scripts/observe_load.js` trong console trình duyệt. Giữ trang hoạt động trong lúc thử.
3. Chạy lệnh dưới đây trên CloudShell cho mỗi lượt, đổi `RUN` giữa hai lượt. Với lượt nhỏ,
   giảm tham số xuống `--players 20 --updates 30 --samples 2`.

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
RUN=week3-run-1
PREFIX=W3-CUONG-SIM
PROBE_SCORE=40000
python3 scripts/load_grouped.py --account "$ACCOUNT" --player-prefix "$PREFIX" \
  --players 1000 --updates 1100 --window 60 --samples 20 --probe-score "$PROBE_SCORE" \
  --output "$RUN-load.json"
```

4. Chờ ít nhất 30 giây sau khi bộ gửi kết thúc. Chạy `window.exportWeek3Samples()` trên
   cùng trang để lưu CSV rồi đưa CSV lên CloudShell. Đổi tên CSV theo mã lượt để đối chiếu.
5. Tổng hợp và xuất số liệu. Dùng `--publish` một lần cho mỗi JSON để tránh đếm trùng
   thông lượng. Có thể chạy bỏ cờ đó để tính lại p95 local.

```bash
python3 scripts/measure_load.py "$RUN-load.json" "$RUN-browser.csv" --publish > "$RUN-result.json"
```

`successfulWithinWindow` đếm các ghi được DynamoDB xác nhận trước hạn 60 giây.
p95 toàn lượt dùng phương pháp nearest rank trên các mẫu nhìn thấy trong hạn 30 giây.
Giữ số mẫu không thấy, mẫu có lỗi đồng hồ và probe ghi thất bại. Hai đồng hồ cần cùng giờ UTC
và được kiểm tra sai lệch trước khi đo. Độ tươi bằng thời điểm trình duyệt quan sát trừ
`generatedAt` đang hiển thị.

### Dashboard và minh chứng

Điền tên Lambda thực tế trước khi chạy. Sau khi CloudWatch nhận dữ liệu, tạo dashboard
và xuất metric theo phút trong khung giờ của lượt tải.

```bash
READER=your-reader-function
WRITER=your-writer-function
python3 infra/week3_dashboard.py "$RUN-load.json" --reader "$READER" --writer "$WRITER" > "$RUN-dashboard.json"
aws cloudwatch put-dashboard --dashboard-name "GameLeaderboard-$RUN" --dashboard-body "file://$RUN-dashboard.json"
python3 infra/week3_dashboard.py "$RUN-load.json" --reader "$READER" --writer "$WRITER" \
  --export-csv > "$RUN-cloudwatch.csv"
```

Đối chiếu các điểm p95 từng phút trên dashboard với mẫu của phút tương ứng. Dùng p95 toàn
lượt trong JSON khi so hai lần chạy. Lưu JSON tải, CSV trình duyệt, JSON kết quả, cấu hình
dashboard và CSV CloudWatch vào thư mục minh chứng cá nhân. Thử một lượt đồng điểm và lưu
Top 10 mong đợi, Top 10 thực tế và ảnh trước/sau. Dọn tài nguyên thử riêng sau khi lấy đủ
minh chứng, ghi lại những tài nguyên đã dọn hoặc giữ.

Trong tuần 2, gửi từng yêu cầu ghi được 590/1.100 lượt trong 60 giây, có thêm 64 lượt sau
hạn và 446 lượt chưa gửi. Website thấy 12/20 mẫu, p95 là 15,630 giây. Gửi theo nhóm giao dịch
ghi được 1.100/1.100 lượt trong 57,504 giây, website thấy 20/20 mẫu, p95 là 2,223 giây.
Dùng kết quả gửi theo nhóm làm mốc chính vì đạt mục tiêu thông lượng. [Số liệu tuần 2](../evidence/week-02/24110176-nong-van-cuong/s3-top10-full-load.json)

Tham chiếu [cấu hình CloudWatch Dashboard](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch-Dashboard-Body-Structure.html).

### Kết quả trên Lab của Cường ngày 21/12/2026

Hai lượt dùng cùng cấu hình ở us-east-1, mỗi lượt 110 giao dịch, mỗi giao dịch 10 cập nhật
trên tổng cộng 1.000 người chơi. Chrome mở trang bằng URL ký sẵn theo tên miền
`<bucket>.s3.us-east-1.amazonaws.com` để khớp origin CORS. Với Boto3, đặt
`endpoint_url="https://s3.us-east-1.amazonaws.com"` và dùng S3 virtual-hosted style khi ký.
Trình duyệt và bộ gửi cùng chạy trên một máy. Độ tươi còn phụ thuộc chênh lệch đồng hồ
giữa máy này và Lambda tạo `generatedAt`.

| Lượt | Ghi trong 60 giây | Thời gian gửi | Mẫu | Timeout | p95 toàn lượt | Độ tươi cực đại |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [2783f3d10623](../evidence/week-03/24110176-nong-van-cuong/run1-result.json) | 1.100 | 57,758 s | 20/20 | 0 | 1.999 ms | 832 ms |
| [c54f237bf8af](../evidence/week-03/24110176-nong-van-cuong/run2-result.json) | 1.100 | 57,741 s | 20/20 | 0 | 2.433 ms | 1.265 ms |

Mỗi lượt có 0 ghi lỗi, 0 ghi ngoài hạn và 0 chưa gửi. CloudWatch đếm 470 và 630 lượt
ghi ở hai phút UTC liên tiếp cho từng RunId. Các biểu đồ p95 dùng thống kê từng phút
của CloudWatch. [Biểu đồ lượt 1](../evidence/week-03/24110176-nong-van-cuong/run1-metrics.png)
và [biểu đồ lượt 2](../evidence/week-03/24110176-nong-van-cuong/run2-metrics.png)
ghép từ ảnh trả về bởi GetMetricWidgetImage.

Các chỉ số AWS/Lambda theo tên hàm bao gồm hoạt động dọn dữ liệu và có chung phút
11:19 UTC. Lambda ghi có Throttles, IteratorAge tối đa 104.288 ms và 205.546 ms
trong hai cửa sổ, Errors bằng 0. Lambda quét lại Scores hiện tại khi xử lý batch nên
website có thể thấy điểm mới trong khi luồng vẫn còn sự kiện cũ. Hai lượt đã dùng cùng
prefix sau khi dọn dữ liệu, có thể còn tồn đọng sự kiện từ lượt trước.
[CSV lượt 1](../evidence/week-03/24110176-nong-van-cuong/run1-cloudwatch.csv) ·
[CSV lượt 2](../evidence/week-03/24110176-nong-van-cuong/run2-cloudwatch.csv)

Sau khi dọn người chơi thử, hai lần đọc nhất quán cho thấy 1.020 bản ghi và Top 10
khớp với GLOBAL và API. Bản Lambda ghi đang triển khai chuyển trường updatedAt thiếu
thành 0 và giữ giá trị null nếu người chơi có trường này bằng null. Ca bảng rỗng tuần 3
dùng DynamoDB mô phỏng. [Kiểm tra đồng điểm](../evidence/week-03/24110176-nong-van-cuong/tie-verification.json)
· [Thử updatedAt](../evidence/week-03/24110176-nong-van-cuong/live-timestamps.json)

## Kiểm thử tuần 4 trên Lab Cường

Cần Python 3.11 trở lên, boto3, Playwright và Chrome. Chạy từ thư mục gốc. Dùng
`python scripts/check_leaderboard_browser.py` để kiểm tra phục hồi sau HTTP 500 bằng
phản hồi mô phỏng. Chạy `python -m unittest discover -s scripts` để kiểm tra bộ đối chiếu.

### Chuẩn bị và đo

- Kiểm tra tài khoản, Region, trạng thái trigger, API trả 200, CORS và URL S3 ký sẵn.
  Chỉ bắt đầu khi website hiện Top 10 và stream đã xử lý xong dữ liệu trước đó.
- Mỗi lượt mở một trang mới. Cài `scripts/observe_load.js` trong console trước khi gửi.
  Dùng prefix thử mới, kiểm tra chưa có bản ghi trùng. Chọn điểm mẫu cao hơn điểm
  lớn nhất hiện có. Nếu giữ cùng tập người chơi qua hai lượt, tăng điểm mẫu lượt 2
  để mẫu mới vẫn xuất hiện trong Top 10. Không dọn dữ liệu giữa hai lượt.
- Chạy các lệnh sau trong Bash với ACCOUNT, PREFIX và PROBE_SCORE đã xác định.
  Đặt N bằng 1 hoặc 2. Thư mục OUT cần có sẵn.

```bash
OUT=evidence/week-04/24110176-nong-van-cuong
RUN="$OUT/run$N"
python scripts/load_grouped.py --week 4 --account "$ACCOUNT" --player-prefix "$PREFIX" \
  --probe-score "$PROBE_SCORE" --players 1000 --updates 1100 --samples 20 --window 60 \
  --output "$RUN-load.json"
```

Chờ thêm 30 giây sau khi bộ gửi kết thúc. Gọi `window.exportWeek3Samples()` trong
console, lưu CSV thành `run1-browser.csv` hoặc `run2-browser.csv` trong OUT. Tên hàm
giữ tương thích tuần 3. Đối chiếu với RunId trước khi phát chỉ số, chỉ phát một lần.

```bash
python scripts/measure_load.py "$RUN-load.json" "$RUN-browser.csv" --publish > "$RUN-result.json"
python infra/week3_dashboard.py "$RUN-load.json" --reader get-leaderboard \
  --writer update-leaderboard > "$RUN-dashboard.json"
ID=$(python -c 'import json,sys;print(json.load(open(sys.argv[1]))["runId"])' "$RUN-load.json")
aws cloudwatch put-dashboard --region us-east-1 --dashboard-name "GameLeaderboard-W4-$ID" \
  --dashboard-body "file://$RUN-dashboard.json"
python infra/week3_dashboard.py "$RUN-load.json" --reader get-leaderboard \
  --writer update-leaderboard --export-csv > "$RUN-cloudwatch.csv"
```

Đợi CloudWatch có số liệu rồi xuất lại CSV nếu còn thiếu. Lưu ảnh Dashboard đúng
RunId. Chờ qua mốc end của dashboard lượt 1 và kiểm tra Lambda không còn xử lý
tồn đọng trước khi bắt đầu lượt 2. Các chỉ số AWS/Lambda theo tên hàm có thể gồm
hoạt động khác trong cùng phút.

### Chốt kết quả

Sau mốc end lượt 2, ghi giờ UTC bắt đầu dọn. Chỉ xóa người chơi của hai lượt thử
sau khi kiểm tra prefix và updateId. Lưu `cleanup.json` gồm `startedAtUtc` theo ISO 8601
có múi giờ, `runIds` chứa hai mã lượt và `remaining` là số bản ghi thử còn lại sau khi đếm.
Giữ hạ tầng cho demo.

```bash
python scripts/check_week4.py "$OUT"
python scripts/lab_costs.py --account "$ACCOUNT"
```

Dùng số ghi xác nhận trong 60 giây để đánh giá mục tiêu. CloudWatch đếm cả ghi
thành công trễ. Khi thiếu dữ liệu Cost Explorer, giữ trạng thái chưa xác định.
Chi phí là số liệu tháng hiện hành của tài khoản trên mọi Region.
