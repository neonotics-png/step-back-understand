from pathlib import Path
import importlib.util,sys
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("frozen_runner",ROOT.parent.parent/"runner.py")
runner=importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
runner.ROOT=ROOT
runner.WORKROOT=Path("/private/tmp/neon-sbu-eval-20261102-authenticated-2143")
if __name__=="__main__": runner.main(sys.argv[1])
