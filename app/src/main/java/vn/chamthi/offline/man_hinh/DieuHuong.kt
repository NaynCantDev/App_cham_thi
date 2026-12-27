package vn.chamthi.offline.man_hinh

import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.lifecycle.createSavedStateHandle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import vn.chamthi.offline.LoiCham

@Composable
fun DieuHuong(loiCham: LoiCham) {
    val dieuHuong = rememberNavController()
    NavHost(dieuHuong, startDestination = "ky") {
        composable("ky") {
            DanhSachKy(
                viewModel { DanhSachKyViewModel(loiCham) },
                khiMo = { dieuHuong.navigate("ky/$it/chup") },
                khiTao = { dieuHuong.navigate("ky/tao") },
            )
        }
        composable("ky/tao") {
            TaoKy(
                viewModel { TaoKyViewModel(loiCham, createSavedStateHandle()) },
                khiXong = { dieuHuong.navigate("ky/$it/chup") { popUpTo("ky") } },
                khiQuayLai = { dieuHuong.popBackStack() },
            )
        }
        composable("ky/{id}/chup") { muc ->
            val kyId = muc.arguments!!.getString("id")!!
            ChupVoiQuyen(
                viewModel { ChupViewModel(loiCham, kyId) },
                khiXemKetQua = { dieuHuong.navigate("ky/$kyId/ket_qua") },
                khiQuayLai = { dieuHuong.popBackStack() },
            )
        }
        composable("ky/{id}/ket_qua") { Text("") }
    }
}
