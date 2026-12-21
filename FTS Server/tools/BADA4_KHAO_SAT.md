# Khảo sát ứng dụng BADA Family 4 cho FTS (khởi tạo 21/12/2026)

- Tài liệu người dùng cung cấp: "User Manual for the Base of Aircraft Data (BADA) Family 4"
  `D:\OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH\Documents\EIH-Technical-Report-121122-58-v1.4.pdf`
- Hiện trạng: engine dùng BADA 3.16 (264 bộ .APF/.OPF/.PTF/.PTD trong
  FTS Server/bluesky/resources/performance/BADA/, perfbada.py).
- Việc cần làm (bước 0): đọc manual nắm khác biệt mô hình (BADA4 = hệ số đa thức
  CL/CD/thrust/fuel, file ACM/XML, bao phủ rộng hơn, chính xác hơn ở biên bao);
  KIỂM TRA có DATA BADA4 không (manual ≠ data — data cần license EUROCONTROL
  riêng); đánh giá đường tích hợp: module perf mới cho BlueSky vs bộ tính ngoài
  (như hướng "bộ tính BADA độc lập" trong báo cáo TGĐ mục I.2).
- Lưu ý: dữ liệu BADA có bản quyền — không đưa ra ngoài repo (CLAUDE.md/guide 1.3).

## Phát hiện bước 0 (21/12)
- Repo ĐÃ CÓ **pyBADA 0.1.12** (thư viện chính thức EUROCONTROL, `FTS Server/pybada`)
  với module `bada4.py` đầy đủ (+ bada3.py, badaH.py) — nền tảng tính toán sẵn sàng.
- NHƯNG dữ liệu BADA4 chỉ có **DUMMY** (`src/aircraft/BADA4/DUMMY/` — xsd + tàu mẫu).
  Manual PDF ≠ data: cần bộ **ACM/XML từng loại tàu** theo license EUROCONTROL BADA 4
  (như đã xin được BADA 3.16). → HỎI người dùng: đã có bộ data BADA4 chưa, đặt ở đâu?
- Lộ trình đề xuất: (1) đọc manual chương mô hình (PTD/PTF Family-4, ACM structure);
  (2) nếu có data: nối pyBADA.bada4 vào "bộ tính BADA độc lập" (hướng báo cáo TGĐ
  I.2 — tính ngoài engine, đối chiếu ROCD/speed envelope thay bảng PTF 3.16 trong
  các verifier); (3) dài hạn: module perf BADA4 cho BlueSky (thay perfbada 3.16).
