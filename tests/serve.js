// Static file server with HTTP range support (like GitHub Pages). Usage: node tests/serve.js docs [port]
const http=require('http'),fs=require('fs'),path=require('path');
const root=process.argv[2], types={'.html':'text/html','.js':'application/javascript','.json':'application/json','.mp3':'audio/mpeg','.png':'image/png','.webmanifest':'application/manifest+json'};
http.createServer((q,r)=>{let f=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';
 fs.stat(f,(e,st)=>{if(e){r.writeHead(404);return r.end()}const t=types[path.extname(f)]||'application/octet-stream';const m=/bytes=(\d*)-(\d*)/.exec(q.headers.range||'');
  if(m){const s=m[1]?+m[1]:0,en=m[2]?+m[2]:st.size-1;r.writeHead(206,{'Content-Type':t,'Content-Range':`bytes ${s}-${en}/${st.size}`,'Accept-Ranges':'bytes','Content-Length':en-s+1});fs.createReadStream(f,{start:s,end:en}).pipe(r)}
  else{r.writeHead(200,{'Content-Type':t,'Accept-Ranges':'bytes','Content-Length':st.size});fs.createReadStream(f).pipe(r)}})}).listen(+process.argv[3]||8891);
