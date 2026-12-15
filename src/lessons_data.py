# src/lessons_data.py
"""
KHO TÀI LIỆU VÀ GIÁO TRÌNH HỌC TIẾNG TRUNG (HSK 1-2)
Bạn có thể tự do thêm bài học, từ vựng hoặc chỉnh sửa nội dung tại file này!
"""

# ==============================================================================
# PHẦN 1: DỮ LIỆU NGỮ ÂM TIẾNG TRUNG (PINYIN)
# ==============================================================================
PHONETICS_OVERVIEW = """Ngữ âm tiếng Trung Quốc gồm có 3 phần hợp thành: **Thanh mẫu** (phụ âm), **Vận mẫu** (nguyên âm/vần) và **Thanh điệu**.
Gồm có **23 thanh mẫu**, **32 vận mẫu** và **4 thanh điệu chính** (kèm thanh nhẹ)."""

# 23 Thanh mẫu chi tiết
INITIALS_LIST = [
    {"pinyin": "p", "sound": "Đọc thành {p}, bật hơi mạnh, tiếng Việt không có", "example": "pa, pā, pá, pà, pà"},
    {"pinyin": "b", "sound": "Đọc thành {p} không bật hơi", "example": "bi, bī, bí, bỉ, bì"},
    {"pinyin": "m", "sound": "Đọc thành {m}, âm mũi, đục", "example": "ma, mā, má, mả, mà"},
    {"pinyin": "n", "sound": "Đọc thành {n}, âm đầu lưỡi, âm mũi", "example": "ni, nī, ní, nỉ, nì"},
    {"pinyin": "h", "sound": "Đọc thành {h}", "example": "he, hē, hé, hě, hè"},
    {"pinyin": "t", "sound": "Đọc thành {th}, âm đầu lưỡi, tắc trong, đưa hơi", "example": "ti, tī, tí, tỉ, tì"},
    {"pinyin": "d", "sound": "Đọc thành {t}, âm đầu lưỡi, tắc trong, đưa hơi", "example": "dian, diān, dián, diǎn, diàn"},
    {"pinyin": "g", "sound": "Đọc thành {c}, không đưa hơi", "example": "gong, gōng, góng, gỏng, gòng"},
    {"pinyin": "j", "sound": "Đọc thành {ch}, không bật hơi, lưỡi kẹp răng trên & dưới", "example": "ji, jī, jí, jỉ, jì"},
    {"pinyin": "f", "sound": "Đọc thành {ph}, âm môi dưới răng trên", "example": "fan, fān, fán, fản, fàn"},
    {"pinyin": "q", "sound": "Giống âm {j} nhưng bật hơi mạnh", "example": "qi, qī, qí, qỉ, qì"},
    {"pinyin": "x", "sound": "Đọc thành {x}", "example": "xie, xiē, xié, xiě, xiè"},
    {"pinyin": "z", "sound": "Đọc thành {ch}, lưỡi từ hàm trên hạ xuống dưới, không ra hơi", "example": "zi, zī, zí, zỉ, zì"},
    {"pinyin": "zh", "sound": "Đọc thành {tr}, cuốn lưỡi vào hơi nặng, không bật hơi", "example": "zhi, zhī, zhí, zhỉ, zhì"},
    {"pinyin": "c", "sound": "Giống chữ {z} nhưng bật hơi mạnh", "example": "ci, cī, cí, cỉ, cì"},
    {"pinyin": "ch", "sound": "Giống chữ {zh} ({tr}) nhưng cuốn lưỡi bật hơi mạnh", "example": "chi, chī, chí, chỉ, chì"},
    {"pinyin": "s", "sound": "Đọc thành {s}, đưa hơi cọ sát ra ngoài", "example": "si, sī, sí, sỉ, sì"},
    {"pinyin": "sh", "sound": "Đọc thành {s} cuốn lưỡi vào, không đưa hơi ra ngoài", "example": "shi, shī, shí, shỉ, shì"},
    {"pinyin": "y", "sound": "Đọc thành {d}", "example": "yi, yī, yí, yỉ, yì"},
    {"pinyin": "w", "sound": "Đọc thành {q/u}", "example": "wo, wō, wó, wǒ, wò"},
    {"pinyin": "r", "sound": "Đọc thành {r}, cuốn lưỡi, không rung hơi", "example": "rong, rōng, róng, rỏng, ròng"},
    {"pinyin": "k", "sound": "Đọc thành {kh}", "example": "ke, kē, ké, kě, kè"},
    {"pinyin": "l", "sound": "Đọc thành {l}", "example": "lai, lāi, lái, lải, lài"}
]

