"""Build the PSP Go exterior model in a new, empty background scene."""

import itertools
import math as m
from math import cos, pi, sin
from pathlib import Path

import bpy as b
from mathutils import Matrix, Vector

src = Path(__file__).resolve().parent
out = src.parent / "public" / "models"
out.mkdir(parents=True, exist_ok=True)
if not b.app.background:
    raise RuntimeError(
        "Run the generator in background mode to keep your open scene intact."
    )


def part_section(name):
    sections.append((name, set(s.objects)))


def mat(name, c, metal=0, r=0.28, coat=0.0):
    a = b.data.materials.new(name)
    if not a.use_nodes:
        a.use_nodes = True
    p = a.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*c, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = r
    p.inputs["Coat Weight"].default_value = coat
    a.diffuse_color = (*c, 1)
    a.metallic = metal
    a.roughness = r
    return a


def mount(o, pa, x, y, z, ma=None, be=0, rot=0):
    o.parent = pa
    o.location = (x, y, z)
    o.rotation_euler.z = rot
    if ma:
        o.data.materials.append(ma)
    if be > 0:
        mod = o.modifiers.new("edge", "BEVEL")
        mod.width = be
        mod.segments = 1 if be < 0.01 else 3
        o.modifiers.new("normals", "WEIGHTED_NORMAL")
    return o


def transform(x, y, z, rx=0, ry=0, rz=0):
    a = b.data.objects.new("local", None)
    s.collection.objects.link(a)
    a.location = (x, y, z)
    a.rotation_euler = tuple(m.radians(v) for v in (rx, ry, rz))
    return a


def solid(pa, points, dep, x, y, z, ma, be, rot=0):
    pts = list(points)
    n = len(pts)
    mesh = b.data.meshes.new("body")
    mesh.from_pydata(
        [(u, v, d) for d in (-dep / 2, dep / 2) for u, v in pts],
        [],
        [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
        + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)],
    )
    obj = b.data.objects.new("part", mesh)
    s.collection.objects.link(obj)
    return mount(obj, pa, x, y, z, ma, be, rot)


def panel(pa, w, h, r, dep, z, ma, x=0, y=0, be=None, rot=0):
    pts = []
    steps = 1 if r < 0.008 else 3 if r < 0.02 else 6
    for j in range(4):
        for i in range(steps + 1):
            a = pi / 2 * (j + i / steps)
            pts.append(
                (
                    (w / 2 - r) * (1 if j in [0, 3] else -1) + r * cos(a),
                    (h / 2 - r) * (1 if j < 2 else -1) + r * sin(a),
                )
            )
    obj = solid(
        pa, pts, dep, x, y, z, ma, be if be is not None else min(dep * 0.32, 0.042), rot
    )
    return obj


def disc(pa, x, y, z, r, h, ma, be=0):
    b.ops.mesh.primitive_cylinder_add(
        vertices=32 if r < 0.12 else 96, radius=r, depth=h
    )
    return mount(b.context.object, pa, x, y, z, ma, be)


def torus(pa, x, y, z, r, t, ma):
    b.ops.mesh.primitive_torus_add(
        major_segments=96, minor_segments=4, major_radius=r, minor_radius=t
    )
    b.ops.object.shade_smooth()
    return mount(b.context.object, pa, x, y, z, ma)


def typ(pa, x, y, z, t, size, ma, stretch=1):
    b.ops.object.text_add()
    o = b.context.object
    o.data.body = t
    o.data.align_x = "CENTER"
    o.data.align_y = "CENTER"
    o.data.size = size
    o.data.resolution_u = 5
    o.scale.x = stretch
    return mount(o, pa, x, y, z + 0.0006, ma)


def rod(pa, x1, y1, x2, y2, z, th, ma):
    return panel(
        pa,
        m.hypot(x2 - x1, y2 - y1) + th,
        th,
        th * 0.48,
        th * 0.25,
        z,
        ma,
        (x1 + x2) / 2,
        (y1 + y2) / 2,
        0,
        m.atan2(y2 - y1, x2 - x1),
    )


def corners(pts, radius):
    # Blend sharp changes in tangent at the ends of the bowed sides.
    join = []
    for i, p in enumerate(pts):
        v = Vector(p)
        incoming = Vector(pts[i - 1]) - v
        outgoing = Vector(pts[(i + 1) % len(pts)]) - v
        if (
            incoming.length > 0.01
            and outgoing.length > 0.01
            and incoming.normalized().dot(outgoing.normalized()) > -0.947
            and max(incoming.length, outgoing.length) > 2
        ):
            join.append(i)
    omit = set()
    joins = {}
    for idx in join:
        u = Vector(pts[idx])
        bb = []
        for side in (-1, 1):
            n = (idx + side) % len(pts)
            while (Vector(pts[n]) - u).length < radius:
                omit.add(n)
                n = (n + side) % len(pts)
            bb.append(u + (Vector(pts[n]) - u).normalized() * radius)
        a, c = bb
        joins[idx] = [
            tuple(a * (1 - t) ** 2 + u * (2 * (1 - t) * t) + c * t * t)
            for t in (j / 18 for j in range(19))
        ]
    return [v for i, p in enumerate(pts) if i not in omit for v in joins.get(i, [p])]


def shell(w, h, t, d, y, z, ma, be):
    pts = []
    for j in [1, -1]:
        for i in range(101):
            v = i / 50 - 1
            pts.append(
                (
                    j * (w / 2 - t * (1 - (1 - 0.55 * v * v) ** 0.5) / (1 - 0.45**0.5)),
                    j * h * 0.5 * v,
                )
            )
    return solid(pa, corners(pts, 0.132 if y < 0 else 0.097), d, 0, y, z, ma, be)


