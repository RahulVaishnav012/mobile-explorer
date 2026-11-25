import os, sys, traceback, importlib.util, shutil
out="/tmp/one-out"; shutil.rmtree(out, ignore_errors=True)
os.environ["ME_TEST_OUT"]=out
spec=importlib.util.spec_from_file_location("tc","/home/kali/Desktop/Mobile Exploration/tests/phase9/test_capture_offline.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for name in sys.argv[1:]:
    try: getattr(m,name)(); print("PASS",name)
    except Exception: print("FAIL",name); traceback.print_exc()
