import {test,expect,type Page} from '@playwright/test';
import {readFileSync} from 'node:fs';
import path from 'node:path';
import type {components} from '../client/src/api-types';
// INT-68 Client assistant: rule-based search intents + personal highlight from an uploaded video (API + storage mocked).
const client=process.env.E2E_CLIENT_UI_URL||'http://localhost:3000';
const user:components['schemas']['UserMe']={id:'usr_ui',username:'Nguyễn An',email:'an@example.test',role:'client',preferences:['cat_football']};
const categories:components['schemas']['Category'][]=[{id:'cat_football',name:'Bóng đá'},{id:'cat_news',name:'Tin tức'},{id:'cat_music',name:'Ca nhạc'}];
const storageUrl=client+'/fake-minio/raw-videos';
type Highlight=components['schemas']['UserHighlight'];

async function setup(page:Page,{quota=false,failWith=''}:{quota?:boolean;failWith?:string}={}){
 const log={search:[] as string[],videos:[] as string[],upload:[] as {auth:string|undefined;body:string}[],started:0,polls:0,deleted:0};
 let current:Highlight|null=null;
 await page.route('**/ui-fixture.mp4',route=>route.fulfill({contentType:'video/mp4',body:readFileSync(path.join(__dirname,'fixtures/video.mp4'))}));
 await page.route('**/fake-minio/**',async route=>{log.upload.push({auth:route.request().headers().authorization,body:route.request().postData()??''});await route.fulfill({status:204});});
 await page.route('**/api/**',async route=>{
  const req=route.request(),url=new URL(req.url()),p=url.pathname;
  if(p==='/api/auth/refresh')return route.fulfill({json:{access_token:'ui-fixture'}});
  if(p==='/api/users/me')return route.fulfill({json:user});
  if(p==='/api/categories')return route.fulfill({json:categories});
  if(p==='/api/users/me/notifications')return route.fulfill({json:{items:[],unread_count:0,next_cursor:null}});
  if(p==='/api/search'){log.search.push(url.searchParams.get('q')??'');return route.fulfill({json:{items:[{video_id:'vid_a',title:'Bàn thắng phút 90',timestamp:75,matched_text:'một bàn thắng tuyệt đẹp'},{video_id:'vid_b',title:'Bản tin sáng',timestamp:12,matched_text:'bàn thắng'}]}});}
  if(p==='/api/videos'){log.videos.push(url.search);return route.fulfill({json:{items:[{id:'vid_a',title:'Chung kết cúp quốc gia',duration_seconds:5400,status:'processed',created_at:'2026-12-01T00:00:00Z'}],next_cursor:null}});}
  const detail=p.match(/^\/api\/videos\/(vid_\w+)$/);
  if(detail)return route.fulfill({json:{id:detail[1],title:'x',status:'processed',created_at:'2026-12-01T00:00:00Z',category:detail[1]==='vid_a'?categories[0]:categories[1],thumbnail_url:null}});
  if(p==='/api/users/me/highlights'&&req.method()==='POST'){
   if(quota)return route.fulfill({status:429,json:{error:{code:'HIGHLIGHT_QUOTA_EXCEEDED',message:'x'}}});
   const body=req.postDataJSON();
   current={id:'uhl_1',title:body.title,status:'awaiting_upload',progress:0,error_code:null,duration_seconds:null,highlight_seconds:null,playback_url:null,created_at:'2026-12-07T00:00:00Z',expires_at:'2026-12-14T00:00:00Z'};
   return route.fulfill({status:201,json:{highlight:current,upload:{url:storageUrl,fields:{key:'vid_x.mp4',policy:'signed-policy','Content-Type':'video/'},expires_at:'2026-12-07T01:00:00Z'}}});
  }
  if(p==='/api/users/me/highlights/uhl_1/start'){log.started++;current={...current!,status:'processing',progress:20};return route.fulfill({status:202,json:current});}
  if(p==='/api/users/me/highlights'&&req.method()==='GET'){
   if(current&&current.status!=='awaiting_upload'&&++log.polls>=2)current=failWith?{...current,status:'failed',progress:0,error_code:failWith}:{...current,status:'ready',progress:100,duration_seconds:600,highlight_seconds:150,playback_url:client+'/ui-fixture.mp4'};
   return route.fulfill({json:{items:current?[current]:[]}});
  }
  if(p==='/api/users/me/highlights/uhl_1'&&req.method()==='DELETE'){log.deleted++;current=null;return route.fulfill({status:204});}
  return route.fulfill({status:404,json:{error:{code:'NOT_FOUND',message:'x'}}});
 });
 return log;
}
async function noOverflow(page:Page){await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);}
async function send(page:Page,text:string){await page.getByLabel('Tin nhắn cho trợ lý').fill(text);await page.getByRole('button',{name:'Gửi',exact:true}).click();}

