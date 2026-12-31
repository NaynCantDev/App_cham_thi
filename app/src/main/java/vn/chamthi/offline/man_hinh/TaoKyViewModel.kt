package vn.chamthi.offline.man_hinh

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlinx.coroutines.launch
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import vn.chamthi.offline.CauHinh
import vn.chamthi.offline.KetQuaTao
import vn.chamthi.offline.LoiCham
import vn.chamthi.offline.LoiNghiepVu
import vn.chamthi.offline.SO_CAU_TOI_DA_P1
import vn.chamthi.offline.SO_CAU_TOI_DA_P2
import vn.chamthi.offline.SO_CAU_TOI_DA_P3
import vn.chamthi.offline.TepDaChon

private const val KHOA_BIEU_MAU = "bieu_mau"

// Biểu mẫu đang gõ dở có thể do bản cũ lưu, còn ô mà bản này đã bỏ.
private val json = Json { ignoreUnknownKeys = true }

/** Ô nhập giữ nguyên chữ người dùng gõ; chỉ đổi sang số khi cần tính. */
@Serializable
data class BieuMau(
    val ten: String,
    val mon: MauMon = MauMon.TOAN,
    val soCauP1: String = "12",
    val diemP1: String = "0.25",
    val soCauP2: String = "4",
    val diemP2: List<String> = listOf("0.1", "0.25", "0.5", "1"),
    val soCauP3: String = "6",
    val diemP3: String = "0.5",
    val dapAn: TepDaChon? = null,
    val danhSachHs: TepDaChon? = null,
) {
    /** null khi còn ô nhập chưa hợp lệ. */
    val cauHinh: CauHinh?
        get() {
            mon.cauHinh?.let { return it }
            return CauHinh(
                soCauP1 = soCau(soCauP1, SO_CAU_TOI_DA_P1) ?: return null,
                diemP1 = diem(diemP1) ?: return null,
                soCauP2 = soCau(soCauP2, SO_CAU_TOI_DA_P2) ?: return null,
                diemP2 = diemP2.map { diem(it) ?: return null },
                soCauP3 = soCau(soCauP3, SO_CAU_TOI_DA_P3) ?: return null,
                diemP3 = diem(diemP3) ?: return null,
            )
        }

    val taoDuoc: Boolean
        get() = ten.isNotBlank() && dapAn != null && (cauHinh?.let { it.soCauP1 + it.soCauP2 + it.soCauP3 > 0 } ?: false)
}

fun soCau(chu: String, toiDa: Int): Int? = chu.trim().toIntOrNull()?.takeIf { it in 0..toiDa }

/** Nhận cả "0,25" lẫn "0.25". */
fun diem(chu: String): Double? =
    chu.trim().replace(',', '.').takeIf { it.matches(Regex("""\d{1,2}(\.\d{1,3})?""")) }?.toDouble()

class TaoKyViewModel(private val loiCham: LoiCham, private val nho: SavedStateHandle) : ViewModel() {
    private val trangThai = mutableStateOf(
        nho.get<String>(KHOA_BIEU_MAU)?.let { json.decodeFromString<BieuMau>(it) }
            ?: BieuMau(ten = "Kỳ chấm " + SimpleDateFormat("dd/MM/yyyy", Locale.ROOT).format(Date())),
    )

    /** Được nhớ lại cả khi Android đóng ứng dụng trong lúc người dùng đang chọn file. */
    var bieuMau: BieuMau
        get() = trangThai.value
        set(moi) {
            trangThai.value = moi
            loi = null
            nho[KHOA_BIEU_MAU] = json.encodeToString(BieuMau.serializer(), moi)
        }

    var loi by mutableStateOf<String?>(null)
        private set
    var dangTao by mutableStateOf(false)
        private set
    var daTao by mutableStateOf<KetQuaTao?>(null)
        private set

    fun datDapAn(tep: TepDaChon) {
        bieuMau = bieuMau.copy(dapAn = tep)
    }

    fun datDanhSachHs(tep: TepDaChon?) {
        bieuMau = bieuMau.copy(danhSachHs = tep)
    }

    fun baoLoi(loiMoi: String) {
        loi = loiMoi
    }

    fun tao() {
        val bm = bieuMau
        val cauHinh = bm.cauHinh ?: return
        val dapAn = bm.dapAn ?: return
        if (dangTao) return
        dangTao = true
        loi = null
        viewModelScope.launch {
            try {
                daTao = loiCham.taoKy(bm.ten, cauHinh, dapAn.tep, bm.danhSachHs?.tep)
            } catch (e: LoiNghiepVu) {
                loi = e.message
            } finally {
                dangTao = false
            }
        }
    }
}
