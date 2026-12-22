// cc -O3 tools/contours.c -lm -o contours; ./contours 1 | magick ppm:- out.jpg
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
static double field(double x, double y) {
    return sin(x + sin(1.7*y)) + .66*cos(1.4*y + .7*sin(1.8*x))
        + .28*sin(2.4*x-y + cos(2*y)) + .085*cos(5*x+3*y+sin(7*y))
        + .027*sin(11*y-8*x+.7*cos(12*x)) + .009*cos(23*x+14*y);
}
static double height(int i, int j, int mode) {
    double x = i/530.0, y = j/530.0;
    return (3+field(x+mode*4, y+mode*5))*(mode==1?10:17);
}
int main(int argc, char **argv) {
    int mode=argc>1?atoi(argv[1]):1;
    puts("P6\n3840 2160\n255");
    for(int j=0;j<2160;j++) for(int i=0;i<3840;i++) {
        double z=height(i,j,mode), d=hypot(height(i+1,j,mode)-z,height(i,j+1,mode)-z);
        double r=round(z), w=fmod(r,5)==0?1.35:.68;
        double ink=fmin(1,fmax(0,w+.5-fabs(z-r)/fmax(d,.00001)));
        double a=(.6+.4*sin(i*.0014+j*.0018))*ink*w + floor(z)*.002;
        putchar(6+39*a); putchar(17+(mode==1?103:64)*a); putchar(31+(mode==1?85:121)*a);
    }
}
