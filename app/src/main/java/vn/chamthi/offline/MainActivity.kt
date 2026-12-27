package vn.chamthi.offline

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import vn.chamthi.offline.man_hinh.DieuHuong
import vn.chamthi.offline.man_hinh.GiaoDien

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val loiCham = (application as UngDung).loiCham
        setContent { GiaoDien { DieuHuong(loiCham) } }
    }
}
