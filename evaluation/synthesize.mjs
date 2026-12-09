// Usage: node synthesize.mjs <path to espeak-ng.js> <temporary output directory>
import {pathToFileURL} from "node:url"
import {writeFileSync,mkdirSync} from "node:fs"
import {join} from "node:path"
const [modulePath,dir]=process.argv.slice(2)
const {default:init}=await import(pathToFileURL(modulePath))
const module=await init()
const voice=new module.eSpeakNGWorker()
const prompts=[
 "आज मेरी meeting है और मुझे presentation prepare करना है",
 "हम कल project का demo देंगे",
 "कृपया database का backup बनाओ",
 "मैं अभी report लिख रहा हूँ",
 "इस feature को test करना होगा",
 "अगले sprint में dashboard तैयार होगा",
 "आपका microphone ठीक काम कर रहा है",
 "आज server की latency कम है",
 "मुझे अपनी recording save करनी है",
 "हमने application का नया version बनाया",
 "आज सुबह मौसम बहुत अच्छा है",
 "The engineering team will review the database migration after lunch."
]
mkdirSync(dir,{recursive:true})
writeFileSync(join(dir,"references.json"),JSON.stringify(prompts))
for(const [i,prompt] of prompts.entries()){
 voice.set_voice(i===11?"en-us":"hi")
 voice.set_rate(i===5?225:155)
 const chunks=[]
 voice.synthesize(prompt,(samples)=>{if(samples)chunks.push(Buffer.from(new Int16Array(samples).buffer));return 0})
 writeFileSync(join(dir,i+".raw"),Buffer.concat(chunks))
}
