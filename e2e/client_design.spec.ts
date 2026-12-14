import {test,expect,type Page} from '@playwright/test';
import {readFileSync,writeFileSync} from 'node:fs';
import path from 'node:path';
import type {components,paths} from '../client/src/api-types';
const client=process.env.E2E_CLIENT_UI_URL||'http://localhost:3000';
const user:components['schemas']['UserMe']={id:'usr_ui',username:'Nguyễn An',email:'an@example.test',role:'client',preferences:['cat_football','cat_sport','cat_music']};
const categories:components['schemas']['Category'][]=[
{id:'cat_football',name:'Bóng đá'},{id:'cat_sport',name:'Thể thao'},{id:'cat_music',name:'Ca nhạc'},{id:'cat_tech',name:'Công nghệ'},{id:'cat_travel',name:'Du lịch'},{id:'cat_food',name:'Ẩm thực'},{id:'cat_news',name:'Tin tức'},{id:'cat_movie',name:'Phim ảnh'},
];
const image='/stitch/interest_onboarding_desktop-0.jpg';
const clips:components['schemas']['Clip'][]=[
{id:'clp_ui1',video_id:'vid_ui1',title:'Bàn thắng quyết định ở phút 89',status:'published',start_time:20,end_time:28,average_score:92,thumbnail_url:image,playback_url:client+'/ui-fixture.mp4',created_at:'2026-10-14T01:00:00Z'},
{id:'clp_ui2',video_id:'vid_ui2',title:'Khoảnh khắc cứu thua xuất thần',status:'published',start_time:0,end_time:8,average_score:86,thumbnail_url:'/stitch/interest_onboarding_mobile-2.jpg',playback_url:client+'/ui-fixture.mp4',created_at:'2026-10-13T01:00:00Z'},
{id:'clp_ui3',video_id:'vid_ui3',title:'Âm nhạc và khoảnh khắc sân khấu',status:'published',start_time:0,end_time:8,average_score:88,thumbnail_url:'/stitch/interest_onboarding_mobile-5.jpg',playback_url:client+'/ui-fixture.mp4',created_at:'2026-10-12T01:00:00Z'},
];
const videos:components['schemas']['VideoDetail'][]=Array.from({length:8},(_,i)=>({id:'vid_ui'+(i+1),title:i===0?'Kiến trúc Tương lai: Sự giao thoa giữa AI và Thiết kế bền vững':i===1?'Khám phá thiên nhiên 4K':i===2?'Sáng tạo âm nhạc cùng công nghệ':'Video khám phá '+(i+1),status:'processed',description:'Khám phá các khoảnh khắc nổi bật trong video.',thumbnail_url:'/stitch/interest_onboarding_desktop-'+i+'.jpg',duration_seconds:120+i*80,category:categories[i],created_at:'2026-10-14T01:00:00Z',clips:clips.filter(c=>c.video_id==='vid_ui'+(i+1))}));
const analysis:components['schemas']['PublicAnalysis']={summary:'Video này khám phá cách các thuật toán AI đang cách mạng hóa kiến trúc bằng cách tối ưu hóa mức tiêu thụ năng lượng và đề xuất các vật liệu xây dựng sinh học mới.',hashtags:['AI','KienTruc'],key_moments:[{timestamp:24,text:'Vật liệu sinh học',label:'',quote:''},{timestamp:26,text:'Tương lai bền vững',label:'',quote:''}],timeline_scores:Array.from({length:120},(_,second)=>({second,score:second>=24&&second<26?94:second%13<4?65:20}))};
const subtitles:components['schemas']['Subtitles']={segments:[{segment_index:0,start_time:20,end_time:24,text:'Chào mừng các bạn đến với VidsAI.',confidence:.98},{segment_index:1,start_time:24,end_time:28,text:'Đây là khoảnh khắc quan trọng của video.',confidence:.62,warning:'low_confidence'}]};
type Interaction=paths['/api/interactions']['post']['requestBody']['content']['application/json'];
for (const width of [390, 1440]) for (const [mode, label] of [
 ['popularity', 'Phổ biến'], ['personalized', 'Dành cho bạn'], ['fallback', 'Phổ biến (dự phòng)'], [undefined, 'Đề xuất'],
] as const) {
 test(`INT-14 ${width} truthful recommendation label ${mode ?? 'legacy'}`, async ({page}, info) => {
  await page.setViewportSize({width,height:width===390?844:900});
  await setup(page);
  await page.route('**/api/feed**', route=>route.fulfill({json:{items:clips,next_cursor:null,...(mode?{recommendation_mode:mode}:{})}}));
  for (const screen of ['feed','discover']) {
   await page.goto(`${client}/${screen}`);
   const labels=page.locator('[data-recommendation-mode]');
   await expect(labels.first()).toHaveAttribute('data-recommendation-mode',mode??'unknown');
   const copy=screen==='discover'&&mode==='personalized'&&width===390?'Gợi ý cho bạn':label;
   if(screen==='discover') { await expect(labels.filter({visible:true})).toHaveText(copy); await labels.filter({visible:true}).scrollIntoViewIfNeeded(); }
   else await expect(labels.first()).toHaveText(copy);
   expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
   await page.screenshot({path:info.outputPath(`${screen}-${mode??'legacy'}-${width}.png`),animations:'disabled'});
  }
 });
}
test('INT-35 compilation title, output timeline and available source notice', async ({ page }) => {
 await setup(page);
 const compiled:components['schemas']['Clip']={...clips[0],id:'clp_compiled_ui',video_id:'vid_ui1',title:'Bản tổng hợp UI',start_time:0,end_time:4,source_segments:[{start_time:10,end_time:12},{start_time:40,end_time:42}],playback_url:'/ui-fixture.mp4'};
 await page.route('**/api/videos/vid_ui1',r=>r.fulfill({json:{...videos[0],playback_url:'/ui-fixture.mp4',clips:[compiled]}}));
 await page.route('**/api/clips/clp_compiled_ui',r=>r.fulfill({json:compiled}));
 await page.goto(client+'/videos/vid_ui1?clip=clp_compiled_ui');
 await expect(page.getByRole('heading',{name:'Bản tổng hợp UI',exact:true,level:1})).toBeVisible();
 await expect(page.locator('.notice')).toContainText('Đang xem video tổng hợp đã xuất bản');
 await expect(page.locator('.notice')).not.toContainText('Video gốc chưa có nguồn phát');
 await expect(page.getByLabel('Vị trí phát video')).toHaveAttribute('max','4');
});

