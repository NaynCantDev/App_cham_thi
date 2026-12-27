package vn.chamthi.offline.man_hinh

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import java.util.Locale

// Xanh đậm lấy từ bản Windows để hai bản nhìn ra cùng một phần mềm.
private val Sang = lightColorScheme(
    primary = Color(0xFF1F4E78), onPrimary = Color.White,
    primaryContainer = Color(0xFFD5E4F3), onPrimaryContainer = Color(0xFF0B2D4A),
    secondary = Color(0xFF4A6076), onSecondary = Color.White,
    secondaryContainer = Color(0xFFD5E4F3), onSecondaryContainer = Color(0xFF0B2D4A),
    background = Color(0xFFF5F7FA), onBackground = Color(0xFF18212B),
    surface = Color(0xFFF5F7FA), onSurface = Color(0xFF18212B),
    surfaceVariant = Color(0xFFE3E9F0), onSurfaceVariant = Color(0xFF47535F),
    surfaceContainerLowest = Color.White, surfaceContainerLow = Color.White,
    surfaceContainer = Color(0xFFECF0F5), surfaceContainerHigh = Color(0xFFE6EBF1),
    surfaceContainerHighest = Color(0xFFDFE6ED),
    outline = Color(0xFF75818D), outlineVariant = Color(0xFFC5CED8),
    error = Color(0xFFB3261E), errorContainer = Color(0xFFFBE3E1), onErrorContainer = Color(0xFF6B120D),
)

private val Toi = darkColorScheme(
    primary = Color(0xFF9CC8F0), onPrimary = Color(0xFF0A2F4F),
    primaryContainer = Color(0xFF1F4E78), onPrimaryContainer = Color(0xFFD5E4F3),
    secondary = Color(0xFFB4C8DC), onSecondary = Color(0xFF1E3245),
    secondaryContainer = Color(0xFF2C4A66), onSecondaryContainer = Color(0xFFD5E4F3),
    background = Color(0xFF11161C), onBackground = Color(0xFFE2E7EC),
    surface = Color(0xFF11161C), onSurface = Color(0xFFE2E7EC),
    surfaceVariant = Color(0xFF2B343D), onSurfaceVariant = Color(0xFFB7C2CD),
    surfaceContainerLowest = Color(0xFF0C1116), surfaceContainerLow = Color(0xFF1A2129),
    surfaceContainer = Color(0xFF1E262F), surfaceContainerHigh = Color(0xFF28313B),
    surfaceContainerHighest = Color(0xFF333D48),
    outline = Color(0xFF87939F), outlineVariant = Color(0xFF3D4853),
    error = Color(0xFFF2B8B5), errorContainer = Color(0xFF5C1713), onErrorContainer = Color(0xFFF9DEDC),
)

/** Màu cho hai trạng thái của một bài: đã đạt và cần kiểm tra. */
@Immutable
data class MauTrangThai(val dat: Color, val nenDat: Color, val canXem: Color, val nenCanXem: Color)

private val TrangThaiSang = MauTrangThai(Color(0xFF1E6B2E), Color(0xFFDDF1E0), Color(0xFF8A4B00), Color(0xFFFFE9CC))
private val TrangThaiToi = MauTrangThai(Color(0xFF93D7A0), Color(0xFF1C3B23), Color(0xFFFFC27A), Color(0xFF4A3010))

val MauTrangThaiHienTai = staticCompositionLocalOf { TrangThaiSang }

@Composable
fun GiaoDien(toi: Boolean = isSystemInDarkTheme(), noiDung: @Composable () -> Unit) {
    CompositionLocalProvider(MauTrangThaiHienTai provides if (toi) TrangThaiToi else TrangThaiSang) {
        MaterialTheme(colorScheme = if (toi) Toi else Sang, content = noiDung)
    }
}

/** Điểm luôn viết với dấu chấm và 2 chữ số lẻ, giống bản Windows. */
fun hienDiem(diem: Double): String = String.format(Locale.ROOT, "%.2f", diem)

@Composable
fun HopThoaiBao(tieuDe: String, noiDung: String, nut: String = "Đã hiểu", khiDong: () -> Unit) {
    AlertDialog(
        onDismissRequest = khiDong,
        title = { Text(tieuDe) },
        text = { Text(noiDung) },
        confirmButton = { TextButton(onClick = khiDong) { Text(nut) } },
    )
}