def cut(mesh, body):
    b.context.view_layer.update()
    mod = mesh.modifiers.new("Bore", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = body
    mod.solver = "EXACT"
    b.context.view_layer.objects.active = mesh
    b.ops.object.modifier_apply(modifier=mod.name)
    b.data.objects.remove(body, do_unlink=True)


def turn(rad, x, y, ma, steps=128):
    v = []
    f = []
    for j in range(len(rad)):
        r, z = rad[j]
        for i in range(steps):
            a = 2 * pi * i / steps
            v.append((r * cos(a), r * sin(a), z))
            k = j * steps
            l = ((j + 1) % len(rad)) * steps
            f.append((k + i, k + (i + 1) % steps, l + (i + 1) % steps, l + i))
    mesh = b.data.meshes.new("turn")
    mesh.from_pydata(v, [], f)
    obj = b.data.objects.new("revolved", mesh)
    s.collection.objects.link(obj)
    for poly in mesh.polygons:
        poly.use_smooth = True
    return mount(obj, pa, x, y, 0, ma)


def bevel(mesh, n):
    mod = mesh.modifiers.new("edge", "BEVEL")
    mod.width = n
    mod.segments = 2
    mod.angle_limit = 0.62
    mesh.modifiers.new("finish", "WEIGHTED_NORMAL")


def decal(file, x, y, z, width, material):
    old = set(s.objects)
    b.ops.import_curve.svg(filepath=str(src / file))
    b.context.view_layer.update()
    added = [o for o in s.objects if o not in old]
    sampled = [o.matrix_world @ Vector(u) for o in added for u in o.bound_box]
    l = min(p.x for p in sampled)
    r = max(p.x for p in sampled)
    bot = min(p.y for p in sampled)
    top = max(p.y for p in sampled)
    for o in added:
        k = width / (r - l)
        o.name = Path(file).stem
        o.parent = pa
        o.location = (
            x + (o.location.x - (l + r) * 0.5) * k,
            y + (o.location.y - (bot + top) * 0.5) * k,
            z,
        )
        o.scale *= k
        o.data.materials.clear()
        o.data.materials.append(material)
        o.data.resolution_u = 10


def stipple(ma, scale, strength, dist):
    nd = ma.node_tree
    noise = nd.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 2.3
    bump = nd.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = dist
    nd.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    bsdf = next(o for o in nd.nodes if o.type == "BSDF_PRINCIPLED")
    nd.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def geometry(name, points, faces, x, y, z, material, angle=0):
    me = b.data.meshes.new(name)
    me.from_pydata(points, [], faces)
    me.update()
    o = b.data.objects.new(name, me)
    s.collection.objects.link(o)
    return mount(o, pa, x, y, z, material, rot=angle)


def inlay(name, perimeter, hole, x, y, z, mat, angle=0):
    n = len(perimeter)
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return geometry(
        name, [(u, v, 0) for u, v in perimeter + hole], faces, x, y, z, mat, angle
    )


def stamp(name, outline, x, y, z, mat, angle=0):
    return geometry(
        name,
        [(u, v, 0) for u, v in outline],
        [tuple(range(len(outline)))],
        x,
        y,
        z,
        mat,
        angle,
    )


def circle(r, n=96, offset=0):
    return [
        (r * cos(2 * pi * j / n + offset), r * sin(2 * pi * j / n + offset))
        for j in range(n)
    ]


def loft(name, sections, x, y, ma, cap=None, angle=0):
    n = len(sections[0][1])
    pts = []
    faces = []
    for ix, (z, outline) in enumerate(sections):
        assert len(outline) == n
        pts += [(u, v, z) for u, v in outline]
        if ix:
            for j in range(n):
                k = (ix - 1) * n
                faces.append((k + j, k + (j + 1) % n, k + (j + 1) % n + n, k + n + j))
    end = len(pts)
    faces.extend([tuple(reversed(range(n))), tuple(range(end - n, end))])
    o = geometry(name, pts, faces, x, y, 0, ma, angle)
    for i in range(len(faces) - 2):
        o.data.polygons[i].use_smooth = True
    if cap:
        o.data.materials.append(cap)
        o.data.polygons[-1].material_index = 1
    return o


def radial(name, slices, x, y, ma, cap=None, n=96):
    return loft(name, [(z, circle(r, n)) for r, z in slices], x, y, ma, cap)


def round_poly(points, amount, steps=9):
    path = []
    for i, p in enumerate(points):
        center = Vector(p)
        dist = amount[i] if isinstance(amount, tuple) else amount
        a = center + (Vector(points[i - 1]) - center).normalized() * dist
        c = (
            center
            + (Vector(points[(i + 1) % len(points)]) - center).normalized() * dist
        )
        for k in range(steps + 1):
            t = k / steps
            path.append(tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * center + t * t * c))
    return path


def key_shape(d):
    # The arc at the outer edge is concentric with the machined seat.
    r = 0.724 + d
    w = 0.195 + d
    tip = 0.186 - 1.414214 * d
    shoulder = 0.383 - 0.414214 * d
    path = [(tip, 0), (shoulder, -w)]
    # Each curved end is tangent to the circular outer profile and to both flat sides.
    q = 0.037 + d
    a = m.asin((w - q) / (r - q))
    cx = (r - q) * cos(a)
    low = [
        (cx + q * cos(t), -w + q + q * sin(t))
        for t in [-pi / 2 + (pi / 2 - a) * k / 11 for k in range(12)]
    ]
    outline = (
        low
        + [
            (r * cos(t), r * sin(t))
            for t in [-a + 2 * a * k / 19 for k in range(1, 19)]
        ]
        + [(x, -y) for x, y in reversed(low)]
    )
    path.extend(outline)
    path.append((shoulder, w))
    result = []
    for i, v in enumerate(path):
        if i in (0, 1, len(path) - 1):
            amt = (0.044 + 0.86 * d) if i == 0 else 0.046 + 0.414 * d
            pp = round_poly([path[i - 1], v, path[(i + 1) % len(path)]], amt, 10)[11:22]
            result.extend(pp)
        else:
            result.append(v)
    return result


def crown(r, z):
    return [
        (r + 0.012, z - 0.074),
        (r + 0.011, z - 0.052),
        (r + 0.007, z - 0.035),
        (r, z - 0.022),
        (r - 0.007, z - 0.013),
        (r - 0.016, z - 0.006),
        (r - 0.026, z - 0.0015),
        (r - 0.034, z),
    ]


