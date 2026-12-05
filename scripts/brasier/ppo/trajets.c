// Les automatismes de trajet des camions : de la destination choisie au champ de distances à descendre, et le temps de route vers chaque bloc.
#include <string.h>
#define LOIN 250
static const unsigned char C[12]={2,3,3,0,2,2,2,2,0,1,3,1}; // coût d'entrée, 0 = infranchissable
// temps de route par coûts croissants. d part des cases de q (à 0). sens 1 : vers le but ; sens 0 : depuis la case de départ
static void champ(const unsigned char*c,int H,int*q,int nq,unsigned char*d,int sens){
  int N=H*H;static _Thread_local int B[4][5*4096];int n[4]={0};memset(d,LOIN,N);for(int i=0;i<nq;i++){d[q[i]]=0;B[0][n[0]++]=q[i];}int vide=0;
  for(int k=0;k<LOIN&&vide<4;k++){int b=k&3;if(!n[b]){vide++;continue;}vide=0;for(int z=0;z<n[b];z++){int i=B[b][z];if(d[i]!=k)continue;int y=i/H,x=i%H;
      for(int m=0;m<4;m++){int Y=y+(m==0?-1:m==1),X=x+(m==2?-1:m==3);if(Y<0||X<0||Y>=H||X>=H)continue;int j=Y*H+X,e=c[j]?k+(sens?c[i]:c[j]):LOIN;if(e<d[j]){d[j]=e;B[e&3][n[e&3]++]=j;}}}n[b]=0;}}
static int va(int a){return a<0?-a:a;}
// temps de route de chaque camion vers chaque bloc de 4x4 cases
void temps(const unsigned char*ter,const unsigned char*cru,const unsigned char*fp,int n,int F,int H,unsigned char*out){int N=H*H,L=H/4;unsigned char c[4096],d[4096];
  for(int k=0;k<n;k++){for(int i=0;i<N;i++)c[i]=cru[k*N+i]?0:C[ter[k*N+i]];for(int f=0;f<F;f++){int p=fp[2*(k*F+f)]*H+fp[2*(k*F+f)+1];unsigned char*o=out+(k*F+f)*L*L;champ(c,H,&p,1,d,0);memset(o,LOIN,L*L);
      for(int y=0;y<H;y++)for(int x=0;x<H;x++){unsigned char v=d[y*H+x],*w=o+(y/4)*L+x/4;if(v<*w)*w=v;}}}}
// choix : un bloc, ou L*L pour aller remplir. Dans le bloc : le feu connu le plus proche et le plus près des maisons, sinon la case praticable la plus centrale.
void champs(const unsigned char*ter,const unsigned char*cru,const unsigned char*rech,const unsigned char*hd,const unsigned char*fp,const unsigned char*eau,const unsigned char*choix,int n,int F,int H,unsigned char*out){int N=H*H,L=H/4;unsigned char c[4096];int q[4096];
  for(int k=0;k<n;k++){const unsigned char*T=ter+k*N,*U=cru+k*N,*R=rech+k*N,*M=hd+k*N;for(int i=0;i<N;i++)c[i]=U[i]?0:C[T[i]];
    for(int f=0;f<F;f++){int z=k*F+f,py=fp[2*z],px=fp[2*z+1],b=choix[z],nq=0;if(b>=L*L||!eau[z]){for(int i=0;i<N;i++)if(R[i]&&c[i])q[nq++]=i;}
      else{int by=b/L*4,bx=b%L*4,s=1<<30,t=-1,u=1<<30,v=-1;for(int y=by;y<by+4;y++)for(int x=bx;x<bx+4;x++){int i=y*H+x;if(U[i]){int e=2*(va(y-py)+va(x-px))+4*M[i];if(e<s){s=e;t=i;}}else if(c[i]){int e=va(2*(y-by)-3)+va(2*(x-bx)-3);if(e<u){u=e;v=i;}}}
        if(t>=0){int y=t/H,x=t%H;if(y&&c[t-H])q[nq++]=t-H;if(y<H-1&&c[t+H])q[nq++]=t+H;if(x&&c[t-1])q[nq++]=t-1;if(x<H-1&&c[t+1])q[nq++]=t+1;}if(!nq&&v>=0)q[nq++]=v;}
      champ(c,H,q,nq,out+z*N,1);}}}
