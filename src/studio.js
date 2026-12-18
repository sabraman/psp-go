import {
  Color, DoubleSide, Mesh, MeshBasicMaterial, PlaneGeometry, PMREMGenerator, Scene
} from 'three'

export function studio(renderer) {
  const room = new Scene()
  room.background = new Color(.165, .165, .19)
  const plane = new PlaneGeometry()
  function card(x, y, z, width, height, intensity, rgb = 0xffffff, tilt = 0) {
    const material = new MeshBasicMaterial({ color: new Color(rgb).multiplyScalar(intensity), side: DoubleSide })
    const light = new Mesh(plane, material)
    light.scale.set(width, height, 1)
    light.position.set(x, y, z)
    light.lookAt(0, 0, 0)
    light.rotateZ(tilt)
    room.add(light)
  }
  card(-3.9, 4.4, 4, 1.1, 6, 1.65, 0xe9efff, -.55)
  card(-3, 4.3, 4, 1, 6, .39, 0xe9efff, -.55)
  card(0, -1.5, 6, 8, 1.2, .75, 0xeadfff)
  card(-5, 4, -.4, 4.5, 1.8, 4)
  card(4, 2, 4, .75, 5, 1.7, 0xe9efff)
  card(2.5, 5, -2, 5, 1.3, 9.5)
  card(-6, -1, 0, .7, 6, 8)
  card(5, 0, -4, 2, 7, 6, 0xff4788)
  card(-3, -3, -4, 5, 1.8, 5, 0xff275f)
  card(1, -6, 2, 6, .75, 4)
  const pmrem = new PMREMGenerator(renderer)
  const env = pmrem.fromScene(room, 0, .1, 20, { size: 256 }).texture
  pmrem.dispose()
  plane.dispose()
  room.children.forEach(child => child.material.dispose())
  return env
}
