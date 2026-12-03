#!/usr/bin/python3
# Independent local recovery, restricted to one fixed service and free writer lock.
import fcntl,json,os,time,subprocess
from datetime import datetime,timezone
from pathlib import Path
state=Path('/var/lib/smartxflow-prematch-health/state.json')
cooldown=Path('/run/smartxflow-prematch-recovery.last')
try:
 fd=os.open(state,os.O_RDONLY|os.O_NOFOLLOW)
 with os.fdopen(fd) as f: data=json.load(f)['latest']
 checked=datetime.fromisoformat(data['checked_at'])
 age=(datetime.now(timezone.utc)-checked).total_seconds()
 if not 0<=age<=90 or data.get('level')!='CRITICAL': raise SystemExit(0)
 if min(int(data.get('snapshot_age_seconds',0)),int(data.get('completion_age_seconds',0)))<720: raise SystemExit(0)
 if cooldown.exists() and time.time()-float(cooldown.read_text())<1800: raise SystemExit(0)
 if subprocess.run(['systemctl','is-active','--quiet','smartxflow-scraper.service']).returncode!=0: raise SystemExit(0)
 with open('/tmp/smartxflow_prematch_writer.lock','r') as lock:
  try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:
   print('RECOVERY_DEFERRED writer lock held; no in-flight write killed',flush=True);raise SystemExit(0)
  cooldown.write_text(str(time.time()))
  r=subprocess.run(['systemctl','restart','smartxflow-scraper.service'],timeout=25)
  print('SAFE_RECOVERY_RESTART result='+str(r.returncode),flush=True)
except (OSError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired) as exc:
 print('RECOVERY_NOT_EXECUTED '+type(exc).__name__,flush=True)
