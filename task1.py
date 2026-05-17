# import pefile

# dll = pefile.PE(r"C:\Windows\System32\libzkfp.dll")

# for exp in dll.DIRECTORY_ENTRY_EXPORT.symbols:
#     print(exp.name)


# ZK9500 Device
#     ↓
# Python SDK (ctypes + libzkfp.dll)
#     ↓
# Django Service Layer
#     ↓
# Database (Users + Fingerprints + Attendance)
#     ↓
# API / Admin Panel


from Atendance.sdk.zkfp import ZKFingerprint


zk = ZKFingerprint()

print("Init:", zk.init())
print("Devices:", zk.get_device_count())