from dataclasses import replace
from pathlib import Path
import numpy as np
from PIL import Image
import pytest

from anachroma.export import export_image, export_jobs, SizeSpec, srgb_profile
from anachroma.high_precision import write_rgb16, read_rgb
from anachroma.inputs import InputList
from anachroma.matrices import BUILTINS, ZERO


@pytest.mark.parametrize('source_extension', ['.png', '.tif'])
@pytest.mark.parametrize('target_extension', ['.png', '.tif'])
def test_16_bit_precision(tmp_path, source_extension, target_extension, monkeypatch):
    x = np.arange(4096, dtype=np.uint16) * 16
    left = np.stack((x, x[::-1], x // 2), axis=-1)[None].repeat(5, axis=0)
    src = tmp_path / ('source' + source_extension)
    profile = srgb_profile()
    write_rgb16(src, np.concatenate((left, 65535 - left), axis=1), profile)
    before = src.read_bytes()
    method = replace(BUILTINS[0], left=((1,0,0),(0,1,0),(0,0,1)), right=ZERO,
                     mode='srgb', correct_rgb=False)
    job, = export_jobs(InputList((src,), tmp_path, False), (src,), tmp_path / 'out',
                       (method,), target_extension)
    assert job.target.suffix == target_extension
    calls = []
    monkeypatch.setattr('anachroma.export.copy_metadata', lambda *args: calls.append(args) or '')
    export_image(src, job.target, method, SizeSpec())
    result, output_profile, gamma = read_rgb(job.target)
    assert result.dtype == np.uint16 and output_profile == profile
    assert np.array_equal(left, result)
    assert len(calls) == int(target_extension == '.tif')
    assert before == src.read_bytes()
    with Image.open(job.target) as decoded:
        assert decoded.size == (4096, 5)
    export_image(src, job.target, method, SizeSpec('Benutzerdefiniert', 'long', 1536))
    result, _, _ = read_rgb(job.target)
    assert result.shape[1] == 1536 and np.unique(result[..., 0]).size > 1000


def test_cielab_preflight(tmp_path):
    src = tmp_path / 'image.png'
    with pytest.raises(ValueError, match='CIELab'):
        export_jobs(InputList((src,), tmp_path, False), (src,), tmp_path,
                    tuple(BUILTINS), '.tif')


@pytest.mark.parametrize('width', [512, 513, 515])
def test_full_sbs_outer_columns_in_high_precision(tmp_path, width):
    pixels = np.arange(4 * width * 3, dtype=np.uint16).reshape(4, width, 3)
    source, output = tmp_path / 'input.png', tmp_path / 'anaglyph.png'
    write_rgb16(source, pixels, srgb_profile())
    matrix = replace(BUILTINS[0], left=((1,0,0),(0,0,0),(0,0,0)),
                     right=((0,0,0),(0,1,0),(0,0,1)), mode='srgb', correct_rgb=False)
    export_image(source, output, matrix, SizeSpec())
    result = read_rgb(output)[0]
    half = width // 2
    np.testing.assert_array_equal(result[:, :, 0], pixels[:, :half, 0])
    np.testing.assert_array_equal(result[:, :, 1:], pixels[:, -half:, 1:])
