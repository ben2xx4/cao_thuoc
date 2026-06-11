# Dataset Summary

- Raw images: 2282
- Cleaned images: 2282
- Freshness-evaluated images: 2282
- Reviewed images: 1661
- Final split images: 0

- Classes under target_final_per_class (1000): 70
- Label rows with needs_review=true: 11
- Rejected dried/specimen images: 12

## Low coverage classes

- `001` 001_Bac_ha: 0 ảnh
- `002` 002_Bach_bo: 0 ảnh
- `003` 003_Bach_dong_nu: 0 ảnh
- `004` 004_Bach_hoa_xa_thiet_thao: 0 ảnh
- `005` 005_Ban_ha_nam: 0 ảnh
- `006` 006_Bo_chinh_sam: 0 ảnh
- `007` 007_Bo_cong_anh: 0 ảnh
- `008` 008_Ca_gai_leo: 0 ảnh
- `009` 009_Cam_thao_dat: 0 ảnh
- `010` 010_Co_man_trau: 0 ảnh
- `011` 011_Co_nho_noi: 0 ảnh
- `012` 012_Co_sua_la_nho: 0 ảnh
- `013` 013_Co_tranh: 0 ảnh
- `014` 014_Co_xuoc: 0 ảnh
- `015` 015_Coi_xay: 0 ảnh
- `016` 016_Cuc_hoa: 0 ảnh
- `017` 017_Cot_khi: 0 ảnh
- `018` 018_Danh_danh: 0 ảnh
- `019` 019_Cuc_tan: 0 ảnh
- `020` 020_Dau_tam: 0 ảnh
- `021` 021_Dia_hoang: 0 ảnh
- `022` 022_Dia_lien: 0 ảnh
- `023` 023_Diep_ha_chau: 0 ảnh
- `024` 024_Dinh_lang: 0 ảnh
- `025` 025_Don_la_do: 0 ảnh
- `026` 026_Dua_can: 0 ảnh
- `027` 027_Gai: 0 ảnh
- `028` 028_Gung: 0 ảnh
- `029` 029_Ha_kho_thao: 0 ảnh
- `030` 030_Hoac_huong: 0 ảnh
- `031` 031_Hung_chanh: 0 ảnh
- `032` 032_Huong_nhu_tia: 0 ảnh
- `033` 033_Huyet_du: 0 ảnh
- `034` 034_Hy_thiem: 0 ảnh
- `035` 035_Ich_mau: 0 ảnh
- `036` 036_Ke_dau_ngua: 0 ảnh
- `037` 037_Kho_sam_cho_la: 0 ảnh
- `038` 038_Kim_ngan: 0 ảnh
- `039` 039_Kim_tien_thao: 0 ảnh
- `040` 040_Kinh_gioi: 0 ảnh
- `041` 041_La_lot: 0 ảnh
- `042` 042_Ma_de: 0 ảnh
- `043` 043_Mach_mon: 0 ảnh
- `044` 044_Man_tuoi: 0 ảnh
- `045` 045_Mo_qua: 0 ảnh
- `046` 046_Mo_tam_the: 0 ảnh
- `047` 047_Nang: 0 ảnh
- `048` 048_Ngai_cuu: 0 ảnh
- `049` 049_Nghe: 0 ảnh
- `050` 050_Ngu_gia_bi_chan_chim: 0 ảnh
- `051` 051_Nhan_tran: 0 ảnh
- `052` 052_Nhot: 0 ảnh
- `053` 053_Oi: 0 ảnh
- `054` 054_Phen_den: 0 ảnh
- `055` 055_Quyt: 0 ảnh
- `056` 056_Rau_ma: 0 ảnh
- `057` 057_Rau_meo: 0 ảnh
- `058` 058_Rau_sam: 0 ảnh
- `059` 059_Sa: 0 ảnh
- `060` 060_Sai_dat: 0 ảnh
- `061` 061_San_day: 0 ảnh
- `062` 062_Sim: 0 ảnh
- `063` 063_Thien_mon_dong: 0 ảnh
- `064` 064_Tia_to: 0 ảnh
- `065` 065_Trac_bach_diep: 0 ảnh
- `066` 066_Trinh_nu_hoang_cung: 0 ảnh
- `067` 067_Xa_can: 0 ảnh
- `068` 068_Xich_dong_nam: 0 ảnh
- `069` 069_Xuyen_tam_lien: 0 ảnh
- `070` 070_Y_di: 0 ảnh

## Freshness counts

- fresh_likely: 2070
- uncertain: 200
- dried_or_specimen: 12

## Top reject reasons

- missing_local_path: 244
- too_blurry: 225
- missing_local_file: 152

## Duplicate summary

- unique | n/a: 2255
- duplicate_review | whash: 19
- duplicate_kept | n/a: 4
- duplicate_removed | sha256: 3
- duplicate_removed | phash: 1

## Label needs_review

- `003` Bạch đồng nữ | Trang nguồn có khả năng lỗi/dòng lặp; yêu cầu Codex scrape và đánh dấu cần kiểm tra chuyên gia; Seed đánh dấu NEEDS_REVIEW, ưu tiên source nếu có.
- `008` Cà gai leo | Có thể cần kiểm tra đồng danh Solanum procumbens
- `009` Cam thảo đất | Nguồn có thể viết nhầm duicis/dulcis; cần kiểm tra; Tên khoa học seed/source lệch: 'Scoparia dulcis L.' vs 'Scoparia duicis L.'.
- `024` Đinh lăng | Nguồn có thể lỗi ký tự; cần xác minh fruticosa; Tên khoa học seed/source lệch: 'Polyscias fruticosa (L.) Harms' vs 'Polyscias ịrmicosa (L.) Harms'.
- `027` Gai | Nguồn có thể viết nivera/nivea; cần kiểm tra; Tên khoa học seed/source lệch: 'Boehmeria nivea (L.) Gaudich.' vs 'Boehmeria nivera (L.) Gaudich.'.
- `032` Hương nhu tía | Tên khoa học seed/source lệch: 'Ocimum tenuiflorum L.' vs 'Ocimum tenuiﬂorum L.'.
- `040` Kinh giới | Seed và source khác chính tả/tác giả; giữ seed, cần review.
- `053` Ổi | Nguồn có thể viết guyjava/guajava; cần kiểm tra; Tên khoa học seed/source lệch: 'Psidium guajava L.' vs 'Psidium guyjava L.'.
- `056` Rau má | Nguồn có thể lỗi khoảng trắng; cần kiểm tra; Tên khoa học seed/source lệch: 'Centella asiatica (L.) Urb.' vs 'Centella asiati ca (L.) Urb.'.
- `057` Râu mèo | Có thể cần kiểm tra đồng danh Orthosiphon aristatus
- `067` Xạ can | Có thể cần kiểm tra đồng danh Iris domestica
