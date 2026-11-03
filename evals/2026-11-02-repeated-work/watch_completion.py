"""Wait for the existing supervised process via macOS process events, not a timer."""
import json, pathlib, select, subprocess, sys
root=pathlib.Path('/Users/neonotics/Projects/step-back-understand/evals/2026-11-02-repeated-work')
state=pathlib.Path('/Volumes/Neon/openclaw-workspace/.runtime/supervised-jobs/sbu-repeat-clean-20261102.json')
pid=json.loads(state.read_text())['pid']
queue=select.kqueue()
try:
 event=select.kevent(pid, filter=select.KQ_FILTER_PROC, flags=select.KQ_EV_ADD|select.KQ_EV_ONESHOT, fflags=select.KQ_NOTE_EXIT)
 queue.control([event],0,0)
 print('Monitoring supervised frozen evaluation PID '+str(pid),flush=True)
 queue.control(None,1,None)
except ProcessLookupError:
 pass
print('Supervised evaluation process ended; collecting independent audit.',flush=True)
p=subprocess.run([sys.executable,'-B',str(root/'audit_results.py')],cwd=root)
print('Independent audit exit: '+str(p.returncode),flush=True)
