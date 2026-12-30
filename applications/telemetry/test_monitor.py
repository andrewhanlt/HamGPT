import unittest,tempfile,time
from pathlib import Path
from unittest.mock import patch
import collector as c,server as s
from fastapi.testclient import TestClient

def demo():
    return dict(timestamp=c.now(),nvidia=[{"fan.speed":0,"temperature.gpu":30.69}],
        system={"cpu_percent":0},hardware_sensors={"Text":"Sensor","Children":[
        {"Text":"Host","Children":[{"Text":"Intel Core i7","Children":[{"Text":"Temperatures",
        "Children":[{"Text":"CPU Package","Value":"46,5 °C","SensorId":"/intelcpu/0/temperature/0"}]}]}]}]},
        errors={},ollama={"online":True,"models":[]})
class Monitor(unittest.TestCase):
    def test_rates(self):
        self.assertIsNone(c.rate("test",100,0))
        self.assertEqual(c.rate("test",110,2),5)
        self.assertIsNone(c.rate("test",0,3))
        self.assertIsNone(c.rate("test",1,90))
    def test_readings(self):
        r=c.summary(demo())
        self.assertEqual(r["gpu_fan"],0)
        self.assertEqual(r["cpu_temperature"],46.5)
        self.assertIsNone(r["gpu_power"])
        self.assertIsNone(c.number("[N/A]"))
    def test_xml(self):
        with patch.object(c,"run",return_value="<nvidia_smi_log><gpu><fan_speed>0 %</fan_speed><serial>secret</serial></gpu></nvidia_smi_log>"):
            self.assertEqual(c.details()[0]["fields"],[["fan_speed","0 %"]])
    def test_api(self):
        with tempfile.TemporaryDirectory() as t,patch.object(s,"DATA",Path(t)),patch.object(s,"DB",Path(t)/"test.db"),patch.object(s,"collect_all",demo),TestClient(s.app) as client:
            for i in range(100):
                if s.latest: break
                time.sleep(.025)
            for p in ["/","/docs","/assets/dashboard.js","/assets/styles.css","/api/live","/api/gpu","/api/system","/api/ollama","/api/history","/api/sensors"]:
                self.assertEqual(client.get(p).status_code,200)
            self.assertEqual(client.get("/api/live",headers={"Origin":"https://example.org"}).status_code,403)
            self.assertEqual(client.get("/api/history?stored=true").json()[0]["gpu_fan"],0)
            with client.websocket_connect("/ws") as w:
                self.assertEqual(w.receive_json()["metrics"]["cpu_temperature"],46.5)
