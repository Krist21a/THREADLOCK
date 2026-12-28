"""Independent macro-camera commissioning. No actuator control or geometry labels into reader."""
from opening import *
from PIL import Image
from scipy.ndimage import gaussian_filter1d
P=ROOT/'perception';P.mkdir(exist_ok=True)
def capture():
 m=hook_model();d=mj.MjData(m);z=np.load(ROOT/'trajectories/H02.npz')
 m.body('socket').pos[:]=z['socket_m']
 m.vis.global_.fovy=32;m.vis.map.znear=.0004
 opt=mj.MjvOption();opt.geomgroup[3]=0
 with mj.Renderer(m,height=640,width=880) as renderer:
    for frame,target,name in [(0,[.032,-.065,.077],'supply'),(552,[.09,0,.105],'open'),(1247,[.09,0,.105],'after')]:
        d.qpos[:]=z['qpos'][frame];mj.mj_forward(m,d)
        cam=mj.MjvCamera();cam.type=mj.mjtCamera.mjCAMERA_FREE;cam.lookat[:]=target;cam.distance=.043;cam.azimuth=90;cam.elevation=-90
        renderer.update_scene(d,camera=cam,scene_option=opt)
        im=renderer.render();Image.fromarray(im).save(P/(name+'.png'))
        print(name,im.shape,im.min(),im.max())
if __name__=='__main__':capture()
