"""Original presentation layer for Rotation / Translation teaching exhibit.

Creates editable visual/decorative objects in dedicated collections. Coordinates
are artistic Blender scene units only, not specifications for real-world
mechanical manufacture. No external assets, fonts, textures, simulations or
music. Does not change any core object's transforms, drivers or constraints.
"""
import bpy
import math
from mathutils import Matrix

TAG="GT_Visual"
def _collection(name):
    if bpy.data.collections.get(name):
        raise RuntimeError("Visual collection already exists: "+name)
    c=bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c
def _material(name, color, metallic=0.0, rough=.42, coat=0.0, emission=0.0):
    mat=bpy.data.materials.new("VISM_"+name)
    mat.diffuse_color=(*color,1.0)
    mat.use_nodes=True
    p=mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1.0)
    p.inputs["Metallic"].default_value=metallic
    p.inputs["Roughness"].default_value=rough
    if "Coat Weight" in p.inputs:p.inputs["Coat Weight"].default_value=coat
    if "Coat Roughness" in p.inputs:p.inputs["Coat Roughness"].default_value=.28
    if emission:
        if "Emission Color" in p.inputs:p.inputs["Emission Color"].default_value=(*color,1.0)
        if "Emission Strength" in p.inputs:p.inputs["Emission Strength"].default_value=emission
    mat["provenance"]="Original node material; no image texture or external file."
    return mat
def _link(name,data,coll,mat=None,loc=(0,0,0),parent=None):
    obj=bpy.data.objects.new("VIS_"+name,data)
    coll.objects.link(obj)
    if parent is not None:
        obj.parent=parent
        obj.matrix_parent_inverse=Matrix.Identity(4)
    obj.location=loc
    if mat is not None and hasattr(data,"materials"):data.materials.append(mat)
    obj["visual_role"]="Editable exhibit art, abstract educational geometry."
    return obj
def _mesh(name,vertices,faces,coll,mat,loc=(0,0,0),parent=None):
    me=bpy.data.meshes.new("VISMESH_"+name)
    me.from_pydata(vertices,[],faces)
    me.update()
    return _link(name,me,coll,mat,loc,parent)
def _bevel(obj,width=.03,segments=3):
    mod=obj.modifiers.new("Soft silhouette (native)","BEVEL")
    mod.width=width;mod.segments=segments
    mod.affect='EDGES';mod.limit_method='ANGLE'
    if hasattr(mod,"harden_normals"):mod.harden_normals=True
    n=obj.modifiers.new("Balanced normals (native)","WEIGHTED_NORMAL")
    n.keep_sharp=True
    return obj
def _box(name,loc,dims,coll,mat,bevel=.035,parent=None):
    a,b,c=[v/2 for v in dims]
    v=[(-a,-b,-c),(a,-b,-c),(a,b,-c),(-a,b,-c),
       (-a,-b,c),(a,-b,c),(a,b,c),(-a,b,c)]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    ob=_mesh(name,v,faces,coll,mat,loc,parent)
    if bevel:_bevel(ob,bevel,4 if bevel>.025 else 3)
    return ob
def _disk(name,loc,r,h,coll,mat,segments=48,bevel=.012,parent=None):
    v=[(r*math.cos(2*math.pi*i/segments),r*math.sin(2*math.pi*i/segments),z)
       for z in [-h/2,h/2] for i in range(segments)]
    f=[tuple(reversed(range(segments))),tuple(range(segments,2*segments))]
    f += [(i,(i+1)%segments,(i+1)%segments+segments,i+segments) for i in range(segments)]
    ob=_mesh(name,v,f,coll,mat,loc,parent)
    for face in ob.data.polygons:
        if face.index>=2:face.use_smooth=True
    if bevel:_bevel(ob,bevel,3)
    return ob