for (const width of [390,1440,1903]) for (const [shape,w,h] of [['square',224,224],['portrait',300,900],['landscape',1600,400]] as const) {
 test(`INT-36 discovery loaded ${shape} images stay inside frames ${width}`,async({page},info)=>{
  await page.setViewportSize({width,height:width===390?844:900});await setup(page);
  await page.route('**/stitch/**',r=>r.fulfill({contentType:'image/svg+xml',body:`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><rect width="100%" height="100%" fill="#73549e"/></svg>`}));
  await page.goto(client+'/discover');
  const area=page.locator(width>=1024?'.discovery-hero':'.mobile-discovery .bento-grid');
  await expect(area).toBeVisible();await expect(area.locator('.thumbnail img')).toHaveCount(3);
  await expect.poll(()=>area.locator('img').evaluateAll(images=>images.every(img=>(img as HTMLImageElement).complete&&(img as HTMLImageElement).naturalWidth>0))).toBe(true);
  const bounds=await area.evaluate(el=>{const rect=(n:Element)=>{const r=n.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,bottom:r.bottom,right:r.right}};return {grid:rect(el),frames:Array.from(el.querySelectorAll('.media-frame')).map(rect),images:Array.from(el.querySelectorAll('.thumbnail img')).map(rect)}});
  writeFileSync(info.outputPath('bounds.json'),JSON.stringify({width,shape,...bounds},null,2));
  await page.screenshot({path:info.outputPath(`discovery-${width}-${shape}.png`)});
  await noOverflow(page);
  for(let i=0;i<bounds.frames.length;i++){
   const frame=bounds.frames[i],image=bounds.images[i];
   expect(image.height).toBeLessThanOrEqual(frame.height+1);expect(image.width).toBeLessThanOrEqual(frame.width+1);
   expect(frame.bottom).toBeLessThanOrEqual(bounds.grid.bottom+1);
  }
  if(width>=1024){
   expect(bounds.grid.height).toBe(520);
   expect(bounds.frames[0].height).toBeLessThanOrEqual(521);
   for(const side of bounds.frames.slice(1))expect(side.height).toBeLessThanOrEqual(249);
   const next=(await page.locator('.desktop-discovery>.discovery-section').nth(1).boundingBox())!;
   expect(next.y).toBeGreaterThanOrEqual(Math.max(...bounds.frames.map(f=>f.bottom)));
  }else{
   expect(Math.abs(bounds.frames[0].height-bounds.frames[0].width*9/16)).toBeLessThan(1);
   for(const side of bounds.frames.slice(1))expect(Math.abs(side.height-side.width)).toBeLessThan(1);
  }
 });
}

async function setup(page:Page,{empty=false,fail='',prefs=user.preferences,role=user.role}: {empty?:boolean;fail?:string;prefs?:string[];role?:components['schemas']['UserMe']['role']}={}){
 const interactions:Interaction[]=[];const requests:string[]=[];const library:string[]=[];const marks={like:new Set<string>(),save:new Set<string>(['clp_ui2'])};
 await page.route('**/ui-fixture.mp4',route=>{
  const body=readFileSync(path.join(__dirname,'fixtures/video.mp4'));
  const range=route.request().headers().range?.match(/bytes=(\d+)-(\d*)/);
  const start=range?Number(range[1]):0,end=range?.[2]?Number(range[2]):body.length-1;
  return route.fulfill({status:range?206:200,contentType:'video/mp4',headers:{'Accept-Ranges':'bytes',...(range?{'Content-Range':`bytes ${start}-${end}/${body.length}`}:{})},body:body.subarray(start,end+1)});
 });
 await page.route('**/api/**',async route=>{
  const req=route.request(),url=new URL(req.url()),pathname=url.pathname;requests.push(pathname);
  if(pathname===fail)return route.fulfill({status:503,json:{error:{code:'AI_UNAVAILABLE',message:'AI service unavailable'}}});
  if(pathname==='/api/auth/refresh')return route.fulfill({json:{access_token:'ui-fixture'}});
  if(pathname==='/api/auth/login'||pathname==='/api/auth/register')return route.fulfill({json:{access_token:'ui-fixture',user},status:pathname.endsWith('register')?201:200});
  if(pathname==='/api/auth/logout')return route.fulfill({status:204});
  if(pathname==='/api/users/me'){if(req.method()==='PUT'){user.username=req.postDataJSON().username;}return route.fulfill({json:{...user,preferences:prefs,role}});}
  if(pathname==='/api/users/me/preferences')return route.fulfill({json:{}});
  if(pathname==='/api/categories')return route.fulfill({json:categories});
  // INT-61 (0.13.0) library state: PUT/DELETE likes|saved, clip-states, saved list, user lists
  const mark=pathname.match(/^\/api\/users\/me\/(likes|saved)\/([^/]+)$/);
  if(mark){const kind=mark[1]==='likes'?'like':'save';library.push(`${req.method()} ${kind} ${mark[2]}`);if(req.method()==='PUT')marks[kind].add(mark[2]);else marks[kind].delete(mark[2]);return route.fulfill({status:204});}
  if(pathname==='/api/users/me/clip-states')return route.fulfill({json:{items:(url.searchParams.get('clip_ids')||'').split(',').filter(Boolean).map(id=>({clip_id:id,liked:marks.like.has(id),saved:marks.save.has(id),list_ids:[]}))}});
  if(pathname==='/api/users/me/saved')return route.fulfill({json:{items:empty?[]:clips.filter(c=>marks.save.has(c.id!)),next_cursor:null}});
  if(pathname==='/api/users/me/lists')return route.fulfill({json:{items:[]}});
  if(pathname==='/api/users/me/notifications')return route.fulfill({json:{items:[],unread_count:0,next_cursor:null}}); // INT-62
  if(pathname==='/api/feed')return route.fulfill({json:{items:empty?[]:clips,next_cursor:null,recommendation_mode:'popularity'} satisfies components['schemas']['FeedPage']});
  if(pathname==='/api/users/me/likes')return route.fulfill({json:{items:empty?[]:clips,next_cursor:null}});
  if(pathname==='/api/users/me/history')return route.fulfill({json:{items:empty?[]:[{clip:clips[0],watched_at:'2026-10-14T02:00:00Z',duration_watched:3}],next_cursor:null}});
  if(pathname==='/api/videos')return route.fulfill({json:{items:empty?[]:videos.filter(v=>!url.searchParams.get('category_id')||v.category?.id===url.searchParams.get('category_id')),next_cursor:null}});
  if(pathname.endsWith('/analysis'))return route.fulfill({json:analysis});
  if(pathname.endsWith('/subtitles'))return route.fulfill({json:subtitles});
  if(pathname.startsWith('/api/videos/'))return route.fulfill({json:videos.find(v=>v.id===pathname.split('/').pop())||videos[0]});
  if(pathname.startsWith('/api/clips/'))return route.fulfill({json:clips.find(c=>c.id===pathname.split('/').pop())});
  if(pathname==='/api/search')return route.fulfill({json:{items:empty?[]:[{video_id:'vid_ui1',title:videos[0].title,timestamp:24,matched_text:'Đây là khoảnh khắc quan trọng.'},{video_id:'vid_ui2',title:videos[1].title,timestamp:2,matched_text:'Khám phá thiên nhiên.'}]}});
  if(pathname==='/api/search/visual')return route.fulfill({json:{results:empty?[]:[{video_id:'vid_ui1',timestamp:24,similarity_score:.982,thumbnail_url:image},{video_id:'vid_ui2',timestamp:2,similarity_score:.855,thumbnail_url:videos[1].thumbnail_url}]}});
  if(pathname==='/api/interactions'){interactions.push(req.postDataJSON());return route.fulfill({status:201,json:{}});}
  if(pathname==='/api/auth/forgot-password')return route.fulfill({json:{message:'OK',reset_token:'dev-reset-fixture'}});
  if(pathname==='/api/auth/reset-password')return route.fulfill({json:{}});
  return route.fulfill({status:404,json:{error:{code:'NOT_FOUND',message:'UI fixture missing '+pathname}}});
 });
 return {interactions,requests,library};
}

