// THREADLOCK | mm | distal link frame | simulation collision solid
$fn=40;
module cap(r,h){hull(){for(i=[-1,1]) translate([0,0,i*h]) sphere(r);}}
// flange
color([0.3700000047683716, 0.36000001430511475, 0.4300000071525574]) multmatrix([[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 9.0], [0.0, 0.0, 0.0, 1.0]]) cylinder(r=31.0,h=18.0,center=true);
// dorsal_plate
color([0.4000000059604645, 0.4000000059604645, 0.4399999976158142]) multmatrix([[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 19.0], [0.0, 0.0, 0.0, 1.0]]) cube([88.0, 66.0, 4.0],center=true);