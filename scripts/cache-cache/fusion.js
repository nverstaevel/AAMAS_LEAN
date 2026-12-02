const fs=require('fs'),[,,a,b,c]=process.argv,A=JSON.parse(fs.readFileSync(a)),B=JSON.parse(fs.readFileSync(b));fs.writeFileSync(c,JSON.stringify({nh:A.nh,H:A.H,S:B.S,parties:A.parties}));
