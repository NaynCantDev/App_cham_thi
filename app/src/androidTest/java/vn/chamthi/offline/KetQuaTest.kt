package vn.chamthi.offline

import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.graphics.toPixelMap
import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsEnabled
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.click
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
import vn.chamthi.offline.man_hinh.KhungNhin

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

    private lateinit var vm: ChiTietBaiViewModel

    private fun moChiTiet(baiId: String) {
        vm = ChiTietBaiViewModel(loi, ky, baiId)
        man.setContent { GiaoDien { ChiTietBai(vm, khiQuayLai = {}) } }
    }

    /** Chờ chỗ kế tiếp hiện ra và nhận chạm. */
    private fun choSang(ten: String) {
        cho(ten)
        man.waitUntil(CHO_LAU) { !vm.dangLuu }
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

    private fun mo(nhan: String) =
        man.onNodeWithContentDescription(nhan).performScrollTo().assertIsDisplayed().performClick()

    private fun baiLuu() = runBlocking { loi.danhSachBai(ky, "", false) }.single()

    private fun chamLenPhieu(xPhieu: Float, yPhieu: Float) {
        man.waitUntilAtLeastOneExists(hasContentDescription("Ảnh phiếu"), CHO_LAU)
        man.onNodeWithContentDescription("Ảnh phiếu").performTouchInput {
            click(KhungNhin.caPhieu(Size(width.toFloat(), height.toFloat()), Size(2000f, 2800f)).raMan(Offset(xPhieu, yPhieu)))
        }
    }

    @Test
    fun xemLaiTungChoToSaiRoiMoiCoDiem() {
        val bai = cham("to_sai.jpg").single()
        moChiTiet(bai.id)
        cho("8.75")
        cho("3 câu có dấu hiệu tô sai quy định")
        man.onNodeWithText("Xem lại 3 chỗ").performClick()

        cho("nghi tô 2 ô (A, B), chưa chấm")
        man.onNodeWithText("Phần I câu 2").assertIsDisplayed()
        man.onNodeWithText("Bỏ trống").assertDoesNotExist()
        man.onNodeWithTag("chon_B").performClick()

        choSang("Phần II câu 2a") // tự sang chỗ kế tiếp
        man.onNodeWithTag("chon_D").performClick()

        choSang("Phần III câu 5")
        man.onNodeWithTag("gia_tri").performTextReplacement("5")
        man.onNodeWithText("Lưu").performClick()

        cho("Không còn chỗ nào cần xem")
        man.onNodeWithText("10.00").assertIsDisplayed()
        assertEquals("OK", baiLuu().trangThai)
        man.onNodeWithContentDescription("Về bài làm").performClick()
        cho("Sửa tay: P1.C2 trống→B, P2.C2a trống→Đ, P3.C5 trống→5")
        man.onNodeWithText("Xem cả phiếu").assertIsDisplayed()
    }

    @Test
    fun quyetDinhKhongTinhDiem() {
        val bai = cham("to_sai.jpg").single()
        moChiTiet(bai.id)
        cho("Xem lại 3 chỗ")
        man.onNodeWithText("Xem lại 3 chỗ").performClick()
        for (ten in listOf("Phần I câu 2", "Phần II câu 2a", "Phần III câu 5")) {
            choSang(ten)
            man.onNodeWithText("Không tính điểm").performClick()
        }
        cho("Không còn chỗ nào cần xem")
        assertEquals(8.75 to "OK", baiLuu().let { it.tongDiem to it.trangThai })
    }

    @Test
    fun chamDupKhongQuyetDinhLuonCauKeTiep() {
        val bai = cham("to_sai.jpg").single()
        moChiTiet(bai.id)
        cho("Xem lại 3 chỗ")
        man.onNodeWithText("Xem lại 3 chỗ").performClick()
        cho("Phần I câu 2")
        man.onNodeWithText("Không tính điểm").performClick()
        cho("Phần II câu 2a")
        man.onNodeWithText("Không tính điểm").performClick() // cái chạm thứ hai, chưa kịp nhìn câu này
        man.waitForIdle()
        Thread.sleep(400)
        assertEquals(2, baiLuu().soChuaCham)
    }

    @Test
    fun chamVaoPhieuDeSuaCauMayDocChac() {
        val bai = cham("chup.jpg").single()
        moChiTiet(bai.id)
        cho("Xem cả phiếu")
        man.onNodeWithText("Xem cả phiếu").performClick()
        chamLenPhieu(280f, 1029f) // giữa hàng câu 1 Phần I
        cho("Đang tính: D")
        man.onNodeWithText("Máy đọc đúng").assertDoesNotExist()
        man.onNodeWithTag("chon_A").performClick()
        cho("Đang tính: A (máy đọc: D)")
        assertEquals(9.75, baiLuu().tongDiem, 0.0)
    }

    @Test
    fun suaMaDeDoiDiemNgay() {
        val bai = cham("chup.jpg").single()
        moChiTiet(bai.id)
        cho("10.00")
        mo("Mã đề: 0102")
        man.onNodeWithTag("gia_tri").performTextReplacement("0103")
        man.onNodeWithText("Lưu").performClick()
        cho("Đang tính: 0103 (máy đọc: 0102)")
        assertEquals(9.75, baiLuu().tongDiem, 0.0)
    }

    @Test
    fun sbdConThieuSoThiPhaiNhapDu() {
        val bai = cham("mo_sbd.jpg").single()
        moChiTiet(bai.id)
        cho("Xem lại 1 chỗ")
        man.onNodeWithText("Xem lại 1 chỗ").performClick()
        cho("Đang tính: 1234?678")
        man.onNodeWithText("Máy đọc đúng").assertDoesNotExist()
        man.onNodeWithText("Lưu").performClick()
        cho("Số báo danh chỉ gồm chữ số, tối đa 8 số.")
        man.onNodeWithTag("gia_tri").performTextReplacement("12345679")
        man.onNodeWithText("Lưu").performClick()
        cho("Không còn chỗ nào cần xem")
        assertEquals("Trần Thị Bình", baiLuu().hoTen)
    }

    @Test
    fun nutDauTruChoBanPhimKhongCo() {
        val bai = cham("chup.jpg").single()
        moChiTiet(bai.id)
        cho("10.00")
        mo("Phần III câu 4: -3")
        man.onNodeWithText("+/−").performClick()
        man.onNodeWithText("Lưu").performClick()
        cho("Đang tính: 3 (máy đọc: -3)")
        man.onNodeWithText("+/−").performClick()
        man.onNodeWithText("Lưu").performClick()
        cho("Đang tính: -3")
        assertEquals(10.0, baiLuu().tongDiem, 0.0)
    }

    @Test
    fun hienCauTraLoiMayDocDuoc() {
        val bai = cham("chup.jpg").single()
        moChiTiet(bai.id)
        cho("10.00")
        for (nhan in listOf("Phần I câu 1: D", "Phần II câu 1a: Đ", "Phần II câu 1d: S", "Phần III câu 1: 1,5")) {
            man.onNodeWithContentDescription(nhan).performScrollTo().assertIsDisplayed()
        }
    }

    @Test
    fun loaSangThiPhaiXemCaPhieu() {
        val bai = cham("loa.jpg").single()
        assertFalse(bai.dat)
        moChiTiet(bai.id)
        cho("Không thấy rõ ô tròn ở Phần III")
        man.onNodeWithText("Xem lại", substring = true).performClick()
        cho("Cả phiếu")
        man.onNodeWithText("Đã xem cả phiếu").performClick()
        man.waitUntilDoesNotExist(hasText("Đã xem cả phiếu"), CHO_LAU)
        assertTrue(baiLuu().ghiChu, "Đã xem: cả phiếu" in baiLuu().ghiChu)
    }

    @Test
    fun xoaBaiPhaiXacNhan() {
        val bai = cham("chup.jpg", "em_2.jpg").first()
        var daThoat = false
        man.setContent {
            GiaoDien { ChiTietBai(ChiTietBaiViewModel(loi, ky, bai.id), khiQuayLai = { daThoat = true }) }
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
        mo("Mã đề: 0102")
        man.onNodeWithTag("gia_tri").performTextReplacement("7777")
        man.onNodeWithText("Lưu").performClick()
        cho("Mã đề '7777' chưa có trong file")
        assertEquals(bai, baiLuu())
    }

    @Test
    fun khungNhinKhongDePhieuRaKhoiMan() {
        val ca = KhungNhin.caPhieu(Size(1000f, 1200f), Size(2000f, 2800f))
        assertTrue(ca.laCaPhieu)
        assertEquals(Offset(1000f - ca.raMan(Offset.Zero).x, 1200f), ca.raMan(Offset(2000f, 2800f)))
        val to = ca.phong(4f, Offset(300f, 500f))
        assertEquals(ca.raPhieu(Offset(300f, 500f)).x, to.raPhieu(Offset(300f, 500f)).x, 0.5f)
        assertEquals(Offset.Zero, to.keo(Offset(1e6f, 1e6f)).raMan(Offset.Zero))
        val cau = ca.den(Rect(112f, 1004f, 451f, 1053f))
        assertTrue(cau.tiLe > 1.5f)
        val giua = cau.raMan(Offset(281f, 1029f))
        assertTrue("$giua", giua.x in 400f..600f && giua.y in 500f..700f)
    }
}
