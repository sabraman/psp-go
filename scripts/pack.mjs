import assert from 'node:assert/strict'
import { readFileSync, writeFileSync } from 'node:fs'
import { MeshoptEncoder } from 'meshoptimizer'

const extension = 'EXT_meshopt_compression'
const models = new URL('../public/models/', import.meta.url)

await MeshoptEncoder.ready
for (const suffix of ['', '-white', '-personal']) {
  pack(`psp-go${suffix}.glb`, `view${suffix}.glb`)
}

function pack(input, output) {
  const source = readFileSync(new URL(input, models))
  const jsonEnd = 20 + source.readUInt32LE(12)
  const gltf = JSON.parse(source.subarray(20, jsonEnd))
  const binary = source.subarray(jsonEnd + 8)

  // The Blender export uses one tightly packed view per accessor.
  assert.equal(gltf.buffers.length, 1)
  assert.equal(gltf.bufferViews.length, gltf.accessors.length)
  assert(gltf.meshes.every(mesh => mesh.primitives.every(p => (p.mode ?? 4) === 4)))
  const chunks = []
  let offset = 0
  for (const { bufferView, count, byteOffset = 0 } of gltf.accessors) {
    const view = gltf.bufferViews[bufferView]
    assert(view.buffer === 0 && !byteOffset && !view.byteStride)
    const start = view.byteOffset ?? 0
    const data = binary.subarray(start, start + view.byteLength)
    const byteStride = data.length / count
    const mode = view.target === 34963 ? 'TRIANGLES' : 'ATTRIBUTES'
    const encoded = MeshoptEncoder.encodeGltfBuffer(data, count, byteStride, mode, 0)
    view.buffer = 1
    view.extensions = {
      [extension]: { buffer: 0, byteOffset: offset, byteLength: encoded.length, byteStride, count, mode },
    }
    const padding = Buffer.alloc((-encoded.length) & 3)
    chunks.push(encoded, padding)
    offset += encoded.length + padding.length
  }

  // Buffer 1 describes the decoded layout. Only buffer 0 ships in the BIN chunk.
  gltf.buffers = [
    { byteLength: offset },
    { byteLength: binary.length, extensions: { [extension]: { fallback: true } } },
  ]
  gltf.extensionsUsed = [...(gltf.extensionsUsed ?? []), extension]
  gltf.extensionsRequired = [...(gltf.extensionsRequired ?? []), extension]

  const json = Buffer.from(JSON.stringify(gltf))
  const spaces = Buffer.alloc((-json.length) & 3, 0x20)
  const jsonSize = json.length + spaces.length
  const header = Buffer.from(source.subarray(0, 20))
  header.writeUInt32LE(28 + jsonSize + offset, 8)
  header.writeUInt32LE(jsonSize, 12)
  const binHeader = Buffer.alloc(8)
  binHeader.writeUInt32LE(offset)
  binHeader.write('BIN', 4)
  const result = Buffer.concat([header, json, spaces, binHeader, ...chunks])
  writeFileSync(new URL(output, models), result)
  console.log(`${input} ${source.length} bytes → ${output} ${result.length} bytes`)
}
