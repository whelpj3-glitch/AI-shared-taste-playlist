"""디자인용 3D 그림 렌더. 실행: python scene.py <출력 폴더> [이름 …] (pip install bpy)"""
import math, sys
import bpy
from mathutils import Vector
OUT, ONLY = sys.argv[1], sys.argv[2:]
C = bpy.context

def reset(res=640, samples=96):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = C.scene
    s.render.engine = 'CYCLES'
    p = C.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):
        try:
            p.compute_device_type = kind; p.get_devices()
            for d in p.devices: d.use = True
            s.cycles.device = 'GPU'; break
        except TypeError: pass
    s.cycles.samples = samples; s.cycles.use_denoising = True
    s.render.resolution_x = s.render.resolution_y = res
    s.render.film_transparent = True
    s.render.image_settings.color_mode = 'RGBA'
    s.view_settings.view_transform = 'Khronos PBR Neutral'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .6, .85, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .38
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam)
    cam.location = (0, -11, 2.4); cam.data.lens = 70; aim(cam, (0, 0, 0)); s.camera = cam
    light((-4, -4, 6), 5, 520, (1, .98, .95)); light((5, -1.5, -1.5), 3, 420, (1, .42, .12))
    light((-5, 1, -2), 3, 200, (.25, .75, .85)); light((1.5, 4, 5), 4, 420, (.8, .85, 1))
    light((3.2, -6, 3), 1, 90, (1, 1, 1), 5)

def aim(o, at): o.rotation_euler = (Vector(at) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler()
def light(loc, size, power, color, tall=None):
    d = bpy.data.lights.new('l', 'AREA'); d.energy = power; d.color = color; d.size = size
    if tall: d.shape = 'RECTANGLE'; d.size_y = tall
    o = bpy.data.objects.new('l', d); o.location = loc; C.scene.collection.objects.link(o); aim(o, (0, 0, 0))

def mat(a, b=None, rough=.16, emit=0, metal=0, axis='Z', span=1.0, mid=None):
    """a→b 그라데이션 유광 재질. emit이면 빛나는 재질."""
    m = bpy.data.materials.new('m'); m.use_nodes = True; t = m.node_tree; n = t.nodes['Principled BSDF']
    rgb = lambda c: tuple(((int(c[i:i+2], 16) / 255) ** 2.2) for i in (1, 3, 5)) + (1,)
    n.inputs['Base Color'].default_value = rgb(a); n.inputs['Roughness'].default_value = rough
    n.inputs['Coat Weight'].default_value = 1; n.inputs['Coat Roughness'].default_value = .04; n.inputs['Metallic'].default_value = metal
    if emit:
        n.inputs['Emission Color'].default_value = rgb(a); n.inputs['Emission Strength'].default_value = emit
    if b:
        co, sep, mr, ramp = (t.nodes.new(k) for k in ('ShaderNodeTexCoord', 'ShaderNodeSeparateXYZ', 'ShaderNodeMapRange', 'ShaderNodeValToRGB'))
        mr.inputs[1].default_value, mr.inputs[2].default_value = -span, span
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = rgb(a), rgb(b)
        if mid:
            ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .2, .8
            ramp.color_ramp.elements.new(.5).color = rgb(mid)
        t.links.new(co.outputs['Object'], sep.inputs[0]); t.links.new(sep.outputs[axis], mr.inputs[0])
        t.links.new(mr.outputs[0], ramp.inputs[0]); t.links.new(ramp.outputs[0], n.inputs['Base Color'])
    return m

def done(m, bevel=0, parent=None):
    o = C.object; o.data.materials.append(m)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 8; b.limit_method = 'ANGLE'
    for f in o.data.polygons: f.use_smooth = True
    if bevel: o.modifiers.new('w', 'WEIGHTED_NORMAL').keep_sharp = False
    if parent: o.parent = parent
    return o
def ball(loc, scale, m, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, location=loc)
    C.object.scale = scale if isinstance(scale, tuple) else (scale,) * 3; return done(m, parent=parent)
def ring(loc, R, r, m, rot=(math.pi / 2, 0, 0), parent=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=128, minor_segments=32, location=loc, rotation=rot); return done(m, parent=parent)
def disc(loc, r, d, m, bevel=.05, rot=(math.pi / 2, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=r, depth=d, location=loc, rotation=rot); return done(m, bevel, parent)
def box(loc, size, m, bevel, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); C.object.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False); return done(m, bevel, parent)
def tube(points, r, m, parent=None, radii=None):
    cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 10; cu.resolution_u = 32; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(points) - 1)
    for i, (bp, p) in enumerate(zip(sp.bezier_points, points)):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'; bp.radius = radii[i] if radii else 1
    o = bpy.data.objects.new('t', cu); C.scene.collection.objects.link(o); cu.materials.append(m); o.parent = parent; return o
