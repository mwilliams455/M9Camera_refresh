// GPUNOISE476 check: the GPU RAW noise filter must give exactly the processor filter's samples.
//
// Synthetic scenes (gradients, edges, fine texture, censored blobs, three noise levels, every
// Bayer phase offset, a width that is not a multiple of 16 with a partial last strip, 12.5 MP and
// a 50 MP-wide strip) are filtered three ways:
//   exact     phase_noise_symtile_adaptive_exact (what the photo uses today)
//   imitated  the shader's arithmetic in single precision on the processor, once as written and
//             once with every division and exp() pushed to the worst error OpenGL ES allows,
//             then the app's own finalisation (phase_noise_gpu476_finalize)
//   gpu       phase_noise_gpu476 through EGL, when a GPU (here Mesa's software one) is available
// Every sample must match. Also reports how close any error came to its allowed band.
//   selftest [--require-gpu] [--full]   (--full adds the whole 8192 x 6144 frame)
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <random>
#include <string>
#include <vector>

extern "C" int phase_noise_symtile_adaptive_exact(const uint16_t*,const float*,const uint8_t*,int,int,uint16_t*,int);
extern "C" int phase_noise_gpu476_finalize(const uint16_t*,const float*,const uint8_t*,int,int,const float*,int,int,uint16_t*,int,double*);
extern "C" int phase_noise_gpu476(const uint16_t*,const float*,const uint8_t*,int,int,uint16_t*,int,double*);
extern "C" const char* phase_noise_gpu476_info();
extern "C" double phase_noise_gpu476_sample_ratio_limit();
extern "C" void phase_noise_gpu476_bound_constants(double*);

namespace {

struct Scene {int w,h;std::vector<uint16_t> raw;std::vector<float> var;std::vector<uint8_t> clip;std::string name;};

Scene makeScene(int w,int h,int phase,double a,double b,unsigned seed,const char* label){
 Scene s{w,h,std::vector<uint16_t>(size_t(w)*h),std::vector<float>(size_t(w)*h),std::vector<uint8_t>(size_t(w)*h),label};
 std::mt19937_64 rng(seed);std::normal_distribution<double> gauss(0.,1.);std::uniform_real_distribution<double> uni(0.,1.);
 struct Rect {int x0,y0,x1,y1;double level;};
 std::vector<Rect> rects;
 for(int k=0;k<40;k++){
  int x0=int(uni(rng)*w),y0=int(uni(rng)*h);int x1=std::min(w,x0+8+int(uni(rng)*w/4)),y1=std::min(h,y0+8+int(uni(rng)*h/4));
  rects.push_back({x0,y0,x1,y1,uni(rng)*1.4-0.2});
 }
 const double channel[4]={0.55,1.0,1.0,0.7};
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
  const int p=(((y+phase)>>0)&1)*2+((x+(phase>>1))&1);
  double base=0.08+0.5*double(x)/w+0.3*double(y)/h+0.08*std::sin(x*0.37)*std::cos(y*0.21)+0.05*std::sin((x+y)*1.9);
  for(const Rect& r:rects)if(x>=r.x0&&x<r.x1&&y>=r.y0&&y<r.y1)base=r.level;
  const double signal=std::clamp(base*channel[p],0.,1.3)*60000.;
  const double gain=1.+0.8*(std::pow((x-w*.5)/(w*.5),2)+std::pow((y-h*.5)/(h*.5),2));
  const double variance=(a*signal+b)*gain*gain;
  const double value=signal+std::sqrt(variance)*gauss(rng);
  const size_t i=size_t(y)*w+x;
  const long q=std::lround(value);
  s.raw[i]=uint16_t(std::clamp(q,0L,65535L));
  s.var[i]=float(variance);
  s.clip[i]=q<=0||q>=65535;
 }
 // A few censored blobs inside the frame, as dead or saturated photosites would be.
 for(int k=0;k<200;k++){
  const int cx=6+int(uni(rng)*(w-12)),cy=6+int(uni(rng)*(h-12)),r=int(uni(rng)*5);
  for(int y=std::max(0,cy-r);y<std::min(h,cy+r+1);y++)for(int x=std::max(0,cx-r);x<std::min(w,cx+r+1);x++)s.clip[size_t(y)*w+x]=1;
 }
 return s;
}

