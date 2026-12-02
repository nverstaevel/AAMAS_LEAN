// Optimum exact par programmation dynamique : nombre maximal de soupes servies en 400 tours.
// clang -O3 opt.c -o opt ; ./opt "ligne1/ligne2/..." horizon "comptoirs utilisables (indices)"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#define NT 10
typedef unsigned char u8; typedef long long ll;
int L,H,nv[2],cellv[2][40],idx[2][200],np,pots[2],nk,kc[6],st[2]; char g[200]; int dd[4];
int NS[2]; int suiv[2][160][4], devant[2][160]; ll Ntot; u8 *V0,*V1; int KB=4;
#define PB 23
static ll POT,KON;
static inline ll enc(int s0,int h0,int s1,int h1,ll p,ll k){return ((((ll)s0*4+h0)*NS[1]+s1)*4+h1)*POT*KON+p*KON+k;}
typedef struct{int h,r;}Res;
static int interact(int pl,int s,int*h,int*pot,int*k){int f=devant[pl][s];char t=g[f];if(t=='X'){for(int i=0;i<nk;i++)if(kc[i]==f){if(*h&&!k[i]){k[i]=*h;*h=0;}else if(!*h&&k[i]){*h=k[i];k[i]=0;}return 0;}return 0;}
 if(t=='O'){if(!*h)*h=1;}else if(t=='D'){if(!*h)*h=2;}else if(t=='P'){for(int i=0;i<np;i++)if(pots[i]==f){if(*h==2&&pot[i]==PB-1){pot[i]=0;*h=3;}else if(*h==1&&pot[i]<3){pot[i]++;*h=0;}}}else if(t=='S'&&*h==3){*h=0;return 1;}return 0;}
// pot : 0,1,2 oignons ; pendant le tour, 3 oignons = code 3 "à démarrer" ; en fin de tour code 3..22 = tic 1..20
typedef struct{int a,b;}Job;
static void*work(void*v){Job*j=v;for(int s0=j->a;s0<j->b;s0++)for(int h0=0;h0<4;h0++)for(int s1=0;s1<NS[1];s1++){int c0=s0>>2,c1=s1>>2;int colis=cellv[0][c0]==cellv[1][c1];for(int h1=0;h1<4;h1++){ll base=enc(s0,h0,s1,h1,0,0);if(colis){memset(V1+base,0,POT*KON);continue;}
  for(ll p=0;p<POT;p++)for(ll k=0;k<KON;k++){int P0[2]={(int)(p%PB),(int)(p/PB)},K0[6];ll q=k;for(int i=0;i<nk;i++){K0[i]=q%KB;q/=KB;}u8 best=0;
   for(int m=0;m<4;m++){int i0=m&1,i1=m>>1;int P[2]={P0[0],P0[1]},K[6]={K0[0],K0[1],K0[2],K0[3],K0[4],K0[5]},a=h0,b=h1,r=0;
    // cuisson : on travaille sur des codes "début de tour"
    if(i0){int x=a;r+=interact(0,s0,&a,P,K);(void)x;} if(i1)r+=interact(1,s1,&b,P,K);
    ll pp=0;for(int i=np-1;i>=0;i--){int c=P[i];if(P0[i]<3&&c==3)c=3;else if(c>=3&&c<PB-1)c++;pp=pp*PB+c;}ll kk=0;for(int i=nk-1;i>=0;i--)kk=kk*KB+K[i];
    ll off=pp*KON+kk;
    for(int x0=0;x0<(i0?1:5);x0++)for(int x1=0;x1<(i1?1:5);x1++){int t0=s0,t1=s1;if(!i0&&x0<4)t0=suiv[0][s0][x0];if(!i1&&x1<4)t1=suiv[1][s1][x1];int C0=cellv[0][t0>>2],C1=cellv[1][t1>>2],o0=cellv[0][c0],o1=cellv[1][c1];if(C0==C1||(C0==o1&&C1==o0)){t0=(c0<<2)|(t0&3);t1=(c1<<2)|(t1&3);}
     u8 w=V0[enc(t0,a,t1,b,0,0)+off]+r;if(w>best)best=w;}}
   V1[base+p*KON+k]=best;}}}return 0;}
int main(int n,char**v){char*s=strdup(v[1]);int T=atoi(v[2]);H=0;for(char*l=strtok(s,"/");l;l=strtok(0,"/")){L=strlen(l);memcpy(g+H*L,l,L);H++;}int dep[2];for(int i=0;i<L*H;i++)if(g[i]=='1'||g[i]=='2'){dep[g[i]-'1']=i;g[i]=' ';}dd[0]=-L;dd[1]=L;dd[2]=1;dd[3]=-1;for(int i=0;i<L*H;i++)if(g[i]=='P')pots[np++]=i;
 if(n>3&&*v[3])for(char*l=strtok(v[3],",");l;l=strtok(0,","))kc[nk++]=atoi(l);if(n>4)KB=atoi(v[4]);
 for(int p=0;p<2;p++){int q[200],nq=0;memset(idx[p],-1,sizeof idx[p]);q[nq++]=dep[p];idx[p][dep[p]]=0;for(int i=0;i<nq;i++)for(int d=0;d<4;d++){int e=q[i]+dd[d];if(g[e]==' '&&idx[p][e]<0){idx[p][e]=nq;q[nq++]=e;}}nv[p]=nq;NS[p]=nq*4;for(int i=0;i<nq;i++){cellv[p][i]=q[i];for(int o=0;o<4;o++){devant[p][i*4+o]=q[i]+dd[o];for(int d=0;d<4;d++){int e=q[i]+dd[d];suiv[p][i*4+o][d]=(g[e]==' '?idx[p][e]:i)*4+d;}}}}
 POT=1;for(int i=0;i<np;i++)POT*=PB;KON=1;for(int i=0;i<nk;i++)KON*=KB;Ntot=(ll)NS[0]*4*NS[1]*4*POT*KON;fprintf(stderr,"états %lld\n",Ntot);V0=calloc(Ntot,1);V1=calloc(Ntot,1);
 for(int t=1;t<=T;t++){pthread_t th[NT];Job J[NT];for(int i=0;i<NT;i++){J[i].a=NS[0]*i/NT;J[i].b=NS[0]*(i+1)/NT;pthread_create(th+i,0,work,J+i);}for(int i=0;i<NT;i++)pthread_join(th[i],0);u8*x=V0;V0=V1;V1=x;if(t%100==0||t==T)printf("horizon %d : %d soupes\n",t,V0[enc(0,0,0,0,0,0)]),fflush(stdout);}}
