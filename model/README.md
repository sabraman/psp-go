# Editing the PSP Go

Choose the Blender file to edit individual parts or the GLB to load the model in a viewer.

| Finish | Blender | glTF |
| --- | --- | --- |
| Piano Black | [psp-go.blend](../public/models/psp-go.blend) | [psp-go.glb](../public/models/psp-go.glb) |
| Pearl White | [psp-go-white.blend](../public/models/psp-go-white.blend) | [psp-go-white.glb](../public/models/psp-go-white.glb) |
| Personal | [psp-go-personal.blend](../public/models/psp-go-personal.blend) | [psp-go-personal.glb](../public/models/psp-go-personal.glb) |

The personal version matches the owner's white console. The rear grips have turned amber and the label behind the screen is missing. Open the slider and look at the back to see the three rows of stamped circles. The top left circle has a small nick, with two pinholes just below it.

Each scene uses Blender's built-in font and needs no external textures. The Outliner groups the parts by function. Select `Slider` and move it down 37.02439 mm along global Z to close the console.

The model covers the exterior. The two standard finishes have simplified rear labels. The case and controls overlap internally. These meshes are unsuitable for checking mechanical clearances.

## Rebuild from source

Run this command from the repository root with Blender 5.3.0 and its SVG importer and glTF exporter enabled.

```sh
blender -b --factory-startup --python-exit-code 1 --python model/build.py
```

Save any manual edits under another name first. [build.py](build.py) recreates all six files in [public/models](../public/models) from scratch. It saves the editable Blender scene before applying modifiers and merging parts by material for the GLB.

## Using the GLB

Each GLB opens with the controls exposed. Coordinates are in metres, with Y up and the screen facing positive Z. The two top-level nodes are `Base` and `Slider`. In Three.js, set `scene.getObjectByName('Slider').position.y` to `-0.03702439` to close it or `0` to open it.

The `Display` mesh has a dark material and a full set of UV coordinates. To put your own image on the screen, replace the material after loading the GLB. This example assumes `THREE` is imported and `canvas` contains the image.

```js
const texture = new THREE.CanvasTexture(canvas)
texture.colorSpace = THREE.SRGBColorSpace
texture.flipY = false
scene.getObjectByName('Display').material = new THREE.MeshBasicMaterial({
  map: texture,
  toneMapped: false,
})
```

## References

The [PSP Go manual, page 16](https://www.playstation.com/content/dam/global_pdc/en/corporate/support/manuals/psp-docs/psp-n1004-psp-go/PSP-N1004_PSP%20Go_IM%24en.pdf#page=16) shows the button layout. The [iFixit teardown photos](https://www.ifixit.com/Guide/PSP+Go+Bottom+Plate+Replacement/1183) show how the shoulder buttons wrap around the corners.

The proportions follow [Sony's dimensions](https://www.sony.com/en/SonyInfo/IR/news/8ido18000001tb03-att/PSPgo.pdf). Evan-Amos photographed the open console [from the left](https://commons.wikimedia.org/wiki/File:PSP-Go-FL-Open.jpg) and [from the right](https://commons.wikimedia.org/wiki/File:PSP-Go-FR-Open.jpg).

The [Sony](https://commons.wikimedia.org/wiki/File:Sony_logo.svg) and [PlayStation](https://commons.wikimedia.org/wiki/File:PlayStation_logo.svg) outlines come from Wikimedia Commons. The local SVGs use cleaned paths for Blender. The Sony outline has a corrected inner contour on the O, and the PlayStation mark omits the registration symbol. The logos identify the hardware. This is an independent project with no affiliation with Sony.