def controls():
    sides = mat("Keys | clear piano black", (0.003, 0.003, 0.0035), 0.05, 0.17, 0.48)
    face = mat("Keys | under glass", (0.019, 0.019, 0.02), 0.09, 0.345, 0.115)
    symbols = mat("Silk-screen | warm grey", (0.54, 0.54, 0.548), 0.18, 0.365)
    seat = mat("Lower plate | graphite", (0.017, 0.017, 0.018), 0.12, 0.455, 0.05)
    if white:
        sides = mat("Clear silver key edges", (0.329, 0.371, 0.401), 0.63, 0.18, 0.79)
        face = mat("Frosted white key faces", (0.737, 0.767, 0.783), 0.08, 0.255, 0.5)
        symbols = mat("Key legends", (0.073, 0.084, 0.093), 0.21, 0.38)
        seat = mat("Pearl key seat", (0.69, 0.711, 0.731), 0.106, 0.371, 0.17)
    stipple(seat, 310, 0.09, 0.003)
    for x in [-2.265, 2.265]:
        cy = -2.027
        disc(pa, x, cy, 0.142, 0.956, 0.023, black, 0.006)
        turn(
            [
                (0.943, 0.151),
                (0.943, 0.165),
                (0.941, 0.17),
                (0.937, 0.172),
                (0.809, 0.172),
                (0.804, 0.171),
                (0.8, 0.166),
                (0.8, 0.15),
            ],
            x,
            cy,
            ringMetal,
            192,
        )
        for rr in [0.817, 0.926]:
            torus(pa, x, cy, 0.172, rr, 0.0006, satin)
        disc(pa, x, cy, 0.155, 0.8, 0.034, seat, 0.007)
    for i, direction in enumerate(["right", "up", "left", "down"]):
        a = i * pi / 2
        x, y = -2.265, -2.027
        loft(
            "D-pad | " + direction + " socket",
            [
                (0.167, key_shape(0.054)),
                (0.174, key_shape(0.050)),
                (0.18, key_shape(0.04)),
            ],
            x,
            y,
            smoke if white else deep,
            angle=a,
        )
        loft(
            "D-pad | " + direction,
            [
                (z, key_shape(d))
                for d, z in [
                    (0.047, 0.172),
                    (0.046, 0.194),
                    (0.042, 0.216),
                    (0.036, 0.235),
                    (0.03, 0.246),
                    (0.019, 0.253),
                    (0.01, 0.257),
                    (0, 0.258),
                ]
            ],
            x,
            y,
            sides,
            face,
            a,
        )
        inlay(
            "D-pad | " + direction + " glyph",
            [(0.647, 0), (0.566, 0.081), (0.566, -0.081)],
            [(0.6276, 0), (0.5797, 0.0479), (0.5797, -0.0479)],
            x,
            y,
            0.2586,
            symbols,
            a,
        )
        x = 2.265 + 0.508 * cos(a)
        y = -2.027 + 0.508 * sin(a)
        radial(
            "Key | socket",
            [(0.269, 0.166), (0.266, 0.174), (0.26, 0.177)],
            x,
            y,
            smoke if white else deep,
        )
        radial(
            "Key | " + ["circle", "triangle", "square", "cross"][i],
            crown(0.236, 0.252),
            x,
            y,
            sides,
            face,
        )
        z = 0.2526
        if i == 0:
            inlay("Circle", circle(0.087), circle(0.066), x, y, z, symbols)
        elif i == 1:
            tri = lambda r: [
                (0, r),
                (-r * 0.8660254, -0.5 * r),
                (r * 0.8660254, -0.5 * r),
            ]
            inlay("Triangle", tri(0.111), tri(0.070), x, y - 0.008, z, symbols)
        elif i == 2:
            square = lambda r: [(r, r), (-r, r), (-r, -r), (r, -r)]
            inlay("Square", square(0.076), square(0.055), x, y, z, symbols)
        else:
            r = 0.093
            q = 0.0108
            stamp(
                "Cross",
                [
                    (r, q),
                    (q, q),
                    (q, r),
                    (-q, r),
                    (-q, q),
                    (-r, q),
                    (-r, -q),
                    (-q, -q),
                    (-q, -r),
                    (q, -r),
                    (q, -q),
                    (r, -q),
                ],
                x,
                y,
                z,
                symbols,
                pi / 4,
            )
    part_section("Analog stick")
    # Analog pad. There is a cavity around the stick rather than stacked discs.
    x, y = -0.712, -2.421
    radial(
        "Analog | collar",
        [
            (0.504, 0.133),
            (0.499, 0.136),
            (0.49, 0.138),
            (0.467, 0.144),
            (0.45, 0.15),
            (0.425, 0.158),
            (0.38, 0.155),
            (0.333, 0.15),
            (0.308, 0.138),
        ],
        x,
        y,
        w,
    )
    disc(pa, x, y, 0.141, 0.312, 0.014, smoke if white else deep, 0.002)
    radial(
        "Analog | grip",
        [
            (0.263, 0.14),
            (0.273, 0.183),
            (0.272, 0.203),
            (0.268, 0.209),
            (0.264, 0.213),
            (0.25, 0.215),
        ],
        x,
        y,
        rubber,
    )
    # Raised diagonal knurl cut into the top of the thumb rest.
    points = []
    faces = []
    for j in range(-19, 20):
        for i in range(-12, 13):
            u = 0.036 * i + (0.018 if j % 2 else 0)
            v = 0.018 * j
            if u * u + v * v > 0.0599:
                continue
            n = len(points)
            points.extend(
                [
                    (u, v + 0.01795, 0),
                    (u - 0.01795, v, 0),
                    (u, v - 0.01795, 0),
                    (u + 0.01795, v, 0),
                    (u, v, 0.016),
                ]
            )
            for k in range(4):
                faces.append((n + k, n + (k + 1) % 4, n + 4))
    geometry(
        "Analog | knurl",
        points,
        faces,
        x,
        y,
        0.2146,
        rubber if white else mat("Moulded rubber", (0.021, 0.021, 0.022), 0.23, 0.33),
    )

    part_section("Select and Start")
    # SELECT / START are inset in one circular surround
    x = 0.712
    disc(pa, x, y, 0.135, 0.516, 0.024, smoke if white else deep, 0.004)
    radial(
        "Menu | base",
        [(0.49, 0.141), (0.49, 0.15), (0.485, 0.158), (0.477, 0.163)],
        x,
        y,
        seat,
    )

    def half(r, t):
        a = m.asin(t / r)
        return round_poly(
            [
                (r * cos(a + (pi - 2 * a) * k / 52), r * sin(a + (pi - 2 * a) * k / 52))
                for k in range(53)
            ],
            0.007,
            2,
        )

    for sg, word in [(1, "SELECT"), (-1, "START")]:
        rot = 0 if sg == 1 else pi
        loft(
            word + " | well",
            [(0.16, half(0.349, 0.038)), (0.164, half(0.344, 0.043))],
            x,
            y,
            sides,
            angle=rot,
        )
        loft(
            word,
            [
                (0.163, half(0.333, 0.05)),
                (0.173, half(0.331, 0.051)),
                (0.18, half(0.326, 0.056)),
                (0.182, half(0.32, 0.058)),
            ],
            x,
            y,
            sides,
            seat,
            rot,
        )
        typ(pa, x, y + 0.158 * sg, 0.1828, word, 0.128, symbols)
    panel(pa, 0.193, 0.085, 0.04, 0.016, 0.193, piano, x=0, y=-3.003)
    panel(pa, 0.129, 0.053, 0.025, 0.02, 0.194, gun, x=0, y=-3.003)


def limit_bevel(obj, amt=0.012):
    mo = obj.modifiers.new("Fitted edges", "BEVEL")
    mo.width = amt
    mo.segments = 1 if amt < 0.01 else 3
    mo.limit_method = "ANGLE"
    mo.angle_limit = 0.62
    mo = obj.modifiers.new("Normals", "WEIGHTED_NORMAL")
    mo.keep_sharp = True


def underside():
    # Rear grip, moulded rear cover and the four black screw wells.
    rear = shell(8.036, 4.104, 0.882, 0.44, -1.188, -0.264, piano, 0)
    for x in (-2.88, 2.88):
        for y in (0.491, -2.8):
            if y < 0:
                x = m.copysign(3.018, x)
            cut(rear, disc(pa, x, y, -0.485, 0.1, 0.152, black))
            disc(pa, x, y, -0.441, 0.086, 0.055, gun, 0.006)
            disc(pa, x, y, -0.462, 0.063, 0.029, satin, 0.008)
            for a in [0.21, pi / 2 + 0.21]:
                panel(pa, 0.088, 0.015, 0.006, 0.003, -0.4778, black, x=x, y=y, rot=a)
    limit_bevel(rear, 0.073)
    # The two grip inserts run parallel to the shell.
    for side in (-1, 1):
        for offset, width, d, ma in [
            (0, 0.174, -0.48, w if white else black),
            (0, 0.135, -0.498, grip),
        ]:
            points = []
            for sign in [1, -1]:
                angle = 0.595
                for j in range(81):
                    a = sign * angle * (1 - 2 * j / 80)
                    r = 2.69 + width * sign
                    points.append((side * (r * cos(a) + 0.11), r * sin(a)))
                a = -sign * angle
                for j in range(1, 23):
                    t = a + (0 if sign == 1 else pi) - pi * j / 23
                    points.append(
                        (
                            side * (2.69 * cos(a) + 0.11 + width * cos(t)),
                            2.69 * sin(a) + width * sin(t),
                        )
                    )
            if side > 0:
                points.reverse()
            solid(pa, points, 0.056, 0, -1.147, d, ma, 0.024)


