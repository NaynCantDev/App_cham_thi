package vn.chamthi.offline.man_hinh

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts.OpenDocument
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import vn.chamthi.offline.LoiNghiepVu
import vn.chamthi.offline.SO_CAU_TOI_DA_P1
import vn.chamthi.offline.SO_CAU_TOI_DA_P2
import vn.chamthi.offline.SO_CAU_TOI_DA_P3
import vn.chamthi.offline.TepDaChon
import vn.chamthi.offline.chepVaoTam

// Nhiều ứng dụng (Zalo, trình quản lý file) khai sai loại file nên phải nhận rộng hơn .xlsx;
// lõi Python sẽ từ chối nếu file không phải Excel thật.
private val LOAI_EXCEL = arrayOf(
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.ms-excel", "application/octet-stream", "application/zip",
)

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun TaoKy(vm: TaoKyViewModel, khiXong: (String) -> Unit, khiQuayLai: () -> Unit) {
    val bm = vm.bieuMau
    val daTao = vm.daTao
    if (daTao != null) {
        if (daTao.canhBao.isEmpty()) {
            LaunchedEffect(daTao) { khiXong(daTao.id) }
        } else {
            HopThoaiBao(
                "File đáp án có chỗ cần xem", daTao.canhBao.joinToString("\n\n"),
                nut = "Vẫn dùng file này", khiDong = { khiXong(daTao.id) },
            )
        }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Kỳ chấm mới") },
                navigationIcon = {
                    IconButton(onClick = khiQuayLai) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Quay lại")
                    }
                },
            )
        },
        bottomBar = {
            Surface(shadowElevation = 6.dp) {
                Column(Modifier.navigationBarsPadding().imePadding().padding(16.dp)) {
                    vm.loi?.let { KhungLoi(it, Modifier.padding(bottom = 12.dp)) }
                    Button(
                        onClick = vm::tao,
                        enabled = bm.taoDuoc && !vm.dangTao,
                        modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp),
                    ) {
                        if (vm.dangTao) CircularProgressIndicator(Modifier.size(22.dp), strokeWidth = 2.dp)
                        else Text("Tạo kỳ chấm")
                    }
                }
            }
        },
    ) { le ->
        Column(
            Modifier.padding(le).verticalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 8.dp),
            verticalArrangement = Arrangement.spacedBy(24.dp),
        ) {
            OutlinedTextField(
                value = bm.ten,
                onValueChange = { vm.bieuMau = bm.copy(ten = it) },
                label = { Text("Tên kỳ chấm") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth().testTag("ten_ky"),
            )

            Muc("File Excel") {
                ChonTep("Đáp án", "Bắt buộc, cột đặt tên P1.1, P2.1a, P3.1", bm.dapAn, vm::datDapAn, vm::baoLoi)
                ChonTep(
                    "Danh sách học sinh", "Không bắt buộc, để hiện họ tên và lớp",
                    bm.danhSachHs, vm::datDanhSachHs, vm::baoLoi, khiBo = { vm.datDanhSachHs(null) },
                )
            }

            Muc("Cấu trúc đề") {
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    for (mon in MauMon.entries) {
                        FilterChip(
                            selected = bm.mon == mon,
                            onClick = { vm.bieuMau = bm.copy(mon = mon) },
                            label = { Text(mon.nhan) },
                        )
                    }
                }
                val ch = bm.cauHinh
                if (bm.mon == MauMon.TUY_CHINH) {
                    TuyChinh(bm) { vm.bieuMau = it }
                } else if (ch != null) {
                    Text(
                        listOf(
                            ch.soCauP1 to "câu trắc nghiệm", ch.soCauP2 to "câu đúng/sai", ch.soCauP3 to "câu trả lời ngắn",
                        ).filter { it.first > 0 }.joinToString(", ") { "${it.first} ${it.second}" },
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                Text(
                    if (ch != null) "Tổng điểm tối đa: ${hienDiem(ch.diemToiDa)}" else "Có ô chưa nhập đúng",
                    fontWeight = FontWeight.SemiBold,
                    color = if (ch != null) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.error,
                )
            }

            Row(
                Modifier.fillMaxWidth().toggleable(bm.denTrang, role = Role.Switch) {
                    vm.bieuMau = bm.copy(denTrang = it)
                }.padding(vertical = 4.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Column(Modifier.weight(1f).padding(end = 16.dp)) {
                    Text("Phiếu đen trắng / photocopy")
                    Text(
                        "Bật khi phiếu là bản photo có nền xám",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                Switch(checked = bm.denTrang, onCheckedChange = null)
            }
        }
    }
}

@Composable
fun KhungLoi(loi: String, modifier: Modifier = Modifier) {
    Surface(
        color = MaterialTheme.colorScheme.errorContainer,
        contentColor = MaterialTheme.colorScheme.onErrorContainer,
        shape = MaterialTheme.shapes.medium,
        modifier = modifier.fillMaxWidth(),
    ) { Text(loi, Modifier.padding(12.dp), style = MaterialTheme.typography.bodyMedium) }
}

@Composable
private fun Muc(tieuDe: String, noiDung: @Composable () -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text(tieuDe, style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.primary)
        noiDung()
    }
}

@Composable
private fun ChonTep(
    nhan: String,
    goiY: String,
    tep: TepDaChon?,
    khiChon: (TepDaChon) -> Unit,
    khiLoi: (String) -> Unit,
    khiBo: (() -> Unit)? = null,
) {
    val context = LocalContext.current
    val phamVi = rememberCoroutineScope()
    val trinhChon = rememberLauncherForActivityResult(OpenDocument()) { uri ->
        if (uri != null) phamVi.launch {
            try {
                khiChon(context.chepVaoTam(uri))
            } catch (e: LoiNghiepVu) {
                khiLoi(e.message!!)
            }
        }
    }
    Card(
        onClick = { trinhChon.launch(LOAI_EXCEL) },
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerLow),
    ) {
        Row(
            Modifier.fillMaxWidth().padding(start = 16.dp, end = 8.dp, top = 12.dp, bottom = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Column(Modifier.weight(1f)) {
                Text(nhan, fontWeight = FontWeight.SemiBold)
                Text(
                    tep?.ten ?: goiY,
                    style = MaterialTheme.typography.bodyMedium,
                    color = if (tep != null) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
            if (tep != null && khiBo != null) TextButton(onClick = khiBo) { Text("Bỏ") }
            TextButton(onClick = { trinhChon.launch(LOAI_EXCEL) }) { Text(if (tep == null) "Chọn" else "Đổi") }
        }
    }
}

@Composable
private fun TuyChinh(bm: BieuMau, doi: (BieuMau) -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
        PhanDe("Phần I, trắc nghiệm A B C D") {
            OSoCau(bm.soCauP1, SO_CAU_TOI_DA_P1, "so_cau_p1", Modifier.weight(1f)) { doi(bm.copy(soCauP1 = it)) }
            ODiem("Điểm mỗi câu", bm.diemP1, "diem_p1", Modifier.weight(1f)) { doi(bm.copy(diemP1 = it)) }
        }
        PhanDe("Phần II, đúng/sai") {
            OSoCau(bm.soCauP2, SO_CAU_TOI_DA_P2, "so_cau_p2", Modifier.weight(1f)) { doi(bm.copy(soCauP2 = it)) }
        }
        for (cap in listOf(0..1, 2..3)) {
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                for (i in cap) {
                    ODiem("Đúng ${i + 1} ý", bm.diemP2[i], "diem_p2_${i + 1}", Modifier.weight(1f)) { moi ->
                        doi(bm.copy(diemP2 = bm.diemP2.mapIndexed { j, cu -> if (j == i) moi else cu }))
                    }
                }
            }
        }
        PhanDe("Phần III, trả lời ngắn") {
            OSoCau(bm.soCauP3, SO_CAU_TOI_DA_P3, "so_cau_p3", Modifier.weight(1f)) { doi(bm.copy(soCauP3 = it)) }
            ODiem("Điểm mỗi câu", bm.diemP3, "diem_p3", Modifier.weight(1f)) { doi(bm.copy(diemP3 = it)) }
        }
    }
}

@Composable
private fun PhanDe(ten: String, noiDung: @Composable androidx.compose.foundation.layout.RowScope.() -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(ten, style = MaterialTheme.typography.bodyMedium)
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp), content = noiDung)
    }
}

@Composable
private fun OSoCau(giaTri: String, toiDa: Int, the: String, modifier: Modifier, doi: (String) -> Unit) =
    ONhap("Số câu", giaTri, if (soCau(giaTri, toiDa) == null) "Từ 0 đến $toiDa" else null, KeyboardType.Number, the, modifier, doi)

@Composable
private fun ODiem(nhan: String, giaTri: String, the: String, modifier: Modifier, doi: (String) -> Unit) =
    ONhap(nhan, giaTri, if (diem(giaTri) == null) "Nhập số" else null, KeyboardType.Decimal, the, modifier, doi)

@Composable
private fun ONhap(
    nhan: String, giaTri: String, loi: String?, banPhim: KeyboardType, the: String, modifier: Modifier, doi: (String) -> Unit,
) {
    OutlinedTextField(
        value = giaTri,
        onValueChange = doi,
        label = { Text(nhan) },
        isError = loi != null,
        supportingText = loi?.let { { Text(it) } },
        singleLine = true,
        keyboardOptions = KeyboardOptions(keyboardType = banPhim),
        modifier = modifier.testTag(the),
    )
}
