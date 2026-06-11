# README raw image folders

File này giải thích hai thư mục ảnh raw chính trong `data/`.

## 1. `raw_crawled/` là gì?

- Chứa ảnh crawl được từ các nguồn có license tương đối an toàn hơn cho dataset chính.
- Thường là các license như `CC0`, `CC-BY`, `CC-BY-SA`.
- Nếu chỉ muốn dùng một phần dữ liệu ít rủi ro hơn, ưu tiên thư mục này.

## 2. `raw_noncommercial/` là gì?

- Chứa ảnh crawl được nhưng license thuộc nhóm không thương mại hoặc nên dùng cho học tập/nghiên cứu.
- Thường gặp ảnh từ iNaturalist/GBIF với license kiểu `CC-BY-NC`, `CC-BY-NC-SA`, hoặc tương tự.
- Không nên dùng cho sản phẩm thương mại nếu chưa kiểm tra lại license.

## 3. Các thư mục con như `gbif`, `inaturalist`, `openverse`, `wikimedia`

- Đây là tên nguồn ảnh.
- Bên trong mỗi nguồn, ảnh được chia tiếp theo từng lớp cây, ví dụ `030_Hoac_huong`, `057_Rau_meo`.

## 4. Tổng số ảnh

- `raw_crawled/`: 1074 ảnh
- `raw_noncommercial/`: 5912 ảnh
- Tổng cộng: 6986 ảnh

## 5. Số ảnh theo nguồn

| Thư mục | Nguồn | Số ảnh |
|---|---:|---:|
| `raw_crawled` | `gbif` | 855 |
| `raw_crawled` | `inaturalist` | 44 |
| `raw_crawled` | `openverse` | 166 |
| `raw_crawled` | `wikimedia` | 9 |
| `raw_noncommercial` | `gbif` | 5306 |
| `raw_noncommercial` | `inaturalist` | 312 |
| `raw_noncommercial` | `openverse` | 294 |

## 6. Số ảnh theo lớp

### `raw_crawled/`

| Lớp | Số ảnh |
|---|---:|
| `001_Bac_ha` | 28 |
| `002_Bach_bo` | 7 |
| `003_Bach_dong_nu` | 18 |
| `004_Bach_hoa_xa_thiet_thao` | 18 |
| `005_Ban_ha_nam` | 22 |
| `006_Bo_chinh_sam` | 12 |
| `007_Bo_cong_anh` | 3 |
| `008_Ca_gai_leo` | 8 |
| `009_Cam_thao_dat` | 9 |
| `010_Co_man_trau` | 14 |
| `011_Co_nho_noi` | 8 |
| `012_Co_sua_la_nho` | 14 |
| `013_Co_tranh` | 32 |
| `014_Co_xuoc` | 7 |
| `015_Coi_xay` | 21 |
| `016_Cuc_hoa` | 19 |
| `017_Cot_khi` | 24 |
| `018_Danh_danh` | 11 |
| `019_Cuc_tan` | 13 |
| `020_Dau_tam` | 6 |
| `022_Dia_lien` | 35 |
| `023_Diep_ha_chau` | 2 |
| `024_Dinh_lang` | 18 |
| `025_Don_la_do` | 3 |
| `026_Dua_can` | 12 |
| `027_Gai` | 5 |
| `028_Gung` | 24 |
| `029_Ha_kho_thao` | 2 |
| `030_Hoac_huong` | 36 |
| `031_Hung_chanh` | 18 |
| `032_Huong_nhu_tia` | 10 |
| `033_Huyet_du` | 24 |
| `034_Hy_thiem` | 7 |
| `035_Ich_mau` | 8 |
| `036_Ke_dau_ngua` | 8 |
| `038_Kim_ngan` | 2 |
| `040_Kinh_gioi` | 5 |
| `041_La_lot` | 3 |
| `042_Ma_de` | 7 |
| `043_Mach_mon` | 33 |
| `044_Man_tuoi` | 19 |
| `045_Mo_qua` | 21 |
| `046_Mo_tam_the` | 8 |
| `047_Nang` | 16 |
| `048_Ngai_cuu` | 29 |
| `049_Nghe` | 35 |
| `050_Ngu_gia_bi_chan_chim` | 22 |
| `051_Nhan_tran` | 11 |
| `052_Nhot` | 71 |
| `053_Oi` | 13 |
| `054_Phen_den` | 22 |
| `055_Quyt` | 21 |
| `056_Rau_ma` | 5 |
| `057_Rau_meo` | 38 |
| `058_Rau_sam` | 19 |
| `059_Sa` | 20 |
| `060_Sai_dat` | 15 |
| `061_San_day` | 8 |
| `062_Sim` | 8 |
| `063_Thien_mon_dong` | 16 |
| `064_Tia_to` | 11 |
| `065_Trac_bach_diep` | 13 |
| `066_Trinh_nu_hoang_cung` | 10 |
| `067_Xa_can` | 21 |
| `068_Xich_dong_nam` | 9 |
| `069_Xuyen_tam_lien` | 10 |
| `070_Y_di` | 27 |