def edge_print(backface):
    # The long axis of each inscription follows the bow of the back cover.
    # Work in the rear view, with the local +Y of each glyph pointing out.
    for side, text, center, width in (
        (-1, "HOLD", -1.981, 0.418),
        (1, "WIRELESS", -2.014, 0.72),
    ):
        radius = 2.052

        def rim(y, radius=radius):
            h = (y + 1.188) / radius
            return 4.018 - 0.882 * (1 - m.sqrt(1 - 0.55 * h * h)) / (1 - m.sqrt(0.45))

        legend = typ(backface, 0, 0, 0.4858, text, 0.096, ink if white else letter)
        legend.name = text
        b.context.view_layer.update()
        mesh = b.data.meshes.new_from_object(
            legend.evaluated_get(b.context.evaluated_depsgraph_get())
        )
        right = max(v.co.x for v in mesh.vertices)
        left = min(v.co.x for v in mesh.vertices)
        factor = width / (right - left)

        def project(u, v, center=center, side=side):
            y = center - side * u * 0.95
            tilt = m.atan((rim(y + 0.001) - rim(y - 0.001)) / 0.002)
            return side * (rim(y) - 0.15 + v * cos(tilt)), y - v * sin(tilt)

        for v in mesh.vertices:
            u = factor * (v.co.x - (right + left) * 0.5)
            v.co.x, v.co.y = project(u, v.co.y)
        if side < 0:
            arrow = [
                project(-width * 0.5 + dx, dy)
                for dx, dy in ((-0.144, 0), (-0.035, -0.028), (-0.035, 0.028))
            ]
            a = stamp("Hold direction", arrow, 0, 0, 0.4864, ink if white else letter)
            a.parent = backface
        b.data.objects.remove(legend, do_unlink=True)
        ob = b.data.objects.new(text, mesh)
        s.collection.objects.link(ob)
        mount(ob, backface, 0, 0, 0.4864)


def rear_marks():
    backface = transform(0, 0, 0)
    backface.parent = pa
    backface.rotation_euler.y = pi
    before = set(s.objects)
    decal("Sony_logo.svg", 0, 0.52, 0.486, 0.992, ink)
    insignia(-1.03, 0.487, 2.05, ink)
    for label in set(s.objects) - before:
        label.parent = backface
    edge_print(backface)


def insignia(y, z, scale, ma):
    # Continuous planar PSP mark, including the square corners.
    side = [
        (-0.18, 0.107),
        (-0.18, 0.085),
        (0.16, 0.085),
        (0.16, 0.011),
        (-0.18, 0.011),
        (-0.18, -0.107),
        (-0.158, -0.107),
        (-0.158, -0.011),
        (0.182, -0.011),
        (0.182, 0.107),
    ]
    mid = [
        (-0.18, -0.107),
        (0.011, -0.107),
        (0.011, 0.085),
        (0.18, 0.085),
        (0.18, 0.107),
        (-0.011, 0.107),
        (-0.011, -0.085),
        (-0.18, -0.085),
    ]
    for j, pp in enumerate([side, mid, side]):
        if j != 1:
            pp = list(reversed(pp))
        stamp(
            "PSP | printed mark",
            [(x * scale, w * scale) for x, w in pp],
            0.424 * (j - 1) * scale,
            y,
            z,
            ma,
        )


def port_outline(delta):
    a = 0.543 + delta
    t = 0.121 + delta
    return round_poly(
        [
            (-a, t * 0.93),
            (-a, -0.065 - delta),
            (-a + 0.083, -t),
            (a - 0.083, -t),
            (a, -0.065 - delta),
            (a, t * 0.93),
        ],
        0.019,
    )


def strap_eyelet(frame):
    # A flat inner wall and a round outside follow the bottom-left casing.
    x, y = -3.417, -2.945
    a = m.atan2(-0.62, -0.785)

    def contour(inset):
        r = 0.224 + inset
        theta = m.acos((0.046 - inset) / r)
        arc = [
            (r * cos(t), r * sin(t))
            for t in (a - theta + 2 * theta * i / 46 for i in range(47))
        ]
        path = []
        for i, v in enumerate(arc):
            if i == 0 or i == len(arc) - 1:
                path.extend(
                    round_poly([arc[i - 1], v, arc[(i + 1) % len(arc)]], 0.013, 5)[6:12]
                )
            else:
                path.append(v)
        return path

    cut(frame, solid(pa, contour(0), 0.64, x, y, -0.045, satin, 0))
    assert frame.data.polygons, "Eyelet boolean failed"
    n = len(contour(0))
    # A dark recessed channel separates the thin polished lip from the casting.
    for label, finish, start, end, raised in [
        ("Eyelet | channel", gun, 0.008, 0.067, 0.0007),
        ("Eyelet | polished lip", chrome, 0.019, 0.058, 0.007),
    ]:
        sections = [
            (start, 0.0001),
            (start + 0.005, raised),
            (end - 0.005, raised),
            (end, 0.0001),
        ]
        vertices = [(u, v, -0.22 - z) for k, z in sections for u, v in contour(k)]
        faces = []
        for k in range(len(sections) - 1):
            for i in range(n):
                u = k * n + i
                v = k * n + (i + 1) % n
                faces.append((u, v, v + n, u + n))
        obj = geometry(label, vertices, faces, x, y, 0, finish)
        for f in obj.data.polygons:
            f.use_smooth = True


def connectors(frame):
    def bore_headphone():
        n = disc(pa, -1.37, -3.202, -0.158, 0.181, 0.48, black)
        n.rotation_euler.x = pi / 2
        return n

    def bore_usb():
        n = solid(pa, port_outline(0.019), 0.48, 0.962, -3.202, -0.147, black, 0)
        n.rotation_euler.x = pi / 2
        return n

    # Stepped lower edge fills out beneath the connectors.
    ledge = [
        (-2.39, 0.06),
        (-2.39, -0.186),
        (-2.24, -0.191),
        (-2.105, -0.232),
        (-1.91, -0.359),
        (-1.79, -0.415),
        (-1.65, -0.443),
        (1.65, -0.443),
        (1.79, -0.415),
        (1.91, -0.359),
        (2.105, -0.232),
        (2.24, -0.191),
        (2.39, -0.186),
        (2.39, 0.06),
    ]
    insert = solid(pa, round_poly(ledge, 0.062), 0.423, 0, -3.084, 0, satin, 0)
    insert.rotation_euler.x = pi / 2
    for obj in [frame, insert]:
        cut(obj, bore_headphone())
        cut(obj, bore_usb())
    limit_bevel(insert, 0.014)
    # Recessed black socket and interior annulus.
    n = turn(
        [
            (0.18, -0.04),
            (0.183, 0.066),
            (0.181, 0.082),
            (0.173, 0.084),
            (0.159, 0.066),
            (0.137, 0.060),
            (0.125, 0.053),
            (0.125, -0.04),
        ],
        -1.37,
        -3.189,
        gun,
    )
    n.rotation_euler.x = pi / 2
    n.location.z = -0.158
    n = disc(pa, -1.37, -3.176, -0.158, 0.159, 0.02, deep)
    n.rotation_euler.x = pi / 2
    n = inlay(
        "USB | bevel",
        port_outline(0.012),
        port_outline(-0.014),
        0.962,
        -3.266,
        -0.147,
        chrome,
    )
    n.rotation_euler.x = pi / 2
    n = solid(pa, port_outline(0.016), 0.14, 0.962, -3.151, -0.147, deep, 0.005)
    n.rotation_euler.x = pi / 2
    panel(pa, 0.841, 0.092, 0.012, 0.026, -0.175, gun, 0.962, -3.211)
    for i in range(18):
        panel(
            pa,
            0.017,
            0.041,
            0.002,
            0.006,
            -0.158,
            chrome,
            x=0.962 + (i - 8.5) * 0.043,
            y=-3.242,
        )
    for x in [-2.814, 2.814]:
        n = panel(pa, 0.009, 0.256, 0.004, 0.008, -0.042, gun, x=x, y=-3.292)
        n.rotation_euler.x = pi / 2
    # Headphone symbol
    mark = transform(-1.673, -3.298, -0.121, 90, 0, 0)
    mark.parent = pa
    for i in range(26):
        a0 = i * pi / 26
        a1 = (i + 1) * pi / 26
        rod(
            mark,
            0.071 * cos(a0),
            0.071 * sin(a0),
            0.071 * cos(a1),
            0.071 * sin(a1),
            0,
            0.009,
            ink,
        )
    for j in [-1, 1]:
        panel(mark, 0.028, 0.052, 0.009, 0.003, 0, ink, j * 0.059, -0.015)


