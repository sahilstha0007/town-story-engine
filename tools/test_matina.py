import hashlib
import json
import os
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image, ImageStat

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

import matina_build
import matina_paint as mp
from engine_report import scan_avatar
from matina_paint import resolve_face_dir


def make_pack(folder, rgb=(253, 186, 148)):
    os.makedirs(folder, exist_ok=True)
    for i, fn in enumerate(mp.FACE_FILES.values()):
        # 2048-like small 64px stand-in: flat bg + dark feature block
        im = Image.new("RGB", (64, 64), rgb)
        for x in range(16 + i, 48 + i):
            for y in range(24, 40):
                im.putpixel((x % 64, y), (40, 20, 20))
        im.save(os.path.join(folder, fn), quality=95)


class FaceTextureTests(unittest.TestCase):
    def test_mapping_is_one_to_one_and_files_exist(self):
        self.assertEqual(list(mp.FACE_FILES), mp.EXPRESSIONS)
        self.assertEqual(len(set(mp.FACE_FILES.values())), 9)
        for fn in mp.FACE_FILES.values():
            self.assertTrue(os.path.isfile(os.path.join(mp.FACE_DIR_DEFAULT, fn)), fn)

    def test_delivered_pack_converts_all_nine_expressions(self):
        images = mp.load_face_textures()
        self.assertEqual(set(images), set(mp.EXPRESSIONS))
        for expr, im in images.items():
            self.assertEqual((im.size, im.mode), ((1024, 1024), "RGB"), expr)
            arr = np.asarray(im)
            corners = np.concatenate([arr[:24, :24].reshape(-1, 3), arr[:24, -24:].reshape(-1, 3),
                                      arr[-24:, :24].reshape(-1, 3), arr[-24:, -24:].reshape(-1, 3)])
            self.assertLessEqual(np.abs(np.median(corners, 0) - mp.SKIN).max(), mp.BG_TOL, expr)
            self.assertGreater(max(ImageStat.Stat(im).stddev), 20.0, expr)
        self.assertEqual(len({im.tobytes() for im in images.values()}), 9)

    def test_expression_mapping_locked(self):
        self.assertEqual(mp.FACE_FILES["talking_a"], "Character_speaking_with_mouth_open_d0399b3a.jpg")
        self.assertEqual(mp.FACE_FILES["talking_o"], "Character_speaking_with_mouth_open_142cf022.jpg")
        self.assertEqual(mp.FACE_FILES["smirk"], "Character_maintaining_style_with…_3f850c52.jpg")
        self.assertEqual(mp.FACE_FILES["happy"], "Character_smiling_with_happy_exp…_211e2215.jpg")

    def test_missing_file_names_offender(self):
        with tempfile.TemporaryDirectory() as td:
            make_pack(td)
            missing = mp.FACE_FILES["sad"]
            os.remove(os.path.join(td, missing))
            with self.assertRaisesRegex(ValueError, "f1251260|sad"):
                mp.load_face_textures(td)

    def test_wrong_background_names_offender(self):
        with tempfile.TemporaryDirectory() as td:
            make_pack(td)
            bad = mp.FACE_FILES["angry"]
            Image.new("RGB", (64, 64), (10, 200, 10)).save(os.path.join(td, bad), quality=95)
            with self.assertRaisesRegex(ValueError, "fe06f228|angry"):
                mp.load_face_textures(td)


class BodyRecipeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts, cls.fmin = matina_build.build_body_parts()

    def test_fifteen_parts_in_r15_order_and_parent_map(self):
        self.assertEqual(list(self.parts), matina_build.R15)
        for n, p in self.parts.items():
            self.assertEqual(p["parent"], matina_build.PARENT[n], n)
            self.assertEqual(p["texture"], "limb_head.png" if n == "Head" else "limb_body.png", n)
        self.assertEqual(len(self.parts), 15)

    def test_body_matches_cookbook_coco_geometry(self):
        with open(os.path.join(ROOT, "assets", "avatars_r15", "coco_r15", "avatar.json")) as f:
            ref_av = json.load(f)
        ref = ref_av["parts"]
        self.assertEqual(list(self.parts), list(ref))
        for n in matina_build.R15:
            a, b = self.parts[n], ref[n]
            for k in ("center", "pivot"):
                self.assertTrue(np.allclose(a[k], b[k], atol=1e-4), (n, k))
            for k, atol in (("verts", 1e-4), ("normals", 1e-3), ("uvs", 2e-5)):
                if k == "uvs" and n.endswith("LowerArm"):
                    # Matina intentionally re-maps the synthesized lower arms to her own reserved flat-skin patch.
                    continue
                self.assertTrue(np.allclose(np.asarray(a[k]), np.asarray(b[k]), atol=atol), (n, k))
            self.assertEqual(a["faces"], b["faces"], n)
            self.assertEqual(a["parent"], b["parent"], n)
            self.assertEqual(a["texture"], b["texture"], n)
        self.assertAlmostEqual(self.fmin, ref_av["foot_min_y"], places=4)

    def test_legs_meet_at_centerline(self):
        self.assertEqual(matina_build.centerline_gap_scanlines(self.parts), [])

    def test_lower_arm_uvs_sit_in_reserved_patch(self):
        x0, y0, x1, y1 = mp.LOWER_ARM_PATCH_RECT
        for side in ("Left", "Right"):
            p = self.parts[side + "LowerArm"]
            uv = np.asarray(p["uvs"])
            px, py = uv[:, 0] * mp.ATLAS_W, uv[:, 1] * mp.ATLAS_H
            self.assertTrue(((px > x0) & (px < x1)).all(), side)
            self.assertTrue(((py > y0) & (py < y1)).all(), side)


def near(arr, rgb, tol):
    return np.abs(arr.astype(int) - np.array(rgb)).max(axis=-1) <= tol


class AtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts, _ = matina_build.build_body_parts()
        cls.uv = mp.rasterize_body_uv(cls.parts)

    def test_body_group_masks_disjoint_and_lower_arm_patch_free(self):
        g = self.uv["group"]
        self.assertEqual(g.shape, (mp.ATLAS_H, mp.ATLAS_W))
        x0, y0, x1, y1 = mp.LOWER_ARM_PATCH_RECT
        self.assertFalse((g[y0:y1, x0:x1] != 0).any(), "reserved lower-arm rect is covered")
        for side in ("Left", "Right"):
            p = self.parts[side + "LowerArm"]
            uv = np.asarray(p["uvs"])
            px, py = uv[:, 0] * mp.ATLAS_W, uv[:, 1] * mp.ATLAS_H
            self.assertTrue((px >= x0 + 12).all() and (px <= x1 - 12).all(), side)
            self.assertTrue((py >= y0 + 12).all() and (py <= y1 - 12).all(), side)

    def test_painted_atlas_palette_and_reserved_sleeve_patch(self):
        im = mp.paint_body_atlas(self.parts)
        self.assertEqual((im.size, im.mode), ((mp.ATLAS_W, mp.ATLAS_H), "RGB"))
        a = np.asarray(im)
        self.assertGreater(near(a, mp.SKIN, 2).mean(), 0.55)
        self.assertGreater(near(a, mp.RED, 50).mean(), 0.15)
        self.assertGreater(near(a, mp.BLACK, 30).mean(), 0.03)
        self.assertGreater(near(a, mp.GOLD_THREAD, 40).mean(), 0.005)
        x0, y0, x1, y1 = mp.LOWER_ARM_PATCH_RECT
        p = a[y0:y1, x0:x1]
        self.assertFalse(near(p, mp.SKIN, 2).any(), "reserved lower-arm patch must not be flat skin")
        self.assertGreater(near(p[:53], mp.RED, 50).mean(), 0.60)
        self.assertGreater(near(p[53:58], mp.GOLD_THREAD, 40).mean(), 0.30)
        self.assertGreater(near(p[58:], mp.RED_DEEP, 50).mean(), 0.95)

    def test_skirt_texture_red_borders_black_field_and_wrap(self):
        im = mp.paint_skirt_texture()
        self.assertEqual((im.size, im.mode), ((512, 512), "RGB"))
        a = np.asarray(im)
        self.assertGreater(near(a[:96], mp.RED, 50).mean(), 0.25)
        self.assertGreater(near(a[96:128], mp.BLACK_DEEP, 30).mean(), 0.85)
        self.assertGreater(near(a[128:420], mp.BLACK_DEEP, 30).mean(), 0.75)
        self.assertGreater(near(a[420:], mp.RED, 50).mean() + near(a[420:], mp.RED_DEEP, 50).mean(), 0.25)
        # _finalize_acc samples u in 0.05..0.95: back seam columns at 0.05*512 and 0.95*512 must match.
        self.assertLess(np.abs(a[:, 25].astype(int) - a[:, 486].astype(int)).mean(), 20.0)

    def test_face_files_written_with_engine_names(self):
        with tempfile.TemporaryDirectory() as td:
            faces = mp.load_face_textures()
            names = mp.paint_face_set(td, faces)
            self.assertEqual(set(names), {"limb_head.png"} | {f"limb_head_{e}.png" for e in mp.EXPRESSIONS[1:]})
            for n in names:
                self.assertEqual(Image.open(os.path.join(td, n)).size, (1024, 1024))


