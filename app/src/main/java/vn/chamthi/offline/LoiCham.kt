package vn.chamthi.offline

import android.graphics.BitmapFactory
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import java.io.File
import java.util.concurrent.Executors
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.asCoroutineDispatcher
import kotlinx.coroutines.withContext
import kotlinx.serialization.DeserializationStrategy
import kotlinx.serialization.builtins.ListSerializer
import kotlinx.serialization.builtins.nullable
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.boolean
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive

private const val SO_DIEM_ANH_TOI_DA = 16_000_000L

private val json = Json { ignoreUnknownKeys = true }

// Python chỉ nên được gọi lần lượt: hai lượt chấm cùng lúc sẽ ghi đè dữ liệu của nhau.
private val luongPython: CoroutineDispatcher =
    Executors.newSingleThreadExecutor { Thread(it, "python") }.asCoroutineDispatcher()

/** Gọi lõi chấm viết bằng Python. [goc] là thư mục lưu mọi kỳ chấm. */
class LoiCham(private val goc: File) {
    private val api: PyObject by lazy { Python.getInstance().getModule("cham_api") }

    suspend fun danhSachKy(): List<KyTomTat> =
        goi("danh_sach_ky", ListSerializer(KyTomTat.serializer()))

    suspend fun taoKy(ten: String, cauHinh: CauHinh, dapAn: File, danhSachHs: File?): KetQuaTao = goi(
        "tao_ky", KetQuaTao.serializer(),
        ten, json.encodeToString(CauHinh.serializer(), cauHinh), dapAn.path, danhSachHs?.path,
    )

    suspend fun xoaKy(kyId: String) = goiKhongKetQua("xoa_ky", kyId)

    suspend fun chamAnh(kyId: String, anh: File): KetQuaCham =
        goi("cham_anh", KetQuaCham.serializer(), kyId, anh.path, mucThuNho(anh))

    suspend fun danhSachCho(kyId: String): List<BaiCho> =
        goi("danh_sach_cho", ListSerializer(BaiCho.serializer()), kyId)

    suspend fun xuLyTrung(kyId: String, choId: String, cach: CachXuLy): Bai? =
        goi("xu_ly_trung", Bai.serializer().nullable, kyId, choId, cach.name)

    suspend fun danhSachBai(kyId: String, tim: String, chiCanKiemTra: Boolean): List<Bai> =
        goi("danh_sach_bai", ListSerializer(Bai.serializer()), kyId, tim, chiCanKiemTra)

    /** Bài kèm từng chỗ trên phiếu, để xem lại và sửa. */
    suspend fun chiTiet(kyId: String, baiId: String): ChiTiet =
        goi("chi_tiet_bai", ChiTiet.serializer(), kyId, baiId)

    /** Ghi đáp án, số báo danh hoặc mã đề do người chấm chọn rồi tính lại điểm. */
    suspend fun datGiaTri(kyId: String, baiId: String, cho: Cho, giaTri: String): ChiTiet =
        goi("dat_gia_tri", ChiTiet.serializer(), kyId, baiId, cho.phan.name, cho.so, giaTri)

    /** Giữ như máy đọc; câu chưa chấm thì thành không tính điểm. */
    suspend fun xacNhan(kyId: String, baiId: String, cho: Cho): ChiTiet =
        goi("xac_nhan", ChiTiet.serializer(), kyId, baiId, cho.phan.name, cho.so)

    suspend fun xoaBai(kyId: String, baiId: String) = goiKhongKetQua("xoa_bai", kyId, baiId)

    suspend fun xuat(kyId: String, loai: LoaiXuat, dich: File) =
        goiKhongKetQua("xuat", kyId, loai.name, dich.path)

    private suspend fun goiKhongKetQua(ham: String, vararg thamSo: Any?) {
        goi(ham, JsonElement.serializer().nullable, *thamSo)
    }

    private suspend fun <T> goi(ham: String, kieu: DeserializationStrategy<T>, vararg thamSo: Any?): T =
        withContext(luongPython) {
            val kq = json.parseToJsonElement(api.callAttr(ham, goc.path, *thamSo).toString()).jsonObject
            if (!kq.getValue("ok").jsonPrimitive.boolean) {
                throw LoiNghiepVu(kq.getValue("loi").jsonPrimitive.content)
            }
            json.decodeFromJsonElement(kieu, kq["du_lieu"] ?: JsonNull)
        }

    /** Mức thu nhỏ khi giải nén (1, 2, 4, 8) để ảnh hàng chục MP không làm hết bộ nhớ. */
    private fun mucThuNho(anh: File): Int {
        val kichThuoc = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        BitmapFactory.decodeFile(anh.path, kichThuoc)
        val soDiem = kichThuoc.outWidth.toLong() * kichThuoc.outHeight
        return listOf(1, 2, 4).firstOrNull { soDiem / (it * it) <= SO_DIEM_ANH_TOI_DA } ?: 8
    }
}