def shoulder(sign, alloy):
    # A continuous profile runs over the corner and down the side of the case.
    # Sections are perpendicular to the local tangent, including the end caps.
    path = [(1.775, 1.131, 0), (3.006, 1.131, 0)]
    bend = 0.913
    radius = 0.378
    for i in range(1, 21):
        a = i * bend / 20
        path.append((3.006 + radius * sin(a), 1.131 - radius * (1 - cos(a)), a))
    x0, y0, a0 = path[-1]
    for i in range(1, 12):
        a = a0 + i * 0.012
        path.append((x0 + 2.67 * (sin(a) - sin(a0)), y0 + 2.67 * (cos(a) - cos(a0)), a))

    def band(label, width, offset, depth, material):
        sections = []
        for end, points in [(-1, [path[0]]), (0, path), (1, [path[-1]])]:
            if end:
                cap = range(9, 0, -1) if end < 0 else range(1, 10)
                steps = [(points[0], k * pi / 20) for k in cap]
            else:
                steps = [(p, 0) for p in points]
            for (x, y, a), phase in steps:
                ds = end * 0.105 * sin(phase)
                row = []
                for i in range(24):
                    t = 2 * pi * i / 24
                    dz = width * m.copysign(abs(cos(t)) ** 0.50, cos(t)) * cos(phase)
                    h = offset + depth * m.copysign(abs(sin(t)) ** 0.50, sin(t))
                    h -= 0.049 * (1 - cos(phase))
                    row.append(
                        (
                            sign * (x + ds * cos(a) + h * sin(a)),
                            y - ds * sin(a) + h * cos(a),
                            -0.116 + dz,
                        )
                    )
                sections.append(row)
        faces = []
        n = len(row)
        for k in range(len(sections) - 1):
            for i in range(n):
                u, v = k * n + i, k * n + (i + 1) % n
                faces.append((u, u + n, v + n, v))
        last = n * (len(sections) - 1)
        faces.extend([tuple(range(n)), tuple(reversed(range(last, last + n)))])
        if sign < 0:
            faces = [f[::-1] for f in faces]
        ob = geometry(
            label,
            list(itertools.chain.from_iterable(sections)),
            faces,
            0,
            0,
            0,
            material,
        )
        for f in ob.data.polygons:
            f.use_smooth = True

    name = "L" if sign < 0 else "R"
    band(
        name + " | gasket",
        0.245,
        -0.141,
        0.099,
        mat(name + " | shoulder underside", (0.142, 0.16, 0.17), 0.61, 0.305, 0.14),
    )
    band(name + " | shoulder", 0.227, -0.026, 0.058, alloy)


def top_controls():
    alloy = mat("Shoulder chrome", (0.66, 0.64, 0.62), 0.93, 0.205, 0.23)
    keys = mat("Silver keys", (0.47, 0.51, 0.55), 0.63, 0.26)
    face = transform(0, 1.052, -0.105, -90, 0, 0)
    face.name = "Top edge"
    face.parent = pa
    panel(face, 3.47, 0.541, 0.065, 0.188, -0.094, satin, be=0.018)
    # The center of the rocker dips below its two ends.
    panel(face, 1.226, 0.274, 0.135, 0.022, -0.008, gun)
    rocker = panel(face, 1.197, 0.239, 0.119, 0.089, -0.001, keys, be=0.013)
    # Subdivide across the flat center, then bend the profile with a lattice of slices.
    import bmesh

    bm = bmesh.new()
    bm.from_mesh(rocker.data)
    for i in range(-10, 11):
        bmesh.ops.bisect_plane(
            bm,
            geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
            plane_co=(i * 0.042, 0, 0),
            plane_no=(1, 0, 0),
            dist=1e-6,
        )
    for v in bm.verts:
        v.co.z -= 0.022 * (1 - min(1, abs(v.co.x) / 0.333) ** 2) ** 2
    bm.to_mesh(rocker.data)
    bm.free()
    rocker.name = "Volume rocker"
    typ(face, 0, 0, 0.032, "VOL", 0.107, smoke, stretch=1.09)
    for sign in (-1, 1):
        shoulder(sign, alloy)
        x = sign * 0.468
        rod(face, x - 0.045, 0, x + 0.045, 0, 0.0441, 0.011, ink)
        if sign == 1:
            rod(face, x, -0.045, x, 0.045, 0.0442, 0.011, ink)
        # Countersunk cross-head screws flank the rocker.
        x = sign * 0.864
        disc(face, x, 0, 0.001, 0.109, 0.007, gun, 0.003)
        disc(face, x, 0, 0.005, 0.095, 0.009, chrome, 0.004)
        disc(face, x, 0, 0.010, 0.086, 0.016, keys, 0.007)
        for a in (0.255, 0.255 + pi / 2):
            panel(face, 0.116, 0.023, 0.005, 0.002, 0.0185, black, x=x, rot=a)
        x = sign * 1.308
        panel(face, 0.434, 0.263, 0.130, 0.018, -0.005, gun, x=x)
        panel(face, 0.411, 0.235, 0.117, 0.07, 0.001, keys, x=x, be=0.015)
        if sign < 0:
            panel(face, 0.136, 0.093, 0.026, 0.002, 0.0363, ink, x=x)
            panel(face, 0.116, 0.073, 0.018, 0.002, 0.0369, keys, x=x)
        else:
            rod(face, x + 0.009, -0.031, x + 0.009, 0.052, 0.0368, 0.013, ink)
            rod(face, x + 0.009, 0.052, x + 0.04, 0.028, 0.0368, 0.013, ink)
            note = disc(face, x - 0.01, -0.037, 0.037, 0.026, 0.002, ink)
            note.scale.y = 0.78
        # The letters are embossed on the chrome, close to the inner ends.
        key = typ(
            face, sign * 1.942, 0.008, 0.111, "L" if sign < 0 else "R", 0.188, alloy
        )
        key.data.extrude = 0.008
        key.data.bevel_depth = 0.0025
        key.data.bevel_resolution = 2
        panel(face, 0.009, 0.115, 0.004, 0.003, -0.038, gun, x=2.16 * sign, y=-0.206)

    for sg in (-1, 1):
        # Small light pipe set flush into the rim
        panel(pa, 0.105, 0.064, 0.03, 0.008, 0.131, smoke, x=sg * 4.039, y=-1.05)

        # Follow the casing curvature with a cover on the left, power switch on the right.
        def casing(y):
            return 4.11 - 0.91 * (1 - m.sqrt(1 - 0.55 * ((y + 1.14) / 2.1525) ** 2)) / (
                1 - m.sqrt(0.45)
            )

        def flank(name, ya, yb, zt, zb, dx, material, bevel, sg=sg):
            vv = []
            ff = []
            steps = max(1, round((yb - ya) * 19))
            for j in range(steps + 1):
                y = ya + (yb - ya) * j / steps
                x = casing(y)
                for d, z in ((-0.027, zb), (-0.027, zt), (dx, zt), (dx, zb)):
                    vv.append((sg * (x + d), y, z))
                if j:
                    for k in range(4):
                        a = (j - 1) * 4 + k
                        c = (j - 1) * 4 + (k + 1) % 4
                        ff.append((a, c, c + 4, a + 4))
            ff.extend([(3, 2, 1, 0), tuple(range(steps * 4, steps * 4 + 4))])
            if sg < 0:
                ff = [tuple(reversed(f)) for f in ff]
            item = geometry(name, vv, ff, 0, 0, 0, material)
            limit_bevel(item, bevel)

        if sg < 0:
            flank(
                "Memory Stick Micro | seam",
                -0.934,
                0.402,
                0.088,
                -0.184,
                0.006,
                gun,
                0.004,
            )
            flank(
                "Memory Stick Micro | lid",
                -0.92,
                0.388,
                0.082,
                -0.176,
                0.011,
                satin,
                0.007,
            )
        name = "WLAN" if sg < 0 else "Power"
        flank(name + " | recess", -2.35, -1.395, 0.061, -0.147, 0.004, smoke, 0.003)
        flank(name + " | switch", -2.24, -1.646, 0.047, -0.136, 0.032, satin, 0.017)
        for j in range(3):
            y = -2.105 + 0.085 * j
            flank(name + " | grip", y, y + 0.032, -0.003, -0.088, 0.041, chrome, 0.008)


