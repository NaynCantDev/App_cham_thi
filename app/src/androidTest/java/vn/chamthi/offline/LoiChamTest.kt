package vn.chamthi.offline

import androidx.test.ext.junit.runners.AndroidJUnit4
import java.io.File
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class LoiChamTest {
    private val loi = loiChamTrong()

    private suspend fun taoKy() = loi.taoKy("Thi thử Toán", TOAN, mau("dap_an.xlsx"), mau("hoc_sinh.xlsx")).id

    @Test
    fun chamPhieuGiaTrenAndroid() = runBlocking {
        val ky = taoKy()
        val kq = loi.chamAnh(ky, mau("chup.jpg"))
        assertEquals(LoaiKetQua.DA_LUU, kq.ketQua)
        val bai = kq.bai!!
        assertEquals("12345678", bai.sbd)
        assertEquals("Nguyễn Văn An", bai.hoTen)
        assertEquals("0102", bai.maDe)
        assertEquals("DBCCBADCBACA", bai.traLoiP1.joinToString(""))
        assertEquals("DDDSDSDSDSSDSDDS", bai.traLoiP2.joinToString(""))
        assertEquals(listOf("1,5", "21", "8", "-3", "5", "100"), bai.traLoiP3)
        assertEquals(listOf(3.0, 4.0, 3.0, 10.0), listOf(bai.diemP1, bai.diemP2, bai.diemP3, bai.tongDiem))
        assertTrue(bai.dat)
        assertTrue(File(bai.fileAnh).isFile)
        assertEquals(1, loi.danhSachKy().single().soBai)
    }

    @Test
    fun anh48MpKhongVang() = runBlocking {
        val kq = loi.chamAnh(taoKy(), mau("chup_48mp.jpg"))
        assertEquals(10.0, kq.bai!!.tongDiem, 0.0)
    }

    @Test
    fun anhThieuGocBiTuChoi() = runBlocking {
        val ky = taoKy()
        val kq = loi.chamAnh(ky, mau("thieu_goc.jpg"))
        assertEquals(LoaiKetQua.TU_CHOI, kq.ketQua)
        assertNull(kq.bai)
        assertEquals("Không thấy đủ 4 góc phiếu. Hãy chụp lại.", kq.lyDo)
        assertTrue(loi.danhSachBai(ky, "", false).isEmpty())
    }

    @Test
    fun trungSbdHoiRoiThayBaiCu() = runBlocking {
        val ky = taoKy()
        loi.chamAnh(ky, mau("chup.jpg"))
        val kq = loi.chamAnh(ky, mau("sai_cau_1.jpg"))
        assertEquals(LoaiKetQua.TRUNG, kq.ketQua)
        val cho = loi.danhSachCho(ky).single()
        assertEquals(10.0, cho.trungVoi.tongDiem, 0.0)
        assertEquals(9.75, loi.xuLyTrung(ky, cho.bai.id, CachXuLy.THAY)!!.tongDiem, 0.0)
        assertEquals(9.75, loi.danhSachBai(ky, "", false).single().tongDiem, 0.0)
    }

    @Test
    fun suaBaiTinhLaiDiem() = runBlocking {
        val ky = taoKy()
        val bai = loi.chamAnh(ky, mau("mo_sbd.jpg")).bai!!
        assertEquals("1234?678", bai.sbd)
        val cho = loi.chiTiet(ky, bai.id).cho
        loi.datGiaTri(ky, bai.id, cho.first { it.phan == Phan.SBD }, "12345679")
        val sua = loi.datGiaTri(ky, bai.id, cho.first { it.phan == Phan.MADE }, "0103").bai
        assertEquals("Trần Thị Bình", sua.hoTen)
        assertEquals(9.75, sua.tongDiem, 0.0)
    }

    @Test
    fun cauToSaiQuyDinhChuaCham() = runBlocking {
        val ky = taoKy()
        val bai = loi.chamAnh(ky, mau("to_sai.jpg")).bai!!
        assertEquals(8.75, bai.tongDiem, 0.0)
        assertEquals(3, bai.soChuaCham)
        assertFalse(bai.dat)
        val ct = loi.chiTiet(ky, bai.id)
        assertEquals(listOf("Phần I câu 2", "Phần II câu 2a", "Phần III câu 5"), ct.conLai.map { it.ten })
        assertEquals("nghi tô 2 ô (A, B), chưa chấm", ct.conLai[0].lyDo)
        assertEquals(4, ct.conLai[0].khung!!.size)
        for (cho in ct.conLai) loi.xacNhan(ky, bai.id, cho)
        val xong = loi.danhSachBai(ky, "", false).single()
        assertTrue(xong.dat)
        assertEquals(8.75, xong.tongDiem, 0.0)
        assertEquals("Không tính điểm: P1.C2, P2.C2a, P3.C5", xong.ghiChu)
    }

    @Test
    fun xuatExcelMoDuoc() = runBlocking {
        val ky = taoKy()
        loi.chamAnh(ky, mau("chup.jpg"))
        for (loai in LoaiXuat.entries) {
            val f = File(ungDung.cacheDir, "xuat_$loai.xlsx").apply { delete() }
            loi.xuat(ky, loai, f)
            assertEquals("PK", f.inputStream().use { String(it.readNBytesCu(2)) })
            assertTrue(f.length() > 3000)
        }
    }

    @Test
    fun loiHienTiengViet() = runBlocking {
        try {
            loi.taoKy("Kỳ", TOAN, mau("dap_an_120_cau.xlsx"), null)
            fail("phải từ chối file 120 câu")
        } catch (e: LoiNghiepVu) {
            assertTrue(e.message!!, e.message!!.startsWith("File đáp án thiếu cột: P1.1"))
        }
    }

    private fun java.io.InputStream.readNBytesCu(n: Int) = ByteArray(n).also { read(it) }
}
