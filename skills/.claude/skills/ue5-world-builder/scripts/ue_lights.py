"""Windows and lanterns that look like light sources instead of glowing cards (tested on 5.9).

  L = runpy.run_path(r"<skill>/scripts/ue_lights.py")
  L["setup"](root="/Game/Materials", nits=900, flame=(0, 55, -36))      # MI_Window, MI_WindowDark, MI_LampGlass

M_Window    one flat opaque pane that shows a lit room behind it: walls, shelf, ceiling beams, a lamp, curtains. The room is worked out per
            pixel from the view direction, so it shifts as the player walks past. No extra meshes, no see-through layer, Nanite is fine.
            The pane's vertex colour must say where on the window a point is: call window_masks(object) in Blender after bake_ao.
M_LampGlass opaque lamp glass with a flame inside. FlamePos is the flame in the mesh's own space, in cm (Unreal axes: Blender Y negated).
Neither lights the scene much by itself. Put a real light beside each: a point light in a lantern, a rect light in front of a big window.
Nits: about half of the brightness that turns white at the scene's exposure. White is 1.2 * 2^EV, so EV 10.6 gives 1860 and nits=900.
"""
import os
import runpy

import unreal

M = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ue_materials.py")); Graph = M["Graph"]; EAL, MEL, MP = M["EAL"], M["MEL"], M["MP"]

ROOM = """
float3 F=-normalize(N); float3 R=normalize(cross(float3(0,0,1),F)); float W=C.b*4, H=C.a*4;
float3 o=float3((C.r-.5)*W, C.g*H, 0), d=normalize(float3(-dot(V,R),-V.z,-dot(V,F))); d.z=max(d.z,.02);
d.x+=(abs(d.x)<1e-4)*1e-4; d.y+=(abs(d.y)<1e-4)*1e-4;
float r=frac(sin(dot(Id,float3(12.9,78.2,37.7)))*437.5), hw=W*.5+.7, y0=-.95, y1=H+.5, dep=2.2+r;
float tx=((d.x>0?hw:-hw)-o.x)/d.x, ty=((d.y>0?y1:y0)-o.y)/d.y, tz=dep/d.z, t=min(tx,min(ty,tz)); float3 p=o+d*t, n, k;
float3 L=float3((r-.5)*W*.35, H*.70, .8+r*.4);
if(t==tz){ n=float3(0,0,-1); k=float3(.55,.40,.24);
  float sh=frac((p.y-y0)/.42), id=floor((p.y-y0)/.42), ix=floor(p.x/.11+id*3.1), q=frac(sin(ix*91.7+id*47.3+r*9)*913.1);
  if(abs(frac(p.x/1.25+r)-.5)<.42 && p.y>-.1 && id<5){ k*=.35; if(sh<.09) k=float3(.30,.17,.08); else if(sh<.2+q*.6 && abs(frac(p.x/.11+id*3.1)-.5)<.42) k=lerp(float3(.45,.13,.06),float3(.16,.26,.20),frac(q*7.3))*(.5+q); } }
else if(t==tx){ n=float3(-sign(d.x),0,0); k=float3(.50,.36,.21); }
else if(d.y>0){ n=float3(0,-1,0); k=frac(p.z/.55)<.28?float3(.12,.07,.035):float3(.42,.32,.2); }
else { n=float3(0,1,0); k=float3(.20,.11,.055)*(.8+.2*step(.06,frac(p.x/.2))); }
float3 l=L-p; float q2=dot(l,l); float3 c=k*(max(dot(n,l)/sqrt(q2),0)*2.4/(q2+.25)+.07);
float s=max(dot(L-o,d),0); float b=length(o+d*s-L); if(s<t) c+=float3(1,.70,.36)*(4*smoothstep(.085,.055,b)+.5*exp(-b*4));
float tc=.10/d.z; float3 g=o+d*tc; float a=abs(g.x)/(W*.5), e=.60+.16*r+.22*pow(saturate(1-g.y/H),2)-.10*sin(saturate(g.y/H)*3.14);
if(a>e || g.y>H*.93){ float f=.62+.38*sin(g.x*62+3*sin(g.y*3+r*9)); float u=length(L.xy-g.xy); c=float3(.62,.42,.22)*f*(.12+.75/(1+u*u*3)); }
float2 pane=frac(C.rg*float2(max(round(W/.5),2),3)); float2 m=min(pane,1-pane); float dirt=saturate(1-min(m.x,m.y)*7);
return c*float3(1.5,.86,.36)*(1-.55*dirt*dirt);
"""
WAVES = """
float2 n=float2(max(round(C.b*8),2),3), i=floor(C.rg*n), p=C.rg*float2(C.b,C.a)*4; float2 h=frac(sin(float2(dot(i+Id.xy,float2(127.1,311.7)),dot(i+Id.yx,float2(269.5,183.3))))*437.5)-.5;
return normalize(float3(h*.05+.018*float2(sin(p.y*23+h.x*20),sin(p.x*19+p.y*7+h.y*20)),1));
"""
FLAME = """
float3 d=-normalize(V); float2 r=d.xy; float t=dot(D.xy,r)/max(dot(r,r),1e-4); float z=d.z*t-D.z; z+=.35*sin(T*7+Id.x*40)*saturate(z*.3);
float dh=length(D.xy-r*t); float w=1.25*smoothstep(7.5,-1.0,z)*smoothstep(-3.2,-1.0,z)+.02;
float core=exp(-pow(dh/w,2))*smoothstep(-3.2,-2,z)*smoothstep(7.5,5,z); float b=length(float2(dh,z-1));
float candle=smoothstep(1.7,1.4,dh)*smoothstep(-3.0,-3.4,z); float k=.92+.08*sin(T*5.3+Id.y*50);
return ((float3(1,.74,.40)*7*core)+float3(1.25,.46,.10)*(1.25*exp(-b*.17)+.12)*(1-.35*candle))*k;
"""


