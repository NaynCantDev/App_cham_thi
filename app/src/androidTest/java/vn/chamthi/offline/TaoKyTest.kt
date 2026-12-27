package vn.chamthi.offline

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsEnabled
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTextClearance
import androidx.compose.ui.test.performTextInput
import androidx.compose.ui.test.performTextReplacement
import androidx.lifecycle.SavedStateHandle
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.chaquo.python.Python
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import vn.chamthi.offline.man_hinh.DanhSachKy
import vn.chamthi.offline.man_hinh.DanhSachKyViewModel
import vn.chamthi.offline.man_hinh.GiaoDien
import vn.chamthi.offline.man_hinh.MauMon
import vn.chamthi.offline.man_hinh.TaoKy
import vn.chamthi.offline.man_hinh.TaoKyViewModel

const val CHO_LAU = 20_000L

@OptIn(androidx.compose.ui.test.ExperimentalTestApi::class)
@RunWith(AndroidJUnit4::class)
class TaoKyTest {
    @get:Rule val man = createComposeRule()

    private val loi = loiChamTrong()
    private val nho = SavedStateHandle()
    private val vm = TaoKyViewModel(loi, nho)
    private var idDaTao: String? = null

    private fun moTaoKy() = man.setContent {
        GiaoDien { TaoKy(vm, khiXong = { idDaTao = it }, khiQuayLai = {}) }
    }

    private fun chonFile() {
        vm.datDapAn(TepDaChon("dap_an.xlsx", mau("dap_an.xlsx")))
        vm.datDanhSachHs(TepDaChon("hoc_sinh.xlsx", mau("hoc_sinh.xlsx")))
    }

    @Test
    fun mauToanHienTongDiem() {
        moTaoKy()
        man.onNodeWithText("Tổng điểm tối đa: 10.00").performScrollTo().assertIsDisplayed()
    }

    @Test
    fun mauMonKhopBanWindows() {
        val goc = Python.getInstance().getModule("du_lieu")["PRESETS"]!!.asMap()
        for (mon in MauMon.entries.filter { it != MauMon.TUY_CHINH }) {
            val p = goc.entries.single { it.key.toString().startsWith(mon.tenBanWindows) }.value.asMap()
                .entries.associate { it.key.toString() to it.value.toString() }
            val ch = mon.cauHinh!!
            assertEquals(p["p1_cnt"]!!.toInt(), ch.soCauP1)
            assertEquals(p["p1_w"]!!.toDouble(), ch.diemP1, 0.0)
            assertEquals(p["p2_cnt"]!!.toInt(), ch.soCauP2)
            assertEquals(p["p2_map"]!!.split(",").map { it.trim().toDouble() }, ch.diemP2)
            assertEquals(p["p3_cnt"]!!.toInt(), ch.soCauP3)
            assertEquals(p["p3_w"]!!.toDouble(), ch.diemP3, 0.0)
        }
    }

    @Test
    fun chuaChonDapAnThiChuaTaoDuoc() {
        moTaoKy()
        man.onNodeWithText("Tạo kỳ chấm").assertIsNotEnabled()
        chonFile()
        man.waitUntilAtLeastOneExists(hasText("dap_an.xlsx"), CHO_LAU)
        man.onNodeWithText("Tạo kỳ chấm").assertIsEnabled()
    }

    @Test
    fun dapAn120CauHienLyDoVaOLai() {
        moTaoKy()
        vm.datDapAn(TepDaChon("dap_an_120_cau.xlsx", mau("dap_an_120_cau.xlsx")))
        man.waitUntilAtLeastOneExists(hasText("dap_an_120_cau.xlsx"), CHO_LAU)
        man.onNodeWithText("Tạo kỳ chấm").performClick()
        man.waitUntilAtLeastOneExists(hasText("File đáp án thiếu cột", substring = true), CHO_LAU)
        assertNull(idDaTao)
        assertEquals(0, runBlocking { loi.danhSachKy() }.size)
    }

    @Test
    fun taoXongThiChuyenTiep() {
        moTaoKy()
        man.onNodeWithTag("ten_ky").performTextReplacement("Khảo sát lần 1")
        chonFile()
        man.waitUntilAtLeastOneExists(hasText("hoc_sinh.xlsx"), CHO_LAU)
        man.onNodeWithText("Tạo kỳ chấm").performClick()
        man.waitUntil(CHO_LAU) { idDaTao != null }
        assertEquals("Khảo sát lần 1", runBlocking { loi.danhSachKy() }.single().ten)
    }

    @Test
    fun tuyChinhNhanDauPhayVaChanSoCauQuaLon() {
        moTaoKy()
        chonFile()
        man.onNodeWithText("Tùy chỉnh").performScrollTo().performClick()
        man.onNodeWithTag("diem_p3").performScrollTo().performTextReplacement("0,25")
        man.onNodeWithText("Tổng điểm tối đa: 8.50").performScrollTo().assertIsDisplayed()
        man.onNodeWithTag("so_cau_p1").performScrollTo().performTextReplacement("41")
        man.onNodeWithText("Từ 0 đến 40").performScrollTo().assertIsDisplayed()
        man.onNodeWithText("Tạo kỳ chấm").assertIsNotEnabled()
    }

    @Test
    fun bieuMauConNguyenKhiHeThongDongUngDung() {
        moTaoKy()
        man.onNodeWithTag("ten_ky").performTextClearance()
        man.onNodeWithTag("ten_ky").performTextInput("Đang nhập dở")
        chonFile()
        man.waitForIdle()
        val moLai = TaoKyViewModel(loi, nho)
        assertEquals("Đang nhập dở", moLai.bieuMau.ten)
        assertEquals("dap_an.xlsx", moLai.bieuMau.dapAn?.ten)
    }

    @Test
    fun nutTaoKyDocDuocBangTrinhDocManHinh() {
        var daBam = false
        man.setContent { GiaoDien { DanhSachKy(DanhSachKyViewModel(loi), khiMo = {}, khiTao = { daBam = true }) } }
        man.onNodeWithContentDescription("Tạo kỳ chấm").performClick()
        assertEquals(true, daBam)
    }

    @Test
    fun xoaKyPhaiXacNhan() {
        runBlocking { loi.taoKy("Kỳ cũ", TOAN, mau("dap_an.xlsx"), null) }
        val ds = DanhSachKyViewModel(loi)
        man.setContent { GiaoDien { DanhSachKy(ds, khiMo = {}, khiTao = {}) } }
        man.waitUntilAtLeastOneExists(hasText("Kỳ cũ"), CHO_LAU)

        man.onNodeWithContentDescription("Xóa Kỳ cũ").performClick()
        man.onNodeWithText("Hủy").performClick()
        assertEquals(1, runBlocking { loi.danhSachKy() }.size)

        man.onNodeWithContentDescription("Xóa Kỳ cũ").performClick()
        man.onNodeWithText("Xóa kỳ chấm").performClick()
        man.waitUntilAtLeastOneExists(hasText("Chưa có kỳ chấm nào"), CHO_LAU)
        assertEquals(0, runBlocking { loi.danhSachKy() }.size)
    }
}
