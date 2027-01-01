include <vex_parts.scad>
lesson=1; stage=3;
module at(x,y,z=0,rz=0) translate([x,y,z]) rotate([0,0,rz]) children();
module base_robot(){at(-55,-42,18) beam(9);at(-55,42,18) beam(9);for(x=[-45,35]) for(y=[-48,48]) at(x,y,32) wheel(30,16);at(-5,0,48) brain();at(-62,0,42) motor();at(48,0,42) motor();}
module wall(x=105){color([.72,.75,.8]) translate([x,-75,0]) cube([12,150,95]);}
module chain_loop(){for(x=[-62,62]) at(x,0,0) sprocket(16);for(i=[0:12]){at(-62+i*10.3,34,3) color([.2,.22,.26]) cube([8,6,5],center=true);at(-62+i*10.3,-34,3) color([.2,.22,.26]) cube([8,6,5],center=true);}}
module belt_loop(){for(x=[-62,62]) at(x,0,0) gear(18,[.25,.3,.38]);color([.08,.08,.1]) difference(){hull(){at(-62,0,7) cylinder(h=5,r=25);at(62,0,7) cylinder(h=5,r=25);}hull(){at(-62,0,6) cylinder(h=7,r=20);at(62,0,6) cylinder(h=7,r=20);}}}
module arm(angle=35){at(0,0,20) rotate([0,-angle,0]) beam(8,[.1,.4,.9]);at(0,0,20) pin();at(-35,0,10) plate(4,3);}
module parts_layout(){
 if(lesson<=18){at(-120,-45) beam(10);at(-120,5) beam(8,[.15,.65,.55]);at(-105,48) plate(4,3);for(i=[0:5]) at(-15+i*18,-55) pin();at(45,35) gear(24);at(105,35) gear(12,[.9,.3,.2]);at(75,-35) wheel(28,16);}
 else {at(-95,0,18) brain();at(25,-38,20) motor();at(25,42,20) sensor();at(105,0,15) battery();for(i=[0:3]) at(-20+i*24,68) pin();}
}
module assembly(){
 if(lesson==1){color([.78,.62,.42]) translate([-175,-75,-8]) cube([190,150,8]);at(-145,-25,0) plate(6,4);at(-90,0,10) beam(16);at(-125,0,24) battery();at(95,0,25) arrow(55);}
 else if(lesson==2){at(-75,-45) beam(12);at(-75,45) beam(12);at(-75,-45,0,90) beam(8);at(65,-45,0,90) beam(8);if(stage>2) at(-72,-42,8,33) beam(13,[.9,.3,.15]);}
 else if(lesson==3){at(-80,0) beam(7);at(0,0,8,35) beam(7,[.15,.65,.55]);at(0,0,4) pin();at(55,35,25) arrow(45);}
 else if(lesson==4){at(-55,-35,0,90) beam(6);at(45,-35,0,90) beam(6);at(-75,0,42) shaft(155);at(0,0,42) rotate([90,0,0]) gear(36);at(70,0,42) rotate([90,0,0]) gear(12,[.9,.3,.2]);}
 else if(lesson==5){at(-10,0,12,12) beam(13);at(0,0,0) plate(3,3);at(-72,8,35) ball(22,[.25,.3,.38]);at(78,-18,20) arrow(45,[.1,.65,.35]);}
 else if(lesson==6){at(-42,0) gear(12,[.9,.3,.2]);at(25,0) gear(36);at(-42,0,10) pin();at(25,0,10) pin();}
 else if(lesson==7){at(-82,28) gear(12,[.9,.3,.2]);at(-35,28) gear(36);at(-35,-28,8) gear(12,[.9,.3,.2]);at(12,-28) gear(36);at(70,0,20) arrow(45);}
 else if(lesson==8){at(0,0,35) rotate([90,0,0]) gear(36);at(-55,0,72) shaft(110,[.95,.65,.1]);for(i=[0:7]) at(-48+i*13,0,72) rotate([90,0,0]) color([.95,.65,.1]) cylinder(h=5,r=15,$fn=24);at(55,0,5) ball(20);}
 else if(lesson==9) chain_loop();
 else if(lesson==10) belt_loop();
 else if(lesson==11){color([.75,.78,.82]) rotate([0,-14,0]) translate([-150,-70,-8]) cube([300,140,8]);at(-55,0,35) wheel(34,20);at(45,0,48) omni(34);at(0,55,45) arrow(65);}
 else if(lesson==12){at(-55,-42,18) beam(9);at(-55,42,18) beam(9);for(x=[-45,35]) for(y=[-48,48]) at(x,y,32) omni(30);at(-5,0,48) brain();at(75,0,35) arrow(55,[.1,.65,.35]);}
 else if(lesson==13){at(-70,-35) beam(11);at(-70,-35,8,55) beam(6,[.9,.3,.15]);at(5,18,8,-25) beam(7,[.15,.65,.55]);at(58,-35,8,90) beam(5);for(p=[[-70,-35],[5,18],[58,-35]]) at(p[0],p[1],12) pin();}
 else if(lesson==14){at(0,0,35) rotate([90,0,0]) color([.95,.65,.1]) cylinder(h=10,r=42,$fn=20);at(28,0,35) rotate([90,0,0]) color([.95,.65,.1]) cylinder(h=10,r=24,$fn=20);at(0,0,92,90) beam(6);at(65,0,95) arrow(40,[.1,.65,.35]);}
 else if(lesson==15){at(0,0,40) rotate([90,0,0]) gear(24,[.9,.3,.15]);at(-45,0,82,25) beam(5,[.15,.65,.55]);at(55,0,5) ball(21);at(55,0,28) shaft(5);}
 else if(lesson==16){at(-85,-28) beam(14);at(-85,28) beam(14);at(-70,0,12) plate(5,3,[.95,.65,.1]);at(0,0,28) gear(18);at(75,0,35) arrow(50,[.1,.65,.35]);}
 else if(lesson==17){at(-45,-38,35) rotate([90,0,0]) cylinder(h=95,r=17,center=true,$fn=28);at(-45,38,35) rotate([90,0,0]) cylinder(h=95,r=17,center=true,$fn=28);at(35,0,35) ball(28);at(-105,0,35) arrow(45,[.1,.65,.35]);}
 else if(lesson==18){arm(20);at(72,-22,48,-18) beam(5,[.95,.65,.1]);at(72,22,48,18) beam(5,[.95,.65,.1]);at(112,0,48) ball(24);}
 else if(lesson==19){at(-95,0,16) battery();at(0,0,18) brain();at(88,-38,20) motor();at(88,42,20) servo();at(-35,0,35) arrow(55,[.95,.75,.1]);}
 else if(lesson==20){at(-65,0,20) motor();at(5,0,20) rotate([90,0,0]) gear(36);at(78,0,35) arrow(50);}
 else if(lesson==21){base_robot();at(0,-105,15) controller();}
 else if(lesson==22){base_robot();color([.95,.85,.2]) translate([-130,-70,1]) cube([260,8,2]);color([.95,.85,.2]) translate([-130,62,1]) cube([260,8,2]);}
 else if(lesson==23){base_robot();at(75,0,35) arrow(65,[.1,.65,.35]);at(35,65,35,90) arrow(55);}
 else if(lesson==24){base_robot();wall(112);at(72,0,38) sensor([.95,.65,.1]);}
 else if(lesson==25){base_robot();wall(125);at(72,0,42) sensor();at(82,0,42) arrow(28,[.2,.75,.95]);}
 else if(lesson==26){at(-55,0,35) sensor([.55,.25,.85]);for(i=[0:2]) at(55,-55+i*55,24) ball(24,[[.9,.15,.15],[.15,.7,.3],[.15,.35,.95]][i]);}
 else if(lesson==27||lesson==28){arm(38);at(88,0,82) ball(13,[.9,.15,.15]);at(45,45,70) arrow(45,[.1,.65,.35]);}
 else if(lesson==29){base_robot();at(95,-55,24) ball(24);at(95,55,12) plate(4,4,[.95,.65,.1]);}
 else if(lesson==30){at(-70,0,5) board();at(35,0,20) servo();at(88,-18,42,-15) beam(4,[.95,.65,.1]);at(88,18,42,15) beam(4,[.95,.65,.1]);}
 else if(lesson==31||lesson==32){at(-65,0,20) motor();at(35,0,34) wheel(34,18);at(35,0,34) rotate([90,0,0]) gear(18,[.2,.75,.95]);}
 else if(lesson==33){rotate([0,-14,0]) at(0,0,8) board();at(75,0,35) arrow(50,[.1,.65,.35]);}
 else if(lesson==34){at(-65,0,5) board();at(65,0,14) sensor();at(-5,0,18) shaft(55,[.95,.75,.1]);}
 else if(lesson==35){at(-70,0,5) board();at(70,0,18) color([.08,.09,.12]) cube([58,105,8],center=true);at(70,0,24) color([.25,.75,.95]) cube([48,88,2],center=true);at(-15,0,42) arrow(48,[.1,.65,.35]);}
 else if(lesson==36){base_robot();at(48,0,82) servo();at(88,-18,95,-15) beam(4,[.95,.65,.1]);at(88,18,95,15) beam(4,[.95,.65,.1]);at(-5,0,72) printed_mount();}
}
if(stage==1) parts_layout();
else if(stage==2){scale([.82,.82,.82]) assembly();at(-125,-72) beam(7);at(85,-72) gear(18);}
else assembly();
