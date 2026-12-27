package vn.chamthi.offline

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

const val SO_CAU_TOI_DA_P1 = 40
const val SO_CAU_TOI_DA_P2 = 4
const val SO_CAU_TOI_DA_P3 = 6

/** Cấu trúc đề và thang điểm của một kỳ chấm. diemP2 là điểm khi đúng 1, 2, 3, 4 ý. */
@Serializable
data class CauHinh(
    @SerialName("p1_count") val soCauP1: Int,
    @SerialName("p1_weight") val diemP1: Double,
    @SerialName("p2_count") val soCauP2: Int,
    @SerialName("p2_diem") val diemP2: List<Double>,
    @SerialName("p3_count") val soCauP3: Int,
    @SerialName("p3_weight") val diemP3: Double,
    @SerialName("bw_mode") val denTrang: Boolean,
) {
    val diemToiDa: Double get() = soCauP1 * diemP1 + soCauP2 * diemP2.last() + soCauP3 * diemP3
}

@Serializable
data class KyTomTat(
    val id: String,
    val ten: String,
    @SerialName("ngay_tao") val ngayTao: String,
    @SerialName("so_bai") val soBai: Int,
    @SerialName("so_can_kiem_tra") val soCanKiemTra: Int,
)

@Serializable
data class KetQuaTao(
    val id: String,
    @SerialName("canh_bao") val canhBao: List<String>,
    @SerialName("so_ma_de") val soMaDe: Int,
    @SerialName("so_hs") val soHocSinh: Int,
)

/** Các chỗ máy đọc chưa chắc mà người chấm chưa xác nhận. */
@Serializable
data class NghiNgo(@SerialName("mo") val khongRo: List<String>, @SerialName("khac") val docKhac: List<String>) {
    val co: Boolean get() = khongRo.isNotEmpty() || docKhac.isNotEmpty()
}

@Serializable
data class Bai(
    val id: String,
    @SerialName("SBD") val sbd: String,
    @SerialName("HoTen") val hoTen: String,
    @SerialName("Lop") val lop: String,
    @SerialName("MaDe") val maDe: String,
    @SerialName("Diem_P1") val diemP1: Double,
    @SerialName("Diem_P2") val diemP2: Double,
    @SerialName("Diem_P3") val diemP3: Double,
    @SerialName("TongDiem") val tongDiem: Double,
    @SerialName("P1_Dung") val dungP1: String,
    @SerialName("P2_YDung") val dungP2: String,
    @SerialName("P3_Dung") val dungP3: String,
    @SerialName("P1_Ans") val traLoiP1: List<String>,
    @SerialName("P2_Ans") val traLoiP2: List<String>,
    @SerialName("P3_Ans") val traLoiP3: List<String>,
    @SerialName("TrangThai") val trangThai: String,
    @SerialName("GhiChu") val ghiChu: String,
    @SerialName("FilePath") val fileAnh: String,
    @SerialName("nghi_ngo") val nghiNgo: NghiNgo,
) {
    /** false nghĩa là bài cần người chấm xem lại. */
    val dat: Boolean get() = trangThai == "OK"

    /** Bài chưa tra được họ tên thì gọi theo số báo danh. */
    val tenHien: String get() = hoTen.ifEmpty { "SBD $sbd" }
}

enum class LoaiKetQua { DA_LUU, TRUNG, TU_CHOI }

@Serializable
data class KetQuaCham(
    @SerialName("ket_qua") val ketQua: LoaiKetQua,
    val bai: Bai?,
    @SerialName("trung_voi") val trungVoi: Bai?,
    @SerialName("ly_do") val lyDo: String,
)

/** Bài trùng số báo danh còn chờ người dùng quyết. */
@Serializable
data class BaiCho(val bai: Bai, @SerialName("trung_voi") val trungVoi: Bai)

enum class CachXuLy { THAY, GIU_CA_HAI, BO }

enum class LoaiXuat { BANG_DIEM, PHO_DIEM }

/** Lỗi có lời giải thích tiếng Việt, hiện thẳng cho người dùng. */
class LoiNghiepVu(message: String) : Exception(message)