# 32 Vận mẫu
FINALS_SUMMARY = """
- **Nhóm âm đơn cơ bản:** `a` (a), `e` (ơ), `er` (ơr), `i` (i), `i` (ư - khi đứng sau z, c, s, zh, ch, sh, r), `u` (u), `ü` (uy), `o` (uo).
- **Nhóm âm đôi & vần:** `ai` (ai), `ao` (ao), `ei` (ây), `ou` (âu), `ong` (ung), `uo` (ua), `ui` (uây), `an` (an), `ang` (ang), `en` (ân), `eng` (âng), `in` (in), `ing` (inh), `ie` (ie), `iao` (ieo), `ia` (i+a), `ian` (ien), `iang` (ieng), `iu` (iu), `iong` (iung), `uan` (oan), `uang` (oang), `ua` (oa), `ue` (uê), `uai` (oai), `un` (uân).
"""

# Thanh điệu & Biến điệu
TONES_AND_RULES = """
#### 1. Bốn thanh điệu chính:
- **Thanh 1 ( — ):** Đọc ngang, kéo dài hơi (Độ cao 55).
- **Thanh 2 ( / ):** Đọc giống dấu hỏi của tiếng Việt (Độ cao 35).
- **Thanh 3 ( ∨ ):** Đọc giống dấu huyền của tiếng Việt (Độ cao 214).
- **Thanh 4 ( \\ ):** Đọc nhanh, dứt khoát hạ giọng (Độ cao 51).

#### 2. Quy tắc biến điệu quan trọng:
- **Hai thanh 3 liền kề:** Thanh 3 thứ nhất biến thành thanh 2.  
  *Ví dụ:* `Nǐ hǎo` ➔ đọc thành `ní hǎo`.
- **Ba thanh 3 liền kề:** Thanh 3 ở chính giữa biến thành thanh 2.  
  *Ví dụ:* `Wǒ yě hǎo` ➔ đọc thành `Wǒ yé hǎo`.
- **Biến âm của "bù" (不) và "yī" (一):**  
  Khi đứng trước chữ mang thanh 4, `bù` đọc thành `bú`.  
  *Ví dụ:* `bù lèi` ➔ `bú lèi`; `bù qù` ➔ `bú qù`.
- **Vận mẫu "i" đọc thành "ư":** Khi nằm sau các thanh mẫu `s, sh, z, zh, c, ch, r`.
- **Vận mẫu "an" khi đi với "y":** Đọc thành vần "en" (Ví dụ: `yan`).
"""

# ==============================================================================
# PHẦN 2: CHỮ HÁN, BÚT THUẬN VÀ BỘ THỦ
# ==============================================================================
STROKE_RULES = [
    {"rule": "1. Ngang trước, sổ sau", "char": "十", "desc": "Viết nét ngang 一 trước, rồi nét sổ 丨 sau."},
    {"rule": "2. Ngoài trước, trong sau", "char": "月", "desc": "Viết khung viền ngoài trước, rồi vẽ bên trong."},
    {"rule": "3. Trái qua phải", "char": "你", "desc": "Viết bộ phận bên trái trước, rồi sang bên phải."},
    {"rule": "4. Trên xuống dưới", "char": "三", "desc": "Viết từ nét trên cùng hạ dần xuống nét dưới cùng."},
    {"rule": "5. Giữa trước, hai bên sau", "char": "小", "desc": "Viết nét chính giữa trước, rồi hai bên cánh sau."},
    {"rule": "6. Vào trước, đóng sau", "char": "国", "desc": "Vào nhà trước rồi mới đóng cửa lại."}
]

