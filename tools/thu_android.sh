#!/bin/bash
# Build, cài và chạy kiểm thử trên máy ảo đang bật. Tham số: tên lớp kiểm thử (bỏ trống = tất cả).
# Gọi am instrument trực tiếp vì nhanh hơn connectedAndroidTest và giữ được nhật ký gọn.
set -o pipefail
cd "$(dirname "$0")/.." && source moi_truong.sh
./gradlew --console=plain -q assembleMayAoDebug assembleMayAoDebugAndroidTest 2>&1 | grep -vE '^$|SDK XML|^Note' | head -40
[ "${PIPESTATUS[0]}" = 0 ] || { echo "BUILD HỎNG"; exit 1; }
A=app/build/outputs/apk
adb install -r -t $A/mayAo/debug/app-mayAo-debug.apk >/dev/null || exit 1
adb install -r -t $A/androidTest/mayAo/debug/app-mayAo-debug-androidTest.apk >/dev/null || exit 1
lop=""; for t in "$@"; do lop="$lop${lop:+,}vn.chamthi.offline.$t"; done
kq=$(adb shell am instrument -w ${lop:+-e class $lop} vn.chamthi.offline.test/androidx.test.runner.AndroidJUnitRunner 2>&1)
echo "$kq" | grep -vE '^\s+at (android|java|androidx|kotlin|org\.junit|com\.android|jdk)' | head -${DONG:-60}
echo "$kq" | grep -q '^OK (' && echo "ĐẠT trên Android $(adb shell getprop ro.build.version.release | tr -d '\r'): $(echo "$kq" | grep '^OK (')"
