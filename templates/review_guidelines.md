# Quy tắc duyệt ảnh thủ công cho dataset 70 cây thuốc

## Accept

Chỉ accept ảnh khi:

- Ảnh đúng loài hoặc rất chắc đúng theo tên khoa học/tên phổ thông.
- Cây/bộ phận cây nhìn rõ.
- Ảnh không quá mờ, không quá nhỏ, không bị watermark che phần chính.
- Nếu có nhiều loài trong ảnh, loài mục tiêu phải là đối tượng chính.

## Reject

Reject ảnh khi:

- Sai loài hoặc không chắc nhưng không đủ thông tin.
- Ảnh sản phẩm đóng gói, thuốc viên, tranh vẽ, icon, infographic.
- Ảnh dược liệu khô nhưng bài toán đang tập trung cây tươi và `allow_dried_medicine=false`.
- Ảnh herbarium sheet, pressed specimen, voucher specimen.
- Ảnh bột, lát cắt, rễ phơi khô, vị thuốc, thuốc bắc, sản phẩm thuốc chế biến.
- Ảnh quá mờ, quá tối, quá sáng, bị che khuất nặng.
- Ảnh có watermark lớn che cây.

## Freshness

- `fresh_likely`: ảnh cây tươi/cây sống, có lá/hoa/quả/thân/cụm cây ngoài tự nhiên hoặc vườn.
- `dried_or_specimen`: ảnh dược liệu khô, herbarium, specimen, powder, slice, processed medicine.
- `uncertain`: chưa chắc là cây tươi hay ảnh quá khó phân biệt, vẫn cần người review.

## Uncertain / Need expert review

Dùng khi:

- Cây thuộc nhóm dễ nhầm.
- Tên Việt/tên khoa học trên nguồn không rõ.
- Ảnh chỉ có lá, trong khi loài cần hoa/quả/củ để phân biệt.
- Bạn không đủ chắc chắn.

## Ghi plant_part

- leaf
- flower
- fruit
- seed
- root
- rhizome
- whole_plant
- dried_medicine
- unknown
