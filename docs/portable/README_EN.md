# AnaChroma 1.2

[Deutsch](README_DE.md)

Convert full SBS photos to anaglyphs and compare methods before exporting.

## Requirements and startup

Extract the entire package into a writable folder. On Windows, run `AnaChroma.exe`. On macOS open the app in the extracted folder. On Linux run `./AnaChroma`.

## First steps

1. Open a single image or an image folder. Opening a single image also enables navigation through neighbouring images.
2. Choose an anaglyph method and inspect the preview.
3. Choose the output folder and image size. Under **Output methods**, optionally select several methods for simultaneous export.
4. Use **Save image** or **Process all**. Folder processing can include subfolders.

JPEG/JPG, PNG, TIFF/TIF, BMP, AVIF and WebP are supported. Full-SBS places the left and right views side by side in that order, each at full width. EXIF orientation is applied before splitting. For Full-SBS photos with an odd width, only the center column is omitted. Both views keep their outer edges and have equal widths.

## Controls

### Methods and preview

18 methods include Dubois LCD with red correction, Dubois, Compromise, Wimmer, Cosima, Rendepth, iaian7, Grey, Color, green/magenta, amber/blue and CIELab Least Squares. Preview and export use the same processing rules.

The automatic preview follows the available window area, up to a 1600 px long edge; CIELab uses up to 1024 px. Both fill the same display area. A black surround keeps existing floating stereo windows visible. The original 7680 × 2160 SBS example image is included.

**Create custom method…**, beneath the standard methods in the menu, opens a compact editor. Adjust two 3 × 3 matrices with exact numeric entry, sliders and the mouse wheel. Optional linear-light calculation and RGB colour correction are available. Changes appear in the main preview; save a preset to reuse it. The editor guide explains coefficients and correction values.

**Keyboard shortcuts…** below the preview opens a short overview. Shortcuts: **Left/Right** or **Page Up/Page Down** browse images; **Ctrl+Left/Right** switch preview methods. Text fields and selected sliders retain their usual controls.

## Input and output

Save anaglyphs as JPEG at 90 or 95 with 4:4:4 sampling, or as 16-bit PNG or TIFF. Each selected method adds its suffix to the file name. Check the destination before starting a folder export.

## Settings and data

Personal settings are stored in `settings.json`. Custom methods are stored in `presets/presets.json`. To keep a previous collection, close the program and copy the old `presets.json` there. For read-only installations AnaChroma uses the user configuration folder. The output preserves relative input paths.

## Keyboard shortcuts

Use Tab and Shift+Tab to move between controls. Space toggles a focused checkbox. F1 opens the controls guide.

## Troubleshooting

If output is missing, check the destination path and free space first. If edges are displaced, check that both views are full width and in the correct order.

## Licenses and sources

The original program code and documentation use the [MIT license](LICENSE.txt). Third-party components and models retain their respective terms.

See `licenses/` for notices.

[Project page](https://github.com/muelli1975/AnaChroma)
