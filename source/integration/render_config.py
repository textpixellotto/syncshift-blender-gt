"""Original studio setup for the abstract SyncShift educational GT.
No external asset, camera script handler, background audio, or business rig edits."""
import bpy
from mathutils import Vector

def aim(obj, location):
    obj.rotation_euler=(Vector(location)-obj.location).to_track_quat('-Z','Y').to_euler()

def link_obj(obj, coll):
    coll.objects.link(obj)
    return obj

def studio_mat():
    m=bpy.data.materials.new("Studio_Midnight_Graphite")
    m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(0.028,0.041,0.056,1.0)
    bs.inputs["Metallic"].default_value=0.0
    bs.inputs["Roughness"].default_value=0.86
    m.diffuse_color=(0.028,0.041,0.056,1.0)
    return m

def area(coll,name,loc,target,power,size,color,shape='DISK',size_y=None):
    l=bpy.data.lights.new(name,'AREA')
    l.energy=power;l.color=color;l.shape=shape;l.size=size
    if shape=='RECTANGLE' and size_y is not None:l.size_y=size_y
    ob=link_obj(bpy.data.objects.new(name,l),coll);ob.location=loc;aim(ob,target)
    return ob

def configure(scene, rig_refs=None):
    # Deliberately only camera/lighting/studio, never the authored mechanism.
    coll=bpy.data.collections.new("GT_Studio")
    scene.collection.children.link(coll)
    verts=[(-90,-90,-0.145),(90,-90,-0.145),(90,90,-0.145),(-90,90,-0.145)]
    mesh=bpy.data.meshes.new("Studio_Floor_Mesh");mesh.from_pydata(verts,[],[(0,1,2,3)]);mesh.update()
    floor=link_obj(bpy.data.objects.new("Studio_Floor",mesh),coll)
    floor.data.materials.append(studio_mat())
    floor["gt_role"]="original neutral photography ground, not mechanism"
    target=(1.55,0.0,0.37)
    camdata=bpy.data.cameras.new("Camera_Product_Orthographic")
    camdata.type='ORTHO';camdata.ortho_scale=8.9;camdata.lens=50;camdata.clip_start=.1;camdata.clip_end=200
    cam=link_obj(bpy.data.objects.new("Camera_Product_Orthographic",camdata),coll)
    cam.location=(4.7,-9.4,10.4);aim(cam,target);scene.camera=cam
    area(coll,"Key_Softbox_Warm",(-2.5,-4.5,7.4),target,1650,5.0,(1.0,.88,.77))
    area(coll,"Fill_Softbox_Cool",(6.1,-.8,5.6),target,1050,4.7,(.68,.83,1.0))
    area(coll,"Rim_Softbox",(1.8,5.4,6.4),target,1900,5.3,(.92,.94,1.0),shape='RECTANGLE',size_y=3.4)
    world=bpy.data.worlds.new("Studio_Dark_Ambient")
    world.use_nodes=True;bg=world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value=(.085,.12,.18,1.0);bg.inputs["Strength"].default_value=.32
    scene.world=world
    scene.render.engine='BLENDER_EEVEE_NEXT'
    scene.eevee.taa_render_samples=48
    if hasattr(scene.eevee,'use_raytracing'):scene.eevee.use_raytracing=False
    scene.render.resolution_x=1280;scene.render.resolution_y=720;scene.render.resolution_percentage=100
    scene.render.fps=30;scene.render.fps_base=1.0;scene.frame_start=1;scene.frame_end=121
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.film_transparent=False
    scene.render.use_file_extension=True
    scene.render.filepath="//frames/frame-"
    scene.view_settings.view_transform='AgX'
    try:scene.view_settings.look='AgX - Medium High Contrast'
    except (TypeError,ValueError):pass
    scene.view_settings.exposure=0.10;scene.view_settings.gamma=1.0
    scene.render.use_sequencer=False
    scene["GT_purpose"]="Fictional educational abstract geometric linkage; not real machinery, fabrication instruction or dimensions."
    scene["GT_animation"]="Frames 1-121 inclusive, 30fps, preview uses frames 1-120."
    scene["GT_assets"]="Original procedural geometry, native materials, built-in font only; no external texture or audio."
    scene.frame_set(1)
    return {"camera":cam,"floor":floor,"collection":coll}

if __name__=="__main__":
    configure(bpy.context.scene)
