package vn.chamthi.offline.man_hinh

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Close
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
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
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.FilterQuality
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.toSize
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import vn.chamthi.offline.ChiTiet
import vn.chamthi.offline.Cho
import vn.chamthi.offline.Phan
import vn.chamthi.offline.TrangThaiCho

private const val PHONG_TOI_DA = 8f
private const val LE_QUANH_CAU = 80f // phần phiếu quanh một câu vẫn thấy khi phóng tới câu đó

// Vẽ trên nền giấy trắng nên giống nhau ở giao diện sáng và tối. Cùng ý nghĩa với bản Windows.
private val MauNghi = Color(0xFFE65100)
private val MauDaDoc = Color(0xFF1565C0)
private val MauDaSua = Color(0xFF7B1FA2)
private val MauDaXem = Color(0xFF2E7D32)

/** Phần của tờ phiếu đang thấy trên màn hình: điểm p trên phiếu hiện ở p * [tiLe] + [dich]. */
@Immutable
data class KhungNhin(val man: Size, val phieu: Size, val tiLe: Float, val dich: Offset) {
    private val vuaMan get() = minOf(man.width / phieu.width, man.height / phieu.height)

    val laCaPhieu: Boolean get() = tiLe <= vuaMan * 1.01f

    fun raMan(p: Offset) = p * tiLe + dich

    fun raPhieu(p: Offset) = (p - dich) / tiLe

    /** Phóng quanh điểm [tam] của màn hình, điểm đó đứng yên. */
    fun phong(heSo: Float, tam: Offset): KhungNhin {
        val moi = (tiLe * heSo).coerceIn(vuaMan, vuaMan * PHONG_TOI_DA)
        return copy(tiLe = moi, dich = tam - raPhieu(tam) * moi).giuTrongMan()
    }

    fun keo(doan: Offset) = copy(dich = dich + doan).giuTrongMan()

    /** Đưa một khung trên phiếu ra giữa màn hình, đủ to để đọc. */
    fun den(khung: Rect): KhungNhin {
        val tl = minOf(man.width / (khung.width + 2 * LE_QUANH_CAU), man.height / (khung.height + 2 * LE_QUANH_CAU))
            .coerceIn(vuaMan, vuaMan * PHONG_TOI_DA)
        return copy(tiLe = tl, dich = man.center() - khung.center * tl).giuTrongMan()
    }

    private fun giuTrongMan(): KhungNhin {
        fun giu(d: Float, man: Float, dai: Float) = if (dai <= man) (man - dai) / 2 else d.coerceIn(man - dai, 0f)
        return copy(dich = Offset(giu(dich.x, man.width, phieu.width * tiLe), giu(dich.y, man.height, phieu.height * tiLe)))
    }

    companion object {
        fun caPhieu(man: Size, phieu: Size) = KhungNhin(man, phieu, 0f, Offset.Zero).phong(1f, Offset.Zero)

        private fun Size.center() = Offset(width / 2, height / 2)
    }
}

private fun Cho.hop(): Rect? = khung?.let { (x1, y1, x2, y2) -> Rect(x1, y1, x2, y2) }

