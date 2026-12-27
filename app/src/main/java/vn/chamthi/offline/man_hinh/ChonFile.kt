package vn.chamthi.offline.man_hinh

import android.content.Context
import android.content.Intent
import androidx.activity.result.contract.ActivityResultContracts.OpenDocument
import androidx.activity.result.contract.ActivityResultContracts.OpenMultipleDocuments

// Android 7 đến 9 giấu bộ nhớ trong khỏi trình chọn file, nên file chép qua cáp sẽ không thấy.
private fun Intent.hienBoNhoTrong() = putExtra("android.content.extra.SHOW_ADVANCED", true)

class ChonMotFile : OpenDocument() {
    override fun createIntent(context: Context, input: Array<String>) = super.createIntent(context, input).hienBoNhoTrong()
}

class ChonNhieuFile : OpenMultipleDocuments() {
    override fun createIntent(context: Context, input: Array<String>) = super.createIntent(context, input).hienBoNhoTrong()
}
