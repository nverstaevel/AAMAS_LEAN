'use strict';const M=require('./monde'),{charge}=require('./cartes');
const KEYS=['ret','deg','dm','maisons','brule','eteints','alertes','chutes','t'];
function stats(L){const n=L.length,o={};for(const k of KEYS){const m=L.reduce((s,r)=>s+r[k],0)/n;o[k]=m;o['e_'+k]=Math.sqrt(L.reduce((s,r)=>s+(r[k]-m)**2,0)/n/(n-1));}return o;}
function ligne(nom,L,B){const o=stats(L);let d='';if(B){const D=L.map((r,i)=>r.ret-B[i].ret),n=D.length,m=D.reduce((a,b)=>a+b,0)/n;d=` | écart apparié ${m.toFixed(2)} ±${Math.sqrt(D.reduce((s,v)=>s+(v-m)**2,0)/n/(n-1)).toFixed(2)}`;}console.log(nom.padEnd(34),'ret',o.ret.toFixed(2),'±'+o.e_ret.toFixed(2),'dég',o.deg.toFixed(0),'maisons',o.dm.toFixed(1),'perdues',o.maisons.toFixed(2),'brûlé',o.brule.toFixed(3),'éteints',o.eteints.toFixed(1),'alertes',o.alertes.toFixed(1),'chutes',o.chutes.toFixed(2),'t',o.t.toFixed(0)+d);}
const joue=(C,pol,cfg)=>C.map(c=>M.episode(c,c.cle,pol,cfg).bilan());module.exports={stats,ligne,joue,charge};
