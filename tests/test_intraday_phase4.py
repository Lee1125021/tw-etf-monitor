import json
import tempfile
import unittest
from datetime import datetime, date
from pathlib import Path
from unittest.mock import patch
from src import monitor as m

class Phase4Tests(unittest.TestCase):
    def test_missing_trade_not_replaced_by_bid(self):
        payload = {"rtcode":"0000","msgArray":[{"c":"0050","z":"-","a":"90_","y":"91","d":"20261130","t":"10:50:00"}]}
        with self.assertRaises(m.ValidationError):
            m.parse_twse_intraday_payload(payload,"0050")

    def test_previous_session(self):
        now = datetime(2026,11,30,10,50,tzinfo=m.TZ)
        with patch.object(m,"trading_sessions",return_value={date(2026,11,27)}), patch.object(m,"run_close",return_value={"etfs":{}}) as close:
            m.run_intraday(now)
            self.assertEqual(close.call_args.args[0].date(),date(2026,11,27))

    def test_health_isolation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(m,"PUBLIC",Path(tmp)):
            for mode in ("close","intraday"):
                m.write_outputs(mode,{"generated_at":"2026-11-30T10:50:00+08:00","mode":mode,"etfs":{}})
            health=json.loads((Path(tmp)/"health.json").read_text())
            self.assertEqual(set(health["modes"]),{"close","intraday"})
            self.assertFalse(health["modes"]["intraday"]["healthy"])

    def test_yahoo_mismatch(self):
        t=datetime(2026,11,30,10,50,tzinfo=m.TZ)
        with patch.object(m,"fetch_yahoo_snapshot",return_value={"date":t.date(),"timestamp":int(t.timestamp()),"price":91}):
            self.assertFalse(m.compare_yahoo_intraday("0050",{"date":t.date(),"timestamp":t,"price":90})[1])
