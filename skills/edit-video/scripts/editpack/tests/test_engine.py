from pathlib import Path
import json
import os
import sys
import tempfile
import unittest
import shutil
import zipfile
import subprocess
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from plan import Plan
from storage import Progress, verify, Cancelled
from audit import compare, duplicates
from pack import build
from restore import restore, clean
from timeline import intervals


class Working(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.t=Path(temp.name)
        self.root=self.t/"Client name #1"
        self.root.mkdir()
        self.output=self.t/"result.zip"

    def put(self,key,blob=b"fixture"):
        f=self.root/key
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(blob)
        return f

    def plan(self,**kwargs):
        return Plan(dict(root=str(self.root),**kwargs))

    def edl(self,media,rows=None):
        return self.put("02 Project files/edit/edl.json",json.dumps(dict(version=1,sources={"A":str(media)},
            ranges=rows or [dict(source="A",start=.33,end=2.8)],grade="",overlays=[])).encode())

    def unzip(self):
        with zipfile.ZipFile(self.output) as z:
            z.extractall(self.t/"expanded")
        root=self.t/"expanded/Edit"
        restore(root,report=lambda *x:None)
        return root


class TestPack(Working):
    def test_deduplicate_restore(self):
        data=b"X"*8192
        for path in ("01 Assets/a.mov","03 Export/b.mov","source/a.mov"):
            self.put(path,data)
        self.put("drawing.png",b"D"*8192)
        self.put("01 Assets/c.mov",b"Y"*8192)
        result=build(self.plan(),self.output)
        self.assertEqual(result["duplicates"],2*len(data))
        self.assertEqual(result["aliases"],2)
        self.assertTrue(verify(self.output)["manifest"])
        dest=self.unzip()
        self.assertEqual((dest/"03 Export/b.mov").read_bytes(),data)
        (dest/"03 Export/b.mov").write_bytes(b"changed")
        self.assertEqual((dest/"01 Assets/a.mov").read_bytes(),data)
        with self.assertRaises(ValueError):
            restore(dest,report=lambda *x:None)
        self.assertEqual((dest/"03 Export/b.mov").read_bytes(),b"changed")

    def test_exclusions_and_extras(self):
        for n in (".env","a/private.pem","foo/__pycache__/file","credentials.json","a/media.local.json","nested.zip","revisions/older.mp4","verify/still.png"):
            self.put(n)
        self.put("01 Assets/needs.wav")
        self.put("live.json")
        skill=self.t/"demo"
        skill.mkdir()
        (skill/"SKILL.md").write_text("x")
        p=self.plan(extra=[skill])
        self.assertEqual({i.name for i in p.files},{"01 Assets/needs.wav","live.json","Skills/demo/SKILL.md"})

    def test_unsafe_paths(self):
        for bad in ("../file","a/./file","a//file","C:/foo","a:b","/x","foo\\bar","con.txt","lpt1","file."):
            with self.subTest(bad):
                with self.assertRaises(ValueError):
                    clean(bad)
        with zipfile.ZipFile(self.output,"w") as z:
            z.writestr("foo/../outside",b"x")
        with self.assertRaises(ValueError):
            verify(self.output)

    def test_tampered_archive(self):
        self.put("a.mp4",b"Test DATA"*3000)
        build(self.plan(),self.output)
        contents=self.output.read_bytes()
        self.assertIn(b"Test DATA",contents)
        self.output.write_bytes(contents.replace(b"Test DATA",b"Test EVIL",1))
        with self.assertRaises((zipfile.BadZipFile,ValueError)):
            verify(self.output)

    def test_no_input_changes(self):
        src=self.put("file.txt")
        p=self.plan()
        self.output.write_text("keep")
        with self.assertRaises(FileExistsError):
            build(p,self.output)
        self.assertEqual(self.output.read_text(),"keep")
        with self.assertRaises(ValueError):
            build(p,self.root/"bad.zip")
        src.write_text("new footage")
        with self.assertRaises(ValueError):
            build(p,self.t/"other.zip")
        self.assertFalse((self.t/"other.zip").exists())
        self.assertFalse(list(self.t.glob("*.partial")))
        self.assertEqual(src.read_text(),"new footage")

    def test_cancel_and_verifier_failures_cleanup(self):
        self.put("big.mp4",b"Y"*5_000_000)
        pr=Progress()
        def stop(d):
            if d["stage"]=="Writing one ZIP":
                pr.event.set()
        pr.emit=stop
        with self.assertRaises(Cancelled):
            build(self.plan(),self.output,progress=pr)
        with patch("pack.verify",side_effect=ValueError("bad zip")):
            with self.assertRaises(ValueError):
                build(self.plan(),self.output)
        self.assertFalse(self.output.exists())
        self.assertFalse(list(self.t.glob("*.partial")))

    def test_base_reuse_and_augmentation(self):
        data=b"x"*9000
        self.put("a.mov",data)
        self.put("b.mov",data)
        build(self.plan(),self.output)
        before=self.output.read_bytes()
        out=self.t/"more.zip"
        result=build(Plan(dict(base=self.output)),out)
        self.assertTrue(result["reused"])
        self.assertFalse(out.exists())
        extra=self.t/"extra.txt"
        extra.write_bytes(b"notes")
        build(Plan(dict(base=self.output,extra=[extra])),out)
        self.assertEqual(self.output.read_bytes(),before)
        old=self.output
        self.output=out
        dest=self.unzip()
        self.assertEqual((dest/"Extras/extra.txt").read_bytes(),b"notes")
        self.assertEqual((dest/"b.mov").read_bytes(),data)
        self.assertTrue(verify(old)["verified"])

    def test_missing_input_and_exclusion_rule(self):
        self.edl(self.t/"media.mp4")
        with self.assertRaises(ValueError):
            build(self.plan(),self.output)
        ext=self.t/"media.mp4"
        ext.write_bytes(b"media")
        self.assertFalse(self.plan().summary()["ready"])
        self.assertTrue(self.plan(extra=[ext]).summary()["ready"])
        self.put(".editpack.json",b'{"required":["**/logo.ai"]}')
        self.assertFalse(self.plan(extra=[ext]).summary()["ready"])

    def test_relink_and_no_in_place_edit(self):
        source=self.put("01 Assets/camera.mp4",b"x"*7000)
        original=self.edl(source)
        before=original.read_bytes()
        build(self.plan(),self.output)
        dest=self.unzip()
        f=dest/original.relative_to(self.root)
        src=json.loads(f.read_text())["sources"]["A"]
        self.assertFalse(Path(src).is_absolute())
        self.assertEqual((f.parent/src).read_bytes(),source.read_bytes())
        self.assertEqual(original.read_bytes(),before)

    def test_different_same_size(self):
        keep=self.t/"Keep"
        keep.mkdir()
        self.put("one",b"aaa")
        self.put("two",b"bbb")
        (keep/"one").write_bytes(b"ccc")
        (keep/"renamed").write_bytes(b"bbb")
        result=compare(self.root,[keep])
        self.assertEqual(result["different"],1)
        self.assertEqual(result["matched"],1)
        self.assertEqual(result["otherPaths"],1)
        self.assertEqual(result["differences"][0]["name"],"one")

    def test_hardlinks(self):
        source=self.put("x",b"example")
        os.link(source,self.root/"y")
        self.put("z",b"example")
        result=duplicates(self.root)
        self.assertEqual(result["duplicateBytes"],7)
        self.assertEqual(result["shared"],7)
        self.assertEqual(result["size"],14)

    def test_unavailable_codec_fallback(self):
        self.edl(self.put("camera.mp4",b"example"))
        r=build(self.plan(),self.output,handles=16)
        self.assertFalse(r["trim"][0]["parts"])
        self.assertEqual((self.unzip()/"camera.mp4").read_bytes(),b"example")

    def test_merge_ranges(self):
        spans=intervals([dict(start=s,end=s+.8) for s in (12,3,4,3)],list(range(16)),16,30,10)
        self.assertEqual(len(spans),2)
        self.assertEqual(sorted(spans[0]["ids"]),[1,2,3])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_verified_av_trim(self):
        source=self.root/"Cam.mp4"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","testsrc2=size=160x90:rate=30000/1001:duration=24",
            "-f","lavfi","-i","sine=frequency=577:sample_rate=48000:duration=24","-c:v","libx264","-crf","24","-g","30",
            "-sc_threshold","0","-preset","fast","-c:a","aac","-b:a","96k",str(source)],check=True)
        edl=self.edl(source,[dict(source="A",start=6.5065,end=7.5075),dict(source="A",start=16.016,end=17.017)])
        result=build(self.plan(),self.output,handles=15)
        parts=result["trim"][0]["parts"]
        self.assertEqual(len(parts),2)
        self.assertLess(sum(p["bytes"] for p in parts),source.stat().st_size)
        dest=self.unzip()
        path=dest/edl.relative_to(self.root)
        doc=json.loads(path.read_text())
        for i,row in enumerate(doc["ranges"]):
            self.assertTrue((path.parent/doc["sources"][row["source"]]).is_file())
            self.assertAlmostEqual(row["start"]+parts[i]["offset"],[6.5065,16.016][i])
            self.assertGreater(row["start"],.5)
        self.assertFalse((dest/"Cam.mp4").exists())


