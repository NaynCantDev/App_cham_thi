package vn.chamthi.offline.man_hinh

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.rememberTransformableState
import androidx.compose.foundation.gestures.transformable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import java.io.File
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import vn.chamthi.offline.Bai
import vn.chamthi.offline.LoiCham
import vn.chamthi.offline.LoiNghiepVu

private const val PHONG_TOI_DA = 6f

class ChiTietBaiViewModel(
    private val loiCham: LoiCham, private val kyId: String, private val baiId: String, private val boNhoTam: File,
) : ViewModel() {
    var bai by mutableStateOf<Bai?>(null)
        private set
    var sbd by mutableStateOf("")
        private set
    var maDe by mutableStateOf("")
        private set
    var loi by mutableStateOf<String?>(null)
        private set
    var daLuu by mutableStateOf(false)
        private set

    /** Vùng số báo danh và mã đề cắt từ phiếu, để đối chiếu ngay cạnh ô nhập. */
    var anhSbd by mutableStateOf<Bitmap?>(null)
        private set

    init {
        viewModelScope.launch {
            try {
                val b = loiCham.danhSachBai(kyId, "", false).firstOrNull { it.id == baiId }
                    ?: throw LoiNghiepVu("Không tìm thấy bài này.")
                bai = b
                sbd = b.sbd
                maDe = b.maDe
                val tep = File(boNhoTam, "sbd_$baiId.jpg")
                try {
                    loiCham.catAnhSbd(kyId, baiId, tep)
                    anhSbd = withContext(Dispatchers.IO) { BitmapFactory.decodeFile(tep.path) }
                } finally {
                    tep.delete()
                }
            } catch (e: LoiNghiepVu) {
                loi = e.message
            }
        }
    }

    fun nhapSbd(moi: String) {
        sbd = moi
        daLuu = false
        loi = null
    }

    fun nhapMaDe(moi: String) {
        maDe = moi
        daLuu = false
        loi = null
    }

    /** Còn chỗ máy đọc chưa chắc và chưa sửa gì: lưu lúc này là xác nhận đã xem phiếu. */
    val dangDoiChieu: Boolean get() = bai?.let { it.nghiNgo.co && it.sbd == sbd && it.maDe == maDe } == true

    fun xoa(xong: () -> Unit) {
        viewModelScope.launch {
            try {
                loiCham.xoaBai(kyId, baiId)
                xong()
            } catch (e: LoiNghiepVu) {
                loi = e.message
            }
        }
    }

    fun luu() {
        viewModelScope.launch {
            loi = null
            try {
                val b = loiCham.suaBai(kyId, baiId, sbd, maDe)
                bai = b
                sbd = b.sbd
                maDe = b.maDe
                daLuu = true
            } catch (e: LoiNghiepVu) {
                loi = e.message
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ChiTietBai(vm: ChiTietBaiViewModel, khiQuayLai: () -> Unit) {
    val bai = vm.bai
    var xemPhieu by rememberSaveable { mutableStateOf(false) }
    var hoiXoa by rememberSaveable { mutableStateOf(false) }
    if (xemPhieu && bai != null) XemPhieu(bai.fileAnh) { xemPhieu = false }
    if (hoiXoa && bai != null) {
        AlertDialog(
            onDismissRequest = { hoiXoa = false },
            title = { Text("Xóa bài này?") },
            text = { Text("Điểm và ảnh phiếu của ${bai.tenHien} sẽ bị xóa khỏi máy, không lấy lại được.") },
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
                    if (bai != null) IconButton(onClick = { hoiXoa = true }) {
                        Icon(Icons.Filled.Delete, contentDescription = "Xóa bài này")
                    }
                },
            )
        },
        bottomBar = { if (bai != null) ThanhLuu(vm, bai) },
    ) { le ->
        Column(
            Modifier.padding(le).verticalScroll(rememberScrollState()).padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(20.dp),
        ) {
            if (bai == null) {
                vm.loi?.let { KhungLoi(it) }
                return@Column
            }
            TomTatBai(bai)
            Column {
                DongDiem("Phần I", bai.dungP1, bai.diemP1)
                DongDiem("Phần II", bai.dungP2, bai.diemP2)
                DongDiem("Phần III", bai.dungP3, bai.diemP3)
            }
            OutlinedButton({ xemPhieu = true }, Modifier.fillMaxWidth().heightIn(min = 48.dp)) { Text("Xem cả phiếu") }

            Text("Sửa số báo danh, mã đề", style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.primary)
            vm.anhSbd?.let {
                Image(
                    it.asImageBitmap(), contentDescription = "Phần tô số báo danh và mã đề trên phiếu",
                    modifier = Modifier.fillMaxWidth().clip(MaterialTheme.shapes.medium), contentScale = ContentScale.FillWidth,
                )
            }
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                OSo("Số báo danh", vm.sbd, "sbd", Modifier.weight(3f), vm::nhapSbd)
                OSo("Mã đề", vm.maDe, "ma_de", Modifier.weight(2f), vm::nhapMaDe)
            }
            CauTraLoi(bai)
        }
    }
}

/** Luôn nằm dưới màn hình để thấy ngay kết quả của việc lưu, dù đang cuộn ở đâu. */
@Composable
private fun ThanhLuu(vm: ChiTietBaiViewModel, bai: Bai) {
    Surface(shadowElevation = 6.dp) {
        Column(Modifier.navigationBarsPadding().imePadding().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            vm.loi?.let { KhungLoi(it) }
            if (vm.daLuu) {
                Text("Đã lưu, điểm mới ${hienDiem(bai.tongDiem)}", color = MauTrangThaiHienTai.current.dat, fontWeight = FontWeight.SemiBold)
                if (!bai.dat) Text(bai.ghiChu, style = MaterialTheme.typography.bodySmall, color = MauTrangThaiHienTai.current.canXem)
            }
            Button(vm::luu, Modifier.fillMaxWidth().heightIn(min = 52.dp)) {
                Text(if (vm.dangDoiChieu) "Đã xem phiếu, giữ kết quả này" else "Lưu và tính lại điểm")
            }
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

/** Những gì máy đọc được, để người chấm so với phiếu. */
@Composable
private fun CauTraLoi(bai: Bai) {
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Câu trả lời máy đọc được", style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.primary)
        NhomTraLoi("Phần I", bai.traLoiP1)
        NhomTraLoi("Phần II", bai.traLoiP2.chunked(4) { cau -> cau.joinToString(" ") { if (it == "D") "Đ" else it.ifEmpty { "–" } } })
        NhomTraLoi("Phần III", bai.traLoiP3)
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun NhomTraLoi(phan: String, traLoi: List<String>) {
    if (traLoi.isEmpty()) return
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text(phan, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            traLoi.forEachIndexed { i, chu ->
                Surface(
                    color = MaterialTheme.colorScheme.surfaceContainerHighest, shape = MaterialTheme.shapes.small,
                    modifier = Modifier.clearAndSetSemantics {
                        contentDescription = "$phan câu ${i + 1}: ${chu.ifEmpty { "bỏ trống" }}"
                    },
                ) {
                    Row(Modifier.padding(horizontal = 10.dp, vertical = 6.dp), Arrangement.spacedBy(6.dp)) {
                        Text("${i + 1}", color = MaterialTheme.colorScheme.onSurfaceVariant)
                        Text(chu.ifEmpty { "–" }, fontWeight = FontWeight.SemiBold)
                    }
                }
            }
        }
    }
}

@Composable
private fun OSo(nhan: String, giaTri: String, the: String, modifier: Modifier, doi: (String) -> Unit) {
    OutlinedTextField(
        value = giaTri, onValueChange = doi, label = { Text(nhan) }, singleLine = true,
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
        modifier = modifier.testTag(the),
    )
}

/** Phiếu toàn màn hình: chụm để phóng to, kéo để xem, chạm hai lần để phóng nhanh hoặc trở lại. */
@Composable
private fun XemPhieu(duongDan: String, khiDong: () -> Unit) {
    val anh by produceState<Bitmap?>(null, duongDan) {
        // Phiếu là ảnh xám nên RGB_565 đủ dùng và chỉ tốn nửa bộ nhớ.
        val cach = BitmapFactory.Options().apply { inPreferredConfig = Bitmap.Config.RGB_565 }
        value = withContext(Dispatchers.IO) { BitmapFactory.decodeFile(duongDan, cach) }
    }
    var phong by remember { mutableFloatStateOf(1f) }
    var doi by remember { mutableStateOf(Offset.Zero) }
    var khung by remember { mutableStateOf(IntSize.Zero) }

    fun dat(phongMoi: Float, doiMoi: Offset) {
        phong = phongMoi.coerceIn(1f, PHONG_TOI_DA)
        val gioiHan = Offset(khung.width * (phong - 1) / 2, khung.height * (phong - 1) / 2)
        doi = Offset(doiMoi.x.coerceIn(-gioiHan.x, gioiHan.x), doiMoi.y.coerceIn(-gioiHan.y, gioiHan.y))
    }

    Dialog(khiDong, DialogProperties(usePlatformDefaultWidth = false)) {
        Box(Modifier.fillMaxSize().background(Color(0xFF0C1116)).safeDrawingPadding().clipToBounds(), Alignment.Center) {
            val a = anh
            if (a == null) CircularProgressIndicator(color = Color.White)
            else Image(
                a.asImageBitmap(), contentDescription = "Ảnh phiếu", contentScale = ContentScale.Fit,
                modifier = Modifier.fillMaxSize().onSizeChanged { khung = it }
                    .transformable(rememberTransformableState { tiLe, keo, _ -> dat(phong * tiLe, doi * tiLe + keo) })
                    .pointerInput(Unit) {
                        detectTapGestures(onDoubleTap = { cham ->
                            if (phong > 1f) dat(1f, Offset.Zero)
                            else dat(3f, (Offset(khung.width / 2f, khung.height / 2f) - cham) * 2f)
                        })
                    }
                    .graphicsLayer {
                        scaleX = phong
                        scaleY = phong
                        translationX = doi.x
                        translationY = doi.y
                    },
            )
            IconButton(khiDong, Modifier.align(Alignment.TopEnd).padding(8.dp).background(Color(0x99000000), MaterialTheme.shapes.extraLarge)) {
                Icon(Icons.Filled.Close, contentDescription = "Đóng ảnh phiếu", tint = Color.White)
            }
        }
    }
}
