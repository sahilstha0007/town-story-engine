import os
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image, ImageStat

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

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


if __name__ == "__main__":
    unittest.main()
