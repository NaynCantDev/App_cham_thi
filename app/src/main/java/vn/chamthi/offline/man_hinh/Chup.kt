package vn.chamthi.offline.man_hinh

import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.camera.view.LifecycleCameraController
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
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
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.LifecycleResumeEffect
import vn.chamthi.offline.Bai
import vn.chamthi.offline.BaiCho
import vn.chamthi.offline.CachXuLy
import vn.chamthi.offline.R
import vn.chamthi.offline.chepVaoTam

private val NenCamera = Color(0xFF0C1116)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun Chup(
    vm: ChupViewModel,
    coQuyenCamera: Boolean,
    khiXinQuyen: () -> Unit,
    khiXemKetQua: () -> Unit,
    khiMoBai: (String) -> Unit,
    khiQuayLai: () -> Unit,
) {
    val context = LocalContext.current
    val tienDo = vm.tienDo
    var hoiThoat by remember { mutableStateOf(false) }
    val mayAnh = if (coQuyenCamera) nhoMayAnh() else null
    val sanSang = mayAnh != null && nhoSanSang(mayAnh) {
        vm.baoLoi("Không mở được camera. Bạn vẫn có thể chọn ảnh có sẵn trong máy.")
    }
    val ban = tienDo != null || vm.dangChup

    // Bài có thể vừa được sửa ở màn hình kết quả.
    LifecycleResumeEffect(vm) {
        vm.taiLai()
        onPauseOrDispose {}
    }

    val thoat = { if ((tienDo?.tong ?: 0) > 1) hoiThoat = true else khiQuayLai() }
    BackHandler(onBack = thoat)

    val chonAnh = rememberLauncherForActivityResult(ChonNhieuFile()) { ds ->
        vm.nhapAnh(ds.map { uri -> suspend { context.chepVaoTam(uri).tep } })
    }

    if (hoiThoat && tienDo != null) {
        AlertDialog(
            onDismissRequest = { hoiThoat = false },
            title = { Text("Dừng chấm?") },
            text = { Text("Còn ${tienDo.tong - tienDo.thu + 1} ảnh chưa chấm. Các bài đã chấm vẫn được giữ.") },
            confirmButton = { TextButton(onClick = khiQuayLai) { Text("Dừng và thoát") } },
            dismissButton = { TextButton(onClick = { hoiThoat = false }) { Text("Chấm tiếp") } },
        )
    }
    if (tienDo == null) vm.cho.firstOrNull()?.let { HoiTrung(it) { cach -> vm.xuLyTrung(it, cach) } }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(vm.tenKy, maxLines = 1, overflow = TextOverflow.Ellipsis) },
                navigationIcon = {
                    IconButton(onClick = thoat) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Quay lại")
                    }
                },
                actions = {
                    TextButton(onClick = khiXemKetQua, enabled = !ban) { Text("Kết quả (${vm.soBai})") }
                },
            )
        },
    ) { le ->
        Column(Modifier.padding(top = le.calculateTopPadding()).fillMaxSize()) {
            Box(Modifier.weight(1f).fillMaxWidth().background(NenCamera), Alignment.Center) {
                if (mayAnh != null) KhungNgam(mayAnh) else XinCamera(khiXinQuyen)
                if (tienDo != null) DangCham(tienDo)
            }
            Surface(shadowElevation = 8.dp) {
                Column(Modifier.navigationBarsPadding().padding(16.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
                    KhungKetQua(vm.ketQua, coQuyenCamera, khiMoBai)
                    HangNut(mayAnh, ban, sanSang, { chonAnh.launch(arrayOf("image/jpeg", "image/png")) }) {
                        mayAnh?.let { vm.chup(context.cacheDir, mayChup(context, it)) }
                    }
                }
            }
        }
    }
}

