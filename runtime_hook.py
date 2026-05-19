import sys
import os
import traceback

os.environ["U2NET_HOME"] = os.path.dirname(sys.executable)

def custom_excepthook(type, value, tb):
    print("\n" + "="*50)
    print("APLIKASI BERHENTI KARENA ERROR:")
    print("="*50)
    traceback.print_exception(type, value, tb)
    print("="*50)
    input("\nTekan ENTER untuk menutup jendela ini...")

sys.excepthook = custom_excepthook