### `raw_noncommercial/`

| Lớp | Số ảnh |
|---|---:|
| `001_Bac_ha` | 70 |
| `002_Bach_bo` | 91 |
| `003_Bach_dong_nu` | 87 |
| `004_Bach_hoa_xa_thiet_thao` | 55 |
| `005_Ban_ha_nam` | 37 |
| `006_Bo_chinh_sam` | 81 |
| `007_Bo_cong_anh` | 97 |
| `008_Ca_gai_leo` | 79 |
| `009_Cam_thao_dat` | 83 |
| `010_Co_man_trau` | 84 |
| `011_Co_nho_noi` | 85 |
| `012_Co_sua_la_nho` | 82 |
| `013_Co_tranh` | 66 |
| `014_Co_xuoc` | 80 |
| `015_Coi_xay` | 71 |
| `016_Cuc_hoa` | 76 |
| `017_Cot_khi` | 73 |
| `018_Danh_danh` | 87 |
| `019_Cuc_tan` | 85 |
| `020_Dau_tam` | 93 |
| `021_Dia_hoang` | 100 |
| `022_Dia_lien` | 41 |
| `023_Diep_ha_chau` | 81 |
| `024_Dinh_lang` | 72 |
| `025_Don_la_do` | 82 |
| `026_Dua_can` | 68 |
| `027_Gai` | 84 |
| `028_Gung` | 95 |
| `029_Ha_kho_thao` | 77 |
| `030_Hoac_huong` | 47 |
| `031_Hung_chanh` | 69 |
| `032_Huong_nhu_tia` | 74 |
| `033_Huyet_du` | 61 |
| `034_Hy_thiem` | 80 |
| `035_Ich_mau` | 79 |
| `036_Ke_dau_ngua` | 80 |
| `038_Kim_ngan` | 83 |
| `040_Kinh_gioi` | 70 |
| `041_La_lot` | 117 |
| `042_Ma_de` | 122 |
| `043_Mach_mon` | 85 |
| `044_Man_tuoi` | 73 |
| `045_Mo_qua` | 109 |
| `046_Mo_tam_the` | 131 |
| `047_Nang` | 114 |
| `048_Ngai_cuu` | 89 |
| `049_Nghe` | 104 |
| `050_Ngu_gia_bi_chan_chim` | 117 |
| `051_Nhan_tran` | 107 |
| `052_Nhot` | 7 |
| `053_Oi` | 123 |
| `054_Phen_den` | 114 |
| `055_Quyt` | 49 |
| `056_Rau_ma` | 130 |
| `057_Rau_meo` | 81 |
| `058_Rau_sam` | 104 |
| `059_Sa` | 100 |
| `060_Sai_dat` | 101 |
| `061_San_day` | 117 |
| `062_Sim` | 112 |
| `063_Thien_mon_dong` | 104 |
| `064_Tia_to` | 109 |
| `065_Trac_bach_diep` | 105 |
| `066_Trinh_nu_hoang_cung` | 101 |
| `067_Xa_can` | 99 |
| `068_Xich_dong_nam` | 111 |
| `069_Xuyen_tam_lien` | 80 |
| `070_Y_di` | 92 |

## 7. File metadata

- Metadata toàn bộ ảnh raw nằm ở `data/metadata_raw.csv`.
- File này có đường dẫn local, source, license, URL gốc và thông tin crawler.