async function expiringSession(page:Page) {
 await setup(page);
 const state={refreshes:0,expired:false,otherUser:false,denied:new Set<string>(),events:[] as string[],beforeRefresh:async()=>{}};
 await page.route('**/api/**',async route=>{
  const req=route.request(),pathname=new URL(req.url()).pathname;
  if(pathname==='/api/auth/refresh'){
   state.refreshes++;
   if(state.refreshes>1)await state.beforeRefresh();
   state.events.push('refresh');
   return route.fulfill({json:{access_token:state.refreshes===1?'ui-fixture':'ui-renewed'}});
  }
  if(pathname==='/api/auth/logout'){state.events.push('logout');return route.fallback();}
  if(pathname==='/api/users/me'&&state.otherUser&&req.headers().authorization==='Bearer ui-renewed')return route.fulfill({json:{...user,id:'usr_other',username:'Other account'}});
  if(state.expired&&['/api/feed','/api/videos','/api/users/me/history'].includes(pathname)&&req.headers().authorization==='Bearer ui-fixture'){
   state.denied.add(pathname);return route.fulfill({status:401,json:{error:{code:'UNAUTHORIZED',message:'Expired'}}});
  }
  return route.fallback();
 });
 return state;
}

test('INT-16 parallel 401s share refresh and hydrate the same user',async({page})=>{
 const state=await expiringSession(page);state.expired=true;
 let release!:()=>void;state.beforeRefresh=()=>new Promise<void>(resolve=>{release=resolve;});
 await page.goto(client+'/discover');
 await expect.poll(()=>state.refreshes).toBe(2);
 await expect.poll(()=>state.denied.size).toBeGreaterThanOrEqual(3);
 state.beforeRefresh=async()=>{};release();
 await expect(page.locator('[data-recommendation-mode]:visible')).toHaveText('Phổ biến');
 expect(state.refreshes).toBe(2);
});

test('INT-16 logout waits for refresh and reload cannot restore it',async({page})=>{
 const state=await expiringSession(page);
 await page.goto(client+'/profile?view=account');await expect(page.getByRole('dialog')).toBeVisible();
 await page.getByRole('button',{name:'Đóng hồ sơ'}).click();await expect(page.getByRole('dialog')).not.toBeVisible();
 state.expired=true;
 let release!:()=>void;state.beforeRefresh=()=>new Promise<void>(resolve=>{release=resolve;});
 await page.getByRole('link',{name:'Khám phá',exact:true}).click();
 await expect.poll(()=>state.refreshes).toBe(2);
 await expect.poll(()=>state.denied.size).toBeGreaterThanOrEqual(3);
 await page.locator('.account-menu summary').click();
 await page.locator('.account-dropdown').getByRole('button',{name:'Đăng xuất',exact:true}).click();
 expect(state.events).toEqual(['refresh']);
 state.beforeRefresh=async()=>{};release();
 await expect(page).toHaveURL(client+'/login');
 await expect(page.getByRole('button',{name:'Đăng nhập',exact:true})).toBeVisible();
 expect(state.events).toEqual(['refresh','refresh','logout']);
 await page.reload();await expect(page.getByRole('button',{name:'Đăng nhập',exact:true})).toBeVisible();
 expect(state.refreshes).toBe(2);
});

test('INT-16 failed logout still closes local session across reload',async({page})=>{
 const state=await expiringSession(page);
 await page.route('**/api/auth/logout',route=>route.fulfill({status:503,json:{}}));
 await page.goto(client+'/profile?view=account');
 await page.getByRole('dialog').getByRole('button',{name:'Đăng xuất',exact:true}).click();
 await expect(page).toHaveURL(client+'/login');
 await expect(page.getByRole('button',{name:'Đăng nhập',exact:true})).toBeVisible();
 await page.reload();await expect(page.getByRole('button',{name:'Đăng nhập',exact:true})).toBeVisible();
 expect(state.refreshes).toBe(1);
 expect(await page.evaluate(()=>localStorage.getItem('client-signed-out'))).toBe('1');
});

test('INT-16 changed refresh-cookie identity never mixes user data',async({page})=>{
 const state=await expiringSession(page);
 await page.goto(client+'/profile?view=account');await expect(page.getByRole('dialog')).toBeVisible();
 await page.getByRole('button',{name:'Đóng hồ sơ'}).click();await expect(page.getByRole('dialog')).not.toBeVisible();
 state.expired=true;state.otherUser=true;
 await page.getByRole('link',{name:'Khám phá',exact:true}).click();
 await expect(page).toHaveURL(client+'/login');
 await expect(page.getByRole('button',{name:'Đăng nhập',exact:true})).toBeVisible();
 await expect(page.getByText('Other account',{exact:true})).toHaveCount(0);
 expect(state.refreshes).toBe(2);
});
async function noOverflow(page:Page){
 await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
 expect(await page.locator('.material-symbols-outlined').count()).toBe(0);
 expect(await page.locator('svg[data-icon]').evaluateAll(elements=>elements.length>0&&elements.every(el=>el.getAttribute('data-fallback')==='false'))).toBe(true);
}
for(const width of [390,1440])for(const mode of ['edited','cleared','legacy']as const){
 test(`INT-21 ${width} detail uses ${mode} editorial hashtags`,async({page})=>{
  await setup(page);await page.setViewportSize({width,height:width===390?844:900});
  const hashtags=mode==='edited'?['BiênTập','AI_2026']:mode==='cleared'?[]:null;
  await page.route('**/api/videos/vid_ui1',route=>route.fulfill({json:{...videos[0],hashtags} satisfies components['schemas']['VideoDetail']}));
  await page.goto(client+'/videos/vid_ui1');
  await expect(page.locator('#ai-summary')).toBeVisible();
  const expected=mode==='legacy'?(analysis.hashtags??[]):(hashtags??[]);
  if(expected.length)await expect(page.locator('.summary-hashtags span')).toHaveText(expected.map(tag=>tag.startsWith('#')?tag:'#'+tag));
  else await expect(page.locator('.summary-hashtags')).toHaveCount(0);
 });
}
// INT-67: genre digests, only data the backend can produce: moments not collapsed (> 30 s after the previous clip), each AI
// suggestion from a keyword in its own quote and its minute from the "Phút N" in that quote. Public moments (PublicKeyMoment) are
// editor-confirmed: minute only when the confirmed label is the AI suggestion; news lines have no label → "Mốc" + whole quote;
// legacy text-only moments still parse a known label prefix.
type Digest={data:components['schemas']['PublicAnalysis'],labels:string[],texts:string[]};
const fb=(timestamp:number,label:string,suggested:string,minute:string,quote:string):components['schemas']['PublicKeyMoment']=>{const shown=label===suggested?minute:'';return {timestamp,label,quote,text:label+(shown?` (phút ${shown})`:'')+': '+quote,...(shown?{minute:shown}:{})};};
const digests:Record<'match'|'news'|'legacy',Digest>={
 match:{data:{...analysis,summary:'Trong 4 pha nổi bật đã xác nhận: 2 bàn thắng (phút 23, 1:35 trong video), 1 tình huống nguy hiểm, 1 tình huống nổi bật.',key_moments:[fb(10,'Bàn thắng','Bàn thắng','23','Phút 23 bóng đi vào lưới sau pha phối hợp đẹp mắt bên cánh trái rồi dứt điểm chéo góc…'),fb(45,'Tình huống nguy hiểm','Tình huống nguy hiểm','','Cú sút xa dội xà ngang'),fb(95,'Bàn thắng','Tình huống nguy hiểm','67','Phút 67, cú đánh đầu dội xà ngang'),fb(115,'Tình huống nổi bật','Thẻ vàng','88','Phút 88, thẻ vàng cho trung vệ')]},
  labels:['Bàn thắng (phút 23)','Tình huống nguy hiểm','Bàn thắng','Tình huống nổi bật'],texts:['Bàn thắng (phút 23): Phút 23 bóng đi vào lưới sau pha phối hợp đẹp mắt bên cánh trái rồi dứt điểm chéo góc…','Tình huống nguy hiểm: Cú sút xa dội xà ngang','Bàn thắng: Phút 67, cú đánh đầu dội xà ngang','Tình huống nổi bật: Phút 88, thẻ vàng cho trung vệ']},
 news:{data:{...analysis,summary:'Điểm tin:\n• Mưa lớn kéo dài tại nhiều tỉnh miền Trung.\n• Bộ Y tế: thêm 300 ca nhiễm mới trong ngày.',key_moments:[{timestamp:5,label:'',quote:'Mưa lớn kéo dài tại nhiều tỉnh miền Trung.',text:'Mưa lớn kéo dài tại nhiều tỉnh miền Trung.'},{timestamp:60,label:'',quote:'Bộ Y tế: thêm 300 ca nhiễm mới trong ngày.',text:'Bộ Y tế: thêm 300 ca nhiễm mới trong ngày.'}]},
  labels:['Mốc','Mốc'],texts:['Mưa lớn kéo dài tại nhiều tỉnh miền Trung.','Bộ Y tế: thêm 300 ca nhiễm mới trong ngày.']},
 legacy:{data:{...analysis,summary:'Trong 2 pha nổi bật đã xác nhận: 1 bàn thắng (phút 23), 1 tình huống nguy hiểm.',key_moments:[{timestamp:10,text:'Bàn thắng (phút 23): Bóng đi vào lưới',label:'',quote:''},{timestamp:45,text:'Tình huống nguy hiểm: Cú sút xa dội xà ngang',label:'',quote:''}]},
  labels:['Bàn thắng (phút 23)','Tình huống nguy hiểm'],texts:['Bàn thắng (phút 23): Bóng đi vào lưới','Tình huống nguy hiểm: Cú sút xa dội xà ngang']},
};
for(const width of [390,1440])for(const genre of ['match','news','legacy']as const){
 test(`INT-67 ${width} ${genre} digest renders lines and moment labels without overflow`,async({page})=>{
  await setup(page);await page.setViewportSize({width,height:width===390?844:900});
  const {data,labels,texts}=digests[genre];
  await page.route('**/api/videos/vid_ui1/analysis',route=>route.fulfill({json:data}));
  await page.goto(client+'/videos/vid_ui1');
  const summary=page.locator('#ai-summary .summary-content');
  await expect(summary).toHaveCSS('white-space','pre-line');
  expect((await summary.innerText()).split('\n')).toEqual(data.summary!.split('\n'));
  const buttons=page.locator('.moment-grid>button');
  await expect(buttons).toHaveCount(texts.length);
  if(width===390){await expect(page.locator('.moment-grid small .mobile-only')).toHaveText(labels);if(genre==='news')await expect(buttons.nth(1)).toContainText('Bộ Y tế: thêm 300 ca nhiễm mới trong ngày.');}
  else for(const [i,t] of texts.entries())await expect(buttons.nth(i)).toContainText(t);
  await expect(page.locator('.moment-grid')).not.toContainText(/Điểm Nhấn|Kết Luận/);
  expect(await buttons.evaluateAll(els=>els.every(el=>el.scrollWidth<=el.clientWidth&&el.getBoundingClientRect().right<=window.innerWidth))).toBe(true);
  await noOverflow(page);
 });
}

