// MIT © AIVIN MEDIA. Pure checks shared by the browser, stdio and HTTP.
const str={type:'string',minLength:1,maxLength:180}, ids={type:'array',items:str,maxItems:500}
const some={...ids,minItems:1}, count={type:'integer',minimum:0,maximum:1e9}
const usd={type:'number',minimum:0,maximum:1e6}
const obj=(properties,required=Object.keys(properties))=>({type:'object',properties,required,additionalProperties:false})
const specs=[
 ['check_tool_order','Tool order','Compare exact tool names in chronological order. A trace cannot prove delivery.',
 {expected:some,actual:ids}, {expected:['lookup','send_receipt'],actual:['lookup','send_receipt','send_receipt']},
 ({expected,actual},check)=>{for(let i=0;i<Math.max(actual.length,expected.length);i++)
   check(expected[i]===actual[i],(i>=expected.length?'extra':i>=actual.length?'missing':'wrong')+'_step',i+1)}],
 ['check_test_evidence','Test evidence','Find missing, skipped, failed or duplicated required test IDs in normalized test records.',
 {required:some,records:{type:'array',maxItems:500,items:obj({id:str,status:{type:'string',enum:['passed','failed','skipped','error']}})}},
 {required:['cart','tax'],records:[{id:'cart',status:'passed'},{id:'tax',status:'skipped'}]},
 ({required,records},check)=>{const seen=new Map();for(const r of records)seen.set(r.id,seen.has(r.id)?'duplicate':r.status)
   required.forEach((id,i)=>check(seen.get(id)==='passed',seen.get(id)||'missing',i+1))}],
 ['check_token_budget','Token budget','Estimate one model in USD. Input includes cached tokens. Rates are per million. Use up to six decimals for USD values.',
 {input:count,cached:count,output:count,inputRate:usd,cachedRate:usd,outputRate:usd,budget:usd},
 {input:20000,cached:5000,output:3000,inputRate:2,cachedRate:0.5,outputRate:6,budget:0.05},
 (a,check)=>{if(a.cached>a.input)throw Error('cached exceeds input')
   const fixed=n=>{if(+n.toFixed(6)!==n)throw Error('Use at most six decimals');return BigInt(Math.round(n*1e6))}
   const v=BigInt(a.input-a.cached)*fixed(a.inputRate)+BigInt(a.cached)*fixed(a.cachedRate)+BigInt(a.output)*fixed(a.outputRate)
   check(v<=fixed(a.budget)*1000000n,'over_budget',1);return {estimatedUSD:Number(v)/1e12}}],
 ['check_retry_budget','Retry budget','Calculate worst-case calls for nested retry loops. Each layer includes the first attempt.',
 {attempts:{type:'array',items:{...count,minimum:1,maximum:1000},minItems:1,maxItems:8},limit:count},
 {attempts:[3,3],limit:3},({attempts,limit},check)=>{let n=attempts.reduce((n,v)=>n*BigInt(v),1n)
   check(n<=BigInt(limit),'retry_amplification',1);return {worstCase:n.toString()}}],
 ['check_mcp_fields','MCP arguments','Compare top-level fields with a contract. All declared fields are required. Reject extras, missing fields, nulls and type drift unless explicitly allowed. No nested schema validation.',
 {fields:{type:'object',minProperties:1,maxProperties:100,additionalProperties:{type:'string',enum:['string','number','integer','boolean','object','array','null']}},
  args:{type:'object',maxProperties:100,additionalProperties:true}},
 {fields:{order_id:'string',notify:'boolean'},args:{order_id:null,notify:1}},
 ({fields,args},check)=>{const keys=[...new Set([...Object.keys(fields),...Object.keys(args)])]
  keys.forEach((k,i)=>{let v=args[k],kind=v===null?'null':Array.isArray(v)?'array':typeof v
    const known=Object.hasOwn(fields,k),sent=Object.hasOwn(args,k)
    check(known&&sent&&(fields[k]===kind||(fields[k]==='integer'&&Number.isSafeInteger(v))),!known?'extra_field':!sent?'missing_field':kind==='null'?'null_value':'wrong_type',i+1)})}],
 ['check_citations','Citation IDs','Check that an answer cites only retrieved IDs and has a citation. Does not evaluate claim support.',
 {retrieved:some,cited:ids},{retrieved:['doc-1','doc-2'],cited:['doc-1','doc-7']},
 ({retrieved,cited},check)=>{const source=new Set(retrieved);if(!cited.length)check(false,'no_citation',1)
  cited.forEach((v,i)=>check(source.has(v),'unknown_citation',i+1))}]
]
export const tools=specs.map(([name,title,description,props])=>({name,title,description,inputSchema:obj(props),annotations:{readOnlyHint:true,destructiveHint:false,openWorldHint:false}}))
export const examples=Object.fromEntries(specs.map(([name,,,,sample])=>[name,sample]))
function validate(s,v,path){
 if(s===true)return
 const invalid=()=>{throw Error('Invalid input at '+path)}
 if(s.enum&&!s.enum.includes(v))invalid()
 switch(s.type){
 case 'object':{
  if(!v||typeof v!=='object'||Array.isArray(v))invalid()
  let keys=Object.keys(v)
  if(keys.length<(s.minProperties||0)||keys.length>(s.maxProperties||500))invalid()
  for(const k of s.required||[])if(!Object.hasOwn(v,k))invalid()
  for(const k of keys){
   if(!k.trim()||k.length>180)invalid()
   if(Object.hasOwn(s.properties||{},k))validate(s.properties[k],v[k],path+'.'+k)
   else if(s.additionalProperties)validate(s.additionalProperties,v[k],path+'.*')
   else invalid()
  }
  break}
 case 'array':
  if(!Array.isArray(v)||v.length<(s.minItems||0)||v.length>s.maxItems)invalid()
  v.forEach((x,i)=>validate(s.items,x,path+'['+i+']'));break
 case 'string': if(typeof v!=='string'||!v.trim()||v.length>180)invalid();break
 case 'number':case 'integer':
  if(!Number.isFinite(v)||v<s.minimum||v>s.maximum||s.type==='integer'&&!Number.isSafeInteger(v))invalid();break
 default: invalid()
 }
}
export function run(name,args){
 const i=tools.findIndex(t=>t.name===name)
 if(i<0)throw Error('Unknown tool')
 validate(tools[i].inputSchema,args,'arguments')
 let checks=0,issues=0,findings=[]
 const extra=specs[i][5](args,(ok,code,position)=>{checks++;if(!ok){issues++;if(findings.length<30)findings.push({code,position})}})
 return {status:issues?'REVIEW':'PASS',checks,issues,findings,...extra}
}
const supportedVersions=['2026-07-28','2025-11-25','2025-06-18','2025-03-26','2024-11-05']
export function rpc(m){
 const id=m?.id??null,fail=(code,message)=>({jsonrpc:'2.0',id,error:{code,message}})
 if(!m||m.jsonrpc!=='2.0'||typeof m.method!=='string'||(id!==null&&!['string','number'].includes(typeof id)))return fail(-32600,'Invalid request')
 if(!Object.hasOwn(m,'id'))return null
 const params=m.params??{},serverInfo={name:'aivin-agent-qa',version:'2.0.0'},capabilities={tools:{}}
 let result
 switch(m.method){
 case 'server/discover':result={supportedVersions,serverInfo,capabilities};break
 case 'initialize':result={protocolVersion:supportedVersions.includes(params.protocolVersion)?params.protocolVersion:'2025-11-25',capabilities,serverInfo};break
 case 'ping':result={};break
 case 'tools/list':result={tools};break
 case 'tools/call':
  if(!tools.some(t=>t.name===params.name))return fail(-32602,'Unknown tool')
  try{let r=run(params.name,params.arguments)
    result={content:[{type:'text',text:JSON.stringify(r)}],structuredContent:r}
  }catch(e){result={isError:true,content:[{type:'text',text:e.message}]}}
  break
 default:return fail(-32601,'Method not found')
 }
 return {jsonrpc:'2.0',id,result}
}
