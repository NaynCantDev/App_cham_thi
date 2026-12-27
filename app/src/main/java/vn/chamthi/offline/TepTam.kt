package vn.chamthi.offline

import android.content.Context
import android.net.Uri
import android.provider.OpenableColumns
import java.io.File
import java.io.IOException
import java.util.UUID
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.Serializable

/** File người dùng đã chọn, chép sẵn vào bộ nhớ tạm để Python đọc được. */
@Serializable
data class TepDaChon(val ten: String, val duongDan: String) {
    constructor(ten: String, tep: File) : this(ten, tep.path)

    val tep: File get() = File(duongDan)
}

suspend fun Context.chepVaoTam(uri: Uri): TepDaChon = withContext(Dispatchers.IO) {
    try {
        val ten = tenTep(uri)
        val dich = File(cacheDir, "nhap/${UUID.randomUUID()}/$ten")
        dich.parentFile!!.mkdirs()
        contentResolver.openInputStream(uri)?.use { vao -> dich.outputStream().use { vao.copyTo(it) } }
            ?: throw IOException("không mở được")
        TepDaChon(ten, dich)
    } catch (_: IOException) {
        throw LoiNghiepVu("Không đọc được file đã chọn. Hãy chép file về máy rồi chọn lại.")
    } catch (_: SecurityException) {
        throw LoiNghiepVu("Ứng dụng không được phép đọc file này. Hãy chép file về máy rồi chọn lại.")
    }
}

private fun Context.tenTep(uri: Uri): String {
    val ten = contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use {
        if (it.moveToFirst()) it.getString(0) else null
    }
    // Tên do ứng dụng khác cung cấp: bỏ mọi ký tự có thể trỏ ra thư mục khác.
    return (ten ?: "tep").replace(Regex("""[/\\:*?"<>|\p{Cntrl}]"""), "_").trimStart('.').ifBlank { "tep" }
}