test('INT-15 one watch row on session end, no heartbeat, seek or duplicate exit',async({page})=>{
 const {interactions}=await setup(page);await page.goto(client+'/feed');
 const video=page.locator('.feed-clip').first().locator('video');
 await expect.poll(()=>video.evaluate((el:HTMLVideoElement)=>el.currentTime)).toBeGreaterThan(.2);
 await video.evaluate((el:HTMLVideoElement)=>el.pause());
 await page.clock.install();
 await video.evaluate((el:HTMLVideoElement)=>{
  const sample={time:0,seeking:false};
  Object.defineProperty(el,'currentTime',{get:()=>sample.time,configurable:true});
  Object.defineProperty(el,'duration',{get:()=>120,configurable:true});
  Object.defineProperty(el,'seeking',{get:()=>sample.seeking,configurable:true});
  Object.assign(window,{watchSample:sample});el.dispatchEvent(new Event('playing'));
 });
 await page.clock.fastForward(12000);
 await video.evaluate(el=>{(window as unknown as {watchSample:{time:number}}).watchSample.time=12;el.dispatchEvent(new Event('timeupdate'));});
 expect(interactions.filter(x=>x.interaction_type==='watch_time')).toHaveLength(0);
 await video.evaluate(el=>{
  const sample=(window as unknown as {watchSample:{time:number;seeking:boolean}}).watchSample;
  sample.seeking=true;sample.time=80;el.dispatchEvent(new Event('seeking'));sample.seeking=false;el.dispatchEvent(new Event('seeked'));
 });
 await page.clock.fastForward(1000);
 await video.evaluate(el=>{(window as unknown as {watchSample:{time:number}}).watchSample.time=81;el.dispatchEvent(new Event('timeupdate'));});
 await page.evaluate(()=>{Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));});
 await page.clock.fastForward(5000);
 await video.evaluate(el=>{(window as unknown as {watchSample:{time:number}}).watchSample.time=86;el.dispatchEvent(new Event('timeupdate'));});
 await page.evaluate(()=>{Object.defineProperty(document,'hidden',{value:false,configurable:true});document.dispatchEvent(new Event('visibilitychange'));});
 await page.evaluate(()=>window.dispatchEvent(new PageTransitionEvent('pagehide')));
 await expect.poll(()=>interactions.filter(x=>x.interaction_type==='watch_time').length).toBe(1);
 expect(interactions.find(x=>x.interaction_type==='watch_time')?.duration_watched).toBeGreaterThanOrEqual(12);
 expect(interactions.find(x=>x.interaction_type==='watch_time')?.duration_watched).toBeLessThanOrEqual(13);
 await page.getByRole('link',{name:'Khám phá',exact:true}).click();
 expect(interactions.filter(x=>x.interaction_type==='watch_time')).toHaveLength(1);
 expect(interactions.filter(x=>x.interaction_type==='skip')).toHaveLength(0);
});

test('INT-15 skip requires visible second and less than three watched seconds',async({page})=>{
 const {interactions}=await setup(page);await page.setViewportSize({width:390,height:844});await page.goto(client+'/feed');
 await expect.poll(()=>page.locator('.feed-clip').first().locator('video').evaluate((el:HTMLVideoElement)=>el.currentTime)).toBeGreaterThan(1.2);
 await page.locator('.feed-scroll').evaluate(el=>el.scrollTo({top:el.clientHeight,behavior:'instant'}));
 await expect.poll(()=>interactions.filter(x=>x.interaction_type==='skip').length).toBe(1);
 expect(interactions.find(x=>x.interaction_type==='skip')?.clip_id).toBe('clp_ui1');
 expect(interactions.filter(x=>x.clip_id==='clp_ui2'&&x.interaction_type==='skip')).toHaveLength(0);
});

