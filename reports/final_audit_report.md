# Final Dataset Audit

- metadata_final tồn tại: no
- Số findings audit: 11
- Số leakage findings: 0
- Target final/class: 1000

- [warning] train_folder_count: train có 0/70 folder class.
- [warning] val_folder_count: val có 0/70 folder class.
- [warning] test_folder_count: test có 0/70 folder class.
- [warning] metadata_final_exists: Chưa có metadata_final.csv; audit đang chạy ở trạng thái ban đầu.
- [warning] review_class_coverage: Chỉ mới review 59/70 class: 001, 002, 003, 004, 005, 006, 007, 008, 009, 010, 011, 012, 013, 014, 015, 016, 017, 018, 019, 020, 021, 022, 023, 024, 025, 026, 027, 028, 029, 030, 031, 032, 033, 034, 035, 036, 038, 040, 041, 042, 043, 044, 045, 046, 047, 048, 049, 050, 052, 053, 054, 055, 056, 058, 059, 060, 061, 065, 069.
- [warning] review_manifest_pending: Review manifest còn 1661 ảnh pending, chưa chốt đủ quyết định review.
- [warning] batch_test_status: Đây là batch crawl/review thủ công, chưa phải final dataset vì chưa chạy split final.
- [pass] freshness_stage_status: Freshness stage đã đánh giá 2282 ảnh; dried/specimen=12.
- [warning] final_dataset_readiness: Chưa đủ điều kiện tạo final dataset vì mới review 59/70 class, target=1000/class và chưa chạy split final.
- [warning] main_training_readiness: Chưa đủ điều kiện train chính vì final dataset chưa sẵn sàng.
- [pass] train_val_test_leakage: Không phát hiện leakage exact/near-duplicate giữa các split.
