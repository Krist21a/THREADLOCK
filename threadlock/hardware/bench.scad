// THREADLOCK | mm. Set level = 1,2,3 for A,B,C. Layout study only.
level=3;
$fn=48;
module plate(x,y,z,d,pitchX,pitchY){
    difference(){
        translate([-x/2,-y/2,0])cube([x,y,z]);
        for(i=[-1,1],j=[-1,1])
            translate([i*pitchX/2,j*pitchY/2,-1])cylinder(d=d,h=z+2);
    }
}
module coupon(){
    color("#c8cfdc") translate([0,0,0])plate(320,200,12,6.6,300,180);
    color("#465367") translate([70,0,12])plate(120,110,24,3.4,96,90);
    color("#216d59") translate([70,0,36])plate(110,104,1.6,3.4,96,90);
    color("#eee4cc")translate([16,-9.75,37.6])cube([7,19.5,2]);
    for(i=[0:29]) color("#cf9547")translate([23, .5*(i-14.5)-.15,37.6])cube([1,.3,.04]);
    // Straight 190 mm coupon overhangs the base by 10.5 mm.
    color("#cb8736")translate([-170.5,-7.75,38.37])cube([190,15.5,.1]);
    color("#232b75")translate([9.5,-7.75,38.17])cube([10,15.5,.2]);
    color("#8798a6")translate([-148,-2.6,12])cube([151,5.2,26.2]);
    color("#424454")translate([-153,-18,12])cube([5,36,26]);
}
module optics(){
    color("#8993a3")translate([66,72,12])cube([20,20,155]);
    color("#8993a3")translate([8,-8,144])cube([64,100,8]);
    color("#252831")translate([24,7,121])cylinder(r=13,h=23);
}
module frame(){
    color("#697189")translate([-45,51,12])cube([30,30,126]);
    color("#646582")translate([-45,-15,122])cube([68,66,12]);
    color("#2f3950")translate([-10,-10,89])cube([30,22,33]);
    color("#939eab")translate([4,-7,61])cube([14,14,28]);
    color("#9c9b9b")translate([17,0,41])cylinder(d=.8,h=20);
}
module cell(){
    color("#bec6d4") translate([0,0,-30])plate(1300,1240,30,10,1250,1190);
    for(a=[[-310,-470,0],[210,460,0]])translate(a)color("#455362")plate(234,238,12,9,196,200);
    color("#657481")translate([0,0,0])plate(335,215,66.58,6.6,300,180);
}
if(level==3)cell();
translate(level==3?[74,0,66.58]:[0,0,0]){
    coupon();
    if(level==1)optics();
    if(level==2)frame();
}
