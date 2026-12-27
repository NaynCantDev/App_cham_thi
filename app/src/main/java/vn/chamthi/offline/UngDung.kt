package vn.chamthi.offline

import com.chaquo.python.android.PyApplication
import kotlin.concurrent.thread

class UngDung : PyApplication() {
    val loiCham: LoiCham by lazy { LoiCham(filesDir) }

    override fun onCreate() {
        super.onCreate()
        thread { donBoNhoTam() }
    }

    /** Ảnh phiếu và file Excel tạm có dữ liệu học sinh nên không để lại quá một ngày. */
    private fun donBoNhoTam() {
        val hanChot = System.currentTimeMillis() - 24 * 3600 * 1000L
        for (ten in listOf("nhap", "xuat")) {
            cacheDir.resolve(ten).walkBottomUp().filter { it.lastModified() < hanChot }.forEach { it.delete() }
        }
    }
}
