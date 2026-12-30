// Tiny headless, deterministic, perspective-correct textured triangle rasterizer.
// Input contains actual registered vanilla model faces; no posed facade is synthesized.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
struct V {float x,y,z,u,v;};
extern "C" void civic_render(const float* quads,int nq,const uint8_t* textures,int w,int h,float focal,const double* eye,const double* basis,uint8_t* image) {
 std::vector<float> depth(w*h,1.e20f);const float near=.15f;
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){float t=float(y)/h;auto p=image+(y*w+x)*3;p[0]=142+68*t;p[1]=177+44*t;p[2]=196+33*t;}
 struct Item {int i;float z;};std::vector<Item> translucent;
 auto pass=[&](int i,bool trans){const auto* row=quads+i*23;V q[7],clipped[8];int n=4,k=0;float zsum=0;for(int a=0;a<4;a++){const float* v=row+a*5;double dx=v[0]-eye[0],dy=v[1]-eye[1],dz=v[2]-eye[2];q[a]={(float)(dx*basis[0]+dy*basis[3]+dz*basis[6]),(float)(dx*basis[1]+dy*basis[4]+dz*basis[7]),(float)(dx*basis[2]+dy*basis[5]+dz*basis[8]),v[3],v[4]};zsum+=q[a].z;}
  if(!trans && row[22]>0.5f){translucent.push_back({i,zsum});return;}
  for(int j=0;j<n;j++){auto a=q[(j+n-1)%n],b=q[j];if((a.z>=near)!=(b.z>=near)){float t=(near-a.z)/(b.z-a.z);clipped[k++]={a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t,near,a.u+(b.u-a.u)*t,a.v+(b.v-a.v)*t};}if(b.z>=near)clipped[k++]=b;}
  if(k<3)return;for(int j=0;j<k;j++){auto &v=clipped[j];float iz=1.f/v.z;v.x=w*.5f+v.x*focal*iz;v.y=h*.5f+v.y*focal*iz;v.u*=iz;v.v*=iz;v.z=iz;}
  for(int j=1;j<k-1;j++){auto a=clipped[0],b=clipped[j],c=clipped[j+1];float den=(b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y);if(fabs(den)<1.e-6f)continue;int x0=std::max(0,(int)floor(std::min({a.x,b.x,c.x}))),x1=std::min(w-1,(int)ceil(std::max({a.x,b.x,c.x}))),y0=std::max(0,(int)floor(std::min({a.y,b.y,c.y}))),y1=std::min(h-1,(int)ceil(std::max({a.y,b.y,c.y})));const auto tex=textures+int(row[20])*16*16*4;
   for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float sx=x+.5f-c.x,sy=y+.5f-c.y;float l=((b.y-c.y)*sx+(c.x-b.x)*sy)/den,m=((c.y-a.y)*sx+(a.x-c.x)*sy)/den,r=1.f-l-m;if(l<-.00001||m<-.00001||r<-.00001)continue;float iz=a.z*l+b.z*m+c.z*r;if(iz<=0)continue;float z=1.f/iz;int p=y*w+x;if(z>=depth[p]-.00005f)continue;int u=std::clamp(int((a.u*l+b.u*m+c.u*r)*z*16),0,15),v=std::clamp(int((a.v*l+b.v*m+c.v*r)*z*16),0,15);auto px=tex+(v*16+u)*4;if(px[3]<3)continue;float alpha=px[3]/255.f,s=row[21];auto out=image+p*3;for(int ci=0;ci<3;ci++)out[ci]=std::clamp(int(out[ci]*(1-alpha)+px[ci]*s*alpha),0,255);if(px[3]>=220)depth[p]=z;}
  }
 };
 for(int i=0;i<nq;i++)pass(i,false);std::sort(translucent.begin(),translucent.end(),[](auto a,auto b){return a.z>b.z;});for(auto a:translucent)pass(a.i,true);
}