@Composable
private fun XinCamera(khiXinQuyen: () -> Unit) {
    Column(
        Modifier.padding(32.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        Text(
            "Cần quyền dùng camera để chụp phiếu. Ảnh chỉ được chấm trên máy này, không gửi đi đâu. " +
                "Không cho phép thì vẫn chấm được ảnh có sẵn trong máy.",
            color = Color(0xFFE2E7EC), textAlign = TextAlign.Center,
        )
        Button(onClick = khiXinQuyen) { Text("Cho phép camera") }
    }
}

@Composable
private fun DangCham(tienDo: TienDo) {
    Box(Modifier.fillMaxSize().background(Color(0xB30C1116)), Alignment.Center) {
        Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(14.dp)) {
            CircularProgressIndicator(color = Color.White)
            Text(
                if (tienDo.tong > 1) "Đang chấm ảnh ${tienDo.thu}/${tienDo.tong}" else "Đang chấm",
                color = Color.White, style = MaterialTheme.typography.titleMedium,
            )
        }
    }
}

@Composable
private fun KhungKetQua(ketQua: KetQuaHien?, coQuyenCamera: Boolean, khiMoBai: (String) -> Unit) {
    Box(Modifier.fillMaxWidth().heightIn(min = 84.dp), Alignment.CenterStart) {
        when (ketQua) {
            null -> Text(
                if (coQuyenCamera) "Đặt phiếu phẳng, đủ sáng. Chụp sao cho thấy cả 4 ô vuông đen ở 4 góc phiếu."
                else "Ảnh cần thấy đủ 4 ô vuông đen ở 4 góc phiếu.",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            is KetQuaHien.MotBai -> Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                TomTatBai(ketQua.bai) { GhiChuCanXem(ketQua.bai) }
                if (!ketQua.bai.dat) OutlinedButton({ khiMoBai(ketQua.bai.id) }, Modifier.fillMaxWidth()) { Text("Xem lại bài này") }
            }
            is KetQuaHien.KhongDuoc -> KhungLoi(ketQua.lyDo)
            is KetQuaHien.NhieuAnh -> Column(
                Modifier.heightIn(max = 180.dp).verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                Text("Đã chấm ${ketQua.soDaCham} ảnh", style = MaterialTheme.typography.titleMedium)
                if (ketQua.soCanXem > 0) {
                    Text("${ketQua.soCanXem} bài cần kiểm tra, mở Kết quả để xem lại.", color = MauTrangThaiHienTai.current.canXem)
                }
                if (ketQua.hong.isNotEmpty()) {
                    Text("${ketQua.hong.size} ảnh không chấm được:", color = MaterialTheme.colorScheme.error)
                    for (h in ketQua.hong) {
                        Text("${h.tenTep}: ${h.lyDo}", style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        }
    }
}

/** Vì sao bài này cần xem lại. Bài nhiều chỗ nghi ngờ thì chỉ hiện vài dòng đầu, đủ hết ở màn bài làm. */
@Composable
fun GhiChuCanXem(bai: Bai) {
    if (bai.dat) return
    val mau = MauTrangThaiHienTai.current
    if (bai.soChuaCham > 0) Text(
        "Chưa chấm ${bai.soChuaCham} câu, điểm này là tạm tính",
        style = MaterialTheme.typography.bodyMedium, color = mau.canXem, fontWeight = FontWeight.SemiBold,
    )
    Text(bai.ghiChu, style = MaterialTheme.typography.bodySmall, color = mau.canXem, maxLines = 3, overflow = TextOverflow.Ellipsis)
}

/** Điểm lớn bên trái, người và mã đề bên phải: thứ cần liếc thấy ngay sau khi chụp. */
@Composable
fun TomTatBai(bai: Bai, them: @Composable () -> Unit) {
    val mau = MauTrangThaiHienTai.current
    Row(verticalAlignment = Alignment.CenterVertically) {
        Surface(
            color = if (bai.dat) mau.nenDat else mau.nenCanXem,
            contentColor = if (bai.dat) mau.dat else mau.canXem,
            shape = MaterialTheme.shapes.medium,
        ) {
            Text(
                hienDiem(bai.tongDiem), Modifier.padding(horizontal = 14.dp, vertical = 14.dp),
                style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold,
            )
        }
        Spacer(Modifier.width(14.dp))
        Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(
                bai.tenHien,
                style = MaterialTheme.typography.titleMedium, maxLines = 2, overflow = TextOverflow.Ellipsis,
            )
            if (bai.hoTen.isNotEmpty()) Text(
                listOf("SBD ${bai.sbd}", bai.lop).filter { it.isNotEmpty() }.joinToString(", "),
                style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Text(
                "Mã đề ${bai.maDe}",
                style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            them()
        }
    }
}

@Composable
private fun HangNut(
    mayAnh: LifecycleCameraController?, ban: Boolean, sanSang: Boolean, khiChonAnh: () -> Unit, khiChup: () -> Unit,
) {
    if (mayAnh == null) {
        OutlinedButton(khiChonAnh, Modifier.fillMaxWidth().heightIn(min = 52.dp), enabled = !ban) {
            Text("Chọn ảnh có sẵn")
        }
        return
    }
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        TextButton(khiChonAnh, Modifier.weight(1f), enabled = !ban) {
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Icon(painterResource(R.drawable.ic_anh), contentDescription = null)
                Text("Chọn ảnh có sẵn", textAlign = TextAlign.Center)
            }
        }
        NutChup(sanSang && !ban, khiChup)
        NutDen(mayAnh, Modifier.weight(1f))
    }
}

@Composable
private fun NutChup(bat: Boolean, khiChup: () -> Unit) {
    val mau = MaterialTheme.colorScheme.primary.copy(alpha = if (bat) 1f else 0.35f)
    Surface(
        onClick = khiChup, enabled = bat, shape = CircleShape, color = Color.Transparent,
        modifier = Modifier.size(76.dp).border(4.dp, mau, CircleShape),
    ) {
        Box(Modifier.padding(9.dp).clip(CircleShape).background(mau), Alignment.Center) {
            // Vòng tròn đặc là nút chụp quen thuộc; chữ chỉ dành cho trình đọc màn hình.
            Icon(painterResource(R.drawable.ic_chup), contentDescription = "Chụp phiếu", tint = MaterialTheme.colorScheme.onPrimary)
        }
    }
}

@Composable
private fun HoiTrung(cho: BaiCho, khiChon: (CachXuLy) -> Unit) {
    AlertDialog(
        onDismissRequest = {}, // phải chọn, nếu không bài mới sẽ treo
        title = { Text("Số báo danh ${cho.bai.sbd} đã có bài") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                if (cho.bai.hoTen.isNotEmpty()) Text(cho.bai.hoTen, style = MaterialTheme.typography.titleMedium)
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    SoSanh("Bài cũ", cho.trungVoi, Modifier.weight(1f))
                    SoSanh("Bài mới", cho.bai, Modifier.weight(1f))
                }
                Button({ khiChon(CachXuLy.THAY) }, Modifier.fillMaxWidth()) { Text("Thay bài cũ") }
                OutlinedButton({ khiChon(CachXuLy.GIU_CA_HAI) }, Modifier.fillMaxWidth()) { Text("Giữ cả hai") }
                TextButton({ khiChon(CachXuLy.BO) }, Modifier.fillMaxWidth()) { Text("Bỏ bài mới") }
            }
        },
        confirmButton = {},
    )
}

@Composable
private fun SoSanh(nhan: String, bai: Bai, modifier: Modifier) {
    Surface(color = MaterialTheme.colorScheme.surfaceContainerHighest, shape = MaterialTheme.shapes.medium, modifier = modifier) {
        Column(Modifier.padding(12.dp)) {
            Text(nhan, style = MaterialTheme.typography.labelLarge)
            Text(hienDiem(bai.tongDiem), style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
            Text("Mã đề ${bai.maDe}", style = MaterialTheme.typography.bodySmall)
        }
    }
}
