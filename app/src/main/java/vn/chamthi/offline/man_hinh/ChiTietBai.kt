package vn.chamthi.offline.man_hinh

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.onClick
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import vn.chamthi.offline.Bai
import vn.chamthi.offline.ChiTiet
import vn.chamthi.offline.Cho
import vn.chamthi.offline.LoiCham
import vn.chamthi.offline.LoiNghiepVu
import vn.chamthi.offline.Phan
import vn.chamthi.offline.TrangThaiCho

private const val NGHI_SAU_KHI_SANG = 600L // ms

class ChiTietBaiViewModel(private val loiCham: LoiCham, private val kyId: String, private val baiId: String) : ViewModel() {
    var chiTiet by mutableStateOf<ChiTiet?>(null)
        private set
    var loi by mutableStateOf<String?>(null)
        private set

    /** Đang mở màn xem phiếu. */
    var xemPhieu by mutableStateOf(false)
        private set

    /** Chỗ đang chọn trên phiếu; null thì hiện cả phiếu. */
    var chon by mutableStateOf<Cho?>(null)
        private set

    /** Đang lưu, hoặc vừa tự sang chỗ mới: bỏ qua mọi quyết định. */
    var dangLuu = false
        private set

    init {
        chay { chiTiet = loiCham.chiTiet(kyId, baiId) }
    }

    fun moPhieu(cho: Cho?) {
        chonCho(cho)
        xemPhieu = true
    }

    fun dongPhieu() {
        chonCho(null)
        xemPhieu = false
    }

    fun chonCho(cho: Cho?) {
        chon = cho
        loi = null
    }

    fun sangChoTiep() = chonCho(chiTiet?.nghiSau(chon))

    fun dat(giaTri: String) = luu { loiCham.datGiaTri(kyId, baiId, it, giaTri) }

    fun xacNhan() = luu { loiCham.xacNhan(kyId, baiId, it) }

    /** Lưu quyết định cho chỗ đang chọn. Xong một chỗ nghi ngờ thì sang ngay chỗ nghi ngờ kế tiếp. */
    private fun luu(viec: suspend (Cho) -> ChiTiet) {
        val cho = chon ?: return
        if (dangLuu) return
        dangLuu = true
        chay {
            try {
                val moi = viec(cho)
                chiTiet = moi
                val lai = moi.cho.firstOrNull { it.cung(cho) }
                if (cho.nghi && lai?.nghi != true) {
                    chonCho(moi.nghiSau(cho))
                    delay(NGHI_SAU_KHI_SANG) // chạm đúp không quyết định luôn câu mới chưa kịp nhìn
                } else {
                    chonCho(lai)
                }
            } finally {
                dangLuu = false
            }
        }
    }

    fun xoa(xong: () -> Unit) = chay {
        loiCham.xoaBai(kyId, baiId)
        xong()
    }

    private fun chay(viec: suspend () -> Unit) {
        viewModelScope.launch {
            try {
                viec()
            } catch (e: LoiNghiepVu) {
                loi = e.message
            }
        }
    }
}

@Composable
fun ChiTietBai(vm: ChiTietBaiViewModel, khiQuayLai: () -> Unit) {
    val cuon = rememberScrollState() // giữ chỗ đang đọc khi mở phiếu rồi quay lại
    val ct = vm.chiTiet
    if (vm.xemPhieu && ct != null) {
        BackHandler(onBack = vm::dongPhieu)
        XemPhieu(vm, ct)
    } else {
        BaiLam(vm, ct, cuon, khiQuayLai)
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun BaiLam(vm: ChiTietBaiViewModel, ct: ChiTiet?, cuon: ScrollState, khiQuayLai: () -> Unit) {
    var hoiXoa by rememberSaveable { mutableStateOf(false) }
    if (hoiXoa && ct != null) {
        AlertDialog(
            onDismissRequest = { hoiXoa = false },
            title = { Text("Xóa bài này?") },
            text = { Text("Điểm và ảnh phiếu của ${ct.bai.tenHien} sẽ bị xóa khỏi máy, không lấy lại được.") },
            confirmButton = {
                TextButton(onClick = {
                    hoiXoa = false
                    vm.xoa(khiQuayLai)
                }) { Text("Xóa bài", color = MaterialTheme.colorScheme.error) }
            },
            dismissButton = { TextButton(onClick = { hoiXoa = false }) { Text("Hủy") } },
        )
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Bài làm") },
                navigationIcon = {
                    IconButton(onClick = khiQuayLai) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Quay lại")
                    }
                },
                actions = {
                    if (ct != null) IconButton(onClick = { hoiXoa = true }) {
                        Icon(Icons.Filled.Delete, contentDescription = "Xóa bài này")
                    }
                },
            )
        },
        bottomBar = {
            if (ct != null) Surface(shadowElevation = 6.dp) {
                val rong = Modifier.navigationBarsPadding().padding(16.dp).fillMaxWidth().heightIn(min = 52.dp)
                val soCho = ct.conLai.size
                if (soCho > 0) Button({ vm.moPhieu(ct.conLai.first()) }, rong) { Text("Xem lại $soCho chỗ") }
                else OutlinedButton({ vm.moPhieu(null) }, rong) { Text("Xem cả phiếu") }
            }
        },
    ) { le ->
        Column(Modifier.padding(le).verticalScroll(cuon).padding(16.dp), verticalArrangement = Arrangement.spacedBy(20.dp)) {
            vm.loi?.let { KhungLoi(it) }
            if (ct != null) NoiDungBai(vm, ct)
        }
    }
}

