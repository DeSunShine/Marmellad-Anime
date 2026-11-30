/* Contract test with a mocked Seanime UI runtime. Not an on-device integration test. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
async function run() {
  let observe, calls=0, inserted=0, text="", elementId="";
  const ctx = {
    fetch: async (url,opts) => {
      assert.equal(url,"https://shikimori.io/api/animes/42310");
      assert.equal(opts.headers.Accept,"application/json");
      calls++;
      return {json:()=>({myanimelist_id:42310,russian:"Киберпанк: Бегущие по краю",fandubbers:["AniLibria","Dream Cast","AniLibria"]})};
    },
    dom:{
      observe: (selector,cb,opts)=>{assert.equal(selector,"[data-anime-entry-page]");assert.equal(opts.identifyChildren,true);observe=cb;},
      createElement: async ()=>({setProperty(){},setText(v){text=v;},getAttribute:async()=> "marm-test"}),
      asElement: id=>({after(){assert.equal(id,"header");inserted++;elementId="marm-test";}})
    }
  };
  const runtime={console,$ui:{register:cb=>cb(ctx)},LoadDoc:()=>()=>({attr:()=> "header"})};
  vm.runInNewContext(fs.readFileSync("extensions/titles/provider.js","utf8")+"\ninit();",runtime);
  const media={id:120377,idMal:42310,title:{native:"サイバーパンク エッジランナーズ",english:"Cyberpunk: Edgerunners",romaji:"Cyberpunk: Edgerunners"}};
  const page={get innerHTML(){return elementId?'id="'+elementId+'"':"";},getDataAttribute:async()=>JSON.stringify(media)};
  await observe([page]);await observe([page]);
  assert.equal(calls,1);assert.equal(inserted,1);
  assert.match(text,/Киберпанк: Бегущие по краю/);assert.match(text,/サイバーパンク/);assert.match(text,/Cyberpunk: Edgerunners/);
  assert.match(text,/AniLibria, Dream Cast/);
  await observe([{innerHTML:"",getDataAttribute:async()=>"{}"}]);assert.equal(calls,1);
  console.log("PASS: UI contract, exact MAL ID, language labels, studio deduplication, no duplicate insertion, missing ID");
}
run().catch(e=>{console.error(e);process.exitCode=1;});
