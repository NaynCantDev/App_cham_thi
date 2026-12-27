package vn.chamthi.offline

import androidx.test.ext.junit.runners.AndroidJUnit4
import com.chaquo.python.Python
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class PythonChayDuocTest {
    @Test
    fun pythonVaThuVienChayDuoc() {
        val kq = JSONObject(Python.getInstance().getModule("cham_api").callAttr("phien_ban").toString())
            .getJSONObject("du_lieu")
        assertEquals("4.5.1", kq.getString("cv2"))
        assertEquals("2.1.3", kq.getString("pandas"))
        assertTrue(kq.getString("python").startsWith("3.10"))
    }
}
