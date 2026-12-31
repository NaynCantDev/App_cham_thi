package vn.chamthi.offline.man_hinh

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import vn.chamthi.offline.Bai
import vn.chamthi.offline.BaiCho
import vn.chamthi.offline.CachXuLy
import vn.chamthi.offline.KetQuaCham
import vn.chamthi.offline.LoaiKetQua
import vn.chamthi.offline.LoiCham
import vn.chamthi.offline.LoiNghiepVu

/** Thứ đang hiện ở khung kết quả dưới camera. */
sealed interface KetQuaHien {
    data class MotBai(val bai: Bai) : KetQuaHien
    data class KhongDuoc(val lyDo: String) : KetQuaHien
    data class NhieuAnh(val soDaCham: Int, val soCanXem: Int, val hong: List<AnhHong>) : KetQuaHien
}

data class AnhHong(val tenTep: String, val lyDo: String)

data class TienDo(val thu: Int, val tong: Int)

/** Chụp một ảnh vào file cho sẵn rồi báo có được không. */
fun interface MayChup {
    fun chup(tep: File, xong: (Boolean) -> Unit)
}

class ChupViewModel(private val loiCham: LoiCham, private val kyId: String) : ViewModel() {
    var tenKy by mutableStateOf("")
        private set
    var soBai by mutableStateOf(0)
        private set
    var ketQua by mutableStateOf<KetQuaHien?>(null)
        private set

    /** Khác null khi đang chấm. */
    var tienDo by mutableStateOf<TienDo?>(null)
        private set

    /** Các bài trùng số báo danh đang chờ người dùng quyết, hỏi lần lượt từ đầu danh sách. */
    var cho by mutableStateOf<List<BaiCho>>(emptyList())
        private set

    /** Đã bấm chụp nhưng máy ảnh chưa lưu xong ảnh. */
    var dangChup by mutableStateOf(false)
        private set

    private var viecCham: Job? = null

    init {
        taiLai()
    }

    fun taiLai() {
        viewModelScope.launch { docLai() }
    }

    private suspend fun docLai() {
        cho = loiCham.danhSachCho(kyId)
        loiCham.danhSachKy().firstOrNull { it.id == kyId }?.let {
            tenKy = it.ten
            soBai = it.soBai
        }
        // Bài đang hiện có thể vừa được sửa hoặc xóa ở màn hình khác.
        (ketQua as? KetQuaHien.MotBai)?.let { cu ->
            ketQua = loiCham.danhSachBai(kyId, "", false).firstOrNull { it.id == cu.bai.id }?.let(KetQuaHien::MotBai)
        }
    }

    /** Chụp rồi chấm ngay. Bấm khi ảnh trước chưa xong thì bỏ qua, để không có ảnh nào bị rơi mất. */
    fun chup(boNhoTam: File, may: MayChup) {
        if (dangChup || viecCham?.isActive == true) return
        val luc = SimpleDateFormat("yyyyMMdd_HHmmss_SSS", Locale.ROOT).format(Date())
        val tep = File(boNhoTam, "nhap/chup_$luc.jpg").apply { parentFile!!.mkdirs() }
        val xong = { duoc: Boolean ->
            dangChup = false
            if (duoc) {
                xuLyAnh(listOf(tep))
            } else {
                tep.delete()
                baoLoi("Không chụp được ảnh. Hãy thử lại.")
            }
        }
        dangChup = true
        try {
            may.chup(tep, xong)
        } catch (_: IllegalStateException) { // camera chưa sẵn sàng hoặc vừa bị ứng dụng khác lấy mất
            xong(false)
        }
    }

    /** Chấm các ảnh theo thứ tự rồi xóa file tạm. Dùng cho cả ảnh vừa chụp lẫn ảnh nhập. */
    fun xuLyAnh(tep: List<File>) = nhapAnh(tep.map { f -> suspend { f } })

    /** Như [xuLyAnh] nhưng chỉ chép từng ảnh ra khi tới lượt, để nhập nhiều ảnh không đầy máy. */
    fun nhapAnh(nguon: List<suspend () -> File>) {
        if (nguon.isEmpty() || viecCham?.isActive == true) return
        tienDo = TienDo(1, nguon.size)
        ketQua = null
        viecCham = viewModelScope.launch {
            var daCham = 0
            var canXem = 0
            val hong = mutableListOf<AnhHong>()
            var cuoi: KetQuaCham? = null
            try {
                nguon.forEachIndexed { i, lay ->
                    tienDo = TienDo(i + 1, nguon.size)
                    var tep: File? = null
                    try {
                        tep = lay()
                        val kq = loiCham.chamAnh(kyId, tep)
                        cuoi = kq
                        if (kq.ketQua == LoaiKetQua.TU_CHOI) hong += AnhHong(tep.name, kq.lyDo) else daCham++
                        if (kq.bai?.dat == false) canXem++
                    } catch (e: LoiNghiepVu) {
                        hong += AnhHong(tep?.name ?: "Ảnh thứ ${i + 1}", e.message!!)
                    } finally {
                        tep?.delete()
                    }
                }
                ketQua = when {
                    nguon.size > 1 -> KetQuaHien.NhieuAnh(daCham, canXem, hong)
                    hong.isNotEmpty() -> KetQuaHien.KhongDuoc(hong[0].lyDo)
                    cuoi?.ketQua == LoaiKetQua.DA_LUU -> cuoi?.bai?.let(KetQuaHien::MotBai)
                    else -> null
                }
                docLai()
            } finally {
                tienDo = null
            }
        }
    }

    fun xuLyTrung(baiCho: BaiCho, cach: CachXuLy) {
        cho = cho - baiCho
        viewModelScope.launch {
            val bai = try {
                loiCham.xuLyTrung(kyId, baiCho.bai.id, cach)
            } catch (_: LoiNghiepVu) {
                null // đã xử lý rồi (bấm hai lần)
            }
            if (ketQua !is KetQuaHien.NhieuAnh) ketQua = bai?.let(KetQuaHien::MotBai)
            docLai()
        }
    }

    fun baoLoi(lyDo: String) {
        ketQua = KetQuaHien.KhongDuoc(lyDo)
    }
}
