import os, sys, tempfile, unittest, time, json, shutil
from pathlib import Path
from unittest.mock import patch, MagicMock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"backend"))
TMP=tempfile.TemporaryDirectory()
root=Path(TMP.name); media=root/"media"; media.mkdir(); work=root/"work"
os.environ.update(EDITOR_AI_TOKEN="test-token-abcdefghijklmnopqrstuvwxyz",EDITOR_AI_MEDIA_ROOTS=str(media),EDITOR_AI_WORKSPACE=str(work),CLOUD_ENABLED="false")
from fastapi.testclient import TestClient
import engine
import app

AUTH={"Authorization":"Bearer "+os.environ["EDITOR_AI_TOKEN"]}

class EditorTests(unittest.TestCase):
    def test_prompt(self):
        r=engine.Request(prompt="Make a 3-second vertical edit. Remove silence. Warm look.",clips=[{"id":"a","path":"/x.mp4"}])
        o=engine.interpret(r)
        self.assertEqual(o["target_seconds"],3)
        self.assertEqual(o["ratio"],"9:16")
        self.assertTrue(o["remove_silence"]); self.assertEqual(o["look"],"warm")
    def test_ranges(self):
        self.assertEqual(engine.keep_ranges(5,[(0,5)]),[(0,5)])
        r=engine.keep_ranges(5,[(1,3)])
        self.assertAlmostEqual(r[0][1],1.18);self.assertAlmostEqual(r[1][0],2.82)
    def test_frame_budget(self):
        opts={"fps":25,"target_seconds":2}
        r=engine.plan_segments({"a":{"ranges":[(0,1.2)]},"b":{"ranges":[(0,3)]}},["a","b"],opts)
        self.assertEqual(sum(x["frames"] for x in r),50)
        self.assertEqual(r[1]["timeline_frame"],30)
    def test_model_validation(self):
        for invalid in [["z"],["a","a"],[],[{}]]:
            with self.assertRaises(ValueError):engine.validate_order(invalid,["a","b"])
        self.assertEqual(engine.validate_order(["b"],["a","b"]),["b"])
    def test_auth_and_path(self):
        c=TestClient(app.app)
        self.assertEqual(c.get("/api/health").status_code,401)
        self.assertEqual(c.get("/api/health",headers=AUTH).status_code,200)
        with self.assertRaises(ValueError):engine.media_path("https://example.com/clip.mp4",[media])
        outside=root/"outside.mp4";outside.touch()
        with self.assertRaises(ValueError):engine.media_path(str(outside),[media])
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_integration(self):
        for i,color in enumerate(["blue","red"]):
            engine.run("ffmpeg",["-v","error","-f","lavfi","-i",f"color={color}:s=320x180:r=25:d=1.6","-c:v","libx264","-pix_fmt","yuv420p","-y",media/f"{i}.mp4"])
        client=TestClient(app.app)
        req={"prompt":"Create a 2-second square montage, reverse order","clips":[{"id":str(i),"path":str(media/f"{i}.mp4")} for i in range(2)]}
        res=client.post("/api/jobs",json=req,headers=AUTH);self.assertEqual(res.status_code,202,res.text)
        jid=res.json()["id"]; base="/api/jobs/"+jid
        for i in range(300):
            d=client.get(base,headers=AUTH).json()
            if d["state"] in ("READY","FAILED"):break
            time.sleep(.1)
        self.assertEqual(d["state"],"READY",d)
        plan=d["plan"];self.assertEqual(plan["segments"][0]["clip_id"],"1")
        self.assertEqual(plan["total_seconds"],2)
        self.assertEqual((plan["width"],plan["height"]),(1080,1080))
        def post(endpoint,body):return client.post(base+endpoint,json=body,headers=AUTH)
        preset=root/"test.epr";preset.write_text("Mock preset; not for Premiere")
        snapshot=json.dumps({"sequence_id":"mock-sequence","width":1080,"height":1080,"duration":2,"tracks":[{"kind":"video","items":[{"path":s["path"],"start":s["timeline_seconds"],"disabled":False} for s in plan["segments"]]}]})
        body={"snapshot":snapshot,"preset":str(preset)}
        self.assertEqual(post("/authorize-export",body).status_code,409)
        self.assertEqual(post("/review",body).status_code,200)
        self.assertEqual(post("/approve",{**body,"confirmed":False}).status_code,409)
        self.assertEqual(post("/approve",{**body,"confirmed":True}).status_code,200)
        self.assertEqual(post("/authorize-export",{**body,"snapshot":snapshot+" "}).status_code,409)
        auth=post("/authorize-export",body);self.assertEqual(auth.status_code,200,auth.text)
        self.assertEqual(post("/authorize-export",body).status_code,409)
        output=Path(auth.json()["output"])
        # Stand in for Adobe's final encode using FFmpeg only for backend integration test.
        listing=work/jid/"concat.txt"
        listing.write_text("".join("file '"+s["path"].replace("\\","/")+"'\n" for s in plan["segments"]))
        engine.run("ffmpeg",["-v","error","-f","concat","-safe","0","-i",listing,"-c","copy",output])
        verified=post("/verify-export",{});self.assertEqual(verified.json()["state"],"COMPLETED",verified.text)
        self.assertTrue((work/jid/"edit-plan.json").is_file())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_cloud_metadata_planning(self):
        """Test that cloud metadata planning uses FreeLLM API gateway correctly."""
        for i,color in enumerate(["blue","red"]):
            engine.run("ffmpeg",["-v","error","-f","lavfi","-i",f"color={color}:s=320x180:r=25:d=1.6","-c:v","libx264","-pix_fmt","yuv420p","-y",media/f"{i}.mp4"])
        # Enable cloud mode and mock the FreeLLM API response
        original_cloud = os.environ.get("CLOUD_ENABLED", "false")
        os.environ["CLOUD_API_KEY"] = "test-freellm-api-key"
        os.environ["CLOUD_MODEL"] = "test-model"
        os.environ["CLOUD_BASE_URL"] = "http://127.0.0.1:31415/v1"
        os.environ["CLOUD_ENABLED"] = "true"
        try:
            # Mock the httpx response for FreeLLM API call
            mock_response = MagicMock()
            mock_response.is_success = True
            mock_response.json.return_value = {"choices": [{"message": {"content": '{"ordered_ids":["b","a"]}'}}]}
            with patch("engine.httpx.Client") as mock_client:
                post = mock_client.return_value.__enter__.return_value.post
                post.return_value = mock_response
                metadata=[
                    {"id":"a","name":"0.mp4","duration":1.6,"width":320,"height":180,"path":str(media/"0.mp4")},
                    {"id":"b","name":"1.mp4","duration":1.6,"width":320,"height":180,"path":str(media/"1.mp4")}
                ]
                request = engine.Request(
                    prompt="Make a 2-second square montage",
                    clips=[{"id":"a","path":str(media/"0.mp4")},{"id":"b","path":str(media/"1.mp4")}],
                    cloud=True
                )
                order, method = engine.order_clips(request, metadata)
                self.assertEqual(method, "cloud metadata-only planning")
                self.assertEqual(order, ["b","a"])
                body = post.call_args.kwargs["json"]
                clips_sent = body["messages"][1]["content"]
                clips_sent = json.loads(clips_sent)["clips"]
                allowed = {"id", "name", "duration", "width", "height"}
                for sent in clips_sent:
                    self.assertEqual(set(sent), allowed,
                        "unexpected keys in cloud payload: " + repr(set(sent) - allowed))
                    self.assertNotIn("path", sent)
                self.assertEqual([c["id"] for c in clips_sent], ["a", "b"])
                self.assertEqual(body["model"], "test-model")
                self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer test-freellm-api-key")
                self.assertEqual(post.call_args.args[0], "http://127.0.0.1:31415/v1/chat/completions")
        finally:
            os.environ["CLOUD_ENABLED"] = original_cloud

if __name__=="__main__": unittest.main(verbosity=2)
