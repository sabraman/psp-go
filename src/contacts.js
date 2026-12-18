import { DepthTexture, MeshBasicMaterial, Vector2, WebGLRenderTarget } from 'three'

// One depth pass keeps the contact shadows attached to the buttons, rails and
// moving screen. All lengths are in metres, like the source meshes.
export function contactLighting(renderer, scene, camera) {
  const size = new Vector2()
  const depth = new WebGLRenderTarget(1, 1, { depthTexture: new DepthTexture(1, 1) })
  const occluder = new MeshBasicMaterial({ colorWrite: false })
  const projection = new Vector2()
  const params = {
    depthMap: { value: depth.depthTexture },
    screenSize: { value: size },
    lens: { value: projection },
    planes: { value: new Vector2(camera.near, camera.far) }
  }
  function apply(root) {
    const materials = new Set()
    root.traverse(({material}) => {
      if (material?.isMeshStandardMaterial) materials.add(material)
    })
    for (const material of materials) {
      const pearl = material.name.startsWith('Pearl ')
      material.customProgramCacheKey = () => pearl ? 'pearl' : 'regular'
      material.onBeforeCompile = shader => {
        Object.assign(shader.uniforms, params)
        if (pearl) {
          shader.vertexShader = 'varying vec3 localPos;\n' + shader.vertexShader
            .replace('#include <begin_vertex>', '#include <begin_vertex>\nlocalPos = position;')
        }
        shader.fragmentShader = (pearl ? 'varying vec3 localPos;\n' : '') + shadows + shader.fragmentShader
          .replace('#include <opaque_fragment>', [
            pearl ? flakes : '',
            'outgoingLight *= shadeContact(vViewPosition, normal);',
            '#include <opaque_fragment>'
          ].join('\n'))
      }
    }
  }
  function render() {
    renderer.getDrawingBufferSize(size)
    depth.setSize(size.x, size.y)
    projection.set(camera.projectionMatrix.elements[0], camera.projectionMatrix.elements[5])
    renderer.setRenderTarget(depth)
    scene.overrideMaterial = occluder
    renderer.render(scene, camera)
    scene.overrideMaterial = null
    renderer.setRenderTarget(null)
    renderer.render(scene, camera)
  }
  return { apply, render }
}

const shadows = /* glsl */ `
uniform sampler2D depthMap;
uniform vec2 screenSize, lens, planes;

float shadeContact(vec3 at, vec3 norm) {
  vec2 uv = gl_FragCoord.xy / screenSize;
  float angle = 6.283185 * fract(52.982 * fract(dot(gl_FragCoord.xy, vec2(.06711056,.00583715))));
  vec2 axis = vec2(cos(angle), sin(angle));
  float blocked = 0.;
  float pixel = at.z * 2. / (screenSize.y * lens.y);
  for (int i = 0; i < 16; ++i) {
    float t = (float(i)+.5) / 16.;
    float radius = max(1.35*pixel, .0001) + .0036*t*t;
    vec2 shift = axis * radius * lens / (2.*at.z);
    float depth = texture2D(depthMap, uv + shift).x;
    float z = planes.x * planes.y / (planes.y - depth*(planes.y-planes.x));
    vec3 delta = at * (1.-z/at.z) + vec3(shift * 2.*z / lens, 0.);
    float d = max(length(delta), .00001);
    float horizon = (dot(norm,delta) - .000017 - .14*pixel) / d;
    blocked += max(horizon-.025, 0.) * (1. - smoothstep(.0012,.006,d));
    axis = mat2(-.73737,.67549,-.67549,-.73737) * axis;
  }
  return max(.21, 1.-blocked*(2.15/16.));
}
`

// A fixed grain under the clear coat. Fade flakes finer than the pixel grid.
const flakes = /* glsl */ `
  vec3 flake = localPos * 5800.;
  float size = max(length(dFdx(flake)),length(dFdy(flake)));
  vec3 cell = fract(floor(flake) * vec3(.1031, .1030, .0973));
  cell += dot(cell, cell.yxz + 33.33);
  float magic = fract((cell.x + cell.y) * cell.z);
  float sparkle = smoothstep(.89, .996, magic) * (1.-smoothstep(.48, 1.5, size));
  float facing = dot(normalize(vViewPosition), normal);
  outgoingLight += sparkle * (.08+.48*pow(max(facing,0.),6.));
`
