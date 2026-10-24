"""Synthetic boundary checks for the explicitly amended operational gates."""
import unittest
from no_mistakes.resources import ResourceMonitor

GIB=1024**3

class ResourcePolicyTests(unittest.TestCase):
    def summary(self,ram=2*GIB,growth=0,disk=16*GIB,count=5):
        monitor=ResourceMonitor()
        monitor.samples=[dict(available=True,ram_available_bytes=ram,swap_used_bytes=0,disk_free_bytes=disk)]
        monitor.samples.extend(dict(available=True,ram_available_bytes=ram,swap_used_bytes=growth,disk_free_bytes=disk) for _ in range(count-1))
        return monitor.summary()

    def test_moderate_swap_is_visible_warning(self):
        result=self.summary(growth=int(1.6*GIB))
        self.assertTrue(result['swap_growth_warning'])
        self.assertFalse(result['unacceptable_pressure'])
        self.assertEqual(result['resource_policy'],'amendment-2-2026-10-24')

    def test_extreme_swap_still_halts(self):
        self.assertTrue(self.summary(growth=4*GIB+1)['unacceptable_pressure'])

    def test_persistent_low_ram_still_halts(self):
        self.assertTrue(self.summary(ram=512*1024**2-1)['unacceptable_pressure'])

    def test_brief_low_ram_does_not_halt(self):
        self.assertFalse(self.summary(ram=512*1024**2-1,count=4)['unacceptable_pressure'])

    def test_disk_reserve_halts(self):
        self.assertTrue(self.summary(disk=8*GIB-1)['unacceptable_pressure'])

    def test_original_safe_boundaries(self):
        result=self.summary(ram=512*1024**2,growth=GIB,disk=8*GIB)
        self.assertFalse(result['swap_growth_warning'])
        self.assertFalse(result['unacceptable_pressure'])
