import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { describe, test } from 'node:test'
import validator from 'gltf-validator'
import { MeshoptDecoder } from 'meshoptimizer'

function readModel(name) {
  const file = readFileSync(new URL('../public/models/' + name, import.meta.url))
  const end = 20 + file.readUInt32LE(12)
  return { file, json: JSON.parse(file.subarray(20, end)), binary: file.subarray(end + 8) }
}

function compareTriangles(original, decoded, byteStride) {
  // Meshopt may rotate the three corners but must preserve winding and triangle order.
  const Index = byteStride === 2 ? Uint16Array : Uint32Array
  const a = new Index(original.buffer, original.byteOffset, original.length / byteStride)
  const b = new Index(decoded.buffer)
  for (let i = 0; i < a.length; i += 3) {
    const x = a[i], y = a[i + 1], z = a[i + 2]
    const p = b[i], q = b[i + 1], r = b[i + 2]
    if (!(x === p && y === q && z === r) &&
        !(x === q && y === r && z === p) &&
        !(x === r && y === p && z === q)) {
      assert.fail(`Indices changed at triangle ${i / 3}`)
    }
  }
}

const models = {
  black: readModel('psp-go.glb'),
  white: readModel('psp-go-white.glb'),
  personal: readModel('psp-go-personal.glb'),
}

for (const [name, source] of Object.entries(models)) {
  const viewer = readModel(name === 'black' ? 'view.glb' : `view-${name}.glb`)
  describe(name, () => {
    test('both GLBs are self-contained and pass glTF validation', async () => {
      for (const { file, json } of [source, viewer]) {
        const { issues } = await validator.validateBytes(file)
        assert.equal(issues.numErrors + issues.numWarnings, 0, JSON.stringify(issues.messages))
        assert(![...json.buffers, ...(json.images ?? [])].some(asset => asset.uri))
      }
    })

    test('the slider owns the UV-mapped display and moves independently of the base', () => {
      const { nodes, scenes, scene, meshes, materials } = source.json
      const roots = scenes[scene].nodes.map(i => nodes[i])
      assert(roots.some(node => node.name === 'Base'))
      const slider = roots.find(node => node.name === 'Slider')
      const display = slider.children.map(i => nodes[i]).find(node => node.name === 'Display')
      const [surface] = meshes[display.mesh].primitives
      assert.equal(materials[surface.material].name, 'Display')
      assert(Number.isInteger(surface.attributes.TEXCOORD_0))
    })

    test('the viewer reproduces every attribute and oriented triangle', async () => {
      await MeshoptDecoder.ready
      for (const field of ['nodes', 'meshes', 'materials', 'accessors', 'scenes']) {
        assert.deepEqual(viewer.json[field], source.json[field])
      }
      assert(viewer.file.length < source.file.length)
      for (const [i, view] of source.json.bufferViews.entries()) {
        const start = view.byteOffset ?? 0
        const original = source.binary.subarray(start, start + view.byteLength)
        const { count, byteStride, mode, byteOffset, byteLength } =
          viewer.json.bufferViews[i].extensions.EXT_meshopt_compression
        assert.equal(count * byteStride, view.byteLength)
        const data = viewer.binary.subarray(byteOffset, byteOffset + byteLength)
        const decoded = new Uint8Array(view.byteLength)
        MeshoptDecoder.decodeGltfBuffer(decoded, count, byteStride, data, mode)
        if (mode === 'TRIANGLES') compareTriangles(original, decoded, byteStride)
        else assert(original.equals(decoded), `Attribute changed in buffer view ${i}`)
      }
    })
  })
}

test('white and personal editions have distinct grips and rear slider panels', () => {
  const { white, personal } = models
  const names = model => new Set(model.json.materials.map(material => material.name))
  const stock = names(white)
  const custom = names(personal)
  for (const name of ['Silicone', 'Metal | etched label']) {
    assert(stock.has(name) && !custom.has(name), name)
  }
  for (const name of ['Aged grip', 'Stamped aluminium', 'Stamped shoulder', 'Pinholes', 'Panel edge']) {
    assert(custom.has(name) && !stock.has(name), name)
  }

  // Only count primitives behind the slider, so a change of finish alone cannot pass.
  function rearVertices({ json }) {
    const shell = json.meshes.find(mesh => mesh.name === 'Slider shell')
    return shell.primitives
      .map(p => json.accessors[p.attributes.POSITION])
      .filter(position => position.max[2] < 0)
      .reduce((sum, position) => sum + position.count, 0)
  }
  assert(rearVertices(white) > 0)
  assert(rearVertices(personal) > rearVertices(white))
})