test('INT-15 staff sessions do not emit product interactions',async({page})=>{
 const {interactions}=await setup(page,{role:'admin'});await page.goto(client+'/feed');
 const first=page.locator('.feed-clip').first();await expect.poll(()=>first.locator('video').evaluate((el:HTMLVideoElement)=>el.currentTime)).toBeGreaterThan(1.2);
 await first.getByRole('button',{name:'Thích',exact:true}).click();
 await page.evaluate(()=>window.dispatchEvent(new PageTransitionEvent('pagehide')));
 await page.getByRole('link',{name:'Khám phá',exact:true}).click();
 expect(interactions).toEqual([]);
});
const screens=[
['login','VidsAI'],['register','Tham gia VidsAI'],['forgot-password','Quên mật khẩu?'],['reset-password?token=dev-reset-fixture','Đặt lại mật khẩu'],
['onboarding',''],['feed',''],['discover',''],['search?q=kiến%20trúc',''],['profile?view=library','Video đã thích'],['videos/vid_ui1?t=22',''],
] as const;
for(const width of [390,1440]){
 test(`INT-06 ${width} onboarding grid and keyboard follow the same API IDs`,async({page})=>{
  await page.setViewportSize({width,height:width===390?844:900});await setup(page,{prefs:[]});await page.goto(client+'/onboarding');
  const cards=page.locator('.interest-card');await expect(cards).toHaveCount(categories.length);
  await expect(cards.first()).toHaveCSS('background-color',width===390?'rgb(255, 248, 245)':'rgb(255, 255, 255)');
  const boxes=await cards.evaluateAll(elements=>elements.map(element=>{const rect=element.getBoundingClientRect();return {id:element.getAttribute('data-category-id'),wide:element.classList.contains('wide'),x:rect.x,y:rect.y,right:rect.right};}));
  expect(boxes.map(box=>box.id).sort()).toEqual(categories.map(category=>category.id).sort());
  for(let i=0;i<boxes.length;i++){
   expect(boxes[i].x).toBeGreaterThanOrEqual(0);expect(boxes[i].right).toBeLessThanOrEqual(width);
   if(i)expect(boxes[i].y).toBeGreaterThanOrEqual(boxes[i-1].y);
   if(width===390&&boxes[i].wide)expect(boxes[i].x).toBe(16);
  }
  await cards.first().focus();
  for(let i=1;i<boxes.length;i++){await page.keyboard.press('Tab');await expect(cards.nth(i)).toBeFocused();}
  for(let i=0;i<3;i++)await cards.nth(i).click();
  await expect(cards.first()).toHaveCSS('background-color',width===390?'rgb(237, 224, 255)':'rgb(245, 243, 255)');
  const save=page.waitForRequest(request=>request.url().endsWith('/api/users/me/preferences')&&request.method()==='PUT');
  await page.getByRole('button',{name:width===390?'Hoàn tất':'Hoàn tất và khám phá',exact:true}).click();
  expect((await save).postDataJSON().category_ids.sort()).toEqual(boxes.slice(0,3).map(box=>box.id).sort());
 });
 test(`INT-06 ${width} register geometry matches Stitch`,async({page})=>{
  await page.setViewportSize({width,height:width===390?844:900});await setup(page);await page.goto(client+'/register');
  await page.evaluate(()=>document.fonts.ready);
  const inputs=page.locator('.auth-field input');await expect(inputs).toHaveCount(4);
  for(let i=0;i<4;i++){
   await expect(inputs.nth(i)).toHaveCSS('height',width===390?'58px':'50px');
   expect((await inputs.nth(i).boundingBox())!.y).toBe((width===390?324:264)+i*102);
  }
  await expect(page.locator('.auth-submit')).toHaveCSS('height','60px');await noOverflow(page);
 });
 test(`INT-06 ${width} shared header and auth spacing follow reference geometry`,async({page})=>{
  await page.setViewportSize({width,height:width===390?844:900});await setup(page);
  if(width===390){
   await page.goto(client+'/discover');
   await expect(page.locator('.discovery-page .mobile-header')).toHaveCSS('height','49px');
   const box=(await page.locator('.discovery-mobile-search input').boundingBox())!;
   expect({x:box.x,y:box.y,width:box.width,height:box.height}).toEqual({x:68,y:79,width:253,height:20});
  }else{
   await page.goto(client+'/login');
   const inputs=page.locator('.auth-field input');
   expect((await inputs.nth(0).boundingBox())!.y).toBe(322.5);expect((await inputs.nth(1).boundingBox())!.y).toBe(424.5);
   await expect(page.getByLabel('Ghi nhớ tôi',{exact:true})).toHaveCSS('height','20px');
   for(const [route,expected]of [['feed',512],['discover',480],['profile?view=library',512]]as const){
    await page.goto(client+'/'+route);await expect(page.locator('.desktop-nav .nav-search input')).toBeVisible();
    expect((await page.locator('.desktop-nav .nav-search input').boundingBox())!.width).toBe(expected);
   }
  }
  await noOverflow(page);
 });
 test(`INT-06 ${width} original video matches the happy-path player layout`,async({page},info)=>{
  await page.setViewportSize({width,height:width===390?844:900});await setup(page);
  await page.route('**/api/videos/vid_ui1',route=>route.fulfill({json:{...videos[0],playback_url:client+'/ui-fixture.mp4',duration_seconds:8} satisfies components['schemas']['VideoDetail']}));
  await page.route('**/api/videos/vid_ui1/analysis',route=>route.fulfill({json:{...analysis,timeline_scores:Array.from({length:8},(_,second)=>({second,score:second>=2&&second<4?94:20})),key_moments:[{timestamp:2,text:'Điểm nhấn'},{timestamp:6,text:'Kết luận'}]}}));
  await page.route('**/api/videos/vid_ui1/subtitles',route=>route.fulfill({json:{segments:[{segment_index:0,start_time:0,end_time:4,text:'Video gốc',confidence:.98}]}}));
  await page.goto(client+'/videos/vid_ui1?t=2');
  await expect.poll(()=>page.locator('.detail-player video').evaluate((video:HTMLVideoElement)=>video.readyState)).toBeGreaterThan(0);
  await expect(page.locator('.detail-left .notice')).toHaveCount(0);
  await expect(page.locator('.auto-highlight-mobile')).toHaveCount(0);
  if(width===390){
   const player=(await page.locator('.detail-player').boundingBox())!,heading=(await page.locator('.detail-metadata h1').boundingBox())!;
   expect(heading.y-player.y-player.height).toBe(16);
  }else{
   await expect(page.locator('.nav-detail .nav-search input')).toHaveAttribute('placeholder','Tìm kiếm video hoặc nội dung AI...');
   await expect(page.locator('.nav-detail .nav-search input')).toHaveCSS('height','32px');
   await expect(page.locator('.nav-detail nav a.active')).toHaveCount(0);
   const auto=page.getByRole('button',{name:'Tự động phát Highlight',exact:true});await expect(auto).toBeEnabled();await auto.click();await expect(auto).toHaveAttribute('aria-pressed','true');
  }
  await page.screenshot({path:info.outputPath(`detail-original-${width}.png`),fullPage:true});await noOverflow(page);
 });
 if(width===1440)test('INT-06 search similarity can be prepared before image upload without an AI request',async({page})=>{
  await page.setViewportSize({width,height:900});const {requests}=await setup(page);await page.goto(client+'/search?q=kiến%20trúc');
  const slider=page.getByLabel('Mức độ tương đồng:',{exact:false});await expect(slider).toBeEnabled();await slider.fill('90');
  await page.getByRole('tab',{name:'Tìm bằng hình ảnh',exact:true}).click();
  expect(requests.filter(path=>path==='/api/search/visual')).toHaveLength(0);
  const searched=page.waitForRequest(request=>request.url().endsWith('/api/search/visual')&&!!request.postData()?.includes('0.9'));
  await page.getByLabel('Ảnh từ thư viện',{exact:true}).setInputFiles(path.join(__dirname,'../client/public/stitch/interest_onboarding_mobile-0.jpg'));
  await searched;await expect(page.locator('.search-result')).toHaveCount(2);
 });
 for(const [route,heading]of screens){
  test('T3.2 '+width+' '+route.split('?')[0]+' layout',async({page},info)=>{
   await page.setViewportSize({width,height:width===390?844:900});await setup(page);const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
   await page.goto(client+'/'+route);
   if(heading)await expect(page.getByRole('heading',{name:route==='forgot-password'&&width===1440?'Khôi phục mật khẩu':heading,exact:true}).first()).toBeVisible();
   if(route==='feed')await expect.poll(()=>page.locator('.feed-clip video').first().evaluate((el:HTMLVideoElement)=>el.currentTime)).toBeGreaterThan(.2);
   if(route==='discover')await expect(page.locator(width===390?'.bento-grid':'.discovery-hero')).toBeVisible();
   if(route.startsWith('search'))await expect(page.locator('.search-result')).toHaveCount(2);
   if(route.startsWith('videos')){await expect(page.getByRole('heading',{name:videos[0].title,exact:true})).toBeVisible();await expect.poll(()=>page.locator('.detail-player video').evaluate((el:HTMLVideoElement)=>el.readyState)).toBeGreaterThan(0);}
   if(route==='onboarding')await expect(page.locator('.interest-card')).toHaveCount(8);
   await page.evaluate(()=>document.fonts.ready);await noOverflow(page);expect(errors).toEqual([]);
   const metrics=await page.locator('header,nav,main,aside,section,h1,h2,input,button').evaluateAll(elements=>elements.slice(0,100).map(element=>{
    const box=element.getBoundingClientRect(),css=getComputedStyle(element);
    return {tag:element.tagName,text:element.textContent?.trim().slice(0,100),id:element.id,x:box.x,y:box.y,width:box.width,height:box.height,font:css.fontFamily,size:css.fontSize,weight:css.fontWeight,line:css.lineHeight,color:css.color,background:css.backgroundColor,padding:css.padding,gap:css.gap,radius:css.borderRadius};
   }));
   writeFileSync(info.outputPath('client-metrics.json'),JSON.stringify({route,viewport:page.viewportSize(),metrics},null,2));
   await page.screenshot({path:info.outputPath(route.split('?')[0].replaceAll('/','-')+'-'+width+'.png'),fullPage:true});
  });
 }
 test('T3.2 '+width+' player seek transcript and download',async({page},info)=>{
  await page.setViewportSize({width,height:width===390?844:900});await setup(page);await page.goto(client+'/videos/vid_ui1?t=22');
  const player=page.locator('.detail-player video');await expect.poll(()=>player.evaluate((el:HTMLVideoElement)=>el.currentTime)).toBeCloseTo(2,0);
  await expect(page.locator('.subtitle-overlay')).toContainText('Bản nháp phụ đề AI');
  if(width===390){const sub=(await page.locator('.subtitle-overlay').boundingBox())!,ctl=(await page.locator('.detail-center-controls').boundingBox())!;expect(sub.y+sub.height).toBeLessThanOrEqual(ctl.y+1);}
  await page.getByRole('button',{name:'Đến 00:24, điểm 94',exact:true}).hover();await expect(page.getByRole('tooltip')).toHaveText('Độ nóng: 94%');
  await page.getByRole('button',{name:'Đến 00:24, điểm 94',exact:true}).click();await expect.poll(()=>player.evaluate((el:HTMLVideoElement)=>el.currentTime)).toBeCloseTo(4,0);
  if(width===390)await page.getByRole('button',{name:'Bản ghi',exact:true}).click();
  const panel=page.locator(width===390?'.transcript-dialog':'.transcript-desktop');
  await expect(panel.getByText('BẢN NHÁP MÁY',{exact:true})).toBeVisible();
  await panel.getByRole('textbox',{name:'Tìm trong bản ghi'}).fill('quan trọng');await expect(panel.locator('.transcript-row')).toHaveCount(1);
  const download=page.waitForEvent('download');await panel.getByRole('button',{name:'Tải bản ghi (.txt)',exact:true}).click();const file=await download;expect(file.suggestedFilename()).toBe('vid_ui1-ban-nhap-ai.txt');const text=readFileSync((await file.path())!,'utf8');expect(text).toMatch(/^BẢN NHÁP PHỤ ĐỀ AI/);expect(text).toContain('Chào mừng các bạn đến với VidsAI.');expect(text).toContain('Đây là khoảnh khắc quan trọng của video.');
  await page.screenshot({path:info.outputPath('transcript-'+width+'.png'),fullPage:true});
  if(width===390){await page.keyboard.press('Escape');await expect(page.locator('.transcript-dialog')).not.toBeVisible();}
  if(width===1440){await page.getByLabel('Cài đặt trình phát').click();await page.getByLabel('Tốc độ phát').selectOption('1.5');expect(await player.evaluate((el:HTMLVideoElement)=>el.playbackRate)).toBe(1.5);}
  await noOverflow(page);
 });
 test('T3.2 '+width+' visual upload and threshold',async({page},info)=>{
  await page.setViewportSize({width,height:width===390?844:900});await setup(page);await page.goto(client+'/search?tab=visual');
  const pending=page.waitForRequest(r=>r.url().endsWith('/api/search/visual'));
  await page.locator('input[aria-label="Ảnh từ thư viện"]').setInputFiles(path.join(__dirname,'../client/public/stitch/interest_onboarding_mobile-0.jpg'));
  expect((await pending).postData()).toContain('0.85');await expect(page.locator('.search-result')).toHaveCount(2);
  await expect(page.getByText(width===390?'98% TƯƠNG ĐỒNG':'Khớp: 98.2%')).toBeVisible();
  const changed=page.waitForRequest(r=>r.url().endsWith('/api/search/visual')&&!!r.postData()?.includes('0.9'));
  await page.getByLabel('Mức độ tương đồng:',{exact:false}).fill('90');await changed;
  await page.screenshot({path:info.outputPath('visual-'+width+'.png'),fullPage:true});await noOverflow(page);
 });
}
test('T3.2 onboarding minimum three and skip',async({page})=>{
 await page.setViewportSize({width:390,height:844});await setup(page,{prefs:[]});await page.goto(client+'/onboarding');
 const button=page.getByRole('button',{name:'Hoàn tất',exact:true});await expect(button).toBeDisabled();
 for(const name of ['Bóng đá','Thể thao','Ca nhạc'])await page.getByRole('button',{name:new RegExp('^'+name)}).click();
 await expect(button).toBeEnabled();const pending=page.waitForRequest(r=>r.url().endsWith('/api/users/me/preferences'));await button.click();expect((await pending).postDataJSON().category_ids).toHaveLength(3);await expect(page).toHaveURL(client+'/feed');
 await page.goto(client+'/onboarding');await page.getByRole('button',{name:'Bỏ qua',exact:true}).click();await expect(page).toHaveURL(client+'/feed');
});
test('T3.2 login wrong credentials stays on form',async({page})=>{
 await setup(page);await page.route('**/api/auth/login',r=>r.fulfill({status:401,json:{error:{code:'INVALID_CREDENTIALS',message:'Email hoặc mật khẩu không đúng.'}}}));
 await page.goto(client+'/login');await page.getByLabel('Email hoặc Số điện thoại').fill('wrong@example.test');await page.getByLabel('Mật khẩu',{exact:true}).fill('wrong-password');await page.getByLabel('Mật khẩu',{exact:true}).press('Enter');
 await expect(page.locator('[role=alert]:not(#__next-route-announcer__)')).toHaveText('Email hoặc mật khẩu không đúng.');await expect(page).toHaveURL(client+'/login');
});
test('T3.2 visual unavailable and invalid file are explicit',async({page})=>{
 await setup(page,{fail:'/api/search/visual'});await page.goto(client+'/search?tab=visual');
 const input=page.locator('input[aria-label="Ảnh từ thư viện"]');await input.setInputFiles({name:'invalid.txt',mimeType:'text/plain',buffer:Buffer.from('bad')});await expect(page.locator('[role=alert]:not(#__next-route-announcer__)')).toContainText('tối đa 5 MB');
 await input.setInputFiles(path.join(__dirname,'../client/public/stitch/interest_onboarding_mobile-0.jpg'));await expect(page.locator('[role=alert]:not(#__next-route-announcer__)')).toContainText('Tính năng AI tạm thời chưa sẵn sàng. Vui lòng thử lại sau.');
 await expect(page.locator('.search-result')).toHaveCount(0);
});
test('T3.2 account edit and logout',async({page},info)=>{
 await setup(page);await page.goto(client+'/profile?view=account');const dialog=page.getByRole('dialog');await expect(dialog).toBeVisible();await dialog.getByLabel('Họ và tên').fill('Nguyễn An UI');const update=page.waitForRequest(r=>r.url().endsWith('/api/users/me')&&r.method()==='PUT');await dialog.getByRole('button',{name:'Lưu thay đổi'}).click();expect((await update).postDataJSON()).toEqual({username:'Nguyễn An UI'});await expect(dialog.getByRole('status')).toHaveText('Đã cập nhật hồ sơ.');await page.screenshot({path:info.outputPath('account.png')});await dialog.getByRole('button',{name:'Đăng xuất',exact:true}).click();await expect(page).toHaveURL(client+'/login');expect(await page.evaluate(()=>localStorage.getItem('client-auth'))).toBeNull();
});
for(const route of ['feed','discover','profile?view=library']){
 test('T3.2 '+route+' empty state',async({page})=>{await setup(page,{empty:true});await page.goto(client+'/'+route);await expect(page.locator('.page-state').first()).toContainText('Chưa');await noOverflow(page);});
}
test('T3.2 feed actions and swipe pause inactive player',async({page})=>{
 await page.setViewportSize({width:390,height:844});const {interactions,library}=await setup(page);await page.goto(client+'/feed');
 const first=page.locator('.feed-clip').first();await expect.poll(()=>first.locator('video').evaluate((el:HTMLVideoElement)=>el.currentTime)).toBeGreaterThan(1.2);
 // INT-61: like / watch later are server state (PUT); the server logs the like/save event, so the client must not post it too.
 await first.getByRole('button',{name:'Thích',exact:true}).click();await first.getByRole('button',{name:'Xem sau',exact:true}).click();
 await expect.poll(()=>library).toEqual(['PUT like clp_ui1','PUT save clp_ui1']);
 await expect(first.getByRole('button',{name:'Thích',exact:true})).toHaveAttribute('aria-pressed','true');await expect(first.getByRole('button',{name:'Xem sau',exact:true})).toHaveAttribute('aria-pressed','true');
 expect(interactions.map(x=>x.interaction_type)).not.toContain('like');expect(interactions.map(x=>x.interaction_type)).not.toContain('save');
 await page.locator('.feed-scroll').evaluate(el=>el.scrollTo({top:el.clientHeight,behavior:'instant'}));
 await expect.poll(()=>first.locator('video').evaluate((el:HTMLVideoElement)=>el.paused)).toBe(true);
 await expect.poll(()=>page.locator('.feed-clip').nth(1).locator('video').evaluate((el:HTMLVideoElement)=>el.paused)).toBe(false);
 await expect.poll(()=>interactions.some(x=>x.interaction_type==='watch_time')).toBe(true);
 expect(interactions.filter(x=>x.interaction_type==='watch_time').every(x=>(x.duration_watched||0)>=0&&(x.duration_watched||0)<=8)).toBe(true);
});

