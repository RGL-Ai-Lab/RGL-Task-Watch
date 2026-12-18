#!/usr/bin/env python3
"""Read-only systemd watcher with bounded progress observation and persistent deduplication."""
import argparse, fcntl, json, os, re, subprocess, tempfile, time
from pathlib import Path
PROPS=("LoadState","ActiveState","SubState","Result","ExecMainCode","ExecMainStatus","InvocationID","ExecMainExitTimestampMonotonic","ControlGroup","NRestarts")

def show(unit,user):
    cmd=["systemctl"]+(["--user"] if user else [])+["show",*[a for p in PROPS for a in ("-p",p)],unit]
    try:
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=5,check=True)
        return dict(x.split("=",1) for x in r.stdout.splitlines() if "=" in x)
    except (OSError,subprocess.SubprocessError):return {}

def activity(group):
    if not group or not group.startswith("/") or ".." in group.split("/"):return None
    p=Path("/sys/fs/cgroup")/group.lstrip("/")
    try:
        cpu=int(next(x.split()[1] for x in (p/"cpu.stat").read_text().splitlines() if x.startswith("usage_usec ")))
        io=sum(int(x) for x in re.findall(r"(?:rbytes|wbytes)=(\d+)",(p/"io.stat").read_text()))
        return [cpu,io]
    except (OSError,ValueError,StopIteration):return None

def phase(d):
    if d.get("LoadState")!="loaded":return "UNKNOWN"
    a=d.get("ActiveState");sub=d.get("SubState")
    if a=="failed" or d.get("Result") not in (None,"","success") or d.get("ExecMainStatus") not in (None,"","0"):
        return "FAILED"
    if a in ("activating","deactivating","reloading") or a=="active" and sub!="exited":return "RUNNING"
    if a=="inactive" or a=="active" and sub=="exited":
        try:exit_seen=int(d.get("ExecMainExitTimestampMonotonic","0"))>0
        except ValueError:exit_seen=False
        if exit_seen and d.get("Result")=="success" and d.get("ExecMainCode")=="1" and d.get("ExecMainStatus")=="0":return "SUCCESS"
        return "IDLE"
    return "UNKNOWN"

def observe(old,d,progress,now,stall_seconds):
    current=phase(d)
    if current=="UNKNOWN":return dict(old),["UNKNOWN"] if not old.get("unknown") else []
    token=d.get("InvocationID") or ""
    if not re.fullmatch(r"[a-f0-9]{32}",token) or token=="0"*32:
        token=d.get("ExecMainExitTimestampMonotonic") or "unidentified"
    same=old.get("token")==token
    events=[]
    if current!="IDLE" and (not same or old.get("phase")!=current):
        events.append(current)
    try:restarts=max(0,int(d.get("NRestarts","0")))
    except ValueError:restarts=0
    if isinstance(old.get("restarts"),int) and restarts>old["restarts"]:events.append("RESTART")
    changed=not same or old.get("progress")!=progress or old.get("phase")!="RUNNING"
    last=now if changed else old.get("last_progress",now)
    if not isinstance(last,(int,float)) or last>now:last=now
    warned=bool(same and not changed and old.get("stall_reported"))
    if current=="RUNNING" and stall_seconds and progress is not None and now-last>=stall_seconds and not warned:
        events.append("POSSIBLE_STALL");warned=True
    return {"token":token,"phase":current,"progress":progress if current=="RUNNING" else None,"last_progress":last,"stall_reported":warned,"restarts":restarts,"unknown":False},events

def load(path):
    if not path.exists():return {}
    if path.is_symlink() or path.stat().st_size>1024*1024:raise ValueError("Invalid state file")
    data=json.loads(path.read_text())
    if not isinstance(data,dict):raise ValueError("Invalid state object")
    return data

def save(path,data):
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".task-watch-")
    try:
        with os.fdopen(fd,"w") as f:json.dump(data,f);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--unit",action="append",required=True)
    p.add_argument("--user",action="store_true")
    p.add_argument("--state",type=Path,default=Path.home()/".local/state/rgl-task-watch/state.json")
    p.add_argument("--stall-seconds",type=int,default=0,help="Enable optional progress warnings for batch jobs only")
    a=p.parse_args()
    units=list(dict.fromkeys(a.unit))
    if len(units)>64 or any(not re.fullmatch(r"[A-Za-z0-9_.@:-]+\.service",u) for u in units):p.error("Use up to 64 valid service unit names")
    if a.stall_seconds and not 60<=a.stall_seconds<=86400:p.error("Stall seconds must be 0 or 60–86400")
    a.state.parent.mkdir(parents=True,exist_ok=True)
    if a.state.is_symlink():p.error("State must not be a symlink")
    scope="user:" if a.user else "system:"
    now=time.time();report=[]
    try:
        with (a.state.parent/(a.state.name+".lock")).open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            state=load(a.state)
            # One config per state file; discard units no longer configured.
            next_state={}
            for unit in units:
                key=scope+unit;old=state.get(key,{})
                if not isinstance(old,dict):old={}
                d=show(unit,a.user)
                progress=activity(d.get("ControlGroup")) if a.stall_seconds and phase(d)=="RUNNING" else None
                new,events=observe(old,d,progress,now,a.stall_seconds)
                current=phase(d)
                if current=="UNKNOWN":new["unknown"]=True
                next_state[key]=new
                report.append({"unit":unit,"phase":current,"events":events,"restart_count":new.get("restarts") if current!="UNKNOWN" else None})
            save(a.state,next_state)
    except (OSError,ValueError):
        print(json.dumps({"status":"UNKNOWN","reason":"State unavailable or scan already running."}));return 3
    print(json.dumps({"observed_at":now,"units":report},indent=2))
    if any(x["phase"]=="FAILED" for x in report):return 2
    if any(x["phase"]=="UNKNOWN" for x in report):return 3
    return 0
if __name__=="__main__":raise SystemExit(main())
