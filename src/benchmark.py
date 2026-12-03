"""Isolated subprocess benchmarks with fresh databases and peak RSS."""
import argparse,json,os,platform,subprocess,sys,tempfile,time,cProfile,pstats,io
from pathlib import Path
from src.batch import records,revision,ROOT
from src.pipeline import process
from src.storage import Storage
from src.policies import load_policies
from src.semantic_engine import default_engine
from src.generate_dataset import generate
from src.stress import generate_stress

def peak_rss():
    if sys.platform=='win32':
        import ctypes
        from ctypes import wintypes
        class PMC(ctypes.Structure):
            _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
        p=PMC(); p.cb=ctypes.sizeof(p); ctypes.windll.kernel32.GetCurrentProcess.restype=wintypes.HANDLE
        ctypes.windll.kernel32.GetCurrentProcess.argtypes=[]
        ctypes.windll.psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD]
        ctypes.windll.psapi.GetProcessMemoryInfo.restype=wintypes.BOOL
        if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(),ctypes.byref(p),p.cb): return None
        return p.PeakWorkingSetSize/1048576
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if sys.platform=='darwin' else 1024)

def run(calls,events,db,workers,profile=False):
    start=time.perf_counter(); cpu=time.process_time(); engine=default_engine(); init=time.perf_counter()-start
    profiler=cProfile.Profile() if profile else None
    with Storage(db) as store:
        if profiler: profiler.enable()
        report=process(records(calls,events),store,load_policies(ROOT/'config/policies.json'),engine,revision(False),workers,workers*4)
        if profiler: profiler.disable()
        report['database_verdicts']=store.counts(); report['integrity']=store.db.execute('PRAGMA integrity_check').fetchone()[0]
    report.update(workers=workers,model_init_seconds=init,wall_seconds=time.perf_counter()-start,cpu_seconds=time.process_time()-cpu,peak_rss_mib=peak_rss(),database_bytes=Path(db).stat().st_size)
    if profiler:
        buf=io.StringIO(); pstats.Stats(profiler,stream=buf).sort_stats('cumulative').print_stats(15); report['coordinator_profile']=buf.getvalue()
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',default='benchmark.json'); p.add_argument('--count',type=int,default=100000); p.add_argument('--sweep-count',type=int,default=1000); p.add_argument('--workers',type=int,nargs='+',default=[1,2,4,8]); p.add_argument('--child',nargs=4); p.add_argument('--profile',action='store_true'); a=p.parse_args()
    if a.child:
        c,e,d,w=a.child; print(json.dumps(run(c,e,d,int(w),a.profile))); return
    report={'environment':{'python':sys.version,'platform':platform.platform(),'logical_cpus':os.cpu_count()},'runs':[]}
    def save(): Path(a.output).write_text(json.dumps(report,indent=2),encoding='utf8')
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); c=root/'calls'; e=root/'events'
        def child(name,w,db,profile=False):
            cmd=[sys.executable,'-m','src.benchmark','--child',str(c),str(e),str(db),str(w)]+(['--profile'] if profile else [])
            r=json.loads(subprocess.check_output(cmd,text=True)); r['name']=name; report['runs'].append(r); save(); print(name,r['counts'],round(r['stored_per_second'],2),flush=True); return r
        generate(c,a.sweep_count,events_path=e)
        sweep=[child(f'sweep-{w}',w,root/f'sweep-{w}.db') for w in a.workers]
        best=max(sweep,key=lambda r:r['stored_per_second'])['workers']; report['selected_workers']=best
        generate(c,a.count,events_path=e); db=root/'full.db'; child('full',best,db); child('replay',best,db)
        generate_stress(c,e,100,pairs=10,invalid_every=10); child('long-mixed',best,root/'stress.db',True)
        save()
if __name__=='__main__': main()
