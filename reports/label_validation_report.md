# Label Validation Report

- Tổng số class: 70
- Số class cần review: 11
- Tổng số cảnh báo/lỗi: 11

## Các class cần review

- `003` Bạch đồng nữ | Stemona tuberosa Lour. | Trang nguồn có khả năng lỗi/dòng lặp; yêu cầu Codex scrape và đánh dấu cần kiểm tra chuyên gia; Seed đánh dấu NEEDS_REVIEW, ưu tiên source nếu có.
- `008` Cà gai leo | Solanum hainanense Hance | Có thể cần kiểm tra đồng danh Solanum procumbens
- `009` Cam thảo đất | Scoparia dulcis L. | Nguồn có thể viết nhầm duicis/dulcis; cần kiểm tra; Tên khoa học seed/source lệch: 'Scoparia dulcis L.' vs 'Scoparia duicis L.'.
- `024` Đinh lăng | Polyscias fruticosa (L.) Harms | Nguồn có thể lỗi ký tự; cần xác minh fruticosa; Tên khoa học seed/source lệch: 'Polyscias fruticosa (L.) Harms' vs 'Polyscias ịrmicosa (L.) Harms'.
- `027` Gai | Boehmeria nivea (L.) Gaudich. | Nguồn có thể viết nivera/nivea; cần kiểm tra; Tên khoa học seed/source lệch: 'Boehmeria nivea (L.) Gaudich.' vs 'Boehmeria nivera (L.) Gaudich.'.
- `032` Hương nhu tía | Ocimum tenuiflorum L. | Tên khoa học seed/source lệch: 'Ocimum tenuiflorum L.' vs 'Ocimum tenuiﬂorum L.'.
- `040` Kinh giới | Elsholtzia ciliata (Thunb.) Hyland. | Seed và source khác chính tả/tác giả; giữ seed, cần review.
- `053` Ổi | Psidium guajava L. | Nguồn có thể viết guyjava/guajava; cần kiểm tra; Tên khoa học seed/source lệch: 'Psidium guajava L.' vs 'Psidium guyjava L.'.
- `056` Rau má | Centella asiatica (L.) Urb. | Nguồn có thể lỗi khoảng trắng; cần kiểm tra; Tên khoa học seed/source lệch: 'Centella asiatica (L.) Urb.' vs 'Centella asiati ca (L.) Urb.'.
- `057` Râu mèo | Orthosiphon spiralis (Lour.) Merr. | Có thể cần kiểm tra đồng danh Orthosiphon aristatus
- `067` Xạ can | Belamcanda chinensis (L.) DC. | Có thể cần kiểm tra đồng danh Iris domestica

## Validation findings

- [warning] class `003` - ten_khoa_hoc: Tên khoa học seed/source khác nhau.
- [warning] class `009` - ten_khoa_hoc: Tên khoa học seed/source khác nhau.
- [warning] class `024` - ten_khoa_hoc: Tên khoa học seed/source khác nhau.
- [warning] class `027` - ten_khoa_hoc: Tên khoa học seed/source khác nhau.
- [warning] class `032` - ten_khoa_hoc: Tên khoa học seed/source khác nhau.
- [warning] class `040` - ten_khoa_hoc: Tên khoa học seed/source khác nhau.
- [info] class `050` - ho_thuc_vat: Thiếu họ thực vật từ source.
- [warning] class `053` - ten_khoa_hoc: Tên khoa học seed/source khác nhau.
- [warning] class `056` - ten_khoa_hoc: Tên khoa học seed/source khác nhau.
- [info] class `068` - ho_thuc_vat: Thiếu họ thực vật từ source.
- [warning] class `002,003` - ten_khoa_hoc: Tên khoa học xuất hiện ở nhiều class.
