"""16-bit RGB path. Keep the two eyes independent through resizing."""
from __future__ import annotations

import io
from pathlib import Path
import numpy as np
from PIL import Image, ImageCms, ImageOps


def read_rgb(path: Path):
    with Image.open(path) as src:
        if src.format in ('AVIF', 'WEBP', 'GIF', 'PNG') and getattr(src, 'n_frames', 1) != 1:
            raise ValueError('Ein Einzelbild wählen. / Select a still image.')
        orientation = src.getexif().get(274, 1)
        profile = src.info.get('icc_profile')
        gamma = src.info.get('gamma') if 'srgb' not in src.info and not profile else None
        if profile:
            # The linear-light methods use the sRGB transfer curve.
            desc = ImageCms.getProfileDescription(ImageCms.ImageCmsProfile(io.BytesIO(profile)))
            if 'srgb' not in desc.lower():
                raise ValueError('16 Bit benötigt derzeit ein sRGB-Profil.')
        if src.format == 'PNG':
            import png
            with path.open('rb') as file:
                w, h, rows, info = png.Reader(file=file).asDirect()
                bits = info['bitdepth']
                data = np.empty((h, w, info['planes']), np.uint16)
                for i, row in enumerate(rows):
                    data[i] = np.asarray(row).reshape(w, -1)
                if bits != 16:
                    data = np.rint(data.astype(np.float32) * (65535 / ((1 << bits) - 1))).astype(np.uint16)
        elif src.format == 'TIFF':
            import tifffile
            with tifffile.TiffFile(path) as tif:
                page = tif.pages[0]
                if page.photometric not in (1, 2) or page.dtype not in (np.uint8, np.uint16):
                    raise ValueError('16 Bit benötigt ein RGB- oder Graustufen-TIFF.')
                if page.dtype == np.uint8 and page.compression == 5:
                    # Pillow applies TIFF orientation on decoding. Do not orient twice.
                    data = np.asarray(ImageOps.exif_transpose(src).convert('RGB'), dtype=np.uint16) * 257
                    orientation = 1
                else:
                    data = page.asarray()
                    if page.planarconfig == 2:
                        data = np.moveaxis(data, 0, -1)
                    if data.ndim == 2:
                        data = data[..., None]
                    if data.dtype == np.uint8:
                        data = data.astype(np.uint16) * 257
        else:
            data = np.asarray(ImageOps.exif_transpose(src).convert('RGB'), dtype=np.uint16) * 257
            orientation = 1
    if data.shape[2] < 3:
        data = np.repeat(data[:, :, :1], 3, axis=2)
    else:
        data = data[:, :, :3]
    if orientation in (5, 6, 7, 8):
        data = data.swapaxes(0, 1)
    if orientation in (2, 3, 6, 7):
        data = data[:, ::-1]
    if orientation in (3, 4, 7, 8):
        data = data[::-1]
    return data, profile, gamma


def resize_rgb(data, size):
    if data.shape[:2] == size[::-1]:
        return data
    result = np.empty((*size[::-1], 3), np.uint16)
    for channel in range(3):
        with Image.fromarray(data[..., channel].astype(np.float32)) as plane:
            resized = plane.resize(size, Image.Resampling.LANCZOS)
            result[..., channel] = np.rint(np.asarray(resized)).clip(0, 65535)
    return result


def write_rgb16(path, rgb, profile, gamma=None):
    if rgb.dtype != np.uint16 or rgb.ndim != 3 or rgb.shape[2] not in (3, 4):
        raise ValueError('RGB/RGBA 16 Bit erwartet.')
    if path.suffix.lower() in ('.tif', '.tiff'):
        import tifffile
        if gamma:
            raise ValueError('Für eine abweichende Gammakurve PNG verwenden oder ein passendes Profil einbetten.')
        tifffile.imwrite(path, rgb, photometric='rgb', compression='deflate',
                         metadata=None, iccprofile=profile)
        return
    if path.suffix.lower() != '.png':
        raise ValueError('PNG oder TIFF erwartet.')
    # PNG scanlines use big endian samples, filter 0. Compress incrementally.
    import struct
    import zlib
    h, w, channels = rgb.shape
    with path.open('wb') as file:
        def chunk(name, data):
            file.write(struct.pack('>I', len(data)))
            file.write(name)
            file.write(data)
            file.write(struct.pack('>I', zlib.crc32(data, zlib.crc32(name))))
        file.write(b'\x89PNG\r\n\x1a\n')
        chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 16, 2 if channels == 3 else 6, 0, 0, 0))
        if gamma:
            chunk(b'gAMA', struct.pack('>I', round(gamma * 100000)))
        elif profile:
            chunk(b'iCCP', b'ICC\0\0' + zlib.compress(profile))
        encoder = zlib.compressobj(4)
        for row in rgb:
            data = encoder.compress(b'\0' + row.astype('>u2').tobytes())
            if data:
                chunk(b'IDAT', data)
        chunk(b'IDAT', encoder.flush())
        chunk(b'IEND', b'')