inline uint32_t hash(uint64_t k){k^=k>>33;k*=0xff51afd7ed558ccdULL;k^=k>>33;k*=0xc4ceb9fe1a85ec53ULL;k^=k>>33;return uint32_t(k);}
inline float ulpOf(float v){v=std::fabs(v);return std::nextafter(v,INFINITY)-v;}
// worst=false: exact single-precision result. worst=true: pushed by the full allowed error
// (never across zero: a GPU's division or exp() does not change the sign).
inline float allow(float v,float ulps,uint64_t key,bool worst){
 if(!worst||v==0.f||!std::isfinite(v))return v;
 const float r=(hash(key)&1u)?v+ulps*ulpOf(v):v-ulps*ulpOf(v);
 return (r>0.f)==(v>0.f)?r:0.f;
}

// The shader's arithmetic (phase_noise_gpu.cpp kShader), in the same order, in single precision.
std::vector<float> imitate(const Scene& s,bool worst){
 const int w=s.w,h=s.h;std::vector<float> out(size_t(w)*h*2,0.f);
 double k[3];phase_noise_gpu476_bound_constants(k);
 const float K1=float(k[0]),K2=float(k[1]),K3=float(k[2]);
 const uint16_t* raw=s.raw.data();const float* var=s.var.data();const uint8_t* clip=s.clip.data();
 #pragma omp parallel for schedule(dynamic,8)
 for(int y=6;y<h-6;y++)for(int x=6;x<w-6;x++){
  const int i=y*w+x;if(clip[i]||!(var[i]>0.f))continue;
  const float centre=float(raw[i]);float S=0.f,W=1.f,A1=0.f,A2=0.f;int n=0;
  for(int dy=-4;dy<=4;dy+=2)for(int dx=-4;dx<=4;dx+=2){
   if(!dx&&!dy)continue;
   n++;
   const int j=i+dy*w+dx;if(clip[j])continue;
   float dist=0.f;int cnt=0,q=0;
   for(int qy=-2;qy<=2;qy+=2)for(int qx=-2;qx<=2;qx+=2){
    q++;const int a=i+qy*w+qx,b=a+dy*w+dx;
    if(clip[a]||clip[b])continue;
    const float v=var[a]+var[b];if(!(v>0.f))continue;
    const float d=float(raw[a])-float(raw[b]);
    dist+=allow(d*d/v,2.5f,uint64_t(i)*1024+n*16+q,worst);cnt++;
   }
   if(cnt<7)continue;
   const float xarg=-2.f*std::max(0.f,allow(dist/float(cnt),2.5f,uint64_t(i)*1024+n*16+11,worst)-1.f);
   const float wgt=allow(std::exp(xarg),3.f+2.f*std::fabs(xarg),uint64_t(i)*1024+n*16+12,worst);
   const float d=float(raw[j])-centre,ad=std::fabs(d);
   S+=wgt*d;W+=wgt;A1+=wgt*ad;A2+=wgt*std::fabs(xarg)*ad;
  }
  const float delta=allow(S/W,2.5f,uint64_t(i)*1024+1000,worst);
  out[2*size_t(i)]=delta;
  out[2*size_t(i)+1]=(K1*A1+K2*A2)/W+K3*std::fabs(delta);
 }
 return out;
}

struct Result {uint64_t differ=0;int maxDiff=0;};
Result compare(const std::vector<uint16_t>& a,const std::vector<uint16_t>& b){
 Result r;for(size_t i=0;i<a.size();i++){int d=std::abs(int(a[i])-int(b[i]));r.differ+=d!=0;r.maxDiff=std::max(r.maxDiff,d);}return r;
}

} // namespace

