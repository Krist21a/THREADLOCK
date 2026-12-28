"""Display geometry in mm. Exposed guides follow the simulation envelope.
Housing details, springs and fillets are an engineering reconstruction of the drawing.
"""
import math
from studio import *
LANES=(np.arange(30)-14.5)*.5
BOARD=-.820
def silk(parent,txt,p,size,angle=0.,group='PCB'):
    d=bpy.data.curves.new(txt,'FONT')
    d.body=txt
    d.align_x='CENTER'
    d.align_y='CENTER'
    d.size=size
    d.extrude=.002
    d.resolution_u=4
    d.materials.append(M['Ink'])
    o=obj(group,'Ink | '+txt,d,parent,p)
    o.rotation_euler.z=math.radians(angle)
    return o

def film():
    group='FPC'
    for i in range(19):
        root=B[f'tape{i:02}']
        tag=f'FPC {i:02}'
        length=10. if i!=18 else 5.5
        # A 65 micron base, buried foil and mask share a 100 micron envelope.
        box(group,tag+' | Base',root,[5.,0.,-.0175],[10,15.50,.065],'PI',.006)
        many(group,tag+' | Foil',root,[([.5*length,y,.024],[length,.30,.018]) for y in LANES],'Copper',.001)
        box(group,tag+' | Coverlay',root,[length*.5,0.,.0405],[length,15.5,.015],'PI mask',.002)
        # Covered tracks are represented by the faint copper-tone relief in the mask.
        many(group,tag+' | Traces',root,[([.5*length,y,.049],[length,.30,.002]) for y in LANES],'PI over copper')
        if i==18:
            box(group,'FPC 18 | Backer',root,[5.,0.,-.15],[10.,15.50,.20],'Support film',.017)
            many(group,'FPC 18 | Adhesive gaps',root,[([2.75,y,.024],[5.5,.20,.018]) for y in np.arange(-7.0,7.01,.50)],'PI')
            for j,y in enumerate(LANES):
                o=box(group,'Finger %02d'%(j+1),root,[7.75,y,.0325],[4.5,.30,.035],'Au',.008)
                o['lane']=j+1
                o['nominal_pitch_mm']=.50
            for side in (-1,1):
                box(group,'Datum | Edge',root,[4.86,7.47*side,.053],[.43,.34,.006],'Ink',.002)
        if i in (2,12,16):
            many(group,'PI register %02d'%i,root,[([3.7+x*.42,y,.052],[.11,.22,.004]) for x in range(6) for y in (-7.53,7.53)],'Ink')
    end=obj('Kinematics','Datum | End thickness centre',parent=B['tape18'],p=(10.,0.,-.10))
    end['reference']='tip site [10,0,-0.1] mm'
    end.empty_display_size=.18

def fixtures(geo):
    appearances={'bench':('Bed',4.),'pick_base':('Clockwork',2.),'pick_rail':('Brushed',.22),
        'pick_recess':('Brushed',.09),'rest_rail':('Graphite',.13),'pcb_fixture':('Clockwork',1.4)}
    for d in geo['box']:
        key=d['name']
        if key.startswith('base_'):finish,b='Graphite',.50
        elif key.startswith('pick_stripe'):finish,b='Ink',.03
        elif key.startswith('support') and key.endswith(('_liner','_lip','_cap','_shoe')):finish,b=('Rubber',.07) if key.endswith('_liner') else ('Clockwork',.055)
        elif key in appearances:finish,b=appearances[key]
        else:continue
        o=box('Fixture',key,B[d['body']],d['xyz'],d['size'],finish,b)
        o.rotation_mode='QUATERNION'
        o.rotation_quaternion=d['quat']
        o['mujoco_geom_id']=d['id']
    box('Fixture','Studio sweep',None,[0,0,-91],[13000,13000,40],'Backdrop',3.)
    for x in range(-5,6):
        for y in range(-5,6):
            if abs(y)<=1 and -2<=x<=2:continue
            if min((x+3.1)**2+(y+4.7)**2,(x-2.1)**2+(y-4.6)**2)<3.4:continue
            cyl('Fixture','Bench counterbore',None,(x*100.,y*100.,-.98),4.25,.05,'Brushed',.02,n=20)
            cyl('Fixture','Bench tapped socket',None,(x*100.,y*100.,-.94),2.68,.05,'Graphite',.02,n=16)
    for sign in (-1,1):
        for x in (-144.,25.):
            cyl('Fixture','Socket shoulder',None,(x,-65.+sign*25.,38.12),3.2,.21,'Brushed',.1)
            cyl('Fixture','Allen socket',None,(x,-65.+sign*25.,38.245),1.42,.05,'Carbon',.02,n=6)