test('T3.2 loading and feed error states',async({page})=>{
 await setup(page);let release!:()=>void;const hold=new Promise<void>(resolve=>release=resolve);
 await page.route('**/api/feed**',async route=>{await hold;await route.fulfill({status:503,json:{error:{code:'SERVICE_UNAVAILABLE',message:'queue unavailable'}}});});
 await page.goto(client+'/feed');await expect(page.locator('.feed-empty .skeleton')).toBeVisible();release();await expect(page.locator('.state-error')).toContainText('Hệ thống đang bận. Vui lòng thử lại sau ít phút.');await expect(page.getByRole('button',{name:'Thử lại',exact:true})).toBeVisible();
});
test('T3.2 analysis failure does not block clip playback',async({page})=>{
 await setup(page,{fail:'/api/videos/vid_ui1/analysis'});await page.goto(client+'/videos/vid_ui1');await expect(page.locator('.detail-left .state-error')).toContainText('Tính năng AI tạm thời chưa sẵn sàng. Vui lòng thử lại sau.');
 const video=page.locator('.detail-player video');await video.evaluate((el:HTMLVideoElement)=>el.play());await expect.poll(()=>video.evaluate((el:HTMLVideoElement)=>el.currentTime)).toBeGreaterThan(.2);
});
test('T3.2 register validates confirmation before API',async({page})=>{
 const {requests}=await setup(page);await page.setViewportSize({width:390,height:844});await page.goto(client+'/register');
 await page.getByLabel('Họ và tên').fill('Nguyễn An');await page.getByLabel('Email hoặc Số điện thoại').fill('an@example.test');await page.getByLabel('Mật khẩu',{exact:true}).fill('Password123');await page.getByLabel('Xác nhận mật khẩu').fill('Different123');await page.getByRole('button',{name:'Đăng ký ngay',exact:true}).click();
 await expect(page.locator('.error-banner')).toHaveText('Mật khẩu xác nhận không khớp.');expect(requests).not.toContain('/api/auth/register');
});
test('T3.2 discovery category chips keep label width and filter API',async({page})=>{
 await page.setViewportSize({width:390,height:844});await setup(page);await page.goto(client+'/discover');
 const chip=page.getByRole('button',{name:'Bóng đá',exact:true});await expect(chip).toBeVisible();expect(await chip.evaluate(el=>el.scrollWidth<=el.clientWidth)).toBe(true);
 const request=page.waitForRequest(r=>r.url().includes('/api/videos?')&&r.url().includes('cat_football'));const feedRequest=page.waitForRequest(r=>r.url().includes('/api/feed?')&&r.url().includes('category_id=cat_football'));await chip.click();await request;await feedRequest;await noOverflow(page);
});
test('T3.2 draft summary hidden and INT-61 watch-later list shows saved clips',async({page})=>{
 await setup(page);await page.route('**/api/videos/vid_ui1/analysis',r=>r.fulfill({json:{timeline_scores:analysis.timeline_scores,summary:null,key_moments:[],hashtags:[]}}));await page.goto(client+'/videos/vid_ui1');await expect(page.getByRole('heading',{name:videos[0].title,exact:true})).toBeVisible();await expect(page.locator('#ai-summary')).toHaveCount(0);
 await page.goto(client+'/profile?view=library');await page.locator('.library-sidebar').getByRole('button',{name:'Danh sách xem sau',exact:true}).click();await expect(page.locator('.library-grid article')).toHaveCount(1);await expect(page.locator('.library-grid')).toContainText(clips[1].title!);
});
test('T3.2 refresh restores session without persisting access token',async({page})=>{
 const {requests}=await setup(page);await page.goto(client+'/feed');await expect(page.locator('.feed-clip')).toHaveCount(3);await page.reload();await expect(page.locator('.feed-clip')).toHaveCount(3);expect(requests.filter(p=>p==='/api/auth/refresh')).toHaveLength(2);expect(await page.evaluate(()=>localStorage.getItem('client-auth'))).toBeNull();
});
test('0.9.0 header inline search suggestions open the matched moment',async({page},info)=>{
 await page.setViewportSize({width:1440,height:900});await setup(page);await page.goto(client+'/feed');
 const box=page.getByRole('textbox',{name:'Tìm kiếm video'});await box.fill('quan trọng');
 const list=page.getByRole('listbox',{name:'Gợi ý tìm kiếm'});await expect(list.getByRole('option')).toHaveCount(2);
 await expect(list.getByRole('option').first()).toContainText('00:24 · Đây là khoảnh khắc quan trọng.');
 await page.screenshot({path:info.outputPath('suggest-1440.png')});
 await box.press('Escape');await expect(list).toHaveCount(0);
 await box.fill('quan trọng!');await list.getByRole('option').first().click();await expect(page).toHaveURL(/\/videos\/vid_ui1\?t=24$/);
});

