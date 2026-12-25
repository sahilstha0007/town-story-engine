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

    def test_painted_atlas_palette_and_flat_skin_patch(self):
        im = mp.paint_body_atlas(self.parts)
        self.assertEqual((im.size, im.mode), ((mp.ATLAS_W, mp.ATLAS_H), "RGB"))
        a = np.asarray(im)
        self.assertGreater(near(a, mp.SKIN, 2).mean(), 0.55)
        self.assertGreater(near(a, mp.BLACK, 24).mean(), 0.18)
        self.assertGreater(near(a, mp.RED, 45).mean(), 0.01)
        x0, y0, x1, y1 = mp.LOWER_ARM_PATCH_RECT
        self.assertTrue(near(a[y0:y1, x0:x1], mp.SKIN, 1).all())

    def test_skirt_texture_red_borders_black_field_and_wrap(self):
        im = mp.paint_skirt_texture()
        self.assertEqual((im.size, im.mode), ((512, 512), "RGB"))
        a = np.asarray(im)
        self.assertGreater(near(a[:96], mp.RED, 50).mean(), 0.35)
        self.assertGreater(near(a[430:], mp.RED, 50).mean(), 0.30)
        self.assertGreater(near(a[110:420], mp.BLACK, 26).mean(), 0.60)
        self.assertLess(np.abs(a[:, 0].astype(int) - a[:, -1].astype(int)).mean(), 30.0)

    def test_face_files_written_with_engine_names(self):
        with tempfile.TemporaryDirectory() as td:
            faces = mp.load_face_textures()
            names = mp.paint_face_set(td, faces)
            self.assertEqual(set(names), {"limb_head.png"} | {f"limb_head_{e}.png" for e in mp.EXPRESSIONS[1:]})
            for n in names:
                self.assertEqual(Image.open(os.path.join(td, n)).size, (1024, 1024))


if __name__ == "__main__":
    unittest.main()