def _ring_mesh(name,loc,outer,inner,h,coll,mat,segments=64,bevel=.008,parent=None):
    # Editable annular decorative surface: four radial loops, no Boolean/Apply.
    verts=[]
    for radius,z in [(outer,-h/2),(outer,h/2),(inner,h/2),(inner,-h/2)]:
        verts += [(radius*math.cos(2*math.pi*i/segments),radius*math.sin(2*math.pi*i/segments),z) for i in range(segments)]
    faces=[]
    for k in range(4):
        k2=(k+1)%4
        for i in range(segments):
            j=(i+1)%segments
            faces.append((k*segments+i,k*segments+j,k2*segments+j,k2*segments+i))
    ob=_mesh(name,verts,faces,coll,mat,loc,parent)
    for face in ob.data.polygons:
        if (face.index//segments)%2==0:face.use_smooth=True
    if bevel:_bevel(ob,bevel,3)
    return ob
def _curve(name,pts,coll,mat,depth=.009,cyclic=False,parent=None):
    cu=bpy.data.curves.new("VISCURVE_"+name,'CURVE');cu.dimensions='3D';cu.resolution_u=2
    cu.bevel_depth=depth;cu.bevel_resolution=3;cu.use_fill_caps=not cyclic
    spl=cu.splines.new('POLY');spl.points.add(len(pts)-1)
    for p,xyz in zip(spl.points,pts):p.co=(*xyz,1)
    spl.use_cyclic_u=cyclic
    return _link(name,cu,coll,mat,parent=parent)
def _circle(name,cx,cy,z,r,coll,mat,depth=.012,start=0,end=2*math.pi,cyclic=True,parent=None):
    count=96 if cyclic else max(3,round(96*(end-start)/(2*math.pi)))
    pts=[]
    for i in range(count if cyclic else count+1):
        a=start+(end-start)*i/count
        pts.append((cx+r*math.cos(a),cy+r*math.sin(a),z))
    return _curve(name,pts,coll,mat,depth,cyclic,parent)
def _text(name,body,loc,size,coll,mat,align='CENTER'):
    t=bpy.data.curves.new("VISLETTER_"+name,'FONT')
    t.body=body;t.size=size;t.align_x=align;t.align_y='CENTER'
    t.extrude=.0006;t.bevel_depth=.00045;t.space_character=1.04
    # Native built-in Bfont; no external typography resource is loaded.
    obj=_link(name,t,coll,mat,loc)
    obj["visual_role"]="Editable original exhibit caption (native Bfont)."
    return obj
def _triangle(name,verts,coll,mat,parent=None):
    # Tiny flat enamel indicator and geometric end marks.
    ob=_mesh(name,verts,[tuple(range(len(verts)))],coll,mat,parent=parent)
    return ob
def build_visual(rig_refs):
    """Build only visual objects. Returns collection/object/material index.

    Required references are fixed by the rig author: phase/O/A/B/rod/crank/
    slider/pivot_pin/crank_pin/slider_pin and control/core collections. Never
    edit existing objects; parent independent motion ornaments only.
    """
    required={'phase','O','A','B','rod','crank','slider','pivot_pin','crank_pin','slider_pin','controls_collection','core_collection'}
    missing=required-set(rig_refs)
    if missing:raise ValueError("Missing rig ref(s): "+str(sorted(missing)))
    collections={
        'base':_collection("GT_Visual_Base"),
        'bearing':_collection("GT_Visual_Bearing"),
        'rails':_collection("GT_Visual_Rails"),
        'marks':_collection("GT_Visual_Marks"),
        'parade':_collection("GT_Visual_Parade"),
    }
    base=collections['base'];bearing=collections['bearing'];rails=collections['rails'];marks=collections['marks'];parade=collections['parade']
    M={
      'navy':_material("Ocean_graphite",(0.026,0.065,0.101),.30,.36,.32),
      'dark':_material("Abyss_recess",(0.011,0.023,0.033),.19,.50),
      'deck':_material("Deep_teal_enamel",(0.050,0.149,0.189),.30,.39,.32),
      'rail':_material("Satin_icy_steel",(0.315,0.530,0.636),.68,.30,.17),
      'ice':_material("Pale_blue_inlay",(0.235,0.511,0.570),.35,.32,.26),
      'gold':_material("Warm_champagne",(0.583,0.330,0.147),.64,.32,.20),
      'goldlight':_material("Honey_enamel",(0.85,0.505,0.17),.35,.39,.20,0.12),
      'cream':_material("Warm_ivory_ink",(0.85,0.83,0.70),.06,.44,0.0,0.06),
      'muted':_material("Mist_ink",(0.26,0.47,0.52),.12,.46),
      'rubber':_material("Graphite_pad",(0.020,0.029,0.035),.05,.74),
      'red':_material("Ochre_stamp",(0.58,0.19,0.10),.20,.50),
    }
    # Layered, low tabletop sculpture plinth. Rounded contours and two subtle
    # color seams are all real, separate mesh objects with live modifiers.
    _box("Floating_Plinth", (1.48,0,.095),(6.62,3.07,.30),base,M['navy'],.13)
    _box("Recessed_Mid_Band",(1.48,0,.212),(6.51,2.98,.080),base,M['dark'],.065)
    _box("Top_Enamel_Deck",(1.48,0,.269),(6.38,2.88,.10),base,M['deck'],.085)
    for x in [-1.28,4.24]:
        for y in [-1.07,1.07]:
            _box("Cushioned_Foot_%+.2f_%+.2f"%(x,y),(x,y,-.079),(.57,.45,.12),base,M['rubber'],.045)
    # Flush warm perimeter accents create an intentional crafted silhouette.
    _box("Front_Copper_Inlay",(1.48,-1.449,.208),(5.90,.025,.020),base,M['gold'],.008)
    _box("Back_Ice_Inlay",(1.48,1.449,.208),(5.90,.025,.020),base,M['ice'],.008)
    # Left phase field; concentric curves/annuli are editable, not baked texture.
    _disk("Phase_Field_Disc",(0,0,.329),1.27,.024,bearing,M['dark'],72,.005)
    _ring_mesh("Phase_Outer_Champagne",(0,0,.347),1.335,1.285,.023,bearing,M['gold'],96,.005)
    _ring_mesh("Phase_Inner_Blue",(0,0,.352),1.245,1.203,.018,bearing,M['ice'],88,.004)
    _circle("Guide_Orbit",0,0,.362,1.0,marks,M['muted'],.008)
    _circle("Outer_Hairline",0,0,.366,1.263,marks,M['cream'],.004)
    # Two arc accents communicate rotary motion without actual machine dimensions.
    _circle("Arc_Rotation_Amber",0,0,.366,1.155,marks,M['goldlight'],.015,start=math.radians(18),end=math.radians(117),cyclic=False)
    _circle("Arc_Rotation_Ice",0,0,.366,1.155,marks,M['ice'],.010,start=math.radians(192),end=math.radians(287),cyclic=False)
    # 24 separate index marks; cardinal marks larger. These are abstract phase
    # cues, not fabrication marks or engineering specifications.
    for i in range(24):
        a=math.tau*i/24
        inner=1.055 if i%6==0 else (1.095 if i%3==0 else 1.13)
        outer=1.181
        _curve("Phase_Tick_%02d"%i,[(inner*math.cos(a),inner*math.sin(a),.368),
              (outer*math.cos(a),outer*math.sin(a),.368)],marks,M['cream'] if i%6==0 else M['muted'],.013 if i%6==0 else .006)
    # Editable captions are small and placed off the actual swept crank tip.
    _text("Caption_Phase_0","0",(1.39,-.08,.334),.115,marks,M['cream'])
    _text("Caption_Phase_90","90",(0,1.39,.334),.105,marks,M['cream'])
    _text("Caption_Phase_180","180",(-1.43,0,.334),.105,marks,M['cream'])
    _text("Caption_Phase_270","270",(0,-1.38,.334),.105,marks,M['cream'])
    # Sculptural bearing podium remains below the z=.7 visual linkage plane.
    _disk("Pivot_Pedestal",(0,0,.411),.42,.142,bearing,M['navy'],64,.024)
    _ring_mesh("Pivot_Ear_Collar",(0,0,.493),.392,.217,.075,bearing,M['gold'],64,.010)
    _ring_mesh("Pivot_Inner_Enamel",(0,0,.539),.302,.218,.024,bearing,M['rail'],64,.005)
    for i in range(5):
        a=math.tau*(i+.5)/5
        _disk("Pivot_Accent_%02d"%i,(.345*math.cos(a),.345*math.sin(a),.541),.037,.022,bearing,M['goldlight'],24,.005)
    # Offset, low-profile rail bed. Parallel guide rails sit below the moving
    # slider and convey the motion axis, without engineering/fabrication detail.
    _box("Travel_Track_Recess",(3.04,0,.334),(3.28,1.00,.045),rails,M['dark'],.055)
    _box("Travel_Trough",(3.04,0,.365),(3.17,.79,.038),rails,M['navy'],.050)
    for sign,label in [(-1,'Front'),(1,'Rear')]:
        y=sign*.432
        _box(label+"_Rail_Ground",(3.04,y,.371),(3.23,.142,.08),rails,M['gold'],.030)
        _box(label+"_Rail_Enamel",(3.04,y,.423),(3.17,.105,.071),rails,M['rail'],.026)
        _box(label+"_Rail_Satin_Trace",(3.04,y,.462),(3.06,.027,.014),rails,M['cream'],.007)
    # Low bridge-like foot pads beneath guide strips; all separate native meshes.
    for idx,x in enumerate([1.62,2.07,2.70,3.33,3.96,4.45]):
        _box("Track_Pad_%02d"%idx,(x,0,.347),(.115,1.06,.051),rails,M['navy'],.014)
    # End art plates are low and outside slider travel, not hard mechanical stops.
    for idx,x in enumerate([1.49,4.59]):
        _box("Track_End_Frame_%02d"%idx,(x,0,.372),(.14,1.06,.089),rails,M['ice'],.024)
        for sign in [-1,1]:
            _disk("End_Accent_%s_%s"%(idx,sign),(x,sign*.34,.430),.049,.025,rails,M['gold'],24,.005)
    # The travel index is deliberately a decorative normalized ruler, no units.
    _box("Travel_Index_Plate",(3.03,-.914,.338),(2.85,.41,.037),marks,M['navy'],.045)
    _curve("Travel_Interval_Line",[(1.93,-.91,.369),(4.12,-.91,.369)],marks,M['ice'],.008)
    for i in range(11):
        x=2+i*.20;d=.105 if i in [0,5,10] else .047
        _curve("Travel_Tick_%02d"%i,[(x,-.912,.372),(x,-.912-d,.372)],marks,M['cream'] if i in [0,5,10] else M['muted'],.009 if i in [0,5,10] else .005)
    for x,name in [(2,'NEAR'),(3,'MID'),(4,'FAR')]:
        _text("Travel_Label_"+name,name,(x,-1.076,.372),.093,marks,M['cream'])
    # Small front badge and visual legend reinforce the teaching-object story.
    _box("Exhibit_Identity_Plate",(2.85,-1.275,.339),(3.37,.225,.046),parade,M['dark'],.037)
    _text("Exhibit_Name","ROTATION   /   TRANSLATION",(2.85,-1.275,.371),.115,parade,M['cream'])
    _box("Art_Left_Tag",(1.05,-1.315,.342),(.42,.135,.038),parade,M['gold'],.025)
    _box("Art_Left_Tag_Inlay",(1.05,-1.315,.365),(.28,.040,.010),parade,M['cream'],.004)
    _text("Rear_Micro_Caption","PHASE RELAY  /  MOTION EXHIBIT",(2.95,1.20,.332),.103,parade,M['muted'])
    # Small geometric motifs on the rear deck corners; distinct from structural axes.
    for idx,x in enumerate([1.86,2.00,2.14]):
        _box("Rear_Diagram_%02d"%idx,(x,.96,.332),(.09,.22-.04*idx,.015),parade,M['ice'],.010)
    for idx,(x,y) in enumerate([(-1.51,1.08),(-1.51,-1.08),(4.55,1.18),(4.55,-1.18)]):
        _disk("Deck_Art_Disc_%02d"%idx,(x,y,.337),.075,.026,parade,M['gold'],32,.009)
        _disk("Deck_Art_Core_%02d"%idx,(x,y,.356),.030,.012,parade,M['navy'],24,.004)
    # Native moving visual ornaments, local coordinates attached only to their
    # already-authored objects. No driver/constraint edits on the parent/core.
    rod=rig_refs['rod'];crank=rig_refs['crank'];B=rig_refs['B']
    for i,x in enumerate([.66,1.5,2.34]):
        _box("Rod_Art_Panel_%02d"%i,(x,0,.086),(.22,.075,.018),parade,
             M['goldlight'] if i==1 else M['cream'],.009,parent=rod)
    _box("Crank_Art_Inlay",(.53,0,.087),(.34,.073,.014),parade,M['cream'],.006,parent=crank)
    # Travel pointer is a decorative planar needle over the normalized index,
    # not a component controlling the sliding motion.
    _triangle("Travel_Moving_Pointer",[(-.066,-.68,-.320),(.066,-.68,-.320),(0,-.839,-.320)],parade,M['goldlight'],parent=B)
    _box("Travel_Pointer_Top",(0,-.687,-.314),(.088,.05,.013),parade,M['cream'],.005,parent=B)
    visual_objects=[obj for c in collections.values() for obj in c.objects]
    for ob in visual_objects:ob["not_manufacturing_geometry"]=True
    return {"collections":collections,"objects":visual_objects,"materials":M,"scope":"Fictional editable display art; no core changes."}