int main(int argc,char** argv){
 bool requireGpu=false,full=false;
 for(int k=1;k<argc;k++){if(!std::strcmp(argv[k],"--require-gpu"))requireGpu=true;if(!std::strcmp(argv[k],"--full"))full=true;}
 struct Spec {int w,h,phase;double a,b;unsigned seed;const char* label;};
 std::vector<Spec> specs={
  {1154,866,0,2.,50.,1,"small-low-noise"},{1154,866,1,20.,500.,2,"small-mid-noise"},
  {1154,866,2,80.,4000.,3,"small-high-noise"},{1154,866,3,40.,20000.,4,"small-dark-noisy"},
  {2010,1500,1,10.,800.,8,"partial-last-strip"},
  {4096,3072,1,30.,1500.,5,"12.5MP-mid-noise"},{8192,1024,2,60.,3000.,6,"50MP-width-strip"}};
 if(full)specs.push_back({8192,6144,0,40.,2000.,7,"50MP-full"});
 const int workers=8;bool ok=true,gpuSeen=false;
 for(const Spec& sp:specs){
  Scene s=makeScene(sp.w,sp.h,sp.phase,sp.a,sp.b,sp.seed,sp.label);
  const size_t count=size_t(s.w)*s.h;
  std::vector<uint16_t> exact(count),test(count);
  if(phase_noise_symtile_adaptive_exact(s.raw.data(),s.var.data(),s.clip.data(),s.w,s.h,exact.data(),workers)){std::printf("exact filter failed\n");return 2;}
  for(int worst=0;worst<2;worst++){
   std::vector<float> g=imitate(s,worst!=0);
   double acc[6]={};
   phase_noise_gpu476_finalize(s.raw.data(),s.var.data(),s.clip.data(),s.w,s.h,g.data(),0,s.h,test.data(),workers,acc);
   Result r=compare(exact,test);
   const bool pass=r.differ==0&&acc[5]==0&&acc[4]<=phase_noise_gpu476_sample_ratio_limit();
   ok=ok&&pass;
   std::printf("GPUNOISE476 %-18s %5dx%-5d imitated-%s: differ %llu (max %d) | rechecked %.2f%% | sampled %.0f, max error %.5f = %.3f of band%s | %s\n",
     s.name.c_str(),s.w,s.h,worst?"worst":"ideal",(unsigned long long)r.differ,r.maxDiff,100.*acc[0]/std::max(1.,acc[2]),
     acc[1],acc[3],acc[4],acc[5]!=0?" | invalid values":"",pass?"ok":"FAIL");
  }
  double gs[20]={};
  const int rc=phase_noise_gpu476(s.raw.data(),s.var.data(),s.clip.data(),s.w,s.h,test.data(),workers,gs);
  if(rc==-11||rc==-4||rc==-5||rc==-2){
   std::printf("GPUNOISE476 %-18s gpu: not available (%d: %s)\n",s.name.c_str(),rc,phase_noise_gpu476_info());
   if(requireGpu)ok=false;
   continue;
  }
  gpuSeen=true;
  Result r=compare(exact,test);
  const bool pass=rc==0&&r.differ==0;
  ok=ok&&pass;
  std::printf("GPUNOISE476 %-18s %5dx%-5d gpu: status %d, differ %llu (max %d) | rechecked %.2f%% | sampled %.0f, max error %.5f = %.3f of band | %.0f strips of %.0f rows | setup %.0f ms, upload %.0f, wait %.0f, finalise %.0f, total %.0f | %s\n",
    s.name.c_str(),s.w,s.h,rc,(unsigned long long)r.differ,r.maxDiff,100.*gs[6]/std::max(1.,gs[12]),gs[7],gs[8],gs[9],gs[10],gs[11],
    gs[1],gs[2],gs[3],gs[4],gs[5],pass?"ok":"FAIL");
 }
 std::printf("GPUNOISE476 gpu: %s\n",phase_noise_gpu476_info());
 if(requireGpu&&!gpuSeen)ok=false;
 std::printf("GPUNOISE476 %s\n",ok?"PASS":"FAIL");
 return ok?0:1;
}