class BuildTests(unittest.TestCase):
    ACC = {
        # name: (id, part, layer, texture, roughness, specular, metallic, tris)
        "matina_hair_braid": (910100, "Head", "hair", "acc_hair_matina_braid.png", 0.95, 0.05, 0.0, 6009),
        "matina_hair_scalp_core": (910101, "Head", "hair", "acc_hair_matina_braid.png", 0.95, 0.05, 0.0, 620),
        "matina_skirt3d": (920301, "LowerTorso", "dress", "acc_matina_skirt.png", 0.95, 0.05, 0.0, 3072),
        "matina_patuka": (920410, "UpperTorso", "dress", "acc_matina_patuka.png", 0.95, 0.05, 0.0, 1152),
        "matina_shawl": (920411, "UpperTorso", "dress", "acc_matina_shawl.png", 0.95, 0.05, 0.0, 840),
        "matina_choker_gold": (920401, "UpperTorso", "dress", "", 0.50, 0.35, 1.0, 248),
        "matina_necklace_gold": (920402, "UpperTorso", "dress", "", 0.50, 0.35, 1.0, 1020),
        "matina_necklace_red": (920403, "UpperTorso", "dress", "", 0.95, 0.05, 0.0, 608),
        "matina_earrings_gold": (920404, "Head", "dress", "", 0.50, 0.35, 1.0, 336),
        "matina_bangle_left": (920405, "LeftLowerArm", "dress", "", 0.50, 0.35, 1.0, 540),
        "matina_bangle_right": (920406, "RightLowerArm", "dress", "", 0.50, 0.35, 1.0, 540),
        "matina_flower": (920409, "Head", "hair", "", 0.95, 0.05, 0.0, 336),
    }

    @classmethod
    def setUpClass(cls):
        cls.out = matina_build.build_matina()
        with open(os.path.join(cls.out, "avatar.json")) as f:
            cls.av = json.load(f)
        with open(os.path.join(cls.out, "rig_meta.json")) as f:
            cls.meta = json.load(f)
        with open(os.path.join(cls.out, "layer_manifest.json")) as f:
            cls.manifest = json.load(f)
        with open(os.path.join(ROOT, "avatars_r15", "matina.json")) as f:
            cls.spec = json.load(f)
        cls.report = scan_avatar(cls.out, "R15")
        cls.accs = {a["name"]: a for a in cls.av["accessories"]}

    def test_scan_avatar_passes_and_budget(self):
        self.assertEqual(self.report["status"], "PASS", self.report["flags"])
        self.assertEqual(self.report["flags"], [])
        self.assertLessEqual(self.report["poly_count"], 25000)
        self.assertGreater(self.report["poly_count"], 8000)
        self.assertEqual(self.report["expressions_count"], 9)
        self.assertTrue(self.report["3d_clothes"])
        self.assertLess(abs(self.report["foot_min_z"]), 0.005)
        self.assertEqual(len(self.av["parts"]), 15)
        self.assertEqual(len(self.av["accessories"]), len(self.ACC))
        body_tris = sum(len(p["faces"]) for p in self.av["parts"].values())
        self.assertEqual(body_tris, 3657)
        self.assertEqual(self.report["poly_count"], body_tris + sum(v[7] for v in self.ACC.values()))

    def test_accessories_names_ids_layers_materials_and_no_borrowed_assets(self):
        self.assertEqual(set(self.accs), set(self.ACC))
        for name, (aid, part, layer, tex, rough, spec, metal, tris) in self.ACC.items():
            a = self.accs[name]
            self.assertEqual((a["id"], a["part"], a["layer"], a["layer_order"], a["texture"]),
                             (aid, part, layer, 1, tex), name)
            self.assertEqual((a["roughness"], a["specular"], a["metallic"]), (rough, spec, metal), name)
            self.assertEqual(len(a["faces"]), tris, name)
            self.assertEqual(len(a["verts"]), len(a["normals"]), name)
            self.assertEqual(len(a["verts"]), len(a["uvs"]), name)
        sk = self.accs["matina_skirt3d"]
        sk_uv = np.asarray(sk["uvs"], dtype=np.float64)
        sk_f = np.asarray(sk["faces"], dtype=np.int64)
        self.assertGreaterEqual(sk_uv[:, 0].min(), 0.05 - 1e-6)
        self.assertLessEqual(sk_uv[:, 0].max(), 0.95 + 1e-6)
        self.assertLess((sk_uv[sk_f, 0].max(axis=1) - sk_uv[sk_f, 0].min(axis=1)).max(), 0.05)
        # gold satin = the five metallic accessories; everything else is authored matte
        gold = {n for n, v in self.ACC.items() if v[6] == 1.0}
        self.assertEqual(gold, {"matina_choker_gold", "matina_necklace_gold", "matina_earrings_gold",
                                "matina_bangle_left", "matina_bangle_right"})
        for n in gold:
            self.assertEqual(self.accs[n]["texture"], "", n)
        bad = ("coco", "srijana", "muna", "white_")
        for n in self.accs:
            self.assertFalse(any(b in n.lower() for b in bad), n)
        for fn in ("acc_hair_matina.png", "acc_dress.png", "acc_cat_hair.png", "acc_arm_warmers.png", "acc_shy_face.png"):
            self.assertFalse(os.path.exists(os.path.join(self.out, fn)), fn)

        def sha(path):
            with open(path, "rb") as f:
                return hashlib.sha256(f.read()).hexdigest()

        for fn in ("limb_body.png", "limb_head.png"):
            self.assertNotEqual(sha(os.path.join(self.out, fn)),
                                sha(os.path.join(ROOT, "assets/avatars_r15/coco_r15", fn)), fn)

    def test_hair_is_supplied_braid2_native_size_with_separate_nape_patch(self):
        h = self.accs["matina_hair_braid"]
        V = np.asarray(h["verts"], dtype=np.float64)
        UV = np.asarray(h["uvs"], dtype=np.float64)
        # supplied Braid2 at native 1.0 scale (no 1.2 scale-up): bounds around the head
        self.assertEqual(matina_build.HAIR_S, 1.0)
        self.assertTrue(np.allclose([V[:, 0].min(), V[:, 0].max(), V[:, 1].min(), V[:, 1].max(),
                                     V[:, 2].min(), V[:, 2].max()],
                                    [-1.045, 0.845, -2.43, 0.838, -0.996, 0.960], atol=0.01))
        self.assertGreaterEqual(UV.min(), 0.002 - 1e-9)
        self.assertLessEqual(UV.max(), 0.998 + 1e-9)
        # Braid2 transform only, side braid on viewer-right (-x)
        mid = (V[:, 1] >= -2.2) & (V[:, 1] <= -1.7) & (V[:, 0] < -0.35)
        self.assertGreater(int(mid.sum()), 500)
        self.assertAlmostEqual(float(np.median(V[mid, 0])), -0.805, delta=0.05)
        self.assertAlmostEqual(float(np.median(V[mid, 2])), -0.535, delta=0.06)
        # braided tail (y < -2.1) hangs at the viewer-right side/front, not straight down the back
        tail = V[:, 1] < -2.1
        self.assertGreater(int(tail.sum()), 200)
        self.assertLess(V[tail, 0].max(), -0.60)
        self.assertLess(V[tail, 2].max(), -0.50)
        # face-framing locks still fall on both sides at the front
        locks = (V[:, 1] < -1.3) & (V[:, 2] < -0.2)
        self.assertLess(V[locks, 0].min(), -0.65)
        self.assertGreater(V[locks, 0].max(), 0.55)

        # the supplied hair mesh stays unmodified in size; the nape cover is a small separate patch
        self.assertEqual((len(V), len(h["faces"])), (17620, 6009))
        s = self.accs["matina_hair_scalp_core"]
        SV = np.asarray(s["verts"], dtype=np.float64)
        SF = np.asarray(s["faces"], dtype=np.int64)
        SN = np.asarray(s["normals"], dtype=np.float64)
        self.assertEqual((len(SV), len(SF)), (399, 620))
        self.assertEqual(s["texture"], h["texture"])
        self.assertTrue(np.allclose(SV.min(0), [-0.624, -0.631, -0.599], atol=0.01))
        self.assertTrue(np.allclose(SV.max(0), [0.624, 0.631, 0.624], atol=0.01))
        cen = SV[SF].mean(1)
        self.assertFalse(((cen[:, 2] < -0.02) & (np.abs(cen[:, 0]) < 0.46) & (cen[:, 1] < 0.47)).any(),
                         "scalp cover intrudes into the face window")
        self.assertGreater(float((SN * SV).sum(1).min()), 0.5, "scalp cover normals face inward")
        self.assertGreater(SV[:, 2].max(), 0.55)
        self.assertLess(SV[:, 1].min(), -0.55)

        with Image.open(os.path.join(self.out, "acc_hair_matina_braid.png")) as im:
            self.assertEqual((im.size, im.mode), ((512, 512), "RGB"))
            a = np.asarray(im)
        self.assertLess(a.mean(), 40.0)
        self.assertLess(int(a.max()), 110)
        self.assertGreater(a.std(), 8.0)

    def test_layers_manifest_spec_and_face_source(self):
        self.assertEqual(self.av["layers"], self.manifest)
        self.assertEqual(self.manifest["order"], ["body", "dress", "hair"])
        self.assertEqual(self.manifest["face_source"], self.av["face_source"])
        self.assertEqual(self.av["face_source"], "user:" + os.path.abspath(mp.FACE_DIR_DEFAULT))
        listed = [p for l in self.manifest["layers"] for p in l.get("parts", [])]
        self.assertEqual(sorted(listed), sorted(self.av["parts"]))
        for layer in self.manifest["layers"]:
            for tex in layer.get("textures", []):
                self.assertTrue(os.path.isfile(os.path.join(self.out, tex)), tex)
        dress = [n for n, v in self.ACC.items() if v[2] == "dress"]
        hair = [n for n, v in self.ACC.items() if v[2] == "hair"]
        self.assertEqual([a["name"] for a in self.manifest["layers"][1]["accessories"]], dress)
        self.assertEqual([a["name"] for a in self.manifest["layers"][2]["accessories"]], hair)
        self.assertEqual(self.manifest["layers"][2]["textures"], ["acc_hair_matina_braid.png"])
        self.assertEqual(self.manifest["layers"][1]["textures"],
                         ["limb_body.png", "acc_matina_patuka.png", "acc_matina_shawl.png", "acc_matina_skirt.png"])
        eb = self.spec["engine_build"]
        self.assertEqual((self.spec["id"], self.spec["engine_name"], self.spec["display_name"]), ("matina", "matina_r15", "Matina"))
        self.assertEqual(self.spec["aliases"], ["Love"])
        self.assertEqual(eb["layers"], self.av["layers"])
        self.assertEqual(eb["face_source"], self.av["face_source"])
        self.assertEqual(eb["catalog_items"], {})
        self.assertEqual(eb["face"], mp.FACE_FILES)
        self.assertEqual((eb["hair_style"], eb["hair_color"]), ("matina_hair_braid", "#141218"))
        self.assertIn("acc_hair_matina_braid.png", eb["hair_detail"])
        self.assertIn("native 1.0 size", eb["hair_detail"])
        self.assertIn("side braid on the viewer-right side", eb["hair_detail"])
        self.assertIn("geometry untouched", eb["hair_detail"])
        self.assertNotIn("scale 1.2", eb["hair_detail"])
        self.assertNotIn("straight down the back", eb["hair_detail"])
        spec_text = json.dumps(self.spec)
        self.assertNotIn("acc_hair_matina.png", spec_text)
        self.assertIn("matina_hair_scalp_core", spec_text)
        self.assertIn("hair mesh not resized or enlarged", eb["hair_detail"])
        self.assertIn("6009-tri supplied mesh", eb["hair_detail"])
        self.assertNotIn("procedural", eb["hair_detail"])
        self.assertIn("red flower", eb["outfit"])
        self.assertNotIn("braid ties", eb["outfit"])

    def test_rig_meta_and_nine_distinct_face_outputs(self):
        self.assertEqual(self.meta["name"], "matina_r15")
        self.assertEqual(self.meta["rig_type"], "R15")
        self.assertEqual(self.meta["gender"], "female")
        self.assertEqual(self.meta["hair_style"], "matina_hair_braid")
        self.assertEqual(self.meta["expressions"], mp.EXPRESSIONS)
        self.assertEqual(self.meta["joints"], matina_build.R15)
        self.assertEqual(self.meta["foot_min_z"], 0.0)
        self.assertAlmostEqual(self.meta["total_height"], 5.2476, places=2)
        self.assertAlmostEqual(self.meta["eye_height"], 4.6524, places=2)
        self.assertAlmostEqual(self.meta["hip_height"], 2.1044, places=2)
        head_files = ["limb_head.png"] + [f"limb_head_{e}.png" for e in mp.EXPRESSIONS[1:]]
        hashes = set()
        for fn in head_files:
            with Image.open(os.path.join(self.out, fn)) as im:
                self.assertEqual((im.size, im.mode), ((1024, 1024), "RGB"), fn)
                a = np.asarray(im)
            self.assertGreater(a.std(), 10.0, fn)
            self.assertGreater(a.std(axis=(0, 1)).max(), 10.0, fn)
            corner = np.concatenate([a[:24, :24].reshape(-1, 3), a[:24, -24:].reshape(-1, 3),
                                     a[-24:, :24].reshape(-1, 3), a[-24:, -24:].reshape(-1, 3)])
            self.assertLessEqual(np.abs(np.median(corner, 0) - mp.SKIN).max(), mp.BG_TOL + 2, fn)
            hashes.add(a.tobytes())
        self.assertEqual(len(hashes), 9)
        self.assertEqual(sorted(os.listdir(self.out)),
                         sorted(head_files + ["limb_body.png", "acc_matina_skirt.png", "acc_matina_patuka.png",
                                              "acc_matina_shawl.png", "acc_hair_matina_braid.png",
                                              "avatar.json", "rig_meta.json", "layer_manifest.json"]))


if __name__ == "__main__":
    unittest.main()
