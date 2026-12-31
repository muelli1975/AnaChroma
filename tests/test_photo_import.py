"""Exercise the actual photo entry point and reject accidental animation flattening."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'src')]
from anachroma.inputs import discover, load_pair
from anachroma.high_precision import read_rgb


class PhotoImportTests(unittest.TestCase):
    def test_still_and_animation(self):
        with TemporaryDirectory() as d:
            folder = Path(d).resolve()
            path = folder / 'test_sbs.AVIF'
            photo = Image.new('RGB', (32, 16), (40, 50, 180))
            photo.save(path, quality=60, subsampling='4:4:4')
            self.assertTrue(path in discover(folder).files)
            result = load_pair(path)[0]
            size = result.size if isinstance(result, Image.Image) else result.shape[1::-1]
            self.assertEqual(size, (16, 16))
            photo.save(path, save_all=True, duration=[33, 34],
                       append_images=[Image.new('RGB', photo.size, 'red')])
            with self.assertRaises((ValueError, RuntimeError)):
                load_pair(path)[0]

    def test_lzw_to_16_bit_anaglyph(self):
        from anachroma.export import export_image, SizeSpec
        from anachroma.matrices import BUILTINS
        with TemporaryDirectory() as d:
            source = Path(d) / 'source.TIFF'
            Image.new('RGB', (32, 16), (12, 88, 253)).save(source, compression='tiff_lzw')
            self.assertEqual(read_rgb(source)[0][0, 0].tolist(), [v * 257 for v in (12, 88, 253)])
            for suffix in ('.png', '.tif'):
                dest = source.with_suffix(suffix)
                export_image(source, dest, BUILTINS[0], SizeSpec())
                self.assertEqual(read_rgb(dest)[0].shape, (16, 16, 3))


if __name__ == '__main__':
    unittest.main()
