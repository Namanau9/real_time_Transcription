// For the disposable CI Compose stack only. Restarts its API and database.
import assert from "node:assert/strict"
import {execFileSync} from "node:child_process"
const base="http://localhost:8080/api/v1/"
const bootstrap=await fetch(base+"session",{method:"POST",headers:{Origin:"http://localhost:8080"}})
assert.equal(bootstrap.status,200)
const cookie=bootstrap.headers.getSetCookie()[0].split(";")[0]
const headers={cookie,origin:"http://localhost:8080","content-type":"application/json","x-csrf-token":(await bootstrap.json()).csrf}
const created=await fetch(base+"transcriptions",{method:"POST",headers,body:JSON.stringify({title:"Restart smoke",content:"Persistent synthetic text"})})
assert.equal(created.status,201)
const url=base+"transcriptions/"+(await created.json()).id
execFileSync("docker",["compose","restart","db","api"],{stdio:"inherit"})
let ok=false
for(let i=0;i<90;i++){
  try { if((await fetch(base+"health/ready")).ok){ok=true;break} } catch {}
  await new Promise(r=>setTimeout(r,1000))
}
assert.ok(ok,"Stack must recover after restart")
const saved=await fetch(url,{headers})
assert.equal(saved.status,200)
assert.equal((await saved.json()).content,"Persistent synthetic text")
assert.equal((await fetch(url,{headers,method:"DELETE"})).status,204)
console.log("Transcript survived API and database restart")

