package vn.chamthi.offline

import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.graphics.toPixelMap
import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsEnabled
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.doubleClick
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTextReplacement
import androidx.compose.ui.test.performTouchInput
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.filters.SdkSuppress
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import vn.chamthi.offline.man_hinh.ChiTietBai
import vn.chamthi.offline.man_hinh.ChiTietBaiViewModel
import vn.chamthi.offline.man_hinh.GiaoDien
import vn.chamthi.offline.man_hinh.KetQua
import vn.chamthi.offline.man_hinh.KetQuaViewModel

@OptIn(ExperimentalTestApi::class)
@RunWith(AndroidJUnit4::class)
class KetQuaTest {
    @get:Rule val man = createComposeRule()

    private val loi = loiChamTrong()
    private lateinit var ky: String

    @Before
    fun taoKy() {
        ky = runBlocking { loi.taoKy("Thi thử 27/12", TOAN, mau("dap_an.xlsx"), mau("hoc_sinh.xlsx")).id }
    }

    private fun cham(vararg ten: String) = runBlocking { ten.map { loi.chamAnh(ky, mau(it)).bai!! } }

    private fun moKetQua() = man.setContent {
        GiaoDien { KetQua(KetQuaViewModel(loi, ky, ungDung.cacheDir), khiMoBai = {}, khiQuayLai = {}) }
    }

    private fun moChiTiet(baiId: String) = man.setContent {
        GiaoDien { ChiTietBai(ChiTietBaiViewModel(loi, ky, baiId, ungDung.cacheDir), khiQuayLai = {}) }
    }

    private fun cho(chu: String) = man.waitUntilAtLeastOneExists(hasText(chu, substring = true), CHO_LAU)

    @Test
    fun timTheoTenKhongDau() {
        cham("chup.jpg", "em_2.jpg")
        moKetQua()
        cho("Nguyễn Văn An")
        man.onNodeWithTag("tim").performTextReplacement("binh")
        man.waitUntilDoesNotExist(hasText("Nguyễn Văn An"), CHO_LAU)
        man.onNodeWithText("Trần Thị Bình").assertIsDisplayed()
    }

    @Test
    fun locBaiCanKiemTra() {
        cham("chup.jpg", "mo_sbd.jpg")
        moKetQua()
        cho("Nguyễn Văn An")
        man.onNodeWithText("Cần kiểm tra (1)").performClick()
        man.waitUntilDoesNotExist(hasText("Nguyễn Văn An"), CHO_LAU)
        man.onNodeWithText("SBD 1234?678").assertIsDisplayed()
    }

    @Test
    fun chuaCoBaiThiKhoaNutXuat() {
        moKetQua()
        cho("Chưa có bài nào")
        man.onNodeWithText("Xuất Excel").assertIsNotEnabled()
    }

    @Test
    fun coBaiThiXuatDuocHaiLoai() {
        cham("chup.jpg")
        moKetQua()
        cho("Nguyễn Văn An")
        man.onNodeWithText("Xuất Excel").assertIsEnabled().performClick()
        cho("Bảng điểm")
        man.onNodeWithText("Phổ điểm").assertIsDisplayed()
    }

    @Test
    fun tenFileXuatKhongCoKyTuCam() {
        cham("chup.jpg")
        val vm = KetQuaViewModel(loi, ky, ungDung.cacheDir)
        val tep = runBlocking { vm.taoFile(LoaiXuat.BANG_DIEM) }
        assertEquals("KetQua_Thi thử 27-12.xlsx", tep.name)
        assertTrue(tep.length() > 3000)
        assertEquals("content", ungDung.uriChiaSe(tep).scheme)
        assertEquals("ThongKe_PhoDiem_Thi thử 27-12.xlsx", runBlocking { vm.taoFile(LoaiXuat.PHO_DIEM) }.name)
    }

    @Test
    fun suaMaDeDoiDiemNgay() {
        val bai = cham("chup.jpg").single()
        moChiTiet(bai.id)
        cho("10.00")
        man.onNodeWithTag("ma_de").performScrollTo().performTextReplacement("0103")
        man.onNodeWithText("Lưu và tính lại điểm").performClick()
        cho("Đã lưu, điểm mới 9.75")
        man.onNodeWithText("Đã lưu, điểm mới 9.75").assertIsDisplayed() // không phải cuộn mới thấy
        assertEquals(9.75, runBlocking { loi.danhSachBai(ky, "", false) }.single().tongDiem, 0.0)
    }

