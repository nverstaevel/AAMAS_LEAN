// Dégâts minimaux espérés pour tuer un monstre en terrain nu, k agents armés, règles de Gridcraft (itération de la valeur).
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <thread>
#include <cmath>
#include <algorithm>
using namespace std; int K,R,W,DMG; double EPS=0.02; const int dx[5]={1,-1,0,0,0},dy[5]={0,0,1,-1,0};
struct P{int x,y;}; static int man(P a,P b){return abs(a.x-b.x)+abs(a.y-b.y);}
// prochain pas du monstre (0,0) vers l'agent le plus proche, ou -1 (au hasard)
int pas(P*a){int b=0;for(int i=1;i<K;i++)if(man(a[i],{0,0})<man(a[b],{0,0}))b=i;P T=a[b];int D0=man(T,{0,0});if(D0>6)return -1;int best=-1,bd=D0;static thread_local int vu[17][17];static thread_local int tag=0;tag++;struct N{int x,y,f,d;};static thread_local N q[400];int h=0,t=0;q[t++]={0,0,-1,0};vu[8][8]=tag;
 while(h<t){N n=q[h++];int d=abs(T.x-n.x)+abs(T.y-n.y);if(n.f>=0&&d<bd){bd=d;best=n.f;if(d==1)return best;}if(n.d>=6)continue;for(int i=0;i<4;i++){int X=n.x+dx[i],Y=n.y+dy[i];if(vu[X+8][Y+8]==tag)continue;bool o=false;for(int j=0;j<K;j++)if(a[j].x==X&&a[j].y==Y)o=true;if(o)continue;vu[X+8][Y+8]=tag;q[t++]={X,Y,n.f<0?i:n.f,n.d+1};}}return best;}
int main(int c,char**v){K=atoi(v[1]);R=atoi(v[2]);DMG=atoi(v[3]);W=2*R+1;int H=(10+DMG-1)/DMG;int C=W*W;long N=1;for(int i=0;i<K;i++)N*=C;vector<float>V(N*(H+1),0);vector<double>Dg(N*(H+1),0);
 auto dec=[&](long s,P*a){for(int i=0;i<K;i++){int z=s%C;s/=C;a[i]={z%W-R,z/W-R};}};auto enc=[&](P*a){long s=0;for(int i=K-1;i>=0;i--)s=s*C+((a[i].y+R)*W+a[i].x+R);return s;};auto okp=[&](P*a){for(int i=0;i<K;i++){if(!a[i].x&&!a[i].y)return false;for(int j=0;j<i;j++)if(a[i].x==a[j].x&&a[i].y==a[j].y)return false;}return true;};
 // états symétriques non exploités. Pour chaque nb de coups restants h (1..H), itérer.
 for(int h=1;h<=H;h++){vector<float>U(N,20);for(int it=0;it<3000;it++){vector<double>dl(8,0);vector<thread>th;for(int w=0;w<8;w++)th.emplace_back([&,w]{for(long s=w;s<N;s+=8){P a[4];dec(s,a);if(!okp(a))continue;double b=1e9;int J=1;for(int i=0;i<K;i++)J*=5;
   for(int j=0;j<J;j++){P n[4];for(int i=0;i<K;i++)n[i]=a[i];bool at[4];int hh=h,z=j;bool ok=true;for(int i=0;i<K&&ok;i++){int m=z%5;z/=5;at[i]=false;if(m==4){if(man(n[i],{0,0})==1&&hh>0){at[i]=true;hh--;}}else{P q={n[i].x+dx[m],n[i].y+dy[m]};if(abs(q.x)>R||abs(q.y)>R||(!q.x&&!q.y&&hh>0)){ok=false;break;}for(int l=0;l<K;l++)if(l!=i&&n[l].x==q.x&&n[l].y==q.y)ok=false;n[i]=q;}}if(!ok)continue;if(hh==0){b=min(b,EPS);continue;}
     auto val=[&](int m){P q[4];double d=0;for(int i=0;i<K;i++){q[i]={n[i].x-dx[m],n[i].y-dy[m]};if(man(q[i],{0,0})==1&&!at[i])d+=2;}for(int i=0;i<K;i++){q[i].x=max(-R,min(R,q[i].x));q[i].y=max(-R,min(R,q[i].y));}if(!okp(q))return d+20.;long t=enc(q);return d+(hh==h?U[t]:V[hh*N+t]);};
     double e=.2*val(4);int p=pas(n);if(p>=0)e+=.8*val(p);else{int l=0;double x=0;for(int m=0;m<4;m++){bool o=false;for(int i=0;i<K;i++)if(n[i].x==dx[m]&&n[i].y==dy[m])o=true;if(!o){l++;x+=val(m);}}e+=.8*(l?x/l:val(4));}
     b=min(b,e+EPS);}
   dl[w]=max(dl[w],fabs(b-U[s]));U[s]=b;}});for(auto&t:th)t.join();double m=0;for(double d:dl)m=max(m,d);if(m<1e-3)break;}
  for(long s=0;s<N;s++)V[h*N+s]=U[s];}
 // départ : agents groupés, à distance R du monstre
 P a[4];double b=1e9,w=0;long cnt=0;double sm=0;for(long s=0;s<N;s++){dec(s,a);if(!okp(a))continue;int mn=99;for(int i=0;i<K;i++)mn=min(mn,man(a[i],{0,0}));if(mn<3)continue;double x=V[H*N+s];b=min(b,x);w=max(w,x);sm+=x;cnt++;}
 printf("%d agent(s), épée à %d : coût espéré (dégâts + %.2f par tour) moyen %.2f, meilleur départ %.2f, pire %.2f\n",K,DMG,EPS,sm/cnt,b,w);}