def stamped_insert():
    # The die leaves three staggered rows underneath the adhesive label.
    # Work in the local orientation of the back panel so that left is negative X.
    back = transform(0, 0, 0, 0, 180, 0)
    back.parent = pa
    back.name = "Uncovered stampings"
    metal = mat("Stamped aluminium", (0.476, 0.458, 0.403), 0.57, 0.352, 0.09)
    groove = mat("Stamped shoulder", (0.179, 0.157, 0.128), 0.63, 0.347, 0.11)
    inside = mat("Pinholes", (0.034, 0.026, 0.015), 0.15, 0.62)
    edge = mat("Panel edge", (0.334, 0.322, 0.293), 0.56, 0.395, 0.13)
    # The panel and the perimeter lip sit on the back of the display.
    panel(back, 4.77, 1.33, 0.142, 0.017, -0.133, edge, 0, 1.933, be=0.007)
    panel(back, 4.733, 1.294, 0.129, 0.012, -0.122, metal, 0, 1.933, be=0.005)

    def form(x, y, notch=False, hole=False):
        # Four stepped annuli and a flat centre. The visible faces point out.
        n = 48 if notch else 28
        profile = [
            (0.112, 0),
            (0.105, 0.0015),
            (0.098, 0.006),
            (0.092, 0.012),
            (0.087, 0.0128),
        ]
        if hole:
            profile = [(0.026, 0), (0.021, 0.001), (0.018, 0.0015)]
        points = []
        faces = []
        for k, (radius, h) in enumerate(profile):
            for i in range(n):
                theta = 2 * pi * i / n
                r = radius
                if notch:
                    d = (theta - 4.087 + pi) % (2 * pi) - pi
                    if abs(d) < 0.604:
                        r -= (
                            0.032 * (1 - abs(d / 0.604) ** 1.85) ** 2 * min(1, k * 0.68)
                        )
                points.append((r * cos(theta), r * sin(theta), h))
                if k:
                    a = (k - 1) * n + i
                    b = (k - 1) * n + (i + 1) % n
                    faces.append((a, b, b + n, a + n))
        faces.append(tuple(range(len(points) - n, len(points))))
        name = "Pinhole" if hole else ("Dimple with nick" if notch else "Dimple")
        ob = geometry(name, points, faces, x, y, -0.1156, metal)
        ob.parent = back
        ob.data.materials.append(groove)
        ob.data.materials.append(inside)
        for i, p in enumerate(ob.data.polygons[:-1]):
            p.use_smooth = True
            if i < 2 * n:
                p.material_index = 1
        if hole:
            ob.data.polygons[-1].material_index = 2

    for j, count in enumerate((15, 14, 15)):
        for i in range(count):
            form(0.31 * (i - (count - 1) / 2), 2.212 - j * 0.279, notch=(i == j == 0))
    for yy in (2.013, 1.853):
        form(-2.234, yy, hole=True)


def slider_panel():
    # Recessed rails and the stamped backing of the moving display.
    for x in (-2.73, 2.73):
        panel(pa, 0.068, 2.083, 0.019, 0.009, 0.202, gun, x, 2.05)
        panel(pa, 0.033, 2.07, 0.012, 0.014, 0.196, chrome, x, 2.049)
    for x, y in [
        (-2.976, 2.729),
        (2.976, 2.729),
        (-2.248, 2.897),
        (0, 2.897),
        (2.248, 2.897),
    ]:
        disc(pa, x, y, 0.197, 0.095, 0.023, gun, 0.006)
        disc(pa, x, y, 0.188, 0.071, 0.02, satin, 0.008)
        for a in [0.21, pi / 2 + 0.21]:
            panel(pa, 0.102, 0.016, 0.006, 0.003, 0.177, black, x=x, y=y, rot=a)
    panel(pa, 4.97, 1.525, 0.19, 0.075, 0.174, satin, 0, 1.93, be=0.035)
    if personal:
        stamped_insert()
        return
    plate = mat("Metal | etched label", (0.426, 0.426, 0.433), 0.34, 0.53)
    panel(pa, 4.65, 1.23, 0.059, 0.006, 0.134, plate, 0, 1.924)
    tag = transform(0, 0, 0)
    tag.parent = pa
    tag.rotation_euler.y = pi
    before = set(s.objects)
    decal("Sony_logo.svg", -1.819, 2.347, -0.129, 0.716, ink)
    typ(tag, -0.87, 2.345, -0.129, "PSP-N1000", 0.142, ink)
    typ(tag, 1.182, 2.345, -0.129, "PSP® (PlayStation®Portable)", 0.153, ink)
    panel(tag, 4.29, 0.009, 0.004, 0.002, -0.129, ink, 0, 2.216)
    typ(tag, 0, 1.911, -0.129, "Sony Computer Entertainment Inc.", 0.128, ink)

    for label in set(s.objects) - before:
        label.parent = tag


def homekey(r):
    a = m.asin(0.012 / r)
    arc = [
        (r * cos(t), r * sin(t))
        for t in [(-pi / 2 - a) + (pi + 2 * a) * i / 70 for i in range(71)]
    ]
    return round_poly(
        arc
        + [
            (-0.012 - 0.024 * (1 - (i / 15) ** 2), i / 15 * r)
            for i in range(14, -15, -1)
        ],
        0.005,
        2,
    )


