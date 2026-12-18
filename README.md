# PSP Go

[![Black PSP Go in the 3D viewer](public/preview.jpg)](https://pspgo.sabraman.art/)

[Open the 3D viewer](https://pspgo.sabraman.art/) · [Inspect the top edge](https://pspgo.sabraman.art/?finish=white&view=top) · [See the back of my PSP](https://pspgo.sabraman.art/?finish=personal&view=back)

I made this model with GPT-6.3 Astra for my [PSP book reader](https://github.com/sabraman/psp-book-reader). I used Sony’s dimensions, reference photos and a video of my own console to work out the shape of the case and the controls.

## Downloads

| Finish | Edit in Blender | Use in a 3D scene |
| --- | --- | --- |
| [Piano Black](https://pspgo.sabraman.art/) | [Blender](https://pspgo.sabraman.art/models/psp-go.blend) | [GLB](https://pspgo.sabraman.art/models/psp-go.glb) |
| [Pearl White](https://pspgo.sabraman.art/?finish=white) | [Blender](https://pspgo.sabraman.art/models/psp-go-white.blend) | [GLB](https://pspgo.sabraman.art/models/psp-go-white.glb) |
| [My PSP Go](https://pspgo.sabraman.art/?finish=personal&view=back) | [Blender](https://pspgo.sabraman.art/models/psp-go-personal.blend) | [GLB](https://pspgo.sabraman.art/models/psp-go-personal.glb) |

Mine is a white PSP Go with amber grips and a worn analog stick. The label behind the screen is gone. Look at the [top left of the exposed plate](https://pspgo.sabraman.art/?finish=personal&view=plate) to find the chipped circle and two pinholes.

Each [source file](public/models) has a separate slider and a blank display for your own artwork. The standard models have simplified labels. All three cover the exterior only. See [editing and export instructions](model/README.md) to change a part, add a screen texture or rebuild the models from Python.

## Viewer

Drag to rotate. Scroll or pinch to zoom in on a detail. Use two fingers, Shift-drag or right-drag to pan. Tap the display to toggle the clock. Close the slider to switch to an analog dial. The cube opens six camera angles and two close-ups. Choose a finish and a preset, then copy the URL to share that view.

With the canvas focused, use the arrow keys to rotate, **+** and **−** to zoom, **Space** to slide, **Enter** to toggle the display and **R** to reset.

### Run locally

Use Node.js 22.12 or newer and a browser with WebGL 2.

```sh
npm ci
npm test
npm run dev
```

The viewer loads a compressed copy of the selected model. The prebuild step creates these copies from the original GLBs. Tests validate the glTF files, check the slider hierarchy and compare the decoded attributes and triangles against the originals.

Run `npm run build` for a static site in `dist/`.

## License

- [MIT](LICENSE) for the Blender generator and viewer code.
- [CC BY 4.0](public/models/LICENSE.md) for the original model geometry, materials and renders. Please credit [sabraman](https://github.com/sabraman/psp-go) and note any changes.
- [Three.js](public/licenses/three.txt), [meshoptimizer](public/licenses/meshoptimizer.md) and [Inter Tight](public/licenses/inter-tight.txt) retain their own licenses.

Sony, PlayStation and PSP marks belong to their respective owners. See [references and logo sources](model/README.md#references). This is an independent project.
