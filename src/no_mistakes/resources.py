"""Best-effort resource telemetry; unavailable counters are explicit, never guessed."""
import threading
import time
from .environment import command

class ResourceMonitor:
    def __init__(self):
        self.stop=threading.Event();self.samples=[];self.thread=None
    def __enter__(self):
        self.thread=threading.Thread(target=self._sample,daemon=True);self.thread.start()
        return self
    def _sample(self):
        try:
            import psutil
        except ImportError:
            self.samples.append({'available':False,'error':'psutil unavailable'});return
        while not self.stop.is_set():
            try:
                mem=psutil.virtual_memory();swap=psutil.swap_memory()
                self.samples.append(dict(available=True,monotonic=time.monotonic(),
                    ram_available_bytes=mem.available,ram_total_bytes=mem.total,
                    swap_used_bytes=swap.used,cpu_percent=psutil.cpu_percent(),
                    gpu=command(['nvidia-smi','--query-gpu=memory.used,memory.free,utilization.gpu','--format=csv,noheader,nounits'],timeout=3)))
            except Exception as e:
                self.samples.append({'available':False,'error':str(e)});return
            self.stop.wait(1)
    def __exit__(self,*args):
        self.stop.set()
        if self.thread:self.thread.join(timeout=4)
    def summary(self):
        good=[s for s in self.samples if s.get('available')]
        low=0; pressure=False
        for s in good:
            low=low+1 if s['ram_available_bytes']<512*1024**2 else 0
            if low>=5:pressure=True
        return dict(samples=self.samples,counters_available=bool(good),
            min_ram_available_bytes=min((s['ram_available_bytes'] for s in good),default=None),
            max_swap_growth_bytes=max((s['swap_used_bytes']-good[0]['swap_used_bytes'] for s in good),default=None),
            unacceptable_pressure=pressure or bool(good and max(s['swap_used_bytes'] for s in good)-good[0]['swap_used_bytes']>1024**3))