    @Test
    fun hienCauTraLoiMayDocDuoc() {
        val bai = cham("chup.jpg").single()
        moChiTiet(bai.id)
        cho("10.00")
        assertEquals("1,5", bai.traLoiP3[0])
        man.onNodeWithContentDescription("Phần I câu 1: ${bai.traLoiP1[0]}").performScrollTo().assertIsDisplayed()
        man.onNodeWithContentDescription("Phần II câu 1: Đ Đ Đ S").performScrollTo().assertIsDisplayed()
        man.onNodeWithContentDescription("Phần III câu 1: 1,5").performScrollTo().assertIsDisplayed()
    }

    @Test
    fun choMayDocKhongRoThiPhaiXacNhanDaXem() {
        val bai = cham("loa.jpg").single()
        assertFalse(bai.dat)
        moChiTiet(bai.id)
        cho("Không thấy rõ ô tròn ở Phần III")
        man.onNodeWithText("Đã xem phiếu, giữ kết quả này").performClick()
        cho("Đã lưu")
        assertEquals("Đã đối chiếu với phiếu", runBlocking { loi.danhSachBai(ky, "", false) }.single().ghiChu)
        man.onNodeWithText("Lưu và tính lại điểm").assertIsDisplayed()
    }

    @Test
    fun xoaBaiPhaiXacNhan() {
        val bai = cham("chup.jpg", "em_2.jpg").first()
        var daThoat = false
        man.setContent {
            GiaoDien { ChiTietBai(ChiTietBaiViewModel(loi, ky, bai.id, ungDung.cacheDir), khiQuayLai = { daThoat = true }) }
        }
        cho("10.00")
        man.onNodeWithContentDescription("Xóa bài này").performClick()
        man.onNodeWithText("Hủy").performClick()
        assertEquals(2, runBlocking { loi.danhSachBai(ky, "", false) }.size)
        man.onNodeWithContentDescription("Xóa bài này").performClick()
        man.onNodeWithText("Xóa bài").performClick()
        man.waitUntil(CHO_LAU) { daThoat }
        assertEquals(listOf("12345679"), runBlocking { loi.danhSachBai(ky, "", false) }.map { it.sbd })
    }

    @Test
    @SdkSuppress(minSdkVersion = 28) // bộ kiểm thử không chụp được hộp thoại trên Android cũ hơn
    fun chamHaiLanPhongToPhieuRoiTroLai() {
        val bai = cham("chup.jpg").single()
        moChiTiet(bai.id)
        cho("10.00")
        man.onNodeWithText("Xem cả phiếu").performClick()
        man.waitUntilAtLeastOneExists(hasContentDescription("Ảnh phiếu"), CHO_LAU)
        val phieu = man.onNodeWithContentDescription("Ảnh phiếu")
        fun soDiemDen(): Int {
            val diem = phieu.captureToImage().toPixelMap()
            // Ô vuông định vị ở góc trên trái phiếu chỉ thấy khi chưa phóng to.
            return (0 until diem.width / 2).sumOf { x ->
                (0 until diem.height / 2).count { y -> diem[x, y].luminance() in 0.0f..0.01f && diem[x, y].alpha == 1f }
            }
        }
        val banDau = soDiemDen()
        phieu.performTouchInput { doubleClick(center) }
        man.waitForIdle()
        val phongTo = soDiemDen()
        assertNotEquals("chạm hai lần phải phóng to", banDau, phongTo)
        phieu.performTouchInput { doubleClick(center) }
        man.waitForIdle()
        assertEquals(banDau, soDiemDen())
    }

    @Test
    fun maDeLaHienLoiVaGiuDiemCu() {
        val bai = cham("chup.jpg").single()
        moChiTiet(bai.id)
        cho("10.00")
        man.onNodeWithTag("ma_de").performScrollTo().performTextReplacement("7777")
        man.onNodeWithText("Lưu và tính lại điểm").performClick()
        cho("Mã đề '7777' chưa có trong file đáp án.")
        assertEquals(bai, runBlocking { loi.danhSachBai(ky, "", false) }.single())
    }
}