for(const width of [390,1440]){
 test(`INT-68 ${width} search intents map to catalog queries`,async({page},info)=>{
  await page.setViewportSize({width,height:width===390?844:900});
  const log=await setup(page);
  await page.goto(client+'/assistant');
  await expect(page.getByRole('log')).toContainText('Xin chào');
  await send(page,'Cho tôi xem video bóng đá xu hướng');
  await expect(page.getByRole('log')).toContainText('Đây là các video đang xu hướng cho chủ đề Bóng đá');
  expect(log.videos.at(-1)).toContain('category_id=cat_football');expect(log.videos.at(-1)).toContain('sort=trending');
  await send(page,'tìm bàn thắng Messi?');
  await expect(page.getByRole('log')).toContainText('"bàn thắng Messi"');
  expect(log.search.at(-1)).toBe('bàn thắng Messi');
  await expect(page.locator('.chat-hit').last()).toHaveAttribute('href','/videos/vid_b?t=12');
  await send(page,'bàn thắng bóng đá');   // keyword + category: hits outside the category are dropped
  await expect(page.locator('.chat-message.bot').last().locator('.chat-hit')).toHaveCount(1);
  expect(log.search.at(-1)).toBe('bàn thắng');
  await send(page,'xin chào');
  await expect(page.locator('.chat-message.bot').last()).toContainText('Tạo highlight từ video của bạn');
  await noOverflow(page);
  await page.screenshot({path:info.outputPath(`assistant-search-${width}.png`)});
 });

 test(`INT-68 ${width} upload goes straight to storage and the highlight becomes playable`,async({page},info)=>{
  await page.setViewportSize({width,height:width===390?844:900});
  const log=await setup(page);
  await page.goto(client+'/assistant');
  await page.getByLabel('Chọn video').setInputFiles({name:'tran-chung-ket.mp4',mimeType:'video/mp4',buffer:Buffer.from('fake-video-bytes')});
  await expect(page.getByRole('log')).toContainText('Đã nhận video');
  expect(log.upload).toHaveLength(1);
  expect(log.upload[0].auth,'storage upload must not carry the API token').toBeUndefined();
  for(const part of ['name="key"','vid_x.mp4','name="policy"','name="Content-Type"','video/mp4','name="file"; filename="tran-chung-ket.mp4"'])expect(log.upload[0].body).toContain(part);
  expect(log.upload[0].body.indexOf('name="file"')).toBeGreaterThan(log.upload[0].body.indexOf('name="policy"'));
  expect(log.upload[0].body.split('name="Content-Type"').length-1,'policy prefix field replaced by the real type').toBe(1);
  expect(log.started).toBe(1);
  const card=page.locator('.chat-log .highlight-card');
  await expect(card.locator('video')).toBeVisible({timeout:15_000});
  await expect(card).toContainText('Đã xong');await expect(card).toContainText('Dài 02:30');
  await expect(card.getByRole('link',{name:'Tải highlight về'})).toHaveAttribute('href',client+'/ui-fixture.mp4');
  if(width===390)await page.getByRole('tab',{name:/Highlight của tôi/}).click();
  const mine=page.getByRole('complementary',{name:'Highlight của tôi'});
  await expect(mine.locator('.highlight-card')).toHaveCount(1);
  await noOverflow(page);
  await page.screenshot({path:info.outputPath(`assistant-ready-${width}.png`)});
  await mine.getByRole('button',{name:'Xóa highlight'}).click();
  await expect(mine).toContainText('Chưa có highlight nào');
  expect(log.deleted).toBe(1);
 });
}

test('INT-68 friendly errors: local file check, quota, failed highlight',async({page})=>{
 let log=await setup(page,{quota:true});
 await page.goto(client+'/assistant');
 await page.getByLabel('Chọn video').setInputFiles({name:'anh.png',mimeType:'image/png',buffer:Buffer.from('png')});
 await expect(page.locator('.chat-message.bot').last()).toContainText('Hãy chọn một tệp video');
 await page.getByLabel('Chọn video').setInputFiles({name:'a.mp4',mimeType:'video/mp4',buffer:Buffer.from('x')});
 await expect(page.locator('.chat-message.bot').last()).toContainText('Bạn đã tạo 3 highlight trong 24 giờ qua');
 expect(log.upload).toHaveLength(0);
 await page.unrouteAll({behavior:'ignoreErrors'});
 log=await setup(page,{failWith:'NO_AI_HIGHLIGHTS'});
 await page.reload();
 await page.getByLabel('Chọn video').setInputFiles({name:'b.mp4',mimeType:'video/mp4',buffer:Buffer.from('x')});
 await expect(page.locator('.chat-log .highlight-card')).toContainText('AI không tìm thấy khoảnh khắc nổi bật',{timeout:15_000});
 await expect(page.locator('body')).not.toContainText('HIGHLIGHT_');
});
