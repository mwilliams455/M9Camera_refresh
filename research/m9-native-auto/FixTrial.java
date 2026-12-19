package com.particlesdevs.photoncamera.m9.render;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.util.Arrays;

/** Offline fixture for the no-history white. No app hooks or persistent state. */
public final class FixTrial {
    private static double percentile(double[] values, int n, double p) {
        Arrays.sort(values,0,n);
        double i=p*(n-1);
        int a=(int)Math.floor(i), b=(int)Math.ceil(i);
        return values[a]+(values[b]-values[a])*(i-a);
    }

    private static double distance(double[] x,double[] n){
        return Math.max(Math.abs(Math.log((x[0]/x[1])/n[0])),
                        Math.abs(Math.log((x[2]/x[1])/n[2])));
    }

    private static boolean valid(double[] x) {
        for(double v:x) if(!(v>.01 && v<.80)) return false;
        return true;
    }

    // Same neutral selection as start_white.choose()['broad'].
    static double[] start(M9AutoHistory464 base,double[] n,double[][] grid) {
        int count=0,all=0;
        double[] red=new double[grid.length],blue=new double[grid.length];
        for(double[] x:grid) if(valid(x)) {
            all++;
            if(distance(x,n)<=.30){
                red[count]=x[0]/x[1];
                blue[count++]=x[2]/x[1];
            }
        }
        if(count<60)return n;
        double[] middle={percentile(red,count,.5),1,percentile(blue,count,.5)};
        int far=0,large=0,close=0;
        double[] green=new double[grid.length];
        for(double[] x:grid) if(valid(x)){
            double d=distance(x,middle);
            if(d>.15)far++;
            if(d<=.12)green[large++]=x[1];
            if(d<=.06 && distance(x,n)<=.30){
                red[close]=x[0]/x[1];blue[close++]=x[2]/x[1];
            }
        }
        if(close==0 || large<180 || far*10<all ||
            percentile(green,large,.9)<1.5*percentile(green,large,.1) ||
            Math.max(Math.abs(middle[0]-n[0]),Math.abs(middle[2]-n[2]))<1e-12)return n;
        try{
            base.read(new double[]{percentile(red,close,.5),1,percentile(blue,close,.5)});
            if(Math.abs(base.read(middle)[1]-base.read(n)[1])<=.003)return middle;
        }catch(IllegalArgumentException invalid){return n;}
        return n;
    }

    private static double[] read(DataInputStream in,int n)throws Exception{
        double[] x=new double[n];
        for(int i=0;i<n;i++) x[i]=in.readDouble();
        return x;
    }

    public static void main(String[] args)throws Exception{
        try(DataInputStream in=new DataInputStream(new BufferedInputStream(System.in))){
            int cases=in.readInt();
            for(int i=0;i<cases;i++){
                int bv=in.readInt();
                M9AutoHistory464 m=new M9AutoHistory464("test",21,read(in,9),17,read(in,9),new double[0][]);
                double[] n=read(in,3);
                double[][] grid=new double[600][];
                for(int j=0;j<600;j++)grid[j]=read(in,3);
                int before=Arrays.deepHashCode(grid);
                double[] s=start(m,n,grid);
                M9AutoHistory464.Projection p;
                try {
                    p=m.nearest464(s);
                } catch (IllegalArgumentException invalid) {
                    // A colour outside the Java solver's physical range keeps the original path.
                    System.out.println(s[0]+" "+s[2]+" 0 0 0 0 0 0 0 0 -1");
                    continue;
                }
                M9HistoryTrial464.Replay a=new M9HistoryTrial464.Replay(grid,bv,n,p);
                if(Arrays.deepHashCode(grid)!=before || m.usable)throw new AssertionError("state changed");
                System.out.println(s[0]+" "+s[2]+" "+p.kelvin+" "+a.pre[0]+" "+a.pre[1]+" "+
                    a.post[0]+" "+a.post[1]+" "+a.after[0]+" "+a.after[2]+" "+a.result.valid+
                    " "+("SCORED".equals(a.status)?1:0));
            }
            if(in.read()!=-1)throw new AssertionError("extra input");
        }
    }
}