def pivot(rot=(0, 0, 0)):
    o = bpy.data.objects.new('p', None); C.scene.collection.objects.link(o); o.rotation_euler = [math.radians(v) for v in rot]; return o
def save(name, halo=True):
    s = C.scene; s.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True)
    if halo:  # 빛나는 부분만 따로 렌더해 뒤에서 번지는 빛으로 씀
        lights = [o for o in s.objects if o.type == 'LIGHT']; bg = s.world.node_tree.nodes['Background'].inputs[1]; keep, n = bg.default_value, s.cycles.samples
        for o in lights: o.hide_render = True
        bg.default_value = 0; s.cycles.samples = 24; s.render.filepath = f'{OUT}/{name}.halo.png'; bpy.ops.render.render(write_still=True)
        for o in lights: o.hide_render = False
        bg.default_value = keep; s.cycles.samples = n
    print('saved', name, flush=True)

BLACK, GLOW = '#0b0b10', '#ff4000'
black = lambda: mat(BLACK, rough=.13); glow = lambda s=2.6: mat(GLOW, emit=s)
sunset = lambda axis='Z', span=1.0: mat('#ff7a33', '#0fa3ab', axis=axis, span=span, mid='#ffc9a3')

def headphones():
    p = pivot((6, 0, -28)); pts = [(1.42 * math.cos(a), 0, .35 + 1.55 * math.sin(a)) for a in [math.pi * k / 12 for k in range(13)]]
    tube([(-1.42, 0, -.35)] + pts[::-1] + [(1.42, 0, -.35)], .13, black(), p)
    tube([(x * .93, 0, .35 + (z - .35) * .93) for x, _, z in pts[2:-2]], .15, sunset('X', 1.2), p)
    for s in (-1, 1):
        side = (0, math.pi / 2, 0)
        disc((1.5 * s, 0, -.5), .82, .42, black(), .16, side, p)
        ring((1.72 * s, 0, -.5), .6, .045, glow(), side, p)
        disc((1.72 * s, 0, -.5), .5, .06, sunset('X', .5), .03, side, p)
        ring((1.2 * s, 0, -.5), .58, .24, mat('#f2ece6', rough=.45), side, p)
def people():
    p = pivot((8, 0, 0))
    def one(x, y, k, body, collar=False):
        ball((x, y, .95 * k), .56 * k, body(), p)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, location=(x, y, -.95 * k)); o = C.object; o.scale = (1.0 * k, .72 * k, 1.12 * k)
        bpy.ops.object.transform_apply(location=False, rotation=False)
        for v in o.data.vertices: v.co.z = max(v.co.z, -.3 * k)
        done(body(), .06, p)
        if collar: ring((x, y, .16 * k), .43 * k, .05, glow(), (0, 0, 0), p)
    one(-1.25, .7, .82, lambda: mat('#0f7f86', '#5ad0c6')); one(1.25, .7, .82, lambda: mat('#ff8a4a', '#ffd2ac')); one(0, -.5, 1.06, black, True)
def key():
    p = pivot((10, 38, -24)); m = black()
    ring((0, 0, 1.15), .72, .27, m, parent=p); ring((0, -.25, 1.15), .72, .055, glow(), parent=p); ring((0, .25, 1.15), .72, .055, glow(), parent=p)
    disc((0, 0, -.75), .25, 2.6, sunset('Z', 1.1), .08, (0, 0, 0), p)
    for z, w in ((-1.0, .62), (-1.65, .82)): box((w / 2, 0, z), (w, .38, .38), sunset('X', .6), .1, parent=p)
def record():
    p = pivot((4, 0, -26)); r = p
    box((-.45, .28, 0), (2.7, .2, 2.7), sunset('Z', 1.35), .1, parent=p)
    disc((.55, 0, 0), 1.3, .09, black(), .03, parent=r)
    g = mat('#1c1c26', rough=.25)
    for k in range(7): ring((.55, -.045, 0), .62 + k * .095, .012, g, parent=r)
    ring((.55, -.03, 0), 1.3, .035, glow(), parent=r); disc((.55, -.05, 0), .45, .05, mat('#ffb27a', '#ff7a3c', span=.4), .02, parent=r); disc((.55, -.08, 0), .07, .06, mat('#ffffff'), .02, parent=r)
def note(found=False, p=None):
    p = p or pivot((6, 0, -24)); m = sunset('Z', .9) if found else black(); e = mat('#19d3c5', emit=2) if found else glow()
    for x, z in ((-.95, -1.1), (.95, -.8)):
        o = ball((x, 0, z), (.55, .42, .4), m, p); o.rotation_euler = (0, -.35, 0)
        disc((x + .43, 0, z + 1.2), .105, 2.3, m, .04, (0, 0, 0), p)
    b = box((.43, 0, 1.2), (2.12, .3, .5), m, .1, (0, -.156, 0), p); box((.43, -.16, 1.2), (1.7, .05, .09), e, .02, (0, -.156, 0), p)
def face(n, p=None):
    a, b = [('#2b4fd0', '#6f9bff'), ('#5a63d8', '#a9b4ff'), ('#b48be0', '#f3d9ff'), ('#ff7f2a', '#ffd066'), ('#ff7a1f', '#ffd447')][n]
    p = p or pivot((4, 0, -9)); ball((0, 0, 0), (1.62, 1.5, 1.55), mat(a, b, rough=.2), p); d = mat('#14121c', rough=.08); w = mat('#ffffff', emit=.6)
    S = lambda x, z, off=.0: -1.5 * math.sqrt(max(0, 1 - (x / 1.62) ** 2 - (z / 1.55) ** 2)) - off
    line = lambda pts, r=.075: tube([(x, S(x, z, -.01), z) for x, z in pts], r, d, p)
    for s in (-1, 1):
        if n == 4: line([(s * .55 - .24, .22), (s * .55, .46), (s * .55 + .24, .22)], .085)
        else:
            h = (.27, .27, .24, .27)[n]; ball((s * .55, S(.55, .2, -.04), .2), (.17, .12, h), d, p); ball((s * .55 - .05, S(.55, .3, .09), .31), .05, w, p)
        if n == 0: line([(s * .32, .84), (s * .55, .74), (s * .82, .56)], .055)
        if n == 1: line([(s * .36, .72), (s * .6, .66), (s * .8, .56)], .05)
        if n >= 3: ball((s * 1.0, S(1.0, -.22, -.1), -.24), (.2, .13, .11), mat('#ff6a4d', rough=.45), p).rotation_euler = (0, 0, s * .62)
    if n == 0: line([(-.36, -.68), (-.2, -.5), (0, -.44), (.2, -.5), (.36, -.68)])
    if n == 1: line([(-.3, -.56), (0, -.46), (.3, -.56)])
    if n == 2: line([(-.28, -.48), (0, -.5), (.28, -.48)])
    if n == 3: line([(-.42, -.36), (-.22, -.54), (0, -.6), (.22, -.54), (.42, -.36)])
    if n == 4: ball((0, S(0, -.45, -.12), -.42), (.46, .2, .34), mat('#5a1420', rough=.15), p); ball((0, S(0, -.6, -.0), -.62), (.24, .1, .12), mat('#ff6b6b'), p); ball((0, S(0, -.24, .02), -.2), (.36, .1, .07), mat('#ffffff'), p)
    if n == 0:
        t = mat('#9fe6ff', rough=.03, emit=.25)
        ball((.66, S(.66, -.32, .06), -.36), (.17, .13, .2), t, p); tube([(.66, S(.66, -.3, .06), -.28), (.62, S(.62, .02, .04), .04)], .15, t, p, [1, .08])

def mascot(t=0):
    a = 2 * math.pi * t
    p = pivot((5 + 5 * math.sin(2 * a), 7 * math.sin(a), -16 + 9 * math.sin(a))); p.location.z = .1 * math.cos(2 * a) - .12; face(3, p)
    pts = [(1.72 * math.cos(k), .1, .25 + 1.72 * math.sin(k)) for k in [math.pi * j / 12 for j in range(13)]]
    tube([(-1.72, .1, -.1)] + pts[::-1] + [(1.72, .1, -.1)], .16, black(), p); tube([(x * 1.06, y, .25 + (z - .25) * 1.06) for x, y, z in pts[3:-3]], .1, sunset('X', 1.2), p)
    side = (0, math.pi / 2, 0)
    for s in (-1, 1):
        ring((1.6 * s, .1, -.1), .5, .2, mat('#fff3e8', rough=.45), side, p); disc((1.86 * s, .1, -.1), .72, .36, black(), .15, side, p)
        ring((2.04 * s, .1, -.1), .5, .05, glow(), side, p); disc((2.03 * s, .1, -.1), .42, .06, sunset('Z', .5), .03, side, p)
    # 떠다니는 음표
    for k, (x, y, z, size) in enumerate([(2.02, .6, 1.72, .27), (-2.05, .5, 1.5, .22)]):
        q = pivot((10, 12 * math.sin(a + k * 2), -20)); q.location = (x, y, z + .14 * math.sin(a + k * 2.4)); q.scale = (size,) * 3; note(k == 1, q)

ALL = {'solo': headphones, 'mascot': mascot, 'group': people, 'invite': key, 'share': record, 'note-mine': note, 'note-found': lambda: note(True), **{f'face-{n}': (lambda n=n: face(n)) for n in range(5)}}
for name, build in ALL.items():
    if ONLY and (name not in ONLY or 'loop' in ONLY): continue
    reset()
    if name == 'mascot': C.scene.camera.data.lens = 72
    build(); save(name)

if 'loop' in ONLY:
    first, step, total = (int(v) for v in ONLY[1:4])
    for k in range(first, total, step):
        reset(560, 48); C.scene.camera.data.lens = 72; mascot(k / total); save(f'loop-{k:02d}')