@Composable
private fun NoiDungBai(vm: ChiTietBaiViewModel, ct: ChiTiet) {
    val bai = ct.bai
    val mau = MauTrangThaiHienTai.current
    TomTatBai(bai) {
        if (bai.trungSbd) Text("Trùng SBD với bài khác", style = MaterialTheme.typography.bodySmall, color = mau.canXem)
    }
    if (ct.conLai.isNotEmpty()) {
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            TieuDe("Cần xem lại (${ct.conLai.size})")
            if (bai.soChuaCham > 0) Text(
                "${bai.soChuaCham} câu có dấu hiệu tô sai quy định nên chưa chấm. Chọn đáp án hoặc quyết định không tính điểm.",
                style = MaterialTheme.typography.bodyMedium,
            )
            for (cho in ct.conLai) DongNghi(cho) { vm.moPhieu(cho) }
        }
    } else if (bai.ghiChu.isNotEmpty()) {
        Text(bai.ghiChu, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
    Column {
        DongDiem("Phần I", bai.dungP1, bai.diemP1)
        DongDiem("Phần II", bai.dungP2, bai.diemP2)
        DongDiem("Phần III", bai.dungP3, bai.diemP3)
    }
    CauTraLoi(ct, vm::moPhieu)
}

@Composable
private fun TieuDe(chu: String) =
    Text(chu, style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.primary)

@Composable
private fun DongNghi(cho: Cho, khiMo: () -> Unit) {
    val mau = MauTrangThaiHienTai.current
    Surface(khiMo, Modifier.fillMaxWidth(), color = mau.nenCanXem, contentColor = mau.canXem, shape = MaterialTheme.shapes.medium) {
        Row(Modifier.padding(horizontal = 14.dp, vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text(cho.ten, fontWeight = FontWeight.SemiBold)
                Text(cho.lyDo, style = MaterialTheme.typography.bodySmall, maxLines = 3, overflow = TextOverflow.Ellipsis)
            }
            if (cho.giaTri.isNotEmpty()) Text(cho.hien, Modifier.padding(start = 12.dp), fontWeight = FontWeight.Bold)
        }
    }
}

@Composable
private fun DongDiem(phan: String, dung: String, diem: Double) {
    Row(Modifier.fillMaxWidth().padding(vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(phan, Modifier.weight(1f))
        Text("Đúng $dung", Modifier.weight(1f), color = MaterialTheme.colorScheme.onSurfaceVariant)
        Text(hienDiem(diem), fontWeight = FontWeight.SemiBold)
    }
    HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
}

/** Những gì máy đọc được hoặc người chấm đã sửa. Chạm vào ô nào thì mở phiếu ngay chỗ đó. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun CauTraLoi(ct: ChiTiet, khiMo: (Cho) -> Unit) {
    val theoPhan = ct.cho.groupBy { it.phan }
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        TieuDe("Máy đọc được")
        Text(
            "Chạm vào một ô để so với phiếu hoặc sửa.",
            style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            for (cho in theoPhan[Phan.SBD].orEmpty() + theoPhan[Phan.MADE].orEmpty()) O(cho, cho.ten, khiMo)
        }
        for ((phan, ten) in listOf(Phan.P1 to "Phần I", Phan.P2 to "Phần II", Phan.P3 to "Phần III")) {
            val cac = theoPhan[phan] ?: continue
            Text(ten, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
            if (phan == Phan.P2) cac.chunked(4).forEachIndexed { cau, y ->
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text("Câu ${cau + 1}", Modifier.width(52.dp))
                    y.forEachIndexed { i, cho -> O(cho, "${"abcd"[i]}", khiMo) }
                }
            } else FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                for (cho in cac) O(cho, "${cho.so + 1}", khiMo)
            }
        }
    }
}

@Composable
private fun O(cho: Cho, nhan: String, khiMo: (Cho) -> Unit) {
    val mau = MauTrangThaiHienTai.current
    val (nen, chu) = when (cho.trangThai) {
        TrangThaiCho.NGHI -> mau.nenCanXem to mau.canXem
        TrangThaiCho.DA_SUA -> MaterialTheme.colorScheme.primaryContainer to MaterialTheme.colorScheme.onPrimaryContainer
        else -> MaterialTheme.colorScheme.surfaceContainerHighest to MaterialTheme.colorScheme.onSurface
    }
    val giaTri = if (cho.chuaCham) "chưa chấm" else if (cho.giaTri.isEmpty()) "bỏ trống" else cho.hien
    Surface(
        { khiMo(cho) }, color = nen, contentColor = chu, shape = MaterialTheme.shapes.small,
        modifier = Modifier.clearAndSetSemantics {
            contentDescription = "${cho.ten}: $giaTri"
            onClick { khiMo(cho); true }
        },
    ) {
        Row(Modifier.padding(horizontal = 10.dp, vertical = 6.dp), Arrangement.spacedBy(6.dp)) {
            Text(nhan, color = chu.copy(alpha = 0.75f))
            Text(if (cho.chuaCham) "?" else cho.hien.takeIf { cho.giaTri.isNotEmpty() } ?: "–", fontWeight = FontWeight.SemiBold)
        }
    }
}
