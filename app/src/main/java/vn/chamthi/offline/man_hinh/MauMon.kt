package vn.chamthi.offline.man_hinh

import vn.chamthi.offline.CauHinh

private val DIEM_P2 = listOf(0.1, 0.25, 0.5, 1.0)

/** Các mẫu cấu trúc đề của bản Windows (PRESETS). */
enum class MauMon(val nhan: String, val tenBanWindows: String, val cauHinh: CauHinh?) {
    TOAN("Toán", "Toán", CauHinh(12, 0.25, 4, DIEM_P2, 6, 0.5, false)),
    LY_HOA_SINH("Lý / Hóa / Sinh", "Lý", CauHinh(18, 0.25, 4, DIEM_P2, 6, 0.25, false)),
    KTPL_SU_DIA("KTPL / Sử / Địa", "KTPL", CauHinh(24, 0.25, 4, DIEM_P2, 0, 0.0, false)),
    TUY_CHINH("Tùy chỉnh", "Tùy chỉnh", null),
}