def custom(g, code, kind, **inputs):
    x = g.e("Custom"); L = []
    for n in inputs:
        i = unreal.CustomInput(); i.set_editor_property("input_name", n); L.append(i)
    x.set_editor_property("inputs", L); x.set_editor_property("code", code.strip()); x.set_editor_property("output_type", kind)
    for n, v in inputs.items(): g.link(v, x, n)
    return x


def setup(root="/Game/Materials", nits=900, flame=(0, 55, -36), replace=False):
    F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT3; made = []
    for n in ("M_Window", "M_LampGlass"):
        p = f"{root}/Master/{n}"
        if replace and EAL.does_asset_exist(p): EAL.delete_asset(p)
        if EAL.does_asset_exist(p): continue
        g = Graph(p); v = g.e("CameraVectorWS"); f = g.e("Frac"); g.link(g.mul(g.e("ObjectPositionWS"), .00137), f, ""); ident = g.mask(f, "rgb")
        if n == "M_Window":
            vc = g.e("VertexColor"); c = g.e("AppendVector"); g.link(vc, c, "A"); g.link((vc, "A"), c, "B"); em = custom(g, ROOM, F3, N=g.e("VertexNormalWS"), V=v, C=c, Id=ident); g.out(custom(g, WAVES, F3, C=c, Id=ident), MP.MP_NORMAL); g.out(g.V("Glass", (.012, .013, .013)), MP.MP_BASE_COLOR); g.out(g.S("Roughness", .07), MP.MP_ROUGHNESS)
        else:
            tp = g.e("TransformPosition", transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD); g.link(g.V("FlamePos", flame), tp, ""); em = custom(g, FLAME, F3, D=g.sub(tp, g.e("WorldPosition")), V=v, T=g.e("Time"), Id=ident); g.out(g.V("Glass", (.05, .035, .02)), MP.MP_BASE_COLOR); g.out(g.S("Roughness", .22), MP.MP_ROUGHNESS)
        g.out(g.mul(em, g.S("Nits", nits)), MP.MP_EMISSIVE_COLOR); g.done(unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES); made.append(n)
    for n, m, k in (("Window", "M_Window", 1.0), ("WindowDark", "M_Window", .035), ("LampGlass", "M_LampGlass", 1.0)):
        p = f"{root}/Instances/MI_{n}"
        i = unreal.load_asset(p) if EAL.does_asset_exist(p) else unreal.AssetToolsHelpers.get_asset_tools().create_asset("MI_" + n, root + "/Instances", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.clear_all_material_instance_parameters(i); MEL.set_material_instance_parent(i, unreal.load_asset(f"{root}/Master/{m}")); MEL.set_material_instance_scalar_parameter_value(i, "Nits", float(nits * k))
        if m == "M_LampGlass": MEL.set_material_instance_vector_parameter_value(i, "FlamePos", unreal.LinearColor(*flame, 1))
        MEL.update_material_instance(i); EAL.save_loaded_asset(i)
    return made
