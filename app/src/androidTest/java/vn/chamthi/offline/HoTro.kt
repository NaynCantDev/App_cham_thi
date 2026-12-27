package vn.chamthi.offline

import android.content.Context
import androidx.test.platform.app.InstrumentationRegistry
import java.io.File

val ungDung: Context get() = InstrumentationRegistry.getInstrumentation().targetContext

val TOAN = CauHinh(
    soCauP1 = 12, diemP1 = 0.25,
    soCauP2 = 4, diemP2 = listOf(0.1, 0.25, 0.5, 1.0),
    soCauP3 = 6, diemP3 = 0.5,
    denTrang = false,
)

/** Chép file mẫu trong assets của bộ kiểm thử ra bộ nhớ tạm. */
fun mau(ten: String): File {
    val dich = File(ungDung.cacheDir, "mau/$ten").apply { parentFile!!.mkdirs() }
    InstrumentationRegistry.getInstrumentation().context.assets.open(ten).use { vao ->
        dich.outputStream().use { vao.copyTo(it) }
    }
    return dich
}

/** Lõi chấm dùng thư mục dữ liệu trống, không đụng dữ liệu thật của ứng dụng. */
fun loiChamTrong(): LoiCham {
    val goc = File(ungDung.cacheDir, "thu_${System.nanoTime()}").apply { mkdirs() }
    return LoiCham(goc)
}