# Regenerate all three versions with identical world coordinates and screen UVs.
for filename, nameplate in [
    ("psp-go", "Piano Black"),
    ("psp-go-white", "Pearl White"),
    ("psp-go-personal", "Personal"),
]:
    white = filename != "psp-go"
    personal = filename == "psp-go-personal"
    b.ops.wm.read_factory_settings(use_empty=True)
    s = b.context.scene
    s.name = nameplate
    s.world = b.data.worlds.new("Studio")
    b.context.preferences.filepaths.save_version = 0
    sections = []

    chrome = mat("satin aluminum", (0.48, 0.49, 0.5), 0.95, 0.25)
    smoke = mat("Indicator surround", (0.08, 0.091, 0.11), 0.47, 0.31)
    black = mat("Black plastic", (0.003, 0.004, 0.006), 0.04, 0.4)
    ink = mat("Printed legends", (0.125, 0.124, 0.135), 0.13, 0.38)

    w = mat("anodized graphite", (0.014, 0.014, 0.015), 0.175, 0.47, 0.035)
    piano = mat("piano black", (0.004, 0.004, 0.006), 0.26, 0.19, 0.5)
    trim = mat("glass", (0.007, 0.007, 0.008), 0.18, 0.245, 0.35)

    gun = mat("d-pad", (0.018, 0.018, 0.020), 0.18, 0.315, 0.16)
    s.world.color = (0.088, 0.09, 0.112)
    letter = mat("white ink", (0.455, 0.455, 0.467), 0.2, 0.405)

    satin = mat("satin magnesium metal", (0.51, 0.525, 0.55), 0.46, 0.33, 0.23)
    deep = mat("Speaker cavity", (0.00025, 0.00026, 0.00035), 0, 0.8)
    lens = mat("Indicator resin", (0.067, 0.07, 0.081), 0.25, 0.27, 0.25)
    rubber = mat("Black stick", (0.011, 0.011, 0.014), 0.125, 0.495, 0.04)
    if white:
        w = mat("Pearl deck", (0.716, 0.745, 0.78), 0.12, 0.32, 0.28)
        piano = mat("Pearl shell", (0.853, 0.871, 0.895), 0.072, 0.2, 0.44)
        trim = mat("Pearl bezel", (0.799, 0.82, 0.849), 0.1, 0.23, 0.47)
        rubber = mat(
            "Analog stick",
            (0.598, 0.517, 0.362) if personal else (0.63, 0.642, 0.65),
            0.027,
            0.47,
            0.02,
        )
        cap = mat("Frosted acrylic", (0.592, 0.636, 0.644), 0.19, 0.24, 0.31)
        ringMetal = mat("Brushed aluminium", (0.46, 0.484, 0.504), 0.76, 0.36, 0.15)
        grip = (
            mat("Aged grip", (0.56, 0.214, 0.029), 0.05, 0.354, 0.22)
            if personal
            else mat("Silicone", (0.63, 0.649, 0.658), 0.012, 0.436, 0.06)
        )
    else:
        cap = gun
        grip = mat("Black grip", (0.013, 0.014, 0.017), 0.056, 0.411, 0.08)
        ringMetal = mat("Brushed aluminium", (0.76, 0.76, 0.76), 0.68, 0.37, 0.1)
    bezel_ink = ink if white else letter

    for ma in [satin, gun, rubber, grip, w, ringMetal]:
        stipple(ma, 230, 0.16, 0.002)
    stipple(trim, 270, 0.022, 0.0008)

    pa = transform(0, 0, 0)

    part_section("Rear shell")
    underside()

    part_section("Rear printing")
    rear_marks()

    part_section("Metal rim")
    # Rounded eyelet integrated in the metal frame
    pts = []
    for j in [1, -1]:
        for i in range(101):
            v = i / 50 - 1
            pts.append(
                (
                    j
                    * (4.11 - 0.91 * (1 - (1 - 0.55 * v * v) ** 0.5) / (1 - 0.45**0.5)),
                    j * 2.1525 * v,
                )
            )
    pts = pts[:184]
    pts.extend(
        [
            (-3.77, -1.387),
            (-3.738, -1.449),
            (-3.731, -1.503),
            (-3.745, -1.557),
            (-3.766, -1.636),
            (-3.785, -1.722),
        ]
    )
    pts.extend(
        [
            (
                -3.413 + 0.373 * cos(pi + pi / 2 * i / 30),
                -1.780 + 0.373 * sin(pi + pi / 2 * i / 30),
            )
            for i in range(31)
        ]
    )
    frame = solid(pa, corners(pts, 0.19), 0.35, 0, -1.14, -0.045, satin, 0)
    strap_eyelet(frame)

    part_section("Ports")
    connectors(frame)
    assert frame.data.polygons, "Metal frame booleans failed"
    limit_bevel(frame, 0.03)

    part_section("Control deck")
    shell(8.008, 4.228, 0.875, 0.034, -1.14, 0.126, piano, 0.011)
    deck = shell(7.965, 4.192, 0.875, 0.075, -1.14, 0.154, w, 0)
    for x in [-2.265, 2.265, -0.712, 0.712]:
        isKey = abs(x) > 1
        sizes = (
            [(0.93, 0.08), (0.93, 0.153), (0.944, 0.158), (1.16, 0.1945), (1.16, 0.26)]
            if isKey
            else [
                (0.487, 0.08),
                (0.487, 0.145),
                (0.504, 0.151),
                (0.598, 0.194),
                (0.598, 0.255),
            ]
        )
        cut(
            deck,
            radial("Seat milling", sizes, x, -2.027 if isKey else -2.421, w, n=256),
        )
    # Keep the highlights concentric up to each intersection of the milled wells.
    deck.data.update()
    normals = []
    for p in deck.data.polygons:
        nz = p.normal.z
        p.use_smooth = True
        for idx in p.vertices:
            v = deck.data.vertices[idx].co + deck.location
            if 0.87 < nz < 0.99999:
                r, cy, k = (
                    (2.265, -2.027, 0.0365 / 0.216)
                    if nz > 0.96
                    else (0.712, -2.421, 0.043 / 0.094)
                )
                normal = (
                    Vector((m.copysign(r, v.x) - v.x, cy - v.y, 0)).normalized() * k
                )
                normal.z = 1
                normals.append(tuple(normal.normalized()))
            else:
                normals.append(tuple(p.normal))
    deck.data.normals_split_custom_set(normals)

    part_section("Shoulders and switches")
    top_controls()

    part_section("Key clusters")
    controls()
    base = pa
    pa = transform(0, 0, 0)
    slider = pa

    part_section("Upper shell")
    # Upper sliding display
    shell(7.51, 3.98, 0.812, 0.199, 1.17, 0.304, satin, 0.065)

    part_section("Slider rails")
    slider_panel()

    part_section("Sliding case")
    shell(7.78, 4.113, 0.85, 0.225, 1.17, 0.429, w if white else black, 0.08)
    shell(7.89, 4.191, 0.85, 0.364, 1.17, 0.595, piano, 0.105)
    face = shell(7.774, 4.095, 0.827, 0.112, 1.17, 0.755, trim, 0)

    part_section("Speakers")
    for sg in (-1, 1):
        for i in range(4):
            angle = i * pi / 2
            x = sg * 3.303 + 0.108 * cos(angle)
            y = 1.896 + 0.108 * sin(angle)
            cut(face, disc(pa, x, y, 0.785, 0.069, 0.32, black))
            turn(
                [
                    (0.079, 0.776),
                    (0.072, 0.810),
                    (0.069, 0.812),
                    (0.065, 0.81),
                    (0.061, 0.804),
                    (0.058, 0.793),
                    (0.058, 0.764),
                ],
                x,
                y,
                piano,
                56,
            )
            disc(pa, x, y, 0.776, 0.0587, 0.006, deep, 0.002)
            for j in range(-3, 4):
                h = m.sqrt(0.056**2 - (j * 0.014) ** 2)
                rod(pa, x + j * 0.014, y - h, x + j * 0.014, y + h, 0.781, 0.0034, gun)
    bevel(face, 0.016)

    part_section("Display glass")
    panel(pa, 5.711, 3.53, 0.066, 0.023, 0.811, smoke, x=0, y=1.155, be=0.009)
    panel(pa, 5.68, 3.507, 0.056, 0.021, 0.822, black, x=0, y=1.155, be=0.007)
    screen = panel(
        pa,
        5.439,
        3.082,
        0.028,
        0.004,
        0.836,
        mat("Display", (0.005, 0.007, 0.012), 0.1, 0.24, 0.15),
        x=0,
        y=1.27,
        be=0,
    )
    screen.name = screen.data.name = "Display"
    uv = screen.data.uv_layers.new()
    for loop in screen.data.loops:
        v = screen.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (v.x / 5.439 + 0.5, v.y / 3.082 + 0.5)

    part_section("Bezel markings")
    decal("Sony_logo.svg", 0, 3.049, 0.816, 0.863, bezel_ink)
    insignia(-0.433, 0.839, 1, letter)

    part_section("Status lights")
    for sg in (-1, 1):
        for width, h, z, ma in [
            (0.214, 0.142, 0.815, piano),
            (0.181, 0.116, 0.823, gun),
            (0.154, 0.097, 0.832, lens),
        ]:
            panel(pa, width, h, h * 0.493, 0.026, z, ma, x=sg * 3.41, y=2.432, be=0.012)
        if sg == 1:
            mark = disc(pa, 3.179, 2.43, 0.816, 0.089, 0.003, bezel_ink)
            mark.scale.x = 0.791
            # Flat printed shapes keep the tiny edges free of contact shadows.
            stamp(
                "Bluetooth | stem",
                [(-0.005, -0.071), (0.005, -0.061), (0.005, 0.061), (-0.005, 0.071)],
                3.179,
                2.43,
                0.818,
                piano if white else black,
            )
            for sign in (-1, 1):
                zig = [
                    (-0.038, 0.031),
                    (-0.031, 0.038),
                    (0.04, -0.033),
                    (-0.005, -0.074),
                    (-0.005, -0.06),
                    (0.025, -0.033),
                ]
                stamp(
                    "Bluetooth | loop",
                    [(u, sign * v) for u, v in (zig if sign < 0 else reversed(zig))],
                    3.179,
                    2.43,
                    0.8183,
                    piano if white else black,
                )
        else:
            stamp(
                "Wireless | dot",
                [(-0.022, -0.022), (0.022, -0.022), (0.022, 0.022), (-0.022, 0.022)],
                -3.238,
                2.39,
                0.818,
                bezel_ink,
            )
            for j in range(3):
                r = 0.051 + 0.033 * j
                outline = [
                    (
                        (r + sign * 0.010) * cos(i * pi / 96),
                        (r + sign * 0.010) * sin(i * pi / 96),
                    )
                    for sign in (1, -1)
                    for i in (range(49) if sign == 1 else range(48, -1, -1))
                ]
                stamp("Wireless | arc", outline, -3.238, 2.39, 0.818, bezel_ink)

    part_section("Home")

    loft(
        "Home | polished surround",
        [
            (z, homekey(r))
            for z, r in [
                (0.798, 0.327),
                (0.818, 0.323),
                (0.84, 0.319),
                (0.86, 0.306),
                (0.868, 0.296),
                (0.871, 0.284),
                (0.865, 0.272),
            ]
        ],
        -3.604,
        0.235,
        cap if white else piano,
        angle=0.306,
    )
    loft(
        "Home | top",
        [(0.864, homekey(0.269)), (0.872, homekey(0.260)), (0.874, homekey(0.253))],
        -3.601,
        0.235,
        chrome if white else piano,
        cap,
        0.306,
    )
    decal("PlayStation_logo.svg", -3.487, 0.258, 0.875, 0.206, bezel_ink)

    # Convert the working dimensions to metres. Blender front view uses -Y.
    sx, sy, sz = 0.128 / 8.22, 0.069 / 4.305, 0.0165 / 1.401
    screen.scale = (0.991, 0.991 * sx / sy, 1)
    s.unit_settings.system = "METRIC"
    s.unit_settings.length_unit = "MILLIMETERS"
    for node, name in [(base, "Base"), (slider, "Slider")]:
        node.name = name
        node.rotation_euler.x = pi / 2
        node.scale = (sx, sy, sz)
        node.location = (0, 0.1745 * sz, 0.0135 * sy)
        node.empty_display_size = 0.65
    part_section("Done")
    for (label, before), (_, after) in itertools.pairwise(sections):
        collection = b.data.collections.new(label)
        s.collection.children.link(collection)
        for ob in sorted(after - before, key=lambda x: x.name):
            if ob in {base, slider}:
                continue
            for source in list(ob.users_collection):
                source.objects.unlink(ob)
            collection.objects.link(ob)
            if ob.name.split(".")[0] in (
                "part",
                "Cylinder",
                "Torus",
                "revolved",
                "local",
                "Text",
            ):
                ob.name = (
                    ob.data.body
                    if ob.type == "FONT"
                    else label
                    + " "
                    + (ob.active_material.name if ob.active_material else "group")
                )
    for col in list(b.data.collections):
        if not col.objects:
            b.data.collections.remove(col)
    s.render.filepath = f"//{filename}.png"
    b.context.view_layer.update()
    b.ops.object.select_all(action="DESELECT")
    b.context.view_layer.objects.active = None
    for ui in b.data.screens:
        for area in ui.areas:
            if area.type == "FILE_BROWSER" and area.spaces.active.params:
                # Factory workspaces otherwise record the local home directory.
                params = area.spaces.active.params
                params.directory = b"/" * len(params.directory)
                params.directory = b"//"
            if area.type == "VIEW_3D":
                view = area.spaces.active
                view.clip_start = 0.0002
                view.clip_end = 8
                view.overlay.show_overlays = False
                view.shading.color_type = "MATERIAL"
                view.shading.show_cavity = True
                view.region_3d.view_distance = 0.23
                view.region_3d.view_rotation = (
                    Matrix.Rotation(0.25, 4, "Z") @ Matrix.Rotation(1.13, 4, "X")
                ).to_quaternion()
                view.region_3d.view_perspective = "PERSP"
    b.data.orphans_purge(do_recursive=True)
    b.ops.wm.save_as_mainfile(filepath=str(out / f"{filename}.blend"), compress=True)

    # Bake the two independent assemblies into a small set of glTF draw calls.
    b.context.view_layer.update()
    depsgraph = b.context.evaluated_depsgraph_get()
    bake = {}
    for node in (base, slider):
        selected = []
        for ob in node.children_recursive:
            if ob.type == "EMPTY":
                continue
            evaluated = ob.evaluated_get(depsgraph)
            mesh = b.data.meshes.new_from_object(evaluated, depsgraph=depsgraph)
            mesh.transform(ob.matrix_world)
            if ob != screen:
                for layer in list(mesh.uv_layers):
                    mesh.uv_layers.remove(layer)
            selected.append((ob == screen, mesh))
        bake[node.name] = selected
    for ob in list(s.objects):
        b.data.objects.remove(ob, do_unlink=True)

    for name, meshes in bake.items():
        root = transform(0, 0, 0)
        root.name = name
        b.ops.object.select_all(action="DESELECT")
        for is_display, mesh in meshes:
            ob = b.data.objects.new("Display" if is_display else name + " shell", mesh)
            s.collection.objects.link(ob)
            ob.parent = root
            if not is_display:
                ob.select_set(True)
                b.context.view_layer.objects.active = ob
        b.ops.object.join()
        b.context.object.name = name + " shell"
        b.context.object.data.name = name + " shell"
    b.data.orphans_purge(do_recursive=True)
    b.data.objects["Display"].data.name = "Display"
    for ma in b.data.materials:
        for shader in list(ma.node_tree.nodes):
            if shader.type in ("BUMP", "TEX_NOISE"):
                ma.node_tree.nodes.remove(shader)
    b.ops.export_scene.gltf(
        filepath=str(out / f"{filename}.glb"),
        export_format="GLB",
        export_animations=False,
        export_lights=False,
        export_cameras=False,
    )
