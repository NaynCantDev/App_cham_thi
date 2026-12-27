package vn.chamthi.offline

import com.chaquo.python.android.PyApplication

class UngDung : PyApplication() {
    val loiCham: LoiCham by lazy { LoiCham(filesDir) }
}
