package vn.chamthi.offline.man_hinh

import android.content.Context
import android.util.Size
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.core.resolutionselector.AspectRatioStrategy
import androidx.camera.core.resolutionselector.ResolutionSelector
import androidx.camera.core.resolutionselector.ResolutionStrategy
import androidx.camera.view.CameraController
import androidx.camera.view.LifecycleCameraController
import androidx.camera.view.PreviewView
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.wrapContentSize
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LocalLifecycleOwner
import java.util.concurrent.ExecutionException
import vn.chamthi.offline.R

/** Tỷ lệ rộng/cao của phiếu tính cả lề, như ảnh chuẩn hóa 2120x2920 bên Python. */
private const val TY_LE_PHIEU = 2120f / 2920f

@Composable
fun nhoMayAnh(): LifecycleCameraController {
    val context = LocalContext.current
    val chuVongDoi = LocalLifecycleOwner.current
    val mayAnh = remember {
        val khung43 = AspectRatioStrategy.RATIO_4_3_FALLBACK_AUTO_STRATEGY
        LifecycleCameraController(context).apply {
            setEnabledUseCases(CameraController.IMAGE_CAPTURE)
            imageCaptureMode = ImageCapture.CAPTURE_MODE_MAXIMIZE_QUALITY
            // Khoảng 12 MP là đủ nét cho ô tròn trên giấy A4; lớn hơn chỉ làm chấm chậm.
            imageCaptureResolutionSelector = ResolutionSelector.Builder()
                .setAspectRatioStrategy(khung43)
                .setResolutionStrategy(
                    ResolutionStrategy(Size(4000, 3000), ResolutionStrategy.FALLBACK_RULE_CLOSEST_LOWER_THEN_HIGHER),
                ).build()
            previewResolutionSelector = ResolutionSelector.Builder().setAspectRatioStrategy(khung43).build()
        }
    }
    DisposableEffect(chuVongDoi) {
        mayAnh.bindToLifecycle(chuVongDoi)
        onDispose { mayAnh.unbind() }
    }
    return mayAnh
}

/** Hình camera kèm 4 góc gợi ý chỗ đặt phiếu. */
@Composable
fun KhungNgam(mayAnh: LifecycleCameraController) {
    Box(Modifier.fillMaxSize().wrapContentSize().aspectRatio(3f / 4f), Alignment.Center) {
        AndroidView(
            factory = { ctx ->
                PreviewView(ctx).apply {
                    implementationMode = PreviewView.ImplementationMode.COMPATIBLE
                    scaleType = PreviewView.ScaleType.FIT_CENTER
                    keepScreenOn = true
                    controller = mayAnh
                }
            },
            modifier = Modifier.fillMaxSize(),
        )
        Canvas(Modifier.fillMaxSize()) {
            val cao = size.height * 0.92f
            val rong = cao * TY_LE_PHIEU
            val (x0, y0) = Offset((size.width - rong) / 2, (size.height - cao) / 2)
            val dai = 32.dp.toPx()
            for ((x, huongX) in listOf(x0 to 1f, x0 + rong to -1f)) {
                for ((y, huongY) in listOf(y0 to 1f, y0 + cao to -1f)) {
                    for (cuoi in listOf(Offset(x + dai * huongX, y), Offset(x, y + dai * huongY))) {
                        drawLine(Color.White, Offset(x, y), cuoi, 3.dp.toPx(), StrokeCap.Round)
                    }
                }
            }
        }
    }
}

@Composable
fun NutDen(mayAnh: LifecycleCameraController, modifier: Modifier = Modifier) {
    var bat by remember { mutableStateOf(false) }
    TextButton(
        onClick = {
            if (mayAnh.cameraInfo?.hasFlashUnit() == true) {
                bat = !bat
                mayAnh.enableTorch(bat)
            }
        },
        modifier = modifier,
    ) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Icon(painterResource(R.drawable.ic_den), contentDescription = null)
            Text(if (bat) "Tắt đèn" else "Bật đèn")
        }
    }
}

/** false cho tới khi camera mở xong; bấm chụp trước lúc đó sẽ hỏng. */
@Composable
fun nhoSanSang(mayAnh: LifecycleCameraController, khiHong: () -> Unit): Boolean {
    val context = LocalContext.current
    var sanSang by remember(mayAnh) { mutableStateOf(false) }
    LaunchedEffect(mayAnh) {
        val mo = mayAnh.initializationFuture
        mo.addListener({
            try {
                mo.get()
                sanSang = mayAnh.hasCamera(CameraSelector.DEFAULT_BACK_CAMERA)
            } catch (_: ExecutionException) {
                sanSang = false
            }
            if (!sanSang) khiHong()
        }, ContextCompat.getMainExecutor(context))
    }
    return sanSang
}

fun mayChup(context: Context, mayAnh: LifecycleCameraController) = MayChup { tep, xong ->
    mayAnh.takePicture(
        ImageCapture.OutputFileOptions.Builder(tep).build(),
        ContextCompat.getMainExecutor(context),
        object : ImageCapture.OnImageSavedCallback {
            override fun onImageSaved(kq: ImageCapture.OutputFileResults) = xong(true)

            override fun onError(loi: ImageCaptureException) = xong(false)
        },
    )
}
