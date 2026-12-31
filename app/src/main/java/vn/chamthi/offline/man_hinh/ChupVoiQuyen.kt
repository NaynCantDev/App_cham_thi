package vn.chamthi.offline.man_hinh

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.Settings
import androidx.activity.compose.LocalActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts.RequestPermission
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalContext
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LifecycleResumeEffect

/** Màn hình chụp kèm việc xin quyền camera: hỏi một lần khi mở, sau đó chỉ hỏi khi bấm nút. */
@Composable
fun ChupVoiQuyen(vm: ChupViewModel, khiXemKetQua: () -> Unit, khiMoBai: (String) -> Unit, khiQuayLai: () -> Unit) {
    val context = LocalContext.current
    val activity = LocalActivity.current
    var coQuyen by remember { mutableStateOf(context.coQuyenCamera()) }
    var daHoi by rememberSaveable { mutableStateOf(false) }
    var bamNut by remember { mutableStateOf(false) }

    val xinQuyen = rememberLauncherForActivityResult(RequestPermission()) { duoc ->
        coQuyen = duoc
        // Đã từ chối hẳn thì Android không hiện hộp thoại nữa, phải mở phần cài đặt.
        val khongHienNua = activity?.shouldShowRequestPermissionRationale(Manifest.permission.CAMERA) == false
        if (!duoc && bamNut && khongHienNua) context.moCaiDat()
    }
    LifecycleResumeEffect(Unit) {
        coQuyen = context.coQuyenCamera() // có thể vừa được cấp trong phần cài đặt
        onPauseOrDispose {}
    }
    LaunchedEffect(Unit) {
        if (!coQuyen && !daHoi) {
            daHoi = true
            xinQuyen.launch(Manifest.permission.CAMERA)
        }
    }

    Chup(
        vm, coQuyen,
        khiXinQuyen = {
            bamNut = true
            xinQuyen.launch(Manifest.permission.CAMERA)
        },
        khiXemKetQua = khiXemKetQua, khiMoBai = khiMoBai, khiQuayLai = khiQuayLai,
    )
}

private fun Context.coQuyenCamera() =
    ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED

private fun Context.moCaiDat() =
    startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", packageName, null)))
