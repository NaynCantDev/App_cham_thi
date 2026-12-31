package vn.chamthi.offline.man_hinh

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import java.io.File
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import vn.chamthi.offline.Bai
import vn.chamthi.offline.LoaiXuat
import vn.chamthi.offline.LoiCham
import vn.chamthi.offline.LoiNghiepVu
import vn.chamthi.offline.tenFileXuat

class KetQuaViewModel(private val loiCham: LoiCham, private val kyId: String, private val boNhoTam: File) : ViewModel() {
    var tenKy by mutableStateOf("")
        private set
    var tongSo by mutableStateOf(0)
        private set
    var soCanXem by mutableStateOf(0)
        private set
    var soChuaCham by mutableStateOf(0)
        private set

    /** Các bài khớp ô tìm và bộ lọc; null khi chưa đọc xong lần đầu. */
    var bai by mutableStateOf<List<Bai>?>(null)
        private set
    var tim by mutableStateOf("")
        private set
    var chiCanXem by mutableStateOf(false)
        private set
    var dangXuat by mutableStateOf(false)
        private set
    var thongBao by mutableStateOf<String?>(null)

    private var viecDoc: Job? = null

    fun timTheo(chu: String) {
        tim = chu
        taiLai()
    }

    fun locCanXem(bat: Boolean) {
        chiCanXem = bat
        taiLai()
    }

    fun taiLai() {
        viecDoc?.cancel() // chỉ giữ kết quả của lần gõ cuối
        viecDoc = viewModelScope.launch {
            val tatCa = loiCham.danhSachBai(kyId, "", false)
            bai = if (tim.isBlank() && !chiCanXem) tatCa else loiCham.danhSachBai(kyId, tim, chiCanXem)
            tongSo = tatCa.size
            soCanXem = tatCa.count { !it.dat }
            soChuaCham = tatCa.sumOf { it.soChuaCham }
            tenKy = docTenKy()
        }
    }

    private suspend fun docTenKy() = loiCham.danhSachKy().firstOrNull { it.id == kyId }?.ten.orEmpty()

    fun tenFile(loai: LoaiXuat) = tenFileXuat(loai, tenKy)

    /** Xuất mọi bài của kỳ (không theo bộ lọc) ra file tạm. */
    suspend fun taoFile(loai: LoaiXuat): File {
        val tep = File(boNhoTam, "xuat/${tenFileXuat(loai, docTenKy())}").apply { parentFile!!.mkdirs() }
        loiCham.xuat(kyId, loai, tep)
        return tep
    }

    /** Tạo file Excel rồi đưa cho [dua] (lưu vào máy hoặc chia sẻ); [dua] trả về câu báo cho người dùng. */
    fun xuat(loai: LoaiXuat, dua: suspend (File) -> String?) {
        if (dangXuat) return
        dangXuat = true
        viewModelScope.launch {
            try {
                thongBao = dua(taoFile(loai))
            } catch (e: LoiNghiepVu) {
                thongBao = e.message
            } finally {
                dangXuat = false
            }
        }
    }
}