COMMON_RADICALS = [
    {"radical": "亻 (人)", "name": "Bộ Nhân", "meaning": "Con người", "example": "你 (Bạn), 他 (Anh ấy), 们 (Chúng tôi)"},
    {"radical": "口", "name": "Bộ Khẩu", "meaning": "Miệng, ăn uống, nói năng", "example": "叫 (Gọi), 吃 (Ăn), 喝 (Uống)"},
    {"radical": "氵 (水)", "name": "Bộ Thủy", "meaning": "Nước, sông hồ, chất lỏng", "example": "没 (Không có), 汉 (Hán)"},
    {"radical": "女", "name": "Bộ Nữ", "meaning": "Phụ nữ, giống cái", "example": "好 (Tốt), 妈 (Mẹ), 姐 (Chị gái)"},
    {"radical": "日", "name": "Bộ Nhật", "meaning": "Mặt trời, ban ngày, thời gian", "example": "明 (Sáng), 时 (Thời gian), 昨 (Hôm qua)"},
    {"radical": "月", "name": "Bộ Nguyệt", "meaning": "Mặt trăng, tháng, thịt/cơ thể", "example": "朋 (Bạn bè), 期 (Kỳ)"},
    {"radical": "心 (忄)", "name": "Bộ Tâm", "meaning": "Trái tim, tâm tư, tình cảm", "example": "想 (Muốn/Nhớ), 忙 (Bận)"},
    {"radical": "手 (扌)", "name": "Bộ Thủ", "meaning": "Bàn tay, động tác tay", "example": "打 (Đánh), 找 (Tìm)"},
    {"radical": "木", "name": "Bộ Mộc", "meaning": "Cây cối, đồ gỗ", "example": "机 (Máy móc), 杯 (Cái cốc)"},
    {"radical": "言 (讠)", "name": "Bộ Ngôn", "meaning": "Lời nói, ngôn ngữ", "example": "说 (Nói), 语 (Ngôn ngữ), 谢 (Cảm ơn)"}
]

# ==============================================================================
# PHẦN 3: DANH SÁCH 16 BÀI HỌC GIAO TIẾP THỰC DỤNG (HSK 1-2)
# ==============================================================================
LESSONS_LIST = [
    {
        "id": 1,
        "title": "Bài 1: Chào hỏi (问好)",
        "sample": "你好！(Nǐ hǎo) - Xin chào bạn!",
        "vocab": "你好 (chào bạn), 早上好 (chào buổi sáng), 老师好 (chào thầy cô), 再见 (tạm biệt)"
    },
    {
        "id": 2,
        "title": "Bài 2: Họ tên & Giới thiệu (姓名)",
        "sample": "你叫什么名字？(Nǐ jiào shénme míngzi?) - Bạn tên là gì?",
        "vocab": "我 (tôi), 你 (bạn), 叫 (tên là), 名字 (tên), 什么 (gì)"
    },
    {
        "id": 3,
        "title": "Bài 3: Quốc tịch & Người nước nào (国籍)",
        "sample": "你是哪国人？(Nǐ shì nǎ guó rén?) - Bạn là người nước nào?",
        "vocab": "是 (là), 哪 (nào), 国 (nước), 人 (người), 中国 (Trung Quốc), 越南 (Việt Nam)"
    },
    {
        "id": 4,
        "title": "Bài 4: Số đếm & Tuổi tác (年龄)",
        "sample": "你今年多大？(Nǐ jīnnián duōdà?) - Năm nay bạn bao nhiêu tuổi?",
        "vocab": "一 二 三 (1, 2, 3), 岁 (tuổi), 今年 (năm nay), 多大 (bao nhiêu tuổi)"
    },
    {
        "id": 5,
        "title": "Bài 5: Gia đình & Người thân (家庭)",
        "sample": "你家有几口人？(Nǐ jiā yǒu jǐ kǒu rén?) - Nhà bạn có mấy người?",
        "vocab": "家 (nhà), 爸爸 (bố), 妈妈 (mẹ), 哥哥 (anh trai), 有 (có)"
    },
    {
        "id": 6,
        "title": "Bài 6: Thời gian & Giờ giấc (时间)",
        "sample": "现在几点？(Xiànzài jǐ diǎn?) - Bây giờ là mấy giờ?",
        "vocab": "现在 (bây giờ), 点 (giờ), 分 (phút), 半 (rưỡi), 早上 (buổi sáng)"
    },
    {
        "id": 7,
        "title": "Bài 7: Ngày tháng & Sinh nhật (日期)",
        "sample": "今天几月几号？(Jīntiān jǐ yuè jǐ hào?) - Hôm nay ngày mấy tháng mấy?",
        "vocab": "今天 (hôm nay), 月 (tháng), 号 (ngày), 星期 (thứ), 生日 (sinh nhật)"
    },
    {
        "id": 8,
        "title": "Bài 8: Ăn uống & Gọi món (吃饭)",
        "sample": "你想吃什么？(Nǐ xiǎng chī shénme?) - Bạn muốn ăn món gì?",
        "vocab": "吃 (ăn), 喝 (uống), 米饭 (cơm), 包子 (bánh bao), 茶 (trà), 水 (nước)"
    },
    {
        "id": 9,
        "title": "Bài 9: Mua sắm & Hỏi giá tiền (买东西)",
        "sample": "这个多少钱？(Zhège duōshao qián?) - Cái này bao nhiêu tiền?",
        "vocab": "买 (mua), 多少 (bao nhiêu), 钱 (tiền), 块 (đồng/tệ), 太贵了 (đắt quá)"
    },
    {
        "id": 10,
        "title": "Bài 10: Hỏi đường & Phương hướng (问路)",
        "sample": "去银行怎么走？(Qù yínháng zěnme zǒu?) - Đi đến ngân hàng đi như thế nào?",
        "vocab": "去 (đi), 在哪儿 (ở đâu), 怎么走 (đi thế nào), 左 (trái), 右 (phải)"
    },
    {
        "id": 11,
        "title": "Bài 11: Phương tiện giao thông (交通)",
        "sample": "你坐什么车去？(Nǐ zuò shénme chē qù?) - Bạn đi bằng xe gì?",
        "vocab": "坐 (ngồi/đi xe), 出租车 (taxi), 公共汽车 (xe buýt), 飞机 (máy bay)"
    },
    {
        "id": 12,
        "title": "Bài 12: Thời tiết & Khí hậu (天气)",
        "sample": "今天天气怎么样？(Jīntiān tiānqì zěnmeyàng?) - Hôm nay thời tiết thế nào?",
        "vocab": "天气 (thời tiết), 热 (nóng), 冷 (lạnh), 下雨 (mưa), 怎么样 (thế nào)"
    },
    {
        "id": 13,
        "title": "Bài 13: Sở thích & Thời gian rảnh (爱好)",
        "sample": "你有什么爱好？(Nǐ yǒu shénme àihào?) - Bạn có sở thích gì?",
        "vocab": "爱好 (sở thích), 听音乐 (nghe nhạc), 看书 (đọc sách), 看电影 (xem phim)"
    },
    {
        "id": 14,
        "title": "Bài 14: Gọi điện thoại & Hẹn gặp (打电话)",
        "sample": "喂，请问张老师在吗？(Wèi, qǐngwèn Zhāng lǎoshī zài ma?) - A lô, xin hỏi thầy Trương có đó không?",
        "vocab": "喂 (a lô), 在 (ở đây), 电话 (điện thoại), 找 (tìm), 等一下 (chờ một chút)"
    },
    {
        "id": 15,
        "title": "Bài 15: Sức khỏe & Khám bệnh (看病)",
        "sample": "你哪儿不舒服？(Nǐ nǎr bù shūfu?) - Bạn cảm thấy khó chịu ở đâu?",
        "vocab": "疼 (đau), 感冒 (cảm cúm), 发烧 (sốt), 吃药 (uống thuốc), 看病 (khám bệnh)"
    },
    {
        "id": 16,
        "title": "Bài 16: Tạm biệt & Lời chúc (告别与祝福)",
        "sample": "祝你一路顺风！(Zhù nǐ yílù shùnfēng!) - Chúc bạn thượng lộ bình an!",
        "vocab": "祝 (chúc), 生日快乐 (sinh nhật vui vẻ), 顺风 (thuận buồm xuôi gió), 再见 (tạm biệt)"
    }
]

