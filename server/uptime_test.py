import unittest

import uptime

NOW = 1798243200  # 2026-12-26 00:00 UTC


class Uptime(unittest.TestCase):
    def test_sample(self):
        status = {'ts': NOW - 20, 'summary': {'hosts_up': 3, 'hosts_total': 4}}
        self.assertEqual(uptime.sample(status, NOW), (3, 4))
        self.assertIsNone(uptime.sample({**status, 'ts': NOW - 999}, NOW))
        self.assertIsNone(uptime.sample({'ts': NOW, 'summary': {}}, NOW))

    def test_days(self):
        days = {}
        for back in range(40, -1, -1):
            uptime.add(days, NOW - back * 86400, 4, 4)
        uptime.add(days, NOW + 60, 2, 4)
        out = uptime.shape(days, NOW)['days']
        self.assertEqual(len(out), 30)
        self.assertEqual(out[-1], {'d': '2026-12-26', 'up': 0.75, 'n': 2})
        self.assertEqual(out[0], {'d': '2026-11-27', 'up': 1.0, 'n': 1})


if __name__ == '__main__':
    unittest.main()