/** Phiếu ở trên, phần sửa ở dưới, để so và sửa cùng lúc. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun XemPhieu(vm: ChiTietBaiViewModel, ct: ChiTiet) {
    val anh by produceState<ImageBitmap?>(null, ct.bai.fileAnh) {
        // Phiếu là ảnh xám nên RGB_565 đủ dùng và chỉ tốn nửa bộ nhớ.
        val cach = BitmapFactory.Options().apply { inPreferredConfig = Bitmap.Config.RGB_565 }
        value = withContext(Dispatchers.IO) { BitmapFactory.decodeFile(ct.bai.fileAnh, cach) }?.asImageBitmap()
    }
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(ct.bai.tenHien, maxLines = 1, overflow = TextOverflow.Ellipsis) },
                navigationIcon = {
                    IconButton(vm::dongPhieu) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Về bài làm") }
                },
                actions = {
                    if (ct.nghiSau(vm.chon)?.cung(vm.chon) == false) {
                        TextButton(vm::sangChoTiep) { Text("Chỗ tiếp (${ct.conLai.size})") }
                    }
                },
            )
        },
    ) { le ->
        Column(Modifier.padding(top = le.calculateTopPadding()).fillMaxSize()) {
            Box(Modifier.weight(1f).fillMaxWidth().background(Color(0xFF0C1116)).clipToBounds(), Alignment.Center) {
                anh?.let { AnhPhieu(it, ct, vm.chon, vm::chonCho) } ?: CircularProgressIndicator(color = Color.White)
            }
            Surface(shadowElevation = 8.dp) {
                Column(
                    Modifier.fillMaxWidth().navigationBarsPadding().imePadding().padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp),
                ) {
                    val chon = vm.chon
                    if (chon == null) ChuaChon(ct) else SuaCho(vm, chon)
                }
            }
        }
    }
}

/** Chụm để phóng to, kéo để xem, chạm một câu để chọn, chạm hai lần để phóng nhanh hoặc trở lại. */
@Composable
private fun AnhPhieu(anh: ImageBitmap, ct: ChiTiet, chon: Cho?, khiChon: (Cho) -> Unit) {
    val phieu = Size(anh.width.toFloat(), anh.height.toFloat())
    var man by remember { mutableStateOf(Size.Zero) }
    var nhin by remember { mutableStateOf<KhungNhin?>(null) }
    val ctMoi by rememberUpdatedState(ct)

    LaunchedEffect(man, chon?.phan, chon?.so) {
        if (man.minDimension > 0) {
            val caPhieu = KhungNhin.caPhieu(man, phieu)
            nhin = chon?.hop()?.let(caPhieu::den) ?: caPhieu
        }
    }
    Canvas(
        Modifier.fillMaxSize().onSizeChanged { man = it.toSize() }.semantics { contentDescription = "Ảnh phiếu" }
            .pointerInput(Unit) {
                detectTransformGestures { tam, keo, heSo, _ -> nhin = nhin?.phong(heSo, tam)?.keo(keo) }
            }
            .pointerInput(Unit) {
                detectTapGestures(
                    onDoubleTap = { cham ->
                        nhin = nhin?.let { if (it.laCaPhieu) it.phong(3f, cham) else KhungNhin.caPhieu(it.man, it.phieu) }
                    },
                    onTap = { cham ->
                        val p = nhin?.raPhieu(cham) ?: return@detectTapGestures
                        ctMoi.cho.firstOrNull { it.hop()?.contains(p) == true }?.let(khiChon)
                    },
                )
            },
    ) {
        val n = nhin ?: return@Canvas
        val net = 1.5.dp.toPx() / n.tiLe
        withTransform({
            translate(n.dich.x, n.dich.y)
            scale(n.tiLe, n.tiLe, Offset.Zero)
        }) {
            drawImage(anh, dstSize = IntSize(anh.width, anh.height), filterQuality = FilterQuality.Medium)
            for ((x, y, r) in ct.oDaDoc) drawCircle(MauDaDoc, r, Offset(x, y), style = Stroke(net))
            for (cho in ct.cho) {
                val hop = cho.hop() ?: continue
                val mau = when (cho.trangThai) {
                    TrangThaiCho.NGHI -> MauNghi
                    TrangThaiCho.DA_SUA -> MauDaSua
                    TrangThaiCho.DA_XEM -> MauDaXem
                    TrangThaiCho.DA_DOC -> MauDaDoc
                }
                val dangChon = cho.cung(chon)
                if (cho.trangThai == TrangThaiCho.DA_DOC && !dangChon) continue
                if (cho.chuaCham) drawRect(mau.copy(alpha = 0.12f), hop.topLeft, hop.size)
                drawRect(mau, hop.topLeft, hop.size, style = Stroke(if (dangChon) net * 2.4f else net * 1.2f))
            }
        }
    }
}

