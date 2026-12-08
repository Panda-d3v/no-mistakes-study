"""Best-effort resource telemetry; unavailable counters are explicit, never guessed."""
import threading
import time
import json
import os
from pathlib import Path
from .environment import command
from .storage import sync_directory

class ResourceMonitor:
    def __init__(self, progress_label=None, telemetry_path=None):
        self.stop=threading.Event();self.samples=[];self.thread=None
        self.progress_label=progress_label
        self.telemetry_path=Path(telemetry_path) if telemetry_path else None
        self.telemetry_file=None
    def __enter__(self):
        self.started=time.monotonic()
        if self.telemetry_path:
            self.telemetry_path.parent.mkdir(parents=True,exist_ok=True)
            self.telemetry_file=self.telemetry_path.open('x',encoding='utf-8')
            sync_directory(self.telemetry_path.parent)
        # Persist a sample before starting the HTTP request, even for very fast replies.
        self._sample_once()
        self.thread=threading.Thread(target=self._sample,daemon=True);self.thread.start()
        return self
    def _append(self,sample):
        self.samples.append(sample)
        if self.telemetry_file:
            self.telemetry_file.write(json.dumps(sample)+'\n')
            self.telemetry_file.flush();os.fsync(self.telemetry_file.fileno())
    def _sample_once(self):
        try:
            import psutil
            mem=psutil.virtual_memory();swap=psutil.swap_memory();disk=psutil.disk_usage('.')
            self._append(dict(available=True,monotonic=time.monotonic(),wall_time=time.time(),
                ram_available_bytes=mem.available,ram_total_bytes=mem.total,
                swap_used_bytes=swap.used,disk_free_bytes=disk.free,cpu_percent=psutil.cpu_percent(),
                gpu=command(['nvidia-smi','--query-gpu=memory.used,memory.free,utilization.gpu','--format=csv,noheader,nounits'],timeout=3)))
        except Exception as e:
            self._append({'available':False,'error':str(e)})
    def _sample(self):
        last_progress=self.started
        while not self.stop.wait(1):
            self._sample_once()
            sample=self.samples[-1]
            if self.progress_label and sample.get('available') and time.monotonic()-last_progress>=30:
                print(f'{self.progress_label}: waiting for API, {time.monotonic()-self.started:.0f}s elapsed; '
                      f'RAM available {sample["ram_available_bytes"]/1024**3:.2f} GiB; '
                      f'swap used {sample["swap_used_bytes"]/1024**3:.2f} GiB',flush=True)
                last_progress=time.monotonic()
    def __exit__(self,*args):
        self.stop.set()
        if self.thread:self.thread.join(timeout=4)
        if self.telemetry_file:self.telemetry_file.close()
    @classmethod
    def recover(cls,path):
        """Use original on-disk samples only; ignore a torn final line after power loss."""
        monitor=cls()
        lines=Path(path).read_bytes().splitlines(keepends=True)
        for i,line in enumerate(lines):
            try:sample=json.loads(line)
            except (ValueError,UnicodeError):
                if i==len(lines)-1 and not line.endswith(b'\n'):break
                raise RuntimeError('Corrupt durable resource telemetry') from None
            monitor.samples.append(sample)
        return monitor.summary()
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