# ==============================================================================
# PHẦN 4: THÔNG TIN GIÁO TRÌNH
# ==============================================================================
CURRICULUM_INFO = {
    "title": "Giáo Trình Tiếng Hoa Giao Tiếp Thực Dụng",
    "author": "Trần Hoài Hân",
    "level": "HSK 1 - HSK 2 Sơ Cấp",
    "goal": [
        "Nắm vững 23 thanh mẫu, 32 vận mẫu, 4 thanh điệu chuẩn âm Bắc Kinh.",
        "Làm chủ 300 từ vựng và các cấu trúc ngữ pháp giao tiếp cơ bản nhất.",
        "Hình thành phản xạ nghe nói tự nhiên trong các tình huống thực tế."
    ],
    "roadmap": [
        {"stage": "Giai đoạn 1 (Tuần 1 - 2)", "content": "Ngữ âm Pinyin, quy tắc biến âm và 6 quy tắc bút thuận chữ Hán."},
        {"stage": "Giai đoạn 2 (Tuần 3 - 5)", "content": "Bài 1 - Bài 5: Chào hỏi, tên tuổi, quốc tịch, gia đình."},
        {"stage": "Giai đoạn 3 (Tuần 6 - 8)", "content": "Bài 6 - Bài 10: Giờ giấc, mua sắm, ăn uống, hỏi đường."},
        {"stage": "Giai đoạn 4 (Tuần 9 - 12)", "content": "Bài 11 - Bài 16: Sở thích, thời tiết, điện thoại, khám bệnh."}
    ]
}