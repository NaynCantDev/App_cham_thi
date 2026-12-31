package vn.chamthi.offline

import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsEnabled
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.test.ext.junit.runners.AndroidJUnit4
import java.io.File
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import vn.chamthi.offline.man_hinh.Chup
import vn.chamthi.offline.man_hinh.ChupViewModel
import vn.chamthi.offline.man_hinh.GiaoDien
import vn.chamthi.offline.man_hinh.MayChup

@OptIn(ExperimentalTestApi::class)
@RunWith(AndroidJUnit4::class)
class ChupTest {
    @get:Rule val man = createComposeRule()

    private val loi = loiChamTrong()
    private lateinit var ky: String
    private lateinit var vm: ChupViewModel
    private var daMo: String? = null

    @Before
    fun moManHinhKhongCoCamera() {
        ky = runBlocking { loi.taoKy("Thi thử", TOAN, mau("dap_an.xlsx"), mau("hoc_sinh.xlsx")).id }
        vm = ChupViewModel(loi, ky)
        man.setContent {
            GiaoDien { Chup(vm, coQuyenCamera = false, khiXinQuyen = {}, khiXemKetQua = {}, khiMoBai = { daMo = it }, khiQuayLai = {}) }
        }
    }

    private fun bai() = runBlocking { loi.danhSachBai(ky, "", false) }

    private fun cho(chu: String) = man.waitUntilAtLeastOneExists(hasText(chu, substring = true), CHO_LAU)

    @Test
    fun hienTenMaDeVaDiemNgay() {
        vm.xuLyAnh(listOf(mau("chup.jpg")))
        cho("Nguyễn Văn An")
        man.onNodeWithText("10.00").assertIsDisplayed()
        man.onNodeWithText("Mã đề 0102", substring = true).assertIsDisplayed()
        man.onNodeWithText("Kết quả (1)").assertIsDisplayed()
    }

    @Test
    fun cauToHaiOBaoNgayVaMoDuocBai() {
        vm.xuLyAnh(listOf(mau("to_sai.jpg")))
        cho("Chưa chấm 3 câu, điểm này là tạm tính")
        man.onNodeWithText("8.75").assertIsDisplayed()
        man.onNodeWithText("Xem lại bài này").performClick()
        val id = bai().single().id
        assertEquals(id, daMo)

        // Sửa ở màn bài làm rồi quay lại thì điểm ở đây phải mới.
        runBlocking { loi.datGiaTri(ky, id, loi.chiTiet(ky, id).conLai.first(), "B") }
        vm.taiLai()
        cho("9.00")
        cho("Chưa chấm 2 câu")
    }

    @Test
    fun anhThieuGocPhaiChupLai() {
        vm.xuLyAnh(listOf(mau("thieu_goc.jpg")))
        cho("Không thấy đủ 4 góc phiếu. Hãy chụp lại.")
        assertEquals(0, bai().size)
    }

    @Test
    fun trungSbdHoiThayHayGiu() {
        vm.xuLyAnh(listOf(mau("chup.jpg")))
        cho("Nguyễn Văn An")
        vm.xuLyAnh(listOf(mau("sai_cau_1.jpg")))
        cho("Thay bài cũ")
        man.onNodeWithText("Giữ cả hai").assertIsDisplayed()
        man.onNodeWithText("Bỏ bài mới").assertIsDisplayed()
        assertEquals(listOf(10.0), bai().map { it.tongDiem })

        man.onNodeWithText("Thay bài cũ").performClick()
        man.waitUntilDoesNotExist(hasText("Thay bài cũ"), CHO_LAU)
        cho("9.75")
        assertEquals(listOf(9.75), bai().map { it.tongDiem })
    }

    @Test
    fun cauHoiTrungConKhiMoLai() {
        runBlocking {
            loi.chamAnh(ky, mau("chup.jpg"))
            loi.chamAnh(ky, mau("sai_cau_1.jpg"))
        }
        vm.taiLai()
        cho("Thay bài cũ")
    }

    @Test
    fun nhapNhieuAnhCoMotAnhHong() {
        val hong = File(ungDung.cacheDir, "mau/hong.jpg").apply { writeText("không phải ảnh") }
        vm.xuLyAnh(listOf(mau("chup.jpg"), mau("em_2.jpg"), hong, mau("mo_sbd.jpg"), mau("sai_cau_1.jpg")))
        cho("Thay bài cũ")  // câu hỏi trùng để sau cùng
        man.onNodeWithText("Giữ cả hai").performClick()
        cho("Đã chấm 4 ảnh")
        cho("1 bài cần kiểm tra")
        man.onNodeWithText("hong.jpg", substring = true).assertIsDisplayed()
        man.waitUntil(CHO_LAU) { bai().size == 4 }
        assertFalse("ảnh tạm phải được xóa", hong.exists())
    }

    @Test
    fun bamChupLienTiepKhongMatAnh() {
        val daGoi = mutableListOf<Pair<File, (Boolean) -> Unit>>()
        val may = MayChup { tep, xong -> daGoi += tep to xong }
        man.runOnUiThread {
            vm.chup(ungDung.cacheDir, may)
            vm.chup(ungDung.cacheDir, may) // ảnh trước chưa lưu xong
        }
        assertEquals(1, daGoi.size)
        val (tep, xong) = daGoi.single()
        mau("chup.jpg").copyTo(tep, overwrite = true)
        man.runOnUiThread {
            xong(true)
            vm.chup(ungDung.cacheDir, may) // đang chấm
        }
        assertEquals(1, daGoi.size)
        cho("Nguyễn Văn An")
        man.runOnUiThread { vm.chup(ungDung.cacheDir, may) }
        assertEquals(2, daGoi.size)
        assertNotEquals(tep, daGoi[1].first)
    }

    @Test
    fun cameraLoiThiBaoChuKhongVang() {
        man.runOnUiThread { vm.chup(ungDung.cacheDir) { _, _ -> throw IllegalStateException("Camera not initialized.") } }
        cho("Không chụp được ảnh. Hãy thử lại.")
        man.runOnUiThread { vm.chup(ungDung.cacheDir) { _, xong -> xong(false) } }
        cho("Không chụp được ảnh. Hãy thử lại.")
        assertFalse(vm.dangChup)
    }

    @Test
    fun dangChamThiChuaMoKetQua() {
        vm.xuLyAnh(listOf(mau("chup.jpg"), mau("em_2.jpg")))
        man.onNodeWithText("Kết quả", substring = true).assertIsNotEnabled()
        cho("Đã chấm 2 ảnh")
        man.onNodeWithText("Kết quả (2)").assertIsEnabled()
    }

    @Test
    fun khongCoCameraVanNhapDuocAnh() {
        man.onNodeWithText("Cần quyền dùng camera để chụp phiếu", substring = true).assertIsDisplayed()
        man.onNodeWithText("Cho phép camera").assertIsEnabled()
        man.onNodeWithText("Chọn ảnh có sẵn").assertIsEnabled()
    }
}
