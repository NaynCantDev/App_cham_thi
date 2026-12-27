package vn.chamthi.offline.man_hinh

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.outlined.Delete
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExtendedFloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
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
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.LifecycleResumeEffect
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.launch
import vn.chamthi.offline.KyTomTat
import vn.chamthi.offline.LoiCham

class DanhSachKyViewModel(private val loiCham: LoiCham) : ViewModel() {
    /** null khi chưa đọc xong lần đầu. */
    var ky by mutableStateOf<List<KyTomTat>?>(null)
        private set

    fun taiLai() {
        viewModelScope.launch { ky = loiCham.danhSachKy() }
    }

    fun xoa(kyId: String) {
        viewModelScope.launch {
            loiCham.xoaKy(kyId)
            ky = loiCham.danhSachKy()
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DanhSachKy(vm: DanhSachKyViewModel, khiMo: (String) -> Unit, khiTao: () -> Unit) {
    var hoiXoa by remember { mutableStateOf<KyTomTat?>(null) }
    LifecycleResumeEffect(vm) {
        vm.taiLai()
        onPauseOrDispose {}
    }

    hoiXoa?.let { ky ->
        AlertDialog(
            onDismissRequest = { hoiXoa = null },
            title = { Text("Xóa “${ky.ten}”?") },
            text = { Text("${ky.soBai} bài đã chấm và ảnh phiếu sẽ bị xóa khỏi máy, không lấy lại được.") },
            confirmButton = {
                TextButton(onClick = {
                    vm.xoa(ky.id)
                    hoiXoa = null
                }) { Text("Xóa kỳ chấm", color = MaterialTheme.colorScheme.error) }
            },
            dismissButton = { TextButton(onClick = { hoiXoa = null }) { Text("Hủy") } },
        )
    }

    Scaffold(
        topBar = { TopAppBar(title = { Text("Chấm thi") }) },
        floatingActionButton = {
            ExtendedFloatingActionButton(
                onClick = khiTao,
                // Material xóa nhãn của phần chữ, nên tên nút phải đặt ở biểu tượng.
                icon = { Icon(Icons.Filled.Add, contentDescription = "Tạo kỳ chấm") },
                text = { Text("Tạo kỳ chấm") },
                containerColor = MaterialTheme.colorScheme.primary,
            )
        },
    ) { le ->
        val ds = vm.ky
        when {
            ds == null -> Box(Modifier.padding(le).fillMaxSize(), Alignment.Center) { CircularProgressIndicator() }
            ds.isEmpty() -> ChuaCoKy(Modifier.padding(le))
            else -> LazyColumn(
                Modifier.padding(le).fillMaxSize(),
                contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 96.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                items(ds, key = { it.id }) { ky -> TheKy(ky, { khiMo(ky.id) }, { hoiXoa = ky }) }
            }
        }
    }
}

@Composable
private fun TheKy(ky: KyTomTat, khiMo: () -> Unit, khiXoa: () -> Unit) {
    Card(
        onClick = khiMo,
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerLow),
        elevation = CardDefaults.cardElevation(1.dp),
    ) {
        Row(Modifier.padding(start = 16.dp, top = 14.dp, bottom = 14.dp, end = 4.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(ky.ten, style = MaterialTheme.typography.titleMedium)
                Text(
                    "${hienNgay(ky.ngayTao)}, ${ky.soBai} bài",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                if (ky.soCanKiemTra > 0) NhanCanXem("${ky.soCanKiemTra} bài cần kiểm tra")
            }
            IconButton(onClick = khiXoa) {
                Icon(
                    Icons.Outlined.Delete, contentDescription = "Xóa ${ky.ten}",
                    tint = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
        }
    }
}

@Composable
fun NhanCanXem(chu: String, modifier: Modifier = Modifier) {
    val mau = MauTrangThaiHienTai.current
    Surface(color = mau.nenCanXem, contentColor = mau.canXem, shape = MaterialTheme.shapes.small, modifier = modifier) {
        Text(chu, Modifier.padding(horizontal = 8.dp, vertical = 3.dp), style = MaterialTheme.typography.labelMedium)
    }
}

@Composable
private fun ChuaCoKy(modifier: Modifier) {
    Column(
        modifier.fillMaxSize().padding(32.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp, Alignment.CenterVertically),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text("Chưa có kỳ chấm nào", style = MaterialTheme.typography.titleLarge)
        Text(
            "Tạo kỳ chấm với file Excel đáp án, rồi chụp từng phiếu để có điểm ngay.",
            Modifier.fillMaxWidth(),
            textAlign = TextAlign.Center,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }
}

/** "2026-12-27T17:05:00" thành "27/12/2026". */
private fun hienNgay(iso: String): String = iso.take(10).split("-").reversed().joinToString("/")
