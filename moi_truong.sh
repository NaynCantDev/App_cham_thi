# Dung: source moi_truong.sh  (chi co tac dung trong cua so lenh hien tai)
_env=/d/Android/env-chamthi
export CONDA_PKGS_DIRS=D:/Android/conda-pkgs
export JAVA_HOME=D:/Android/env-chamthi/Library/lib/jvm
export ANDROID_HOME=D:/Android/Sdk
export ANDROID_USER_HOME=D:/Android/user
export ANDROID_AVD_HOME=D:/Android/avd
export GRADLE_USER_HOME=D:/Android/gradle
export PYTHONUTF8=1
_sdk=/d/Android/Sdk
export PATH="$_env:$_env/Library/mingw-w64/bin:$_env/Library/usr/bin:$_env/Library/bin:$_env/Scripts:/d/Android/env-chamthi/Library/lib/jvm/bin:$_sdk/cmdline-tools/latest/bin:$_sdk/platform-tools:$_sdk/emulator:$_sdk/build-tools/35.0.0:$PATH"
sdkmanager() { sdkmanager.bat "$@"; }
avdmanager() { avdmanager.bat "$@"; }
apksigner() { apksigner.bat "$@"; }
