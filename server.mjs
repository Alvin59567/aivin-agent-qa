import {rpc,examples,run} from './core.mjs'
import {createInterface} from 'node:readline'
if(process.argv[2]==='--demo'){
 for(const [k,v] of Object.entries(examples))console.log(k,run(k,v))
}else{
 const lines=createInterface({input:process.stdin,crlfDelay:Infinity})
 for await (const line of lines){
  let result
  try{if(Buffer.byteLength(line)>131072)throw Error()
    result=rpc(JSON.parse(line))
  }catch{result={jsonrpc:'2.0',id:null,error:{code:-32700,message:'Invalid JSON or request over 128 KiB'}}}
  if(result)process.stdout.write(JSON.stringify(result)+'\n')
 }
}
