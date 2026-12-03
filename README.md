# CYBR AMBER

Optical studies of fossil resin on real geometry: solid CAD parts, a fly trapped inside amber, and a backlit sigil. Includes Aether-ready scenes and the render evidence.

<p align="center">
  <a href="media/amber-render-comparison.mp4"><img src="media/readme-hero.gif" alt="Amber render comparison reel" width="100%" /></a><br />
  <sub><b>Amber in Aether</b> &middot; Comparison reel cut from actual renders &middot; <a href="media/amber-render-comparison.mp4">Watch full clip (MP4)</a></sub>
</p>

## Gallery
<table>
  <tr>
    <td align="center" width="33%">
      <a href="media/CYBR-GEO-Amber-Geneva-Eclipse-Aether.jpg"><img src="media/CYBR-GEO-Amber-Geneva-Eclipse-Aether.jpg" alt="Geneva · Eclipse" width="300" /></a><br />
      <b>Geneva · Eclipse</b><br />
      <sub>Light catches the edges and passes through nine solid CAD parts.</sub>
    </td>
    <td align="center" width="33%">
      <a href="media/CYBR-GEO-Amber-Vise-Cool-Edge-Aether.jpg"><img src="media/CYBR-GEO-Amber-Vise-Cool-Edge-Aether.jpg" alt="Machinist vise · Cool Edge" width="300" /></a><br />
      <b>Machinist vise · Cool Edge</b><br />
      <sub>The cast-amber vise retains the original CAD geometry.</sub>
    </td>
    <td align="center" width="33%">
      <a href="media/CYBR-ELEMENTS-Sigil-02-Amber-Hero.png"><img src="media/CYBR-ELEMENTS-Sigil-02-Amber-Hero.png" alt="Sigil · Hero study" width="300" /></a><br />
      <b>Sigil · Hero study</b><br />
      <sub>A separate amber silhouette and studio lighting study.</sub>
    </td>
  </tr>
</table>

## Highlights

- **Solid casts, not shells.** The Geneva and vise each use nine original CAD solids. Grounded and floorless scenes share the exact mesh buffers.
- **Two lighting rigs.** Recover the cool edge and eclipse looks from the [camera, light and exposure manifest](fixtures/cad/relight-manifest.json).
- **See the inclusion tests.** [Compare opaque, thin and closed veined fly wings](media/Fossil-Wings-Native-Three-Way.jpg). The closed-wing trial recovered some contrast on the left, not the right.

## Quick start

```sh
python3 tools/check_fixtures.py
```

The check validates glTF buffers and media without a GPU. For rendering, see the [scene inputs and Aether flags](fixtures/cad/README.txt). Use a build that supports authored HDR and adjacent dielectric media.

## Project layout

- [`fixtures/cad/`](fixtures/cad/) — Geneva, vise, studio HDRs and shot manifest.
- [`fixtures/fossil/`](fixtures/fossil/) — the earlier editable fly and pendant geometry.
- [`media/`](media/) — the original stills and MP4 reel.

## Material provenance

The fixtures keep the authored absorption settings for each scene. The amber IOR is 1.54, in line with [GIA’s reference](https://my.gia.edu/amber); these are not specimen-calibrated absorption profiles. The fly is modeled, not scanned. The sigil image does not prove the later relief experiment, and the reel is a montage, not a moving-camera render.