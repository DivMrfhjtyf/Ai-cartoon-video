"""Differences between Blender 4.5 LTS and 5.x, plus the post-processing chain."""
import bpy

NEW = bpy.app.version >= (5, 0, 0)

def fcurves(obj):
    ad = obj.animation_data
    if not ad or not ad.action: return []
    if not NEW: return ad.action.fcurves
    from bpy_extras import anim_utils
    bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return bag.fcurves if bag else []

def sky(node):
    node.sky_type = "MULTIPLE_SCATTERING" if NEW else "NISHITA"

def composite(S, SC, aces):
    """Bloom, colour grade and ACES curve."""
    if NEW:
        nt = bpy.data.node_groups.new("post", "CompositorNodeTree")
        S.compositing_node_group = nt
        nt.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        out = nt.nodes.new("NodeGroupOutput")
    else:
        S.use_nodes = True; nt = S.node_tree; nt.nodes.clear()
        out = nt.nodes.new("CompositorNodeComposite")

    def mix(op, a, b, fac=1.0):
        n = nt.nodes.new("ShaderNodeMix" if NEW else "CompositorNodeMixRGB")
        if NEW:
            n.data_type, n.blend_type = "RGBA", op
            ins = [s for s in n.inputs if s.type == "RGBA"]; res = [s for s in n.outputs if s.type == "RGBA"][0]
            n.inputs[0].default_value = fac
        else:
            n.blend_type = op; ins = [n.inputs[1], n.inputs[2]]; res = n.outputs["Image"]
            n.inputs[0].default_value = fac
        for sock, v in zip(ins, (a, b)):
            if isinstance(v, (int, float)): sock.default_value = (v, v, v, 1)
            elif isinstance(v, tuple): sock.default_value = (*v, 1)
            else: nt.links.new(v, sock)
        return res

    rl = nt.nodes.new("CompositorNodeRLayers")
    col = rl.outputs["Image"]
    glare = nt.nodes.new("CompositorNodeGlare")
    if NEW:
        for key, v in (("Type", "Fog Glow"), ("Threshold", 1.2), ("Strength", SC.get("bloom", .4))):
            glare.inputs[key].default_value = v
    else:
        glare.glare_type = "FOG_GLOW"; glare.threshold = 1.2
        glare.mix = SC.get("bloom", .4) - 1
    nt.links.new(col, glare.inputs["Image"])
    col = glare.outputs["Image"]
    # warm highlights, cool shadows
    col = mix("MULTIPLY", col, tuple(SC.get("grade_gain", (1.06, 1.01, .94))))
    col = mix("ADD", col, tuple(SC.get("grade_lift", (0.0, .001, .006))))
    if aces:                                    # ACES filmic curve (Narkowicz fit)
        x = mix("MULTIPLY", col, .8)
        top = mix("MULTIPLY", x, mix("ADD", mix("MULTIPLY", x, 2.51), .03))
        bottom = mix("ADD", mix("MULTIPLY", x, mix("ADD", mix("MULTIPLY", x, 2.43), .59)), .14)
        col = mix("DIVIDE", top, bottom)
    nt.links.new(col, out.inputs[0])

def occlude(SC):
    """Ambient occlusion in every material: darkens creases and contact points, leaves the sky alone."""
    strength = SC.get("ao_strength", .4)
    if not strength: return
    for m in bpy.data.materials:
        if not m.use_nodes or m.name.startswith("blade"): continue   # grass is self-shading
        nt = m.node_tree
        for bsdf in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
            if bsdf.inputs["Metallic"].default_value >= 1: continue     # keep gold and mirrors clean
            base = bsdf.inputs["Base Color"]
            ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 1
            ao.inputs["Distance"].default_value = SC.get("ao_distance", .8)
            fac = nt.nodes.new("ShaderNodeMapRange")
            fac.inputs["To Min"].default_value = 1 - strength
            nt.links.new(ao.outputs["AO"], fac.inputs["Value"])
            mul = nt.nodes.new("ShaderNodeVectorMath"); mul.operation = "SCALE"
            if base.is_linked: nt.links.new(base.links[0].from_socket, mul.inputs[0])
            else: mul.inputs[0].default_value = base.default_value[:3]
            nt.links.new(fac.outputs["Result"], mul.inputs["Scale"])
            nt.links.new(mul.outputs[0], base)
