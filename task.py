import ctypes

zkfp = ctypes.WinDLL(r"C:\Windows\System32\libzkfp.dll")

# =========================
# INIT SDK
# =========================
zkfp.ZKFPM_Init.restype = ctypes.c_int

# =========================
# DEVICE COUNT
# =========================
zkfp.ZKFPM_GetDeviceCount.restype = ctypes.c_int

# =========================
# OPEN DEVICE
# =========================
zkfp.ZKFPM_OpenDevice.argtypes = [ctypes.c_int]
zkfp.ZKFPM_OpenDevice.restype = ctypes.c_void_p


print("Init:", zkfp.ZKFPM_Init())
print("Devices:", zkfp.ZKFPM_GetDeviceCount())