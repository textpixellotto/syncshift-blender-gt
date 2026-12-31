"""Original abstract slider-crank teaching rig for order 23782 (not fabrication)."""
import math
import bpy

CONTROL_NAMES = ("Phase", "O", "A", "B")
MESH_NAMES = ("ConnectingRod", "CrankArm", "SliderBlock", "PivotPin", "CrankPin", "SliderPin")

def _collection(name, scene):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col

def _role(obj, role):
    obj["gt_role"] = role
    return obj

def _empty(name, xyz, col, role, size=0.10, display='SPHERE'):
    obj = bpy.data.objects.new(name, None)
    col.objects.link(obj)
    obj.location = xyz
    obj.empty_display_type = display
    obj.empty_display_size = size
    return _role(obj, role)

def _material(name, rgba, metallic, roughness):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = rgba
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat

def _mesh(name, verts, faces, col, mat, role):
    mesh = bpy.data.meshes.new(name + "_EditableMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    mesh.materials.append(mat)
    return _role(obj, role)

def _bevel(obj, width, segments=4):
    mod = obj.modifiers.new("Editable soft edge", 'BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(25)
    mod.profile = 0.5
    return mod

def _box(name, xmin, xmax, width, depth, col, mat, role):
    y, z = width/2, depth/2
    verts = [(xmin,-y,-z),(xmax,-y,-z),(xmax,y,-z),(xmin,y,-z),
             (xmin,-y,z),(xmax,-y,z),(xmax,y,z),(xmin,y,z)]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return _mesh(name, verts, faces, col, mat, role)

def _cylinder(name, radius, depth, col, mat, role, sides=40):
    verts = [(radius*math.cos(i*math.tau/sides),radius*math.sin(i*math.tau/sides),z)
             for z in (-depth/2,depth/2) for i in range(sides)]
    faces = [tuple(range(sides-1,-1,-1)),tuple(range(sides,2*sides))]
    faces += [(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)]
    obj = _mesh(name, verts, faces, col, mat, role)
    for poly in obj.data.polygons:
        poly.use_smooth = poly.index >= 2
    return obj

def _parent_local(obj, parent, xyz=(0.0,0.0,0.0)):
    obj.parent = parent
    obj.location = xyz

def _driver(obj, index, expr, phase):
    fc = obj.driver_add("location", index)
    drv = fc.driver
    drv.type = 'SCRIPTED'
    variable = drv.variables.new()
    variable.name = "p"
    variable.type = 'SINGLE_PROP'
    variable.targets[0].id_type = 'OBJECT'
    variable.targets[0].id = phase
    variable.targets[0].data_path = '["Phase"]'
    drv.expression = expr
    return fc

def _linear_fcurves(obj):
    action = obj.animation_data.action
    # Blender 4.5 single-slot compatibility interface, with layered-action fallback.
    curves = []
    if hasattr(action, "fcurves"):
        curves = list(action.fcurves)
    if not curves:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    curves.extend(bag.fcurves)
    return curves

def _location_track(obj, origin, aim):
    copy = obj.constraints.new('COPY_LOCATION')
    copy.name = "Follow pivot location"
    copy.target = origin
    copy.target_space = 'WORLD'
    copy.owner_space = 'WORLD'
    copy.use_x = copy.use_y = copy.use_z = True
    copy.use_offset = False
    track = obj.constraints.new('DAMPED_TRACK')
    track.name = "Aim local +X at target"
    track.target = aim
    track.track_axis = 'TRACK_X'
    return copy, track

def build_rig():
    """Build one native editable demonstration in the active clean scene."""
    scene = bpy.context.scene
    existing = [n for n in CONTROL_NAMES + MESH_NAMES if bpy.data.objects.get(n)]
    if existing:
        raise RuntimeError("Clean scene required; existing rig name(s): " + ", ".join(existing))
    scene.frame_start = 1
    scene.frame_end = 121
    scene.render.fps = 30
    scene.render.fps_base = 1.0
    controls = _collection("GT_Rig_Controls", scene)
    core = _collection("GT_Rig_Core", scene)

    phase = _empty("Phase", (0.0,0.0,0.7), controls, "phase_control", 0.38, 'CIRCLE')
    phase["Phase"] = 0.0
    phase.id_properties_ui("Phase").update(
        description="Abstract teaching phase in radians. Keyframed linearly; reversible.",
        min=-math.tau*2, max=math.tau*2, soft_min=-math.tau, soft_max=math.tau)
    phase.keyframe_insert(data_path='["Phase"]', frame=1, group="Phase control")
    phase["Phase"] = math.tau
    phase.keyframe_insert(data_path='["Phase"]', frame=121, group="Phase control")
    phase.animation_data.action.name = "Phase_0_to_2pi_Linear"
    fcurves = [fc for fc in _linear_fcurves(phase) if fc.data_path == '["Phase"]']
    if len(fcurves) != 1:
        raise RuntimeError("Expected one native Phase animation curve")
    for key in fcurves[0].keyframe_points:
        key.interpolation = 'LINEAR'
    fcurves[0].update()

    o = _empty("O", (0.0,0.0,0.7), controls, "pivot_origin")
    a = _empty("A", (1.0,0.0,0.7), controls, "crank_point")
    b = _empty("B", (4.0,0.0,0.7), controls, "slider_point")
    _driver(a, 0, "cos(p)", phase)
    _driver(a, 1, "sin(p)", phase)
    # Equivalent to cos(theta)+sqrt(9-sin(theta)^2); allowed native simple expression.
    _driver(b, 0, "cos(p)+sqrt(9-sin(p)*sin(p))", phase)

    crank_mat = _material("Rig_Crank_Teal",(0.045,0.30,0.32,1),0.38,0.34)
    rod_mat = _material("Rig_Rod_Copper",(0.58,0.23,0.095,1),0.50,0.30)
    pin_mat = _material("Rig_Pins_Brass",(0.64,0.46,0.14,1),0.63,0.27)
    slider_mat = _material("Rig_Slider_Blue",(0.075,0.23,0.47,1),0.34,0.37)

    # Lengths are abstract scene-unit animation parameters, not manufacturing dimensions.
    # Unmodified beam points lie at local x=0 and x=3, with the origin at A.
    rod = _box("ConnectingRod",0.0,3.0,0.22,0.14,core,rod_mat,"connecting_rod")
    _bevel(rod,0.045,4)
    _location_track(rod,a,b)
    rod["nominal_local_length"] = 3.0
    rod["local_tip_axis"] = "+X"

    crank = _box("CrankArm",0.0,1.0,0.26,0.14,core,crank_mat,"crank_arm")
    # A slight z offset is intentionally not imposed: all three mathematical pivots are z=.7.
    _bevel(crank,0.05,4)
    _location_track(crank,o,a)
    crank["nominal_local_length"] = 1.0

    slider = _box("SliderBlock",-0.44,0.44,0.72,0.30,core,slider_mat,"slider_body")
    _bevel(slider,0.075,4)
    # Keep the editable slider object origin exactly at mathematical marker B.
    # Offset its mesh vertices, not its parent transform, for the visual support below the pin.
    for vertex in slider.data.vertices:
        vertex.co.z -= 0.12
    slider.data.update()
    _parent_local(slider,b)

    pivot_pin = _cylinder("PivotPin",0.22,0.34,core,pin_mat,"pivot_pin")
    _bevel(pivot_pin,0.024,3)
    _parent_local(pivot_pin,o)
    crank_pin = _cylinder("CrankPin",0.15,0.31,core,pin_mat,"crank_pin")
    _bevel(crank_pin,0.023,3)
    _parent_local(crank_pin,a)
    slider_pin = _cylinder("SliderPin",0.15,0.31,core,pin_mat,"slider_pin")
    _bevel(slider_pin,0.023,3)
    _parent_local(slider_pin,b)

    scene.frame_set(1)
    bpy.context.view_layer.update()
    return {"phase":phase,"O":o,"A":a,"B":b,"rod":rod,"crank":crank,"slider":slider,
            "pivot_pin":pivot_pin,"crank_pin":crank_pin,"slider_pin":slider_pin,
            "controls_collection":controls,"core_collection":core}
