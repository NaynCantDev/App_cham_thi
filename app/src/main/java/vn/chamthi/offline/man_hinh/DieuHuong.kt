package vn.chamthi.offline.man_hinh

import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalContext
import androidx.lifecycle.createSavedStateHandle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import vn.chamthi.offline.LoiCham

@Composable
fun DieuHuong(loiCham: LoiCham) {
    val dieuHuong = rememberNavController()
    val boNhoTam = LocalContext.current.cacheDir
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
                khiMoBai = { dieuHuong.navigate("ky/$kyId/bai/$it") },
                khiQuayLai = { dieuHuong.popBackStack() },
            )
        }
        composable("ky/{id}/ket_qua") { muc ->
            val kyId = muc.arguments!!.getString("id")!!
            KetQua(
                viewModel { KetQuaViewModel(loiCham, kyId, boNhoTam) },
                khiMoBai = { dieuHuong.navigate("ky/$kyId/bai/$it") },
                khiQuayLai = { dieuHuong.popBackStack() },
            )
        }
        composable("ky/{id}/bai/{baiId}") { muc ->
            val kyId = muc.arguments!!.getString("id")!!
            val baiId = muc.arguments!!.getString("baiId")!!
            ChiTietBai(
                viewModel { ChiTietBaiViewModel(loiCham, kyId, baiId) },
                khiQuayLai = { dieuHuong.popBackStack() },
            )
        }
    }
}
