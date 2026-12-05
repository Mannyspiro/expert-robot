"""Local HTTP acceptance for the opt-in business demo."""
from __future__ import annotations

from pathlib import Path
import http.client
import json
import sys
import tempfile
import threading
import time
import unittest

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO))
from server import create_server

SCOPE = "business-demo"
OTHER = "nonprofit-demo"
ID = "a" * 32
NOW = 1796468400

class BusinessHTTP(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.server = None
        self.addCleanup(self.stop)
        self.boot()

    def boot(self, enabled=True, root=None):
        self.server = create_server(data_dir=root or self.folder.name, start_bundled=False, business_demo=enabled,
                                    model_factory=lambda _: self.fail("Model must not run"))
        if enabled:
            self.server.app.business.clock = lambda: NOW
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval":.01})
        self.thread.start()
        self.status, self.token_data = self.request("/api/status")

    def stop(self):
        if self.server:
            self.server.shutdown()
            self.thread.join(2)
            self.server.server_close()
            self.server = None

    def request(self, path, data=None, *, authorized=True, overlay=None):
        conn = http.client.HTTPConnection("127.0.0.1",self.server.server_port, timeout=4)
        hdr = {}
        if data is not None:
            hdr = {"Content-Type":"application/json"}
            if authorized:
                hdr["X-Merlin-Token"] = self.token_data["session_token"]
        hdr.update(overlay or {})
        try:
            conn.request("GET" if data is None else "POST",path,None if data is None else json.dumps(data),hdr)
            r=conn.getresponse()
            return r.status, json.loads(r.read()) if r.headers["Content-Type"].startswith("application/json") else r.read().decode()
        finally:
            conn.close()

    def snap(self, scope=SCOPE):
        status,d=self.request("/api/business?workspace="+scope)
        self.assertEqual(200,status,d)
        self.assertEqual("sample_only",d["data_mode"])
        return d

    def task(self, **fields):
        value=dict(action="create",workspace=SCOPE,id=ID,title="Fictional task",
                   due_at="2026-12-04T00:00:00Z",remind_at="2026-12-03T00:00:00Z")
        return self.request("/api/business/tasks", value | fields)

    def action(self, action, scope=SCOPE):
        return self.request("/api/business/tasks",dict(action=action,workspace=scope,id=ID))

    def test_disabled_by_default_at_server_and_command(self):
        self.stop()
        self.boot(False, Path(self.folder.name) / "fresh-default")
        self.assertFalse(self.token_data["business_demo"])
        for path in ("/studio/business","/api/business?workspace="+SCOPE):
            self.assertEqual(404,self.request(path)[0])
        self.assertEqual(404,self.task()[0])
        self.assertFalse((Path(self.folder.name)/"fresh-default"/"business_demo").exists())

    def test_live_routes_and_scope(self):
        self.assertIn("Sample only",self.request("/studio/business")[1])
        self.assertEqual(200,self.task()[0])
        self.assertEqual(1,self.snap()["metrics"]["overdue"])
        self.assertEqual(1,self.snap()["metrics"]["reminders_due"])
        self.assertEqual(0,self.snap(OTHER)["metrics"]["open"])
        self.assertEqual(404,self.action("complete",OTHER)[0])
        self.assertEqual(1,self.snap()["metrics"]["open"])
        self.assertEqual(200,self.action("acknowledge")[0])
        self.assertEqual(0,self.snap()["metrics"]["reminders_due"])
        self.assertEqual(200,self.action("complete")[0])
        updated = self.snap()
        self.assertEqual(1,updated["metrics"]["completed"])
        self.assertEqual(7,len(updated["activity_7_days"]))
        self.assertEqual((1,1),tuple(updated["activity_7_days"][-1][key] for key in ("added","completed")))
        self.assertEqual(0,sum(day["added"] for day in self.snap(OTHER)["activity_7_days"]))

    def test_restart_preserves_reminder_until_acknowledgement(self):
        self.assertEqual(200,self.task()[0])
        self.stop(); self.boot()
        self.assertEqual(1,self.snap()["metrics"]["reminders_due"])
        self.assertEqual(200,self.action("acknowledge")[0])
        self.stop(); self.boot()
        self.assertEqual(0,self.snap()["metrics"]["reminders_due"])
        self.assertTrue(self.snap()["tasks"][0]["reminder_acknowledged"])

    def test_due_boundaries_and_replay(self):
        self.assertEqual(200,self.task(due_at="2026-12-07T00:00:00Z",remind_at=None)[0])
        self.assertEqual(200,self.task(due_at="2026-12-07T00:00:00Z",remind_at=None)[0])
        self.assertEqual(400,self.task(title="different")[0])
        self.assertEqual(1,self.snap()["metrics"]["due_next_7_days"])
        self.assertEqual(0,self.snap()["metrics"]["overdue"])
        self.assertEqual(400,self.action("acknowledge")[0])

    def test_invalid_inputs_and_boundary(self):
        for update in (dict(workspace="live"),dict(title=""),dict(remind_at="2026-12-06T00:00:00Z"),
                       dict(id="invalid"),dict(extra="unknown"),dict(due_at="2026-02-30T12:00:00Z")):
            self.assertEqual(400,self.task(**update)[0])
        p="/api/business/tasks"
        req=dict(action="complete",workspace=SCOPE,id=ID)
        self.assertEqual(403,self.request(p,req,authorized=False)[0])
        self.assertEqual(403,self.request(p,req,overlay={"Origin":"https://example.invalid"})[0])
        self.assertEqual(403,self.request("/api/business?workspace="+SCOPE,overlay={"Host":"example.invalid"})[0])
        self.assertEqual(400,self.request("/api/business?workspace="+SCOPE+"&workspace="+OTHER)[0])
        self.assertEqual(0,self.snap()["metrics"]["open"])

    def test_merlin_chat_reads_aggregate_without_model(self):
        self.assertEqual(200,self.task(title="sample-private-title")[0])
        status,res=self.request("/api/conversations",{"title":"MIS test"})
        self.assertEqual(201,status)
        status,run=self.request("/api/chat",{"conversation_id":res["conversation"]["id"],"message":"/business business-demo"})
        self.assertEqual(202,status)
        for _ in range(50):
            status,data=self.request("/api/runs/"+run["run_id"])
            self.assertEqual(200,status)
            if data["run"]["status"] != "running": break
            time.sleep(.025)
        last=data["conversation"]["messages"][-1]
        self.assertEqual("assistant",last["role"],data["run"])
        self.assertIn("1 overdue",last["content"])
        self.assertNotIn("sample-private-title",last["content"])

if __name__ == "__main__":
    unittest.main()
