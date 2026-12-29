import {fileURLToPath} from 'node:url'
import {strict as assert} from 'node:assert'
import {test} from 'node:test'
import {spawnSync} from 'node:child_process'
import {tools,examples,run,rpc} from './core.mjs'
const valid=[
 {actual:['lookup','send_receipt']},
 {records:[{id:'tax',status:'passed'},{id:'cart',status:'passed'}]},
 {budget:0.0505},{limit:9},
 {args:{order_id:'a',notify:true}},{cited:['doc-2']}]
for(const [i,t] of tools.entries()){
 const args=examples[t.name]
 test(t.name+' review',()=>assert.equal(run(t.name,args).status,'REVIEW'))
 test(t.name+' pass',()=>assert.equal(run(t.name,{...args,...valid[i]}).status,'PASS'))
 test(t.name+' invalid',()=>{assert.throws(()=>run(t.name,{}));assert.throws(()=>run(t.name,{...args,unknown:0}))})
}
test('edge cases',()=>{
 assert.equal(run('check_retry_budget',{attempts:[3,3],limit:4}).worstCase,'9')
 assert.equal(run('check_retry_budget',{attempts:Array(8).fill(1000),limit:100}).worstCase,'1'+'0'.repeat(24))
 assert.equal(run('check_token_budget',examples.check_token_budget).estimatedUSD,0.0505)
 assert.throws(()=>run('check_token_budget',{...examples.check_token_budget,cached:30000}))
 assert.equal(run('check_test_evidence',{required:['t'],records:Array(2).fill({id:'t',status:'passed'})}).issues,1)
 assert.equal(run('check_mcp_fields',{fields:{n:'integer'},args:{n:true}}).issues,1)
 assert.equal(run('check_mcp_fields',{fields:{n:'string'},args:{other:'value'}}).issues,2)
 assert.equal(run('check_citations',{retrieved:['a'],cited:[]}).status,'REVIEW')
})
test('MCP stdio frames',()=>{
 const messages=['initialize','notifications/initialized','server/discover','tools/list','tools/call','tools/call','nonsense'].map((method,i)=>({method,jsonrpc:'2.0',id:i===1?undefined:i,params:{name:'check_retry_budget',arguments:i===4?examples.check_retry_budget:{},protocolVersion:'2025-11-25'}}))
 const proc=spawnSync(process.execPath,[fileURLToPath(new URL('./server.mjs',import.meta.url))],{input:messages.map(v=>JSON.stringify(v)).join('\n')+'\n{\n',encoding:'utf8'})
 assert.equal(proc.status,0);const r=proc.stdout.trim().split('\n').map(v=>JSON.parse(v))
 assert.equal(r.length,7);assert.equal(r[0].result.protocolVersion,'2025-11-25');assert.ok(r[1].result.supportedVersions.includes('2026-07-28'))
 assert.equal(r[2].result.tools.length,6);assert.equal(r[3].result.structuredContent.worstCase,'9');assert.equal(r[4].result.isError,true)
 assert.equal(r[5].error.code,-32601);assert.equal(r[6].error.code,-32700)
 assert.equal(rpc({id:1,jsonrpc:'2.0',method:'tools/call',params:{name:'nonexistent'}}).error.code,-32602)
})