@Composable
private fun ChuaChon(ct: ChiTiet) {
    val mau = MauTrangThaiHienTai.current
    Row(verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text(
                if (ct.conLai.isEmpty()) "Không còn chỗ nào cần xem" else "Còn ${ct.conLai.size} chỗ cần xem",
                style = MaterialTheme.typography.titleMedium,
            )
            Text("Chạm vào một câu trên phiếu để sửa.", color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Text(
            hienDiem(ct.bai.tongDiem), style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold,
            color = if (ct.bai.dat) mau.dat else mau.canXem,
        )
    }
}

@Composable
private fun SuaCho(vm: ChiTietBaiViewModel, cho: Cho) {
    val mau = MauTrangThaiHienTai.current
    Row(verticalAlignment = Alignment.Top) {
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(cho.ten, style = MaterialTheme.typography.titleMedium)
            if (cho.nghi) Text(cho.lyDo, style = MaterialTheme.typography.bodyMedium, color = mau.canXem)
            if (cho.phan != Phan.CA_PHIEU && !cho.chuaCham) Text(
                "Đang tính: ${cho.hien}" + (cho.mayDoc?.let { " (máy đọc: $it)" } ?: ""),
                style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
        IconButton({ vm.chonCho(null) }) { Icon(Icons.Filled.Close, contentDescription = "Bỏ chọn câu này") }
    }
    vm.loi?.let { KhungLoi(it) }
    when (cho.phan) {
        Phan.CA_PHIEU -> {}
        Phan.P1 -> HangChon(cho, listOf("A", "B", "C", "D"), vm::dat)
        Phan.P2 -> HangChon(cho, listOf("D", "S"), vm::dat)
        else -> ONhapSo(cho, vm::dat)
    }
    val laDapAn = cho.phan in listOf(Phan.P1, Phan.P2, Phan.P3)
    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        val rong = Modifier.weight(1f).heightIn(min = 48.dp)
        if (laDapAn && cho.giaTri.isNotEmpty()) OutlinedButton({ vm.dat("") }, rong) { Text("Bỏ trống") }
        // Số báo danh, mã đề còn dấu ? thì phải nhập đủ, không giữ nguyên được.
        if (cho.nghi && "?" !in cho.giaTri) Button(vm::xacNhan, rong) {
            Text(if (cho.phan == Phan.CA_PHIEU) "Đã xem cả phiếu" else if (cho.chuaCham) "Không tính điểm" else "Máy đọc đúng")
        }
    }
}

@Composable
private fun HangChon(cho: Cho, nhan: List<String>, khiChon: (String) -> Unit) {
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        for (n in nhan) {
            val chu = if (n == "D" && cho.phan == Phan.P2) "Đ" else n
            val rong = Modifier.weight(1f).heightIn(min = 52.dp).testTag("chon_$n")
            if (cho.giaTri == n) Button({ khiChon(n) }, rong) { Text(chu, style = MaterialTheme.typography.titleMedium) }
            else OutlinedButton({ khiChon(n) }, rong) { Text(chu, style = MaterialTheme.typography.titleMedium) }
        }
    }
}

@Composable
private fun ONhapSo(cho: Cho, khiLuu: (String) -> Unit) {
    var chu by remember(cho.phan, cho.so, cho.giaTri) { mutableStateOf(cho.giaTri) }
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
        OutlinedTextField(
            value = chu, onValueChange = { chu = it }, singleLine = true,
            label = { Text(if (cho.phan == Phan.P3) "Đáp án, ví dụ -1,5" else cho.ten) },
            keyboardOptions = KeyboardOptions(
                keyboardType = if (cho.phan == Phan.P3) KeyboardType.Decimal else KeyboardType.Number, imeAction = ImeAction.Done,
            ),
            keyboardActions = KeyboardActions(onDone = { khiLuu(chu) }),
            modifier = Modifier.weight(1f).testTag("gia_tri"),
        )
        // Bàn phím số của nhiều máy không có dấu trừ.
        if (cho.phan == Phan.P3) OutlinedButton({ chu = if (chu.startsWith("-")) chu.drop(1) else "-$chu" }) { Text("+/−") }
        Button({ khiLuu(chu) }) { Text("Lưu") }
    }
}