def board():
    g='PCB'
    b=B['socket']
    box(g,'PCB | Glass epoxy',b,[54.,0.,BOARD-.8075],[110.,108.,1.585],'FR4',.055)
    box(g,'PCB | Soldermask',b,[54.,0.,BOARD-.0075],[110.,108.,.015],'Mask',.003)
    for j,y in enumerate(LANES):
        pad=box(g,'Land %02d'%(j+1),b,[6.55,y,BOARD+.018],[1.30,.30,.036],'Au',.011)
        pad['lane']=j+1
        box(g,'Route %02d'%(j+1),b,[8.,y,BOARD+.019],[1.60,.22,.038],'Covered copper',.011)
        x=10.2+(j%3)*.75
        box(g,'Escape %02d'%(j+1),b,[(8.8+x)*.5,y,BOARD+.016],[x-8.8,.16,.032],'Covered copper',.005)
        cyl(g,'Via collar %02d'%(j+1),b,(x,y,BOARD+.0205),.203,.041,'Covered copper',.008,n=24)
        cyl(g,'Via core %02d'%(j+1),b,(x,y,BOARD+.0435),.087,.006,'Vacant',.001,n=18)
    for sign in (-1,1):
        y=sign*(7.67+1.15)
        box(g,'Anchor land '+str(sign),b,[2.54,y,BOARD+.018],[3.6,2.30,.036],'Tin',.014)
        for k in range(4):
            x=23.+12*k
            cy=sign*25.
            box(g,'IC case',b,(x,cy,BOARD+1.),(8.,12.,2.),'Carbon',.27)
            cyl(g,'Pin-one dent',b,(x-2.9,cy-4.45,BOARD+2.),.26,.025,'Graphite',.01)
            for side in (-1,1):
                many(g,'Lead bank',b,[([x+side*4.25,cy+(i-7)*.72,BOARD+.31],[1.52,.34,.49]) for i in range(15)],'Tin',.09)
            silk(b,'U%d'%(k+1+(sign>0)*4),(x,cy+7.02,BOARD+.006),1.3)
        for k in range(8):
            x=12.5+2.2*k
            axis=sign*(11.5+(k%2)*2.9)
            box(g,'MLCC core',b,(x,axis,BOARD+.39),(.90,1.5,.74),'Tan ribs',.105)
            for s in (-1,1):box(g,'Ceramic end cap',b,(x,axis+.7*s,BOARD+.39),(.96,.45,.78),'Tin',.09)
        for x in (3.8,103.):
            y=sign*47.
            cyl(g,'Stand-off collar',b,(x,y,BOARD+.20),3.25,.38,'Tin',.13)
            cyl(g,'Captive screw',b,(x,y,BOARD+.76),2.75,.9,'Brushed',.23)
            cyl(g,'Socket drive',b,(x,y,BOARD+1.214),1.33,.02,'Carbon',.009,n=6)
        cyl(g,'Fiducial bright',b,(15,19*sign,BOARD+.042),1.50,.082,'Au',.02)
        cyl(g,'Fiducial moat',b,(15,19*sign,BOARD+.085),1.10,.01,'Mask',.003)
        cyl(g,'Fiducial',b,(15,19*sign,BOARD+.105),.55,.036,'Au',.012)
        for x,length in ((3.,6.),(14.,11.)):
            box(g,'Placement corner',b,(x,sign*10.47,BOARD+.009),(length,.13,.018),'Ink',.008)
        box(g,'Placement mark',b,(.06,sign*9.78,BOARD+.009),(.13,1.4,.018),'Ink',.008)
        silk(b,'1' if sign<0 else '30',(7.69,sign*8.18,BOARD+.011),.95,90.)
    silk(b,'J1',(2.33,-11.89,BOARD+.01),1.44,0.)
    silk(b,'FPC   /   0.50',(8.56,-11.88,BOARD+.01),.98,0.)
    silk(b,'30P',(3.2,12.1,BOARD+.01),1.24)
    silk(b,'REV  A',(14.0,0.,BOARD+.01),1.,90.)

