package vn.chamthi.offline

import android.content.ClipData
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.provider.DocumentsContract
import androidx.core.content.FileProvider
import java.io.File
import java.io.IOException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

const val LOAI_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

/** Tên file giống bản Windows, bỏ các ký tự Windows và Android không cho đặt tên. */
fun tenFileXuat(loai: LoaiXuat, tenKy: String): String {
    val dau = if (loai == LoaiXuat.BANG_DIEM) "KetQua_" else "ThongKe_PhoDiem_"
    return dau + tenKy.replace(Regex("""[/\\:*?"<>|\p{Cntrl}]"""), "-").take(80).trim() + ".xlsx"
}

fun Context.uriChiaSe(tep: File): Uri = FileProvider.getUriForFile(this, "$packageName.chia_se", tep)

fun Context.chiaSe(tep: File) {
    val uri = uriChiaSe(tep)
    val gui = Intent(Intent.ACTION_SEND).setType(LOAI_XLSX).putExtra(Intent.EXTRA_STREAM, uri)
        .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    gui.clipData = ClipData.newRawUri(tep.name, uri)
    startActivity(Intent.createChooser(gui, tep.name))
}

/** Chép [tep] vào chỗ người dùng đã chọn. Hỏng giữa chừng thì xóa file dở để không ai mở nhầm. */
suspend fun Context.luuVao(tep: File, uri: Uri) = withContext(Dispatchers.IO) {
    try {
        contentResolver.openOutputStream(uri, "wt")?.use { ra -> tep.inputStream().use { it.copyTo(ra) } }
            ?: throw IOException("không mở được")
    } catch (e: Exception) {
        runCatching { DocumentsContract.deleteDocument(contentResolver, uri) }
        if (e is IOException || e is SecurityException) {
            throw LoiNghiepVu("Không lưu được file. Hãy kiểm tra dung lượng trống hoặc chọn thư mục khác.")
        }
        throw e
    }
}
