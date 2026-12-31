package vn.chamthi.offline.man_hinh

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts.CreateDocument
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Clear
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.LifecycleResumeEffect
import vn.chamthi.offline.Bai
import vn.chamthi.offline.LOAI_XLSX
import vn.chamthi.offline.LoaiXuat
import vn.chamthi.offline.chiaSe
import vn.chamthi.offline.luuVao

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun KetQua(vm: KetQuaViewModel, khiMoBai: (String) -> Unit, khiQuayLai: () -> Unit) {
    val context = LocalContext.current
    val khungBao = remember { SnackbarHostState() }
    var chonXuat by rememberSaveable { mutableStateOf(false) }
    // Nhớ loại đang lưu, vì Android có thể đóng ứng dụng trong lúc người dùng chọn thư mục.
    var loaiDangLuu by rememberSaveable { mutableStateOf(LoaiXuat.BANG_DIEM) }

    LifecycleResumeEffect(vm) {
        vm.taiLai()
        onPauseOrDispose {}
    }
    vm.thongBao?.let { LaunchedEffect(it) { khungBao.showSnackbar(it); vm.thongBao = null } }

    val chonNoiLuu = rememberLauncherForActivityResult(CreateDocument(LOAI_XLSX)) { uri ->
        if (uri != null) vm.xuat(loaiDangLuu) { tep ->
            context.luuVao(tep, uri)
            "Đã lưu file Excel."
        }
    }

    if (chonXuat) {
        ChonXuat(
            vm.soCanXem, vm.soChuaCham,
            khiDong = { chonXuat = false },
            khiLuu = { loai ->
                chonXuat = false
                loaiDangLuu = loai
                chonNoiLuu.launch(vm.tenFile(loai))
            },
            khiChiaSe = { loai ->
                chonXuat = false
                vm.xuat(loai) { tep ->
                    context.chiaSe(tep)
                    null
                }
            },
        )
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Kết quả") },
                navigationIcon = {
                    IconButton(onClick = khiQuayLai) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Quay lại")
                    }
                },
            )
        },
        snackbarHost = { SnackbarHost(khungBao) },
        bottomBar = {
            Surface(shadowElevation = 6.dp) {
                Button(
                    onClick = { chonXuat = true },
                    enabled = vm.tongSo > 0 && !vm.dangXuat,
                    modifier = Modifier.navigationBarsPadding().padding(16.dp).fillMaxWidth().heightIn(min = 52.dp),
                ) {
                    if (vm.dangXuat) CircularProgressIndicator(Modifier.size(22.dp), strokeWidth = 2.dp)
                    else Text("Xuất Excel")
                }
            }
        },
    ) { le ->
        Column(Modifier.padding(le).fillMaxSize()) {
            if (vm.tongSo > 0) BoLoc(vm)
            val ds = vm.bai
            when {
                ds == null -> Box(Modifier.fillMaxSize(), Alignment.Center) { CircularProgressIndicator() }
                vm.tongSo == 0 -> Trong("Chưa có bài nào", "Quay lại để chụp hoặc chọn ảnh phiếu.")
                ds.isEmpty() -> Trong("Không có bài nào khớp", "Thử từ khác hoặc bỏ bộ lọc.")
                else -> LazyColumn(
                    Modifier.fillMaxSize(),
                    contentPadding = PaddingValues(horizontal = 16.dp, vertical = 8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    items(ds, key = { it.id }) { bai -> DongBai(bai) { khiMoBai(bai.id) } }
                }
            }
        }
    }
}

@Composable
private fun BoLoc(vm: KetQuaViewModel) {
    Column(Modifier.padding(horizontal = 16.dp)) {
        OutlinedTextField(
            value = vm.tim,
            onValueChange = vm::timTheo,
            placeholder = { Text("Tìm theo tên hoặc số báo danh") },
            leadingIcon = { Icon(Icons.Filled.Search, contentDescription = null) },
            trailingIcon = if (vm.tim.isEmpty()) null else {
                { IconButton({ vm.timTheo("") }) { Icon(Icons.Filled.Clear, contentDescription = "Xóa ô tìm") } }
            },
            singleLine = true,
            modifier = Modifier.fillMaxWidth().testTag("tim"),
        )
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(!vm.chiCanXem, { vm.locCanXem(false) }, { Text("Tất cả (${vm.tongSo})") })
            FilterChip(vm.chiCanXem, { vm.locCanXem(true) }, { Text("Cần kiểm tra (${vm.soCanXem})") })
        }
    }
}

@Composable
private fun DongBai(bai: Bai, khiMo: () -> Unit) {
    val mau = MauTrangThaiHienTai.current
    Card(
        onClick = khiMo,
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerLow),
    ) {
        Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 12.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f).padding(end = 12.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(bai.tenHien, style = MaterialTheme.typography.titleMedium, maxLines = 2, overflow = TextOverflow.Ellipsis)
                Text(
                    listOf(if (bai.hoTen.isEmpty()) "" else "SBD ${bai.sbd}", bai.lop, "Mã đề ${bai.maDe}")
                        .filter { it.isNotEmpty() }.joinToString(", "),
                    style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                GhiChuCanXem(bai)
            }
            Text(
                hienDiem(bai.tongDiem), style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold,
                color = if (bai.dat) mau.dat else mau.canXem,
            )
        }
    }
}

@Composable
private fun Trong(tieuDe: String, goiY: String) {
    Column(
        Modifier.fillMaxSize().padding(32.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp, Alignment.CenterVertically),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text(tieuDe, style = MaterialTheme.typography.titleLarge, textAlign = TextAlign.Center)
        Text(goiY, textAlign = TextAlign.Center, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

@Composable
private fun ChonXuat(soCanXem: Int, soChuaCham: Int, khiDong: () -> Unit, khiLuu: (LoaiXuat) -> Unit, khiChiaSe: (LoaiXuat) -> Unit) {
    AlertDialog(
        onDismissRequest = khiDong,
        title = { Text("Xuất Excel") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(20.dp)) {
                if (soCanXem > 0) Text(
                    "Còn $soCanXem bài cần kiểm tra" + (if (soChuaCham > 0) ", $soChuaCham câu chưa chấm" else "") +
                        ". Điểm các bài này là tạm tính.",
                    color = MauTrangThaiHienTai.current.canXem,
                )
                MucXuat("Bảng điểm", "Điểm từng phần, câu trả lời và trạng thái của mọi bài", LoaiXuat.BANG_DIEM, khiLuu, khiChiaSe)
                MucXuat("Phổ điểm", "Số học sinh theo từng mức điểm", LoaiXuat.PHO_DIEM, khiLuu, khiChiaSe)
            }
        },
        confirmButton = { TextButton(onClick = khiDong) { Text("Đóng") } },
    )
}

@Composable
private fun MucXuat(ten: String, moTa: String, loai: LoaiXuat, khiLuu: (LoaiXuat) -> Unit, khiChiaSe: (LoaiXuat) -> Unit) {
    Column {
        Text(ten, style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.onSurface)
        Text(moTa, style = MaterialTheme.typography.bodyMedium)
        Row(Modifier.padding(top = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button({ khiLuu(loai) }) { Text("Lưu vào máy") }
            OutlinedButton({ khiChiaSe(loai) }) { Text("Chia sẻ") }
        }
    }
}