def connector():
    b=B['socket']
    g='Housing'
    # Bottom of entrance is z=-0.260. Upper contact datum is z=+0.260.
    base=[(0.,-.72),(.12,-.82),(3.50,-.82),(3.50,-.26),(.18,-.26),(0.,-.33)]
    prism(g,'Housing | Lower lip',b,base,0,15.6,'White PPS',.028)
    spine=[(3.5,-.82),(5.84,-.82),(5.9,-.68),(5.90,.80),(5.78,1.08),(5.66,1.18),
           (3.77,1.18),(3.50,1.08)]
    prism(g,'Housing | Back stop',b,spine,0,15.6,'White PPS',.043)
    # Recessed support between the 30 contact springs.
    for i in range(31):
        y=(i-15)*.50
        profile=[(2.70,.38),(2.84,.30),(3.5,.30),(3.67,.48),(3.67,1.04),(3.46,1.04),(3.25,.91),(2.93,.87),(2.70,.62)]
        prism(g,'Comb %02d'%i,b,profile,y,.215,'White PPS',.016)
    for sign in (-1,1):
        # Side wall preserves the 15.600 mm entrance and the 19.500 mm body span.
        wall=[(.0,-.70),(.10,-.82),(5.85,-.82),(5.90,-.70),(5.90,.89),(5.65,1.18),
              (3.03,1.18),(2.68,1.04),(2.48,1.04),(2.19,1.17),(.51,1.17),(.17,.99),(.0,.62)]
        prism(g,'Housing | Cheek '+str(sign),b,wall,sign*8.275,.95,'White PPS',.046)
        outside=[(.22,-.57),(.48,-.70),(4.48,-.70),(4.62,-.55),(5.88,-.55),(5.88,.57),
                 (5.64,.74),(3.51,.74),(3.33,1.),(.48,1.),(.22,.78)]
        prism(g,'Housing | Anchor '+str(sign),b,outside,sign*9.13,.76,'Natural PPS',.046)
        box(g,'Retainer | Moulded insert',b,(4.81,sign*9.555,.13),(1.33,.31,.91),'White PPS',.065)
        cyl(g,'Pivot | Cap',b,(2.4,sign*9.57,.43),.312,.15,'Tan ribs',.023,'y')
        cyl(g,'Pivot | Recess',b,(2.4,sign*9.65,.43),.158,.028,'Graphite',.008,'y')
        box(g,'Cheek ledge',b,(.89,sign*9.13,1.018),(1.18,.89,.20),'White PPS',.03)
        cyl(g,'Pivot reveal',b,(2.4,sign*8.765,.43),.39,.04,'Tan ribs',.013,'y')
        cyl(g,'Pivot shoulder',b,(2.4,sign*8.793,.43),.20,.04,'Tin',.01,'y')
        # Folded tin-plated anchor and distinct wetting bead on the hold-down land.
        plate=[(.89,-.78),(4.15,-.78),(4.15,-.66),(3.67,-.66),(3.67,.26),(3.46,.53),
               (3.05,.53),(2.91,.41),(3.43,.34),(3.46,-.53),(3.36,-.62),(1.16,-.62),(.89,-.67)]
        prism('Contacts','Hold-down '+str(sign),b,plate,9.46*sign,.57,'Tin',.023)
        box('Contacts','Fillet | Hold-down',b,(2.54,9.695*sign,-.735),(3.35,.11,.16),'Solder',.067)
    for i,y in enumerate(LANES):
        # Local reconstruction of a folded spring, without force deformation.
        pin=[(2.715,.43),(2.79,.311),(2.904,.26),(3.005,.26),(3.138,.32),
             (3.24,.499),(3.38,.557),(3.65,.52),(3.65,.692),(3.43,.753),
             (3.19,.736),(3.047,.665),(2.962,.535),(2.86,.468)]
        prism('Contacts','Leaf %02d'%(i+1),b,pin,y,.19,'Au',.012)
        tail=[(5.66,.47),(5.94,.47),(6.07,.35),(6.13,-.43),(6.21,-.59),(6.7,-.59),
              (6.70,-.735),(6.12,-.735),(5.99,-.65),(5.905,-.42),(5.856,.205),(5.66,.231)]
        prism('Contacts','Tail %02d'%(i+1),b,tail,y,.19,'Rolled alloy',.012)
        core=[(3.54,.522),(3.85,.46),(4.18,.26),(4.41,.23),(5.71,.23),
              (5.71,.464),(4.68,.464),(4.39,.531),(4.20,.748),(4.15,1.15),
              (3.96,1.15),(3.89,.81),(3.69,.696),(3.54,.69)]
        prism('Contacts','Embedded web %02d'%(i+1),b,core,y,.189,'Rolled alloy',.007)
        # Rear sockets and a gold edge remain visible at the top of each lane.
        prism('Contacts','Terminal crown %02d'%(i+1),b,[(3.88,1.164),(4.19,1.164),(4.19,1.18),(3.88,1.18)],y,.17,'Rolled alloy',.005)
        bead=[(5.993,-.787),(6.908,-.787),(6.89,-.766),(6.754,-.718),(6.70,-.628),
              (6.235,-.628),(6.155,-.589),(6.078,-.595),(6.041,-.685)]
        prism('Contacts','Wetting %02d'%(i+1),b,bead,y,.22,'Solder',.009)
    # This shoe is a logged, compliant body. The contact face is the lower Z surface.
    mat('Compliant pad','b05932',.29,.42,16.)
    box('Actuator','Latch | Pressure pad',B['shoe'],(0.,0.,0.),(.800,14.80,.300),'Compliant pad',.031)
    latch=B['cover']
    # Angle comes directly from the cover body's world transform in the trace.
    g='Actuator'