from finish import finish


class TestFinish(Working):
    def setUp(self):
        super().setUp()
        self.put("Originals/unselected.mxf",b"Complete test recording")
        self.client=dict(client="Test Client",project="Full handover",messages=[dict(file="Messages/Original.txt")],
                         instructions=["Retain all raw media"],skills=["edit-video"],
                         originals=["Originals/unselected.mxf"])
        self.brief=self.put("Client/brief.json",json.dumps(self.client).encode())
        self.put("Client/Messages/Original.txt",b"Please retain all the shots.")

    def run_finish(self,**kwargs):
        return finish(dict(root=self.root,**kwargs))

    def test_repeat_change_and_refresh(self):
        final=self.put("03 Export/approved.mp4",b"A"*30000)
        self.put("02 Project files/edit/project.md")
        self.put("02 Project files/edit/verify/x.png")
        self.put("03 Export/cues.srt")
        self.assertTrue(self.run_finish(dry_run=True)["ready"])
        self.assertFalse(list(self.root.rglob("*.zip")))
        first=self.run_finish()
        target=Path(first["path"])
        self.assertTrue(target.exists())
        before=target.stat().st_mtime_ns
        self.assertTrue(self.run_finish()["reused"])
        self.assertEqual(before,target.stat().st_mtime_ns)
        with zipfile.ZipFile(target) as z:
            self.assertIn("Edit/Skills/edit-video/SKILL.md",z.namelist())
            self.assertNotIn("Edit/02 Project files/edit/verify/x.png",z.namelist())
        final.write_bytes(b"Z"*30000)
        changed=self.run_finish()
        self.assertFalse(changed["created"])
        self.assertEqual(changed["changes"]["changed"],["03 Export/approved.mp4"])
        self.assertEqual(before,target.stat().st_mtime_ns)
        self.assertTrue(self.run_finish(refresh=True)["refreshed"])
        self.assertEqual(list(self.root.rglob("*.zip")),[target])
        with zipfile.ZipFile(target) as z:
            self.assertEqual(z.read("Edit/03 Export/approved.mp4"),final.read_bytes())

    def test_drop_block(self):
        old=self.put("03 Export/interview.mp4")
        self.put("02 Project files/edit/render.py")
        first=self.run_finish()
        self.assertTrue(first["created"])
        dest=Path(first["path"])
        before=dest.read_bytes()
        old.rename(self.root/"approved.mp4")
        self.assertFalse(self.run_finish(refresh=True)["created"])
        self.assertEqual(dest.read_bytes(),before)
        self.assertTrue(self.run_finish(refresh=True,allow_removed=True)["refreshed"])

    def test_failed_refresh_preserves_package(self):
        src=self.put("render.py",b"sys")
        first=self.run_finish()
        before=Path(first["path"]).read_bytes()
        src.write_text("updated")
        with patch("pack.verify",side_effect=ValueError("damaged temporary output")):
            with self.assertRaises(ValueError):
                self.run_finish(refresh=True)
        self.assertEqual(Path(first["path"]).read_bytes(),before)
        self.assertFalse(list(self.t.rglob("*.partial")))

    def test_refuse_replace_unrelated(self):
        self.put("03 Export/demo.mp4")
        with zipfile.ZipFile(self.output,"w") as z:
            z.writestr("mine",b"mine")
        before=self.output.read_bytes()
        with self.assertRaises(ValueError):
            self.run_finish(output=self.output,refresh=True)
        self.assertEqual(self.output.read_bytes(),before)

    def test_media_allowlist(self):
        self.put("02 Project files/edit/render.py")
        self.put("01 Assets/SFX/tick.wav")
        self.put("01 Assets/stock/ignored.mp4")
        self.put("03 Export/v1.mp4")
        self.put("03 Export/v2.mp4")
        self.put(".editpack.json",b'{"used":["01 Assets/SFX/*.wav","03 Export/v2.mp4"]}')
        result=self.run_finish()
        self.assertTrue(result["created"])
        with zipfile.ZipFile(result["path"]) as z:
            self.assertNotIn("Edit/03 Export/v1.mp4",z.namelist())
            self.assertIn("Edit/01 Assets/stock/ignored.mp4",z.namelist())
            self.assertIn("Edit/01 Assets/SFX/tick.wav",z.namelist())
            self.assertIn("Edit/03 Export/v2.mp4",z.namelist())


    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_actual_pipeline_after_move(self):
        from plan import house_skill
        SKILL=house_skill("edit-rough-cut")
        self.assertIsNotNone(SKILL)
        from timeline import decoded
        source=self.root/"01 Assets/01 RAW/Sony test.mp4"
        source.parent.mkdir(parents=True)
        subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","testsrc2=size=160x90:rate=30000/1001:duration=24",
            "-f","lavfi","-i","sine=frequency=577:sample_rate=48000:duration=24","-c:v","libx264","-crf","24","-g","30",
            "-sc_threshold","0","-preset","fast","-c:a","aac","-b:a","96k",str(source)],check=True)
        edl=self.edl(source,[dict(source="A",start=4.004,end=8.008,zoom=1.1),dict(source="A",start=16.016,end=20.020)])
        extra=self.put("01 Assets/01 RAW/unselected.mp4",b"unused")
        def render(script,folder,target):
            p=subprocess.run([sys.executable,"-B",str(script),"--edit-dir",str(folder),"--final","-o",str(target)],
                             capture_output=True,text=True,cwd=folder)
            self.assertEqual(p.returncode,0,p.stdout[-300:]+p.stderr[-800:])
            return decoded(target,0,8.008,Progress())
        before=render(SKILL/"scripts/render_edit.py",edl.parent,self.t/"before.mp4")
        result=self.run_finish(output=self.output)
        self.assertTrue(result.get("verified"),result.get("issues"))
        self.assertFalse(result["trim"])
        self.assertTrue(result["fullSources"])
        dest=self.unzip()
        self.assertEqual((dest/extra.relative_to(self.root)).read_bytes(),extra.read_bytes())
        self.assertEqual((dest/source.relative_to(self.root)).read_bytes(),source.read_bytes())
        # Make the source name unavailable. Only files in this test's temporary directory are affected.
        source.rename(source.with_name("offline.mp4"))
        after=render(dest/"Skills/edit-rough-cut/scripts/render_edit.py",dest/edl.parent.relative_to(self.root),self.t/"after.mp4")
        self.assertEqual(before,after)


    def test_renamed_output_detected(self):
        self.put("03 Export/interview.mp4")
        old=Path(self.run_finish()["path"])
        new=old.with_name("Keep this one.zip")
        old.rename(new)
        self.assertTrue(self.run_finish()["reused"])
        self.assertFalse(old.exists())
        with self.assertRaises(ValueError):
            self.run_finish(output=self.output)
        self.assertFalse(self.output.exists())

    def test_review_needed_for_multiple_versions(self):
        self.put("03 Export/talk v01.mp4")
        self.put("03 Export/talk v02.mp4")
        result=self.run_finish()
        self.assertFalse(result["ready"])
        self.assertFalse(list(self.root.rglob("*.zip")))
        result=self.run_finish(rules={"used":["03 Export/talk v02.mp4"]})
        self.assertTrue(result["created"])

    def test_repack_extracted_edit(self):
        self.put("02 Project files/edit/scene.js")
        self.put("03 Export/dest.mp4",b"sample"*4500)
        self.put("01 Assets/copy.mp4",b"sample"*4500)
        self.run_finish(output=self.output)
        restored=self.unzip()
        out=self.t/"updated.zip"
        (restored/"02 Project files/edit/scene.js").write_text("update")
        self.assertTrue(finish(dict(root=restored,output=out))["verified"])
        with zipfile.ZipFile(out) as z:
            self.assertEqual(z.read("Edit/02 Project files/edit/scene.js"),b"update")

    def test_html_ref_protection(self):
        self.put("scene.html",b'<img src="design/logo.svg">')
        self.put("design/logo.svg")
        self.put("assets/image.png")
        r=self.run_finish(rules={"used":["assets/image.png"]})
        self.assertFalse(r["ready"])
        self.assertFalse(r["created"])

    def test_scripted_source_never_retimed(self):
        src=self.put("01 Assets/full.mp4")
        self.edl(src)
        self.assertEqual(len(self.plan().inputs),1)
        self.put("02 Project files/edit/composite.py",b"clip='../../01 Assets/full.mp4'")
        self.assertFalse(self.plan().inputs)

    def test_typescript_source_survives_media_allowlist(self):
        self.put("02 Project files/motion.ts")
        self.put("01 Assets/icon.png")
        self.put("01 Assets/other.png")
        p=self.plan(rules={"used":["01 Assets/icon.png"]})
        self.assertIn("02 Project files/motion.ts",{i.name for i in p.files})
        self.assertNotIn("01 Assets/other.png",{i.name for i in p.files})



    def test_all_originals_at_intake_even_unused(self):
        from handover import capture
        originals=["01 Assets/01 RAW/Unused.BRAW","Footage/CardA/clip.MXF","Originals/DCIM/F1.R3D",
                   "camera B /clip.nev".replace("B ","B"),"Shorts/song.avi","S1 screen recording.mov","room.wav",
                   "Card/camera.xml","rushes/Clip01.RAW","01 Assets/B-roll/stock.mp4"]
        for i,name in enumerate(originals):
            self.put(name,bytes([i+1])*5000)
        self.put("03 Export/final.mp4",b"done")
        self.put("draft/old.mp4",b"still counts")
        capture(self.root)
        report=self.run_finish(output=self.output,rules={"used":["03 Export/final.mp4"]})
        self.assertTrue(report["fullSources"],report)
        self.assertEqual(report["coverage"]["catalogued"],len(originals)+2)
        self.assertEqual(report["coverage"]["clientRecord"]["messages"],1)
        with zipfile.ZipFile(self.output) as z:
            manifest=json.loads(z.read("Edit/_EditPack/manifest.json"))
            for name in originals:
                self.assertIn(name,manifest["originals"])
                self.assertEqual(z.read("Edit/"+name),(self.root/name).read_bytes())
            self.assertEqual(manifest["trim"],[])
            self.assertIn("Edit/Client/Messages/Original.txt",z.namelist())

    def test_known_original_cannot_disappear(self):
        from handover import capture
        f=self.put("new take.mkv",b"not selected")
        first=capture(self.root)
        self.assertEqual(first["files"],2)
        f.rename(self.t/"missing.mkv")
        result=self.run_finish(reviewed=True)
        self.assertFalse(result["ready"])
        with self.assertRaises(ValueError):
            capture(self.root,extend=True)

    def test_same_size_substitution_fails(self):
        from handover import capture
        f=self.put("new take.mov",b"11111")
        capture(self.root)
        f.write_bytes(b"22222")
        with self.assertRaisesRegex(ValueError,"recorded source"):
            self.run_finish(output=self.output)
        self.assertFalse(self.output.exists())
        self.assertFalse(list(self.t.rglob("*.partial")))

    def test_adding_sources_is_append_only(self):
        from handover import capture
        self.assertTrue(capture(self.root)["written"])
        self.assertFalse(capture(self.root)["written"])
        self.put("late.wav")
        with self.assertRaisesRegex(ValueError,"extend"):
            capture(self.root)
        self.assertEqual(capture(self.root,extend=True)["files"],2)
        r=self.run_finish()
        self.assertEqual(r["coverage"]["catalogued"],2)

    def test_no_final_trim_or_exclusion(self):
        with self.assertRaises(ValueError):
            self.run_finish(handles=12)
        with self.assertRaises(ValueError):
            self.run_finish(compact=True)
        with self.assertRaises(ValueError):
            self.run_finish(exclude=["source"])
        with self.assertRaises(ValueError):
            self.run_finish(omit=["Originals/unselected.mxf"])
        r=self.run_finish(rules={"exclude":["Originals/*"]},reviewed=True)
        self.assertFalse(r["ready"])
        with self.assertRaises(ValueError):
            self.run_finish(omit=["Client/Messages/Original.txt"])

    def test_client_record_required(self):
        self.brief.rename(self.t/"removed.json")
        r=self.run_finish(reviewed=True)
        self.assertFalse(r["ready"])
        self.assertTrue(any("Client/brief.json" in i["text"] for i in r["issues"]))

    def test_missing_message_instructions_or_skill(self):
        for key,val in (("messages",[]),("instructions",[]),("skills",["unavailable-client-skill"]),
                        ("messages",[dict(file="missing.md")]),("instructions",[dict(file="../unsafe.md")])):
            with self.subTest(key=key):
                self.brief.write_text(json.dumps(dict(self.client,**{key:val})))
                self.assertFalse(self.run_finish(reviewed=True)["ready"])

    def test_no_tokens_in_correspondence(self):
        self.put("Client/Messages/Original.txt",b"Link?rlkey=example-testing-token-value")
        r=self.run_finish(reviewed=True)
        self.assertFalse(r["ready"])
        self.assertNotIn("example-testing-token-value",json.dumps(r))

    def test_external_files_and_packaged_skill(self):
        from handover import capture
        skillpath=self.root/"Client/Skills/other.skill"
        skillpath.parent.mkdir()
        with zipfile.ZipFile(skillpath,"w") as s:
            s.writestr("other/SKILL.md","Test client style")
            s.writestr("other/assets/lut.cube","test")
        self.client["skills"].append("other")
        self.brief.write_text(json.dumps(self.client))
        ext=self.t/"Card37"
        ext.mkdir()
        (ext/"B001.MOV").write_bytes(b"z"*5555)
        (ext/"B002.MOV").write_bytes(b"z"*5555)
        (ext/"B001.smi").write_bytes(b"metadata")
        capture(self.root,[ext])
        self.assertFalse(self.run_finish(dry_run=True)["ready"])
        result=self.run_finish(raw_dirs=[ext],output=self.output)
        self.assertTrue(result["verified"])
        self.assertEqual(result["aliases"],1)
        self.assertEqual(result["coverage"]["rawFiles"],4)
        dest=self.unzip()
        for name in ("B001.MOV","B002.MOV","B001.smi"):
            self.assertEqual((dest/"Originals"/ext.name/name).read_bytes(),(ext/name).read_bytes())
        self.assertEqual((dest/"Client/Skills/other.skill").read_bytes(),skillpath.read_bytes())

    def test_reject_codex_outputs(self):
        dest=self.t/"Documents/Codex/job/outputs"
        dest.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError,"outputs"):
            self.run_finish(output=dest/"bad.zip")
        self.assertFalse(list(dest.iterdir()))


    def test_declared_finals_do_not_duplicate_other_exports(self):
        self.put("03 Export/another copy.mp4",b"video")
        self.put("03 Export/first-draft.mp4",b"old")
        self.put("03 Export/01 RAW/take.mov",b"raw")
        self.put("Final.mp4",b"video")
        self.client["deliverables"]=["Final.mp4"]
        self.brief.write_text(json.dumps(self.client))
        result=self.run_finish()
        self.assertTrue(result["fullSources"])
        with zipfile.ZipFile(result["path"]) as z:
            names=z.namelist()
            self.assertNotIn("Edit/03 Export/another copy.mp4",names)
            self.assertNotIn("Edit/03 Export/first-draft.mp4",names)
            self.assertIn("Edit/03 Export/01 RAW/take.mov",names)
            self.assertIn("Edit/Final.mp4",names)

    def test_external_client_record_and_skill_folder(self):
        context=self.root/"Client"
        other=self.t/"Project record"
        context.rename(other)
        extra=self.t/"editor-assets"
        extra.mkdir()
        (extra/"SKILL.md").write_text("Client instructions")
        (extra/"lut.cube").write_bytes(b"lut")
        self.client["skills"].append(extra.name)
        (other/"brief.json").write_text(json.dumps(self.client))
        report=self.run_finish(client_dir=other,extra=[extra])
        self.assertTrue(report["fullSources"])
        with zipfile.ZipFile(report["path"]) as z:
            self.assertEqual(z.read("Edit/Skills/editor-assets/lut.cube"),b"lut")
            self.assertEqual(z.read("Edit/Client/Messages/Original.txt"),b"Please retain all the shots.")

    def test_client_update_requires_refresh(self):
        report=self.run_finish()
        before=Path(report["path"]).read_bytes()
        self.put("Client/Messages/Original.txt",b"New requested ending")
        r=self.run_finish()
        self.assertFalse(r["created"])
        self.assertIn("Client/Messages/Original.txt",r["changes"]["changed"])
        self.assertEqual(Path(report["path"]).read_bytes(),before)
        self.assertTrue(self.run_finish(refresh=True)["refreshed"])
        with zipfile.ZipFile(report["path"]) as z:
            self.assertEqual(z.read("Edit/Client/Messages/Original.txt"),b"New requested ending")

    def test_unreferenced_secret_is_blocked(self):
        self.put("Client/Brief/Notes.md",b"access link?rlkey=test-token")
        r=self.run_finish(reviewed=True)
        self.assertFalse(r["ready"])
        self.assertFalse(r["created"])

