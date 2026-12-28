from paired import *
for seed in (1,3):
 m=build()
 g=m.geom('pick_rail');g.pos[0]-=.0015;g.size[0]-=.0015
 t=Cycle(seed,model=m,debug=False)
 t.prefix();accepted,obs=gate(t)
 t.close()
 write_record(t,f'relief_{seed}','fixed',accepted,obs)
 print(score(t,'fixed',accepted))
