// Parametric VEX-IQ-like parts for curriculum renders. Units: mm, pitch=12.7.
pitch=12.7; beam_t=6.35; hole_d=4.2;
module beam(n=6,c=[.1,.35,.9]) color(c) difference(){
 hull(){translate([0,0,0]) cylinder(h=beam_t,r=pitch/2,$fn=20);translate([(n-1)*pitch,0,0]) cylinder(h=beam_t,r=pitch/2,$fn=20);}
 for(i=[0:n-1]) translate([i*pitch,0,-1]) cylinder(h=beam_t+2,d=hole_d,$fn=24);}
module plate(x=4,y=4,c=[.15,.65,.55]) color(c) difference(){
 translate([-pitch/2,-pitch/2,0]) cube([x*pitch,y*pitch,3.2]);
 for(i=[0:x-1],j=[0:y-1]) translate([i*pitch,j*pitch,-1]) cylinder(h=6,d=hole_d,$fn=20);}
module pin(c=[.95,.55,.1]) color(c){cylinder(h=14,d=4,$fn=20);translate([0,0,12]) cylinder(h=3,d=7,$fn=20);}
module shaft(len=70,c=[.75,.78,.82]) color(c) rotate([0,90,0]) cylinder(h=len,d=4.5,$fn=20);
module gear(teeth=24,c=[.95,.65,.1]){r=teeth*1.06;color(c) difference(){union(){cylinder(h=6,r=r,$fn=20);for(i=[0:teeth-1]) rotate([0,0,i*360/teeth]) translate([r,0,0]) cube([4,3.2,6],center=false);}translate([0,0,-1]) cylinder(h=8,d=5,$fn=20);for(a=[0:60:359]) rotate([0,0,a]) translate([r*.58,0,-1]) cylinder(h=8,d=max(5,r*.28),$fn=20);}}
module sprocket(teeth=16,c=[.25,.3,.38]) gear(teeth,c);
module wheel(r=32,w=18,c=[.08,.09,.11],hub=[.9,.25,.2]){color(c) rotate([90,0,0]) cylinder(h=w,r=r,center=true,$fn=20);color(hub) rotate([90,0,0]) cylinder(h=w+3,r=r*.38,center=true,$fn=20);}
module omni(r=32){wheel(r,18);for(a=[0:30:359]) rotate([a,0,0]) translate([0,0,r]) color([.85,.85,.88]) sphere(r=5,$fn=16);}
module motor(c=[.12,.14,.18]){color(c) cube([58,38,38],center=true);color([.9,.3,.15]) translate([32,0,0]) rotate([0,90,0]) cylinder(h=10,d=14,center=true,$fn=24);}
module brain(){color([.1,.12,.16]) cube([105,72,34],center=true);color([.2,.75,.95]) translate([0,0,18]) cube([62,42,3],center=true);for(i=[-2:2]) color([.95,.8,.2]) translate([i*18,31,18]) cube([10,6,3],center=true);}
module controller(){color([.12,.14,.18]) cube([120,62,28],center=true);for(x=[-32,32]){color([.85,.2,.2]) translate([x,0,17]) cylinder(h=18,d=9,$fn=20);color([.2,.2,.22]) translate([x,0,28]) sphere(r=11,$fn=24);}}
module sensor(c=[.15,.55,.95]){color(c) cube([42,32,24],center=true);color([.05,.05,.08]) translate([22,0,0]) rotate([0,90,0]) cylinder(h=5,d=16,center=true,$fn=28);}
module servo(){color([.08,.35,.85]) cube([38,20,34],center=true);color([.95,.95,.95]) translate([0,0,22]) cube([42,7,4],center=true);color([.1,.1,.1]) translate([0,0,19]) cylinder(h=7,d=10,$fn=20);}
module board(){color([.05,.45,.25]) cube([92,58,4],center=true);color([.08,.08,.1]) translate([-22,0,6]) cube([30,24,7],center=true);for(i=[0:3]) color([.95,.8,.2]) translate([28,-20+i*13,6]) cube([16,8,7],center=true);}
module battery(){color([.12,.12,.14]) cube([72,42,28],center=true);color([.95,.75,.1]) translate([0,0,15]) cube([42,18,2],center=true);}
module tabletop(){color([.78,.62,.42]) translate([-170,-90,-8]) cube([340,180,8]);}
module arrow(len=70,c=[.9,.15,.15]) color(c){rotate([0,90,0]) cylinder(h=len,d=5,$fn=16);translate([len,0,0]) rotate([0,90,0]) cylinder(h=16,d1=15,d2=0,$fn=20);}
module ball(r=24,c=[.95,.45,.1]) color(c) sphere(r=r,$fn=20);
module printed_mount(){color([.65,.25,.85]) difference(){cube([72,48,8],center=true);for(x=[-25,25],y=[-15,15]) translate([x,y,0]) cylinder(h=12,d=5,center=true,$fn=20);} }