// INT-65 (opt-in E2E_STITCH_COMPARE=1): same-viewport captures of each Stitch code.html and the matching Client route (mocked API),
// plus element geometry/style metrics, for the layout/effects review. Writes to E2E_STITCH_OUT (default: INT-65 evidence folder).
const stitchOut=process.env.E2E_STITCH_OUT??path.resolve('coordination/claude/evidence/INT-65_2026-12-03');
const stitchScreens:[string,string,boolean][]=[
 ['login','/login',false],['ng_k','/register',false],['qu_n_m_t_kh_u','/forgot-password',false],['interest_onboarding','/onboarding',true],
 ['short_video_feed','/feed',true],['discovery','/discover',true],['multimodal_search','/search?q='+encodeURIComponent('khoảnh khắc'),true],
 ['personal_library','/profile',true],['video_detail_ai_player_animated','/videos/vid_ui1',true],['video_detail_ai_player','/videos/vid_ui1',true],
];
const metricsOf=(page:Page)=>page.locator('header,nav,main,aside,section,article,h1,h2,h3,input,button,a,video,img').evaluateAll(els=>els.filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0;}).slice(0,160).map(e=>{
 const r=e.getBoundingClientRect(),c=getComputedStyle(e);
 return {tag:e.tagName,text:(e.textContent||e.getAttribute('aria-label')||'').trim().replace(/\s+/g,' ').slice(0,60),cls:(e.getAttribute('class')||'').slice(0,120),x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),
  font:c.fontFamily.split(',')[0],size:c.fontSize,weight:c.fontWeight,color:c.color,bg:c.backgroundColor,radius:c.borderRadius,padding:c.padding,gap:c.gap,shadow:c.boxShadow==='none'?'':c.boxShadow.slice(0,80),
  transition:c.transitionProperty==='all'&&c.transitionDuration==='0s'?'':`${c.transitionProperty} ${c.transitionDuration}`,animation:c.animationName==='none'?'':c.animationName,blur:c.backdropFilter==='none'?'':c.backdropFilter};
}));
for (const width of [390,1440]) for (const [screen,route,auth] of stitchScreens) {
 const folder=`${screen}_${width===390?'mobile':'desktop'}`;
 const html=path.join(__dirname,'..','stitch_ai_video_platform_vietnamese',folder,'code.html');
 test(`INT-65 Stitch vs Client ${folder}`,async({browser})=>{
  test.skip(process.env.E2E_STITCH_COMPARE!=='1','Opt-in capture');
  let source='';try{source=readFileSync(html,'utf8');}catch{test.skip(true,'No Stitch variant for this width');}
  test.setTimeout(90_000);const viewport={width,height:width===390?844:900};
  const tag=`${screen}-${width}`;
  // Stitch reference (own context): original HTML, Tailwind CDN + fonts + images from the network (missing images recorded, not fatal).
  // Its inline script sends visitors without localStorage.currentUser to the login mock, so signed-in screens get one.
  const ref=await browser.newContext({viewport});const sp=await ref.newPage();
  if(auth)await sp.addInitScript(()=>localStorage.setItem('currentUser',JSON.stringify({username:'Nguyễn An',email:'an@example.test'})));
  const failed:string[]=[];sp.on('requestfailed',r=>failed.push(r.url().slice(0,120)));
  await sp.route(`${client}/__stitch/${folder}/code.html`,r=>r.fulfill({contentType:'text/html; charset=utf-8',body:source}));
  await sp.goto(`${client}/__stitch/${folder}/code.html`,{waitUntil:'networkidle'}).catch(()=>{});
  await sp.evaluate(()=>document.fonts.ready);await sp.waitForTimeout(800);
  await sp.screenshot({path:path.join(stitchOut,'stitch',`${tag}.png`),fullPage:true,animations:'disabled'});
  writeFileSync(path.join(stitchOut,'stitch',`${tag}.json`),JSON.stringify({folder,url:sp.url().replace(client,''),failed_requests:failed,metrics:await metricsOf(sp)},null,1));
  await ref.close();
  // Current Client (fresh context): built HEAD, every /api call mocked by setup(); signed-out screens get 401 on refresh/me.
  const ctx=await browser.newContext({viewport});const page=await ctx.newPage();
  await setup(page);
  if(!auth)await page.route(/\/api\/(auth\/refresh|users\/me)$/,r=>r.fulfill({status:401,json:{error:{code:'UNAUTHORIZED',message:'signed out'}}}));
  const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(client+route,{waitUntil:'networkidle'});
  await page.evaluate(()=>document.querySelectorAll('video').forEach(v=>{v.pause();}));await page.waitForTimeout(500);
  await page.screenshot({path:path.join(stitchOut,'current',`${tag}.png`),fullPage:true,animations:'disabled'});
  writeFileSync(path.join(stitchOut,'current',`${tag}.json`),JSON.stringify({route:page.url().replace(client,''),page_errors:errors,scroll_width:await page.evaluate(()=>document.documentElement.scrollWidth),metrics:await metricsOf(page)},null,1));
  await ctx.close();
 });
}
test('INT-72 machine subtitles below transcript_quality 0.7 stay hidden until editors fix them',async({page})=>{
 await page.setViewportSize({width:1440,height:900});await setup(page);
 const segments=[{segment_index:0,start_time:20,end_time:28,text:'ÍN RƯN ĐỘN CỨI BỊ CHẮN',confidence:.85}];
 await page.route('**/api/videos/vid_ui1/subtitles',route=>route.fulfill({json:{segments,transcript_quality:.5} satisfies components['schemas']['Subtitles']}));
 await page.goto(client+'/videos/vid_ui1?t=22');
 const panel=page.locator('.transcript-desktop');
 await expect(panel.getByTestId('transcript-low-quality')).toContainText('tạm ẩn');
 await expect(panel.getByText('Phụ đề đang chờ biên tập.')).toBeVisible();
 await expect(panel.locator('.transcript-row')).toHaveCount(0);
 await expect(page.locator('.subtitle-overlay')).toHaveCount(0);
 await expect(page.getByText('ÍN RƯN ĐỘN')).toHaveCount(0);
});
