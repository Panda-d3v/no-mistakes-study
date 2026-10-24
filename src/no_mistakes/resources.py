"""Best-effort resource telemetry; unavailable counters are explicit, never guessed."""
import threading
import time
from .environment import command

class ResourceMonitor:
    def __init__(self, progress_label=None):
        self.stop=threading.Event();self.samples=[];self.thread=None
        self.progress_label=progress_label
    def __enter__(self):
        self.started=time.monotonic()
        self.thread=threading.Thread(target=self._sample,daemon=True);self.thread.start()
        return self
    def _sample(self):
        try:
            import psutil
        except ImportError:
            self.samples.append({'available':False,'error':'psutil unavailable'});return
        last_progress=self.started
        while not self.stop.is_set():
            try:
                mem=psutil.virtual_memory();swap=psutil.swap_memory();disk=psutil.disk_usage('.')
                self.samples.append(dict(available=True,monotonic=time.monotonic(),
                    ram_available_bytes=mem.available,ram_total_bytes=mem.total,
                    swap_used_bytes=swap.used,disk_free_bytes=disk.free,cpu_percent=psutil.cpu_percent(),
                    gpu=command(['nvidia-smi','--query-gpu=memory.used,memory.free,utilization.gpu','--format=csv,noheader,nounits'],timeout=3)))
                if self.progress_label and time.monotonic()-last_progress>=30:
                    print(f'{self.progress_label}: waiting for API, {time.monotonic()-self.started:.0f}s elapsed; '
                          f'RAM available {mem.available/1024**3:.2f} GiB; swap used {swap.used/1024**3:.2f} GiB',flush=True)
                    last_progress=time.monotonic()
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
        swap_growth=max((s['swap_used_bytes']-good[0]['swap_used_bytes'] for s in good),default=None)
        disk_min=min((s['disk_free_bytes'] for s in good if 'disk_free_bytes' in s),default=None)
        return dict(samples=self.samples,counters_available=bool(good),
            resource_policy='amendment-2-2026-10-24',
            min_ram_available_bytes=min((s['ram_available_bytes'] for s in good),default=None),
            min_disk_free_bytes=disk_min,max_swap_growth_bytes=swap_growth,
            swap_growth_warning=bool(swap_growth is not None and swap_growth>1024**3),
            unacceptable_pressure=pressure or bool(swap_growth is not None and swap_growth>4*1024**3)
                or bool(disk_min is not None and disk_min<8*1024**3))
