# INT-65 — Client vs Stitch: layout + effects review · 2026-12-03 (Claude)

Captures: `e2e/client_design.spec.ts` test `INT-65` (opt-in `E2E_STITCH_COMPARE=1`), client `next build` of HEAD on host :3000, API mocked (no real data touched).
`stitch/<screen>-<w>.png|json` = Stitch `code.html` render, `current/...` = Client. 19 pairs (390×844 + 1440×900; video detail has 2 mobile variants).
Review: workflow, 1 compare agent per screen (screenshots + metrics + code.html effects vs TSX/globals.css) → 1 skeptical verifier per screen. Full data: `review.json`.

| Screen | Claimed | Real | Gap (H/M/L) | Intentional |
|---|---|---|---|---|
| login | 14 | 14 | 14 (0/3/11) | 0 |
| ng_k | 15 | 14 | 14 (0/3/11) | 0 |
| qu_n_m_t_kh_u | 18 | 18 | 16 (0/2/14) | 2 |
| interest_onboarding | 17 | 17 | 17 (0/2/15) | 0 |
| short_video_feed | 18 | 18 | 14 (0/7/7) | 4 |
| discovery | 21 | 21 | 21 (1/6/14) | 0 |
| multimodal_search | 28 | 28 | 27 (0/5/22) | 1 |
| personal_library | 21 | 21 | 19 (0/7/12) | 2 |
| video_detail | 24 | 24 | 22 (2/3/17) | 2 |

Gap = real and not justified by docs/decisions. Intentional = truthful-data policy / missing API / plan 04 / INT-61..64 decisions.

## login

- **[MEDIUM] both effect** — The primary 'Đăng nhập' button has no transition, press-scale or hover shadow  
  Stitch: login_desktop/code.html:178 has `hover:bg-primary-container hover:shadow-lg active:scale-95 transition-all duration-200 shadow-md`, and script lines 237-241 add `scale-95` on mousedown to every button. login_mobile/code.html:166 has `hover:bg-primary-container active:scale-[0.98] transition-all duration-150`. Stitch metrics show transition=all 0.2s (1440) and all 0.15s (390).  
  Client: globals.css:134-148: `.btn-primary` only changes the background on `:hover:not(:disabled)`. It has no `transition` (the metric transition is empty), no `:active` scale and no hover shadow. `.auth-submit` (globals.css:503) adds only a static shadow.  
  Fix: Add `transition: all .2s` to `.auth-submit` (.15s below 1024px), `.auth-submit:active:not(:disabled){transform:scale(.95)}` (.98 on mobile), and on desktop a hover shadow of `0 10px 15px -3px #0000001a, 0 4px 6px -4px #0000001a`.
- **[MEDIUM] both effect** — The input focus style differs from Stitch at both widths, and there is no transition or focus scale  
  Stitch: Desktop (code.html:153,161): `focus:ring-2 focus:ring-primary focus:border-transparent transition-all` gives a 2px #630ed4 ring and a transparent border. Mobile (code.html:148,158): `focus:border-primary focus:ring-0 transition-all` gives only a primary border with no ring. Mobile script lines 204-212 also add `scale-[1.01]` to the input wrapper on focus, and the left icon uses `group-focus-within:text-primary transition-colors` (line 147,157). Metrics show transition=all 0.15s on both inputs.  
  Client: globals.css:199-202: `.input:focus{border-color:primary; box-shadow:0 0 0 2px #d2bbff}` gives a lavender ring at both widths. That is wrong on desktop (Stitch uses a primary ring with a hidden border) and wrong on mobile (Stitch has no ring). `.input` has no transition (empty metric), the wrapper does not scale, and `.input-wrap:focus-within .input-icon` (globals.css:230) switches colour instantly.  
  Fix: Mobile: `.input:focus{box-shadow:none}`, add `transition:all .15s` to `.input` and `.input-icon`, and add `.auth-field .input-wrap:focus-within{transform:scale(1.01)}` with a transition. Desktop (>=1024px): `.auth-form .input:focus{border-color:transparent; box-shadow:0 0 0 2px var(--primary)}`.
- **[MEDIUM] 390 style** — Mobile placeholders are twice as dark as Stitch  
  Stitch: login_mobile/code.html:148,158: `placeholder:text-outline/50` (#7b7487 at 50% alpha). The darkest sampled pixel of 'name@example.com' and of the password dots in stitch/login-390.png is rgb(189,185,195).  
  Client: globals.css:3697: `.auth-field input::placeholder { color: #7b7487; }` has full opacity. The darkest sampled pixel in current/login-390.png is rgb(123,116,135) for both the email placeholder and the password dots.  
  Fix: Inside `@media(max-width:1023px)`: `.auth-field input::placeholder{color:#7b748780}`. Desktop Stitch uses the forms-plugin default #6b7280, which is close enough.
- **[LOW] both effect** — The submit loading state has no spinning icon  
  Stitch: login_desktop/code.html:214-228: on submit the button content is replaced with an `<svg class="animate-spin h-5 w-5">` spinner plus 'Đang xử lý...' inside a flex row with `space-x-2`.  
  Client: login/page.tsx:60 shows only the text 'Đang xử lý…' when loading. There is no spinner element, and globals.css has no spin @keyframes for auth.  
  Fix: Render a small spinning svg (or a 20px border spinner using a `@keyframes spin`) before the text when `loading`.
- **[LOW] both effect** — The text links 'Quên mật khẩu?' and 'Đăng ký ngay' do not underline on hover  
  Stitch: Desktop code.html:175 'Quên mật khẩu?' and line 194 'Đăng ký ngay' use `hover:underline transition-all`. Mobile code.html:154 uses `hover:underline` and line 180 uses `hover:underline decoration-2 underline-offset-4`.  
  Client: globals.css:54-57 sets `a{text-decoration:none}`. `.auth-footer a` (528), `.remember-row>a` (613) and `.forgot-mobile` (513) have no :hover rule.  
  Fix: `.auth-footer a:hover,.remember-row>a:hover,.forgot-mobile:hover{text-decoration:underline}`, plus `text-decoration-thickness:2px; text-underline-offset:4px` on mobile for the footer link.
- **[LOW] both effect** — The show/hide-password button has no hover colour, and it turns purple on focus where Stitch does not  
  Stitch: Desktop code.html:162 uses `text-outline hover:text-primary transition-colors`. Mobile code.html:159 uses `text-outline hover:text-on-surface transition-colors`. Neither changes colour when the input is focused (on mobile only the left icon has group-focus-within).  
  Client: The button is `.input-icon--action` (globals.css:223-229) with no :hover rule and no transition. `.input-wrap:focus-within .input-icon` (globals.css:230) also colours the right eye icon primary whenever the field is focused.  
  Fix: Add `.input-icon--action{transition:color .15s}`, a hover colour (primary on desktop, on-surface on mobile), and limit the focus-within rule to `.input-icon--left`.
- **[LOW] 1440 effect** — The 'Ghi nhớ tôi' label has no hover darkening, and its weight is 400 instead of 500  
  Stitch: code.html:169-173: `<label class="... group">` with span `font-label-md text-label-md text-on-surface-variant group-hover:text-on-surface transition-colors` (label-md = 14px/20px, weight 500).  
  Client: globals.css:602-612: `.remember-row` sets 14px and on-surface-variant. There is no font-weight (so 400), no hover and no transition.  
  Fix: Add `.remember-row{font-weight:500}`, `.remember-row>label:hover{color:var(--on-surface)}` and `transition:color .15s`.
- **[LOW] both style** — 'Quên mật khẩu?' is weight 400 instead of 500  
  Stitch: Desktop code.html:175 uses label-md (14px, weight 500), and the metric shows weight=500. Mobile code.html:154 uses label-sm (12px/16px, weight 500, .02em tracking), and the metric shows weight=500, h=16.  
  Client: The 1440 metric shows weight=400 (`.remember-row>a`, globals.css:613). The 390 metric shows weight=400 and h=18 (`.forgot-mobile`, globals.css:513-520, with no font-weight or line-height).  
  Fix: Add `font-weight:500` to both, plus `line-height:16px; letter-spacing:.02em` on `.forgot-mobile`.
- **[LOW] 1440 layout** — Desktop input icons and text sit 4-8px further right than Stitch  
  Stitch: Desktop code.html:152-153,160-162: left icon `left-3` (12px), input `pl-10` (40px), eye `right-3`. The metric shows input padding `12px 16px 12px 40px` and the eye button at x=875. In the screenshot the placeholder starts at x≈570.  
  Client: globals.css:203-221 applies the mobile values at every width: `padding-left:48px!important`, icon `left:16px`, `right:16px`. The metric shows padding `0 48px` and the eye at x=871. In the screenshot the placeholder starts at x≈578.  
  Fix: In the >=1024px block: `.auth-form .input--with-left-icon{padding-left:40px!important}` and `.auth-form .input-icon--left{left:12px}` / `.input-icon--right{right:12px}`.
- **[LOW] 1440 style** — Desktop field labels get letter-spacing .02em that Stitch does not have  
  Stitch: Desktop code.html:150,158 use `font-label-md text-label-md` (14px, weight 500, no letter-spacing). The label 'Email hoặc Số điện thoại' ends at x≈696 in stitch/login-1440.png.  
  Client: globals.css:3698: `.auth-field label { letter-spacing: .02em; }` applies at all widths. That is right for the mobile label-sm, but on desktop the label ends at x≈703.  
  Fix: Scope the rule to `@media(max-width:1023px)` or reset it to `letter-spacing:normal` in the desktop block.
- **[LOW] 1440 style** — The 'Ghi nhớ tôi' checkbox uses the native control with a dark grey border  
  Stitch: code.html:171: forms-plugin checkbox `h-5 w-5 rounded border-outline-variant text-primary focus:ring-primary/20`. The border is #ccc3d8 (sampled rgb(204,195,216)) with radius 4px, and it fills primary when checked.  
  Client: globals.css: `input[type=checkbox]{accent-color:primary}` plus a 20px size (line 1037). The native border samples at rgb(118,118,118).  
  Fix: Use `appearance:none; border:1px solid var(--outline-variant); border-radius:4px; background:#fff`, and on `:checked` a primary background with a check mark, or accept the native control.
- **[LOW] 390 effect** — The footer links 'Điều khoản / Bảo mật / Trợ giúp' are plain spans with no hover and a lighter colour  
  Stitch: login_mobile/code.html:182-186: three `<a>` with `hover:text-primary transition-colors`, coloured on-surface inside an `opacity-60` row (sampled rgb(120,114,112)).  
  Client: AuthFrame.tsx:19 renders `<span>`s, so there is no hover or focus. They inherit on-surface-variant from `.auth-footer` (globals.css:521-538), sampled at rgb(146,139,149), which is lighter. Plain text is defensible because there are no legal or help pages, but the colour still differs.  
  Fix: Set `.legal-links{color:var(--on-surface)}`. Make them links with a primary hover only if real pages exist.
- **[LOW] both style** — The card, submit-button and desktop-logo shadows are heavier or tinted differently from Stitch  
  Stitch: Desktop card `shadow-xl` = 0 20px 25px -5px rgba(0,0,0,.1) and 0 8px 10px -6px rgba(0,0,0,.1) (code.html:135). Submit `shadow-md` = 0 4px 6px -1px rgba(0,0,0,.1) and 0 2px 4px -2px rgba(0,0,0,.1) (code.html:178, 166). Desktop logo `shadow-lg` is black/10 (code.html:139).  
  Client: `.auth-card` box-shadow is `0 20px 25px -5px #0003` (alpha .2) (globals.css ~985). `.auth-submit` is `0 4px 6px #0002` (alpha .13, no -1px spread) (globals.css:508). `.logo-desktop` keeps the mobile purple shadow `0 8px 16px #630ed433` from `.auth-logo` (globals.css:463-476).  
  Fix: Use the Tailwind shadow values exactly, and override box-shadow on `.logo-desktop` to `0 10px 15px -3px #0000001a,0 4px 6px -4px #0000001a`.
- **[LOW] 1440 style** — The 'Digital Creator' quick-login button has a white background (Stitch is transparent) and is faded by the disabled state  
  Stitch: code.html:185: `border border-primary text-primary hover:bg-primary/5` with no background, so the glass card shows through. It is fully opaque and has `active:scale-[0.98]`.  
  Client: login/page.tsx:61 renders `btn-outline` (globals.css:149-158 `background:white`) with `disabled`, so it gets opacity .5 (globals.css:71-73). Disabling it is deliberate because quick login has no API (docs/T3.2_client_design_parity.md:52), so only the white fill is a real difference.  
  Fix: `.quick-login button{background:transparent}`. Keep it disabled.

## ng_k

- **[MEDIUM] 1440 missing-element** — Desktop card has no divider line between the submit button and the 'Đã có tài khoản?' footer  
  Stitch: ng_k_desktop/code.html:172-175: <div class="relative my-8"> with an inner <div class="w-full border-t border-outline-variant/50">, a full-width 1px rule 32px under the button (visible at y≈788 in stitch/ng_k-1440.png), then the footer uses pt-2.  
  Client: AuthFrame.tsx:18 renders the auth-footer with no rule. The desktop override .auth-register .auth-footer {padding:0; margin-top:40px} (globals.css ~1096) has no border-top. Forgot/reset do have one (globals.css ~1107 border-top). current/ng_k-1440.png shows no line.  
  Fix: Inside @media(min-width:1024px), give .auth-register .auth-footer {margin-top:32px; padding-top:8px+?; border-top:1px solid #ccc3d880} so the rule sits 32px under the button and the text 8px+ below it, matching y=798 for the link.
- **[MEDIUM] 1440 style** — Desktop brand icon movie_edit is outlined in the Client but filled in Stitch  
  Stitch: ng_k_desktop/code.html:116: <span class="material-symbols-outlined text-primary text-[40px]" style="font-variation-settings: 'FILL' 1">movie_edit</span>, a solid purple clapper in stitch/ng_k-1440.png.  
  Client: AuthFrame.tsx:12 renders <Icon name="movie_edit" size={40}/> with no filled prop, so current/ng_k-1440.png shows an outline clapper. Icon.tsx:99 already has a filled movie_edit path.  
  Fix: Pass filled={mode === "register"} (or filled) to the logo-desktop Icon in AuthFrame.tsx:12.
- **[MEDIUM] both effect** — The loading state shows text only and has no animate-spin spinner  
  Stitch: ng_k_desktop/code.html:211-219: on submit the button content is swapped for <svg class="animate-spin h-5 w-5 text-white"> plus <span>Đang xử lý...</span> and the button is disabled.  
  Client: register/page.tsx:58 renders {loading ? "Đang xử lý..." : ...} with no spinner. There is no spin keyframe in globals.css (grep 'spin' finds nothing).  
  Fix: Render a small spinning SVG/Icon (e.g. progress_activity with @keyframes spin) before the text while loading.
- **[LOW] 1440 style** — Desktop CTA shadow is small and grey; Stitch uses a large purple shadow-lg shadow-primary/20  
  Stitch: ng_k_desktop/code.html:167: shadow-lg shadow-primary/20, which is 0 10px 15px -3px rgba(99,14,212,.2), 0 4px 6px -4px rgba(99,14,212,.2) (json stitch BUTTON shadow ends 'rgba(99, 14, ...'). It shows as a violet glow under the button.  
  Client: globals.css .auth-submit {box-shadow: 0 4px 6px #0002} (~line 503-508). json current BUTTON shadow is rgba(0,0,0,0.133) 0px 4px 6px 0px. This is neutral and tighter.  
  Fix: @media(min-width:1024px){ .auth-register .auth-submit{box-shadow:0 10px 15px -3px #630ed433,0 4px 6px -4px #630ed433} }
- **[LOW] both effect** — Submit button lacks the press-scale and eased hover transition  
  Stitch: Desktop code.html:167: hover:bg-primary-container active:scale-95 transition-all duration-200. Mobile code.html:164: active:scale-[0.98] transition-transform duration-100 (json mobile BUTTON transition=transform 0.1s, desktop transition=all 0.2s).  
  Client: register/page.tsx:58 uses .btn-primary.auth-submit. globals.css:146 has .btn-primary:hover background only. There is no transition on .btn-primary/.auth-submit and no :active rule for it (grep ':active' finds only .interest-card:active at 756). The hover colour snaps and the press does not shrink. json current BUTTON has no transition.  
  Fix: .auth-submit{transition:background-color .2s, transform .1s} .auth-submit:active:not(:disabled){transform:scale(.98)} (desktop: scale(.95)).
- **[LOW] 1440 effect** — Desktop input focus ring is thinner and a different colour, and it has no transition  
  Stitch: ng_k_desktop/code.html:129/137/145/156: focus:border-primary focus:ring-4 focus:ring-primary/10 transition-all outline-none. That is a soft 4px violet halo at 10% alpha (json INPUT transition=all 0.15s; mobile 0.2s at code.html:127).  
  Client: globals.css:199-202 .input:focus{border-color:primary; box-shadow:0 0 0 2px #d2bbff}, a hard 2px lavender ring. .input (188-198) has no transition, so the border and ring snap on focus on both widths (json current INPUT has no transition).  
  Fix: .auth-form .input{transition:border-color .15s, box-shadow .15s} and @media desktop .auth-register .input:focus{box-shadow:0 0 0 4px #630ed41a}.
- **[LOW] 390 style** — Mobile ambient glows are mirrored, with the purple glow top-left instead of top-right  
  Stitch: ng_k_mobile/code.html:100-101: primary/10 w-64 glow at -top-24 -right-24 (top-right) and secondary/5 w-80 glow at top-1/2 -left-32 (left). stitch/ng_k-390.png shows the violet tint in the top-right corner.  
  Client: globals.css .auth-glow-one {top:-96px; left:-96px} and .auth-glow-two {top:50%; right:-128px} (~lines 430-443). current/ng_k-390.png shows the violet tint in the top-left corner.  
  Fix: Swap left↔right: .auth-glow-one{right:-96px; left:auto} .auth-glow-two{left:-128px; right:auto}. Check that login uses the same Stitch placement before changing the shared rule.
- **[LOW] 390 missing-element** — The bottom-right ambient ornament image is missing on mobile  
  Stitch: ng_k_mobile/code.html:192-194: a fixed bottom-[-20px] right-[-20px] w-48 h-48 opacity-10 background image (abstract node pattern). In stitch/ng_k-390.png it shows as a faint tinted square over the right of the CTA (y≈712-772).  
  Client: AuthFrame.tsx:9 only renders auth-backdrop and auth-glow-one/two. There is no ornament element.  
  Fix: Add a fixed 192px div with opacity .1 and the exported ornament asset in client/public/stitch (register only), or record it as intentionally cut.
- **[LOW] 390 style** — Mobile input icons are darker and the eye toggle is lighter than in Stitch  
  Stitch: ng_k_mobile/code.html:128/137/146/158: left icons are text-on-surface-variant opacity-60 (≈#928f99 on white). The eye button at code.html:147 is text-on-surface-variant at full opacity, rgb(74,68,85) (json stitch BUTTON color). Script code.html:203-207 keeps the primary colour after blur if the input has a value.  
  Client: globals.css:209-216 .input-icon{color:var(--outline)} (#7b7487, no opacity) for both left icons and the eye (json current BUTTON color rgb(123,116,135)). globals.css:230 .input-wrap:focus-within reverts on blur regardless of value and also tints the right eye button.  
  Fix: Mobile: .auth-register .input-icon--left{color:var(--on-surface-variant);opacity:.6} and .auth-register .input-icon--action{color:var(--on-surface-variant)}. Scope the focus-within tint to .input-icon--left.
- **[LOW] both effect** — Minor hover effects missing: eye toggle, login link, card shadow, mobile logo un-rotate  
  Stitch: Desktop: the eye button has hover:text-primary transition-colors (code.html:146). The 'Đăng nhập ngay' link has hover:text-primary-container transition-colors (182). The card has transition-all duration-300 hover:shadow-primary/5 (112). The terms links have hover:underline (163). Mobile: the logo tile has rotate-3 transition-transform hover:rotate-0 duration-300 (code.html:109), and the login link has hover:underline (182).  
  Client: globals.css has no :hover rules for .input-icon--action, .auth-footer a, .auth-card, .terms-link or .auth-logo (grep 'auth[^{]*:hover' returns nothing). The terms 'links' are plain <span className="terms-link"> (register/page.tsx:56), so they cannot be hovered or focused.  
  Fix: Add .input-icon--action:hover{color:var(--primary)}, .auth-footer a:hover{color:var(--primary-container)} (mobile: underline), .auth-register .auth-logo{transition:transform .3s} .auth-register .auth-logo:hover{transform:none}, each with a transition.
- **[LOW] both style** — Field labels get extra letter-spacing (.02em) that Stitch label-md does not have, and terms text is lighter  
  Stitch: Labels use font-label-md text-label-md, which is 14px/20px weight 500 with no letterSpacing (code.html tailwind config, line 93). Terms text uses label-sm, 12px weight 500 with .02em (desktop code.html:162; json stitch terms links weight 500).  
  Client: globals.css:3698 .auth-field label{letter-spacing:.02em}, so 'Email hoặc Số điện thoại' renders about 7px wider (ends x≈695 vs 688 in the 1440 PNGs). .terms (globals.css:596) is weight 400 with no letter-spacing (json current checkbox row weight 400), so the terms copy looks thinner and narrower (ends x≈893 vs 910).  
  Fix: Drop the letter-spacing on .auth-field label (or restrict it to label-sm uses). Give .auth-register .terms {font-weight:500; letter-spacing:.02em}.
- **[LOW] 1440 effect** — Desktop backdrop overlay lacks the 2px backdrop blur  
  Stitch: ng_k_desktop/code.html:107: the overlay is bg-gradient-to-br from-black/40 via-transparent to-primary/20 backdrop-blur-[2px], which softens the studio photo.  
  Client: globals.css ~1044 .auth-register .auth-backdrop combines the gradient (#0006, transparent, #630ed433, a matching gradient) with url('/stitch/studio.png') in one layer, with no blur. The photo renders fully sharp in current/ng_k-1440.png.  
  Fix: Add .auth-register .auth-backdrop::after{content:'';position:absolute;inset:0;backdrop-filter:blur(2px)} or filter the image layer slightly.
- **[LOW] both style** — 'Đăng nhập ngay' sits 2px closer to the question text (missing ml-1)  
  Stitch: Desktop code.html:182 and mobile code.html:182 have class ml-1 on the link. json stitch link x=724 (1440) / 199 (390).  
  Client: AuthFrame.tsx:18 <p>Đã có tài khoản? <Link ...> has a space only. json current link x=722 / 197.  
  Fix: .auth-footer a{margin-left:4px}, scoped to register if login differs.
- **[LOW] both effect** — A logged-in user opening /register is not redirected away  
  Stitch: ng_k_desktop/code.html:2-6: if (localStorage.getItem('currentUser')) location.href = '../discovery_desktop/code.html'.  
  Client: register/page.tsx has no effect that redirects when useAuthStore has a user (only router.push('/onboarding') after a successful submit, line 42). login/page.tsx has no guard either.  
  Fix: useEffect(() => { if (ready && user) router.replace('/feed') }, [ready, user]).

## qu_n_m_t_kh_u

- **[MEDIUM] both effect** — Submit loading/success micro-interactions missing (spinner, card fade, bounce check, green 'Đã gửi!')  
  Stitch: desktop code.html:180-220: on submit the button is disabled and swapped to <span class="animate-spin">progress_activity</span> + 'Đang xử lý...'; after that the .glass-card fades out (opacity 0, translateY(10px)) and back in with a success state: 64px bg-primary-container rounded-full check_circle (FILL 1) with animate-bounce, h2 'Đã gửi yêu cầu!', explanation p, full-width 'Hoàn tất' button (hover:bg-primary-container). mobile code.html:175-194: spinner animate-spin + 'Đang xử lý...', opacity-80 cursor-not-allowed, then button turns bg-green-600 with check_circle 'Đã gửi!' for 3s  
  Client: forgot-password/page.tsx:30: loading only swaps the label to 'Đang gửi…' and keeps the static send icon, with no spinner. The success state swaps instantly (no fade/translate) to a plain .notice paragraph + .reset-code + a btn-primary Link. There is no check_circle/bounce emblem and no success heading. globals.css has no spin/bounce @keyframes (only pulse at :278 and hm-pulse at :3619)  
  Fix: Add @keyframes spin + a spinner icon while loading. Wrap the success state in a fade/translateY transition with a check_circle emblem (primary-container circle, bounce once) and a heading. Keep the honest dev-token copy
- **[MEDIUM] 1440 style** — Glass card is more translucent and has a heavier shadow than the design  
  Stitch: desktop code.html:126-130 .glass-card: background rgba(255,255,255,0.95), backdrop-filter blur(10px), border 1px rgba(231,229,228,0.5). Line 142: rounded-xl (12px), p-10, shadow-lg (0 10px 15px -3px rgb(0 0 0/.1), 0 4px 6px -4px)  
  Client: globals.css:979-988 .auth-card @1024: background #ffffffd9 (0.85 alpha), blur 12px, border #ccc3d84d, box-shadow 0 20px 25px -5px #0003. The .auth-forgot override (:1103-1106) changes only max-width/padding. In the 1440 capture the card looks grey with the studio photo showing through, while the design card is near-opaque white  
  Fix: .auth-forgot .auth-card{background:#fffffff2;backdrop-filter:blur(10px);border-color:#e7e5e480;box-shadow:0 10px 15px -3px #0000001a,0 4px 6px -4px #0000001a}
- **[LOW] 1440 effect** — Card hover scale effect missing  
  Stitch: desktop code.html:142: card has 'transform transition-all duration-300 hover:scale-[1.01]'  
  Client: .auth-card (globals.css:444-452, 979-988, 1103-1106) has no transition and no :hover rule. JSON current/1440: no transition recorded on the card  
  Fix: @media(min-width:1024px){.auth-forgot .auth-card{transition:transform .3s}.auth-forgot .auth-card:hover{transform:scale(1.01)}}
- **[LOW] both effect** — Submit button has no transition and no active press-scale  
  Stitch: desktop code.html:165: 'hover:bg-primary-container active:scale-95 transition-all duration-200 shadow-md' (JSON stitch/1440 BUTTON transition 'all 0.2s'). mobile code.html:157: 'hover:bg-primary-container active:scale-[0.98] transition-all duration-200 shadow-lg' (JSON transition 'all 0.2s')  
  Client: globals.css:146 .btn-primary:hover changes the background, but .btn-primary/.auth-submit (:134-145, :503-509, :641-644, :1111-1114) have no transition and no :active transform. JSON current BUTTON transition is empty at both widths, so the hover colour snaps  
  Fix: .auth-submit{transition:all .2s}.auth-submit:active:not(:disabled){transform:scale(.98)} (.95 on desktop forgot)
- **[LOW] 1440 content** — Desktop submit icon is 'send' instead of arrow_forward, and the hover slide is missing  
  Stitch: desktop code.html:166-167: 'Gửi yêu cầu' + 24px material arrow_forward with 'transition-transform group-hover:translate-x-1'  
  Client: forgot-password/page.tsx:30 uses <Icon name="send" size={18}/> at both widths (send is correct only for mobile, code.html mobile:159 at 18px). The 1440 capture shows the triangular send glyph. The icon has no hover translate  
  Fix: Render arrow_forward size 24 on desktop (desktop-only span), send 18 on mobile. Add .auth-submit:hover svg{transform:translateX(4px)} with a transition
- **[LOW] both effect** — 'Quay lại đăng nhập' link hover effects missing  
  Stitch: desktop code.html:172: 'hover:underline hover:opacity-80 transition-opacity' (JSON transition 'opacity 0.15s'). mobile code.html:164-165: 'hover:underline group' with the arrow 'group-hover:-translate-x-1 transition-transform'  
  Client: globals.css:627-632 .back-login has no :hover rule and no transition. JSON current A transition is empty  
  Fix: .back-login{transition:opacity .15s}.back-login:hover{text-decoration:underline;opacity:.8}.back-login svg{transition:transform .15s}.back-login:hover svg{transform:translateX(-4px)}
- **[LOW] both style** — Back link is bold (700) instead of medium (500); desktop arrow is 18px instead of 14px  
  Stitch: desktop code.html:172-173 and mobile :164: font-label-md (14px/500). Desktop arrow 'text-sm' (14px), mobile arrow text-[18px]. JSON stitch A weight 500 at both widths  
  Client: globals.css:528 .auth-footer a{font-weight:700}, so JSON current A weight is 700 at both widths and the text is visibly bolder in both captures. AuthFrame.tsx:18 uses Icon size 18 at all widths  
  Fix: .auth-forgot .back-login{font-weight:500}. Use 14px icon on desktop
- **[LOW] 1440 style** — Desktop input background is white instead of surface-container-low, and icon/text inset differs  
  Stitch: desktop code.html:160-161: input bg-surface-container-low (#faf2ee, JSON bg rgb(250,242,238)), pl-10 (40px), py-3, icon 'left-3' (12px) text-outline. Focus is 'focus:ring-2 focus:ring-primary' (solid #630ed4 2px ring) + border-primary + transition-all  
  Client: globals.css:188-198 .input bg white (JSON rgb(255,255,255)). .input--with-left-icon padding-left 48px (:203) and .input-icon--left left 16px (:217), so the text starts at x≈590 vs 582. Focus (:199-202) uses a 0 0 0 2px #d2bbff ring with no transition  
  Fix: @media(min-width:1024px){.auth-forgot .input{background:var(--surface-container-low);padding-left:40px!important;transition:all .15s}.auth-forgot .input-icon--left{left:12px}.auth-forgot .input:focus{box-shadow:0 0 0 2px var(--primary)}}
- **[LOW] 1440 style** — Desktop logo tile colour, radius, fill and shadow differ  
  Stitch: desktop code.html:146-147: w-10 h-10 bg-primary-container (#7c3aed), rounded-lg (8px), text-on-primary-container (#ede0ff), play_circle with FILL 1 (solid disc), no shadow  
  Client: AuthFrame.tsx:12 renders the logo-desktop Icon without 'filled' (outlined circle). globals.css:1004-1010 .logo-desktop background var(--primary) #630ed4, color #fff, radius 12px. .auth-logo box-shadow 0 8px 16px #630ed433 (:463-474) is not reset for forgot (:3448-3453 resets only size/transform)  
  Fix: For forgot desktop: background var(--primary-container); color var(--on-primary-container); border-radius 8px; box-shadow none. Pass filled to the desktop Icon when mode=forgot
- **[LOW] 1440 style** — Backdrop overlay gradient direction and tint are reversed  
  Stitch: desktop code.html:123-125 .cinematic-overlay: linear-gradient(135deg, rgba(99,14,212,.15) 0%, rgba(30,27,25,.6) 100%). Light purple tint at top-left, 60% dark at bottom-right (see stitch screen.png)  
  Client: globals.css:1045 .auth-forgot .auth-backdrop: linear-gradient(135deg,#0006,transparent,#630ed433) over /stitch/studio.png. Dark 40% at top-left, purple at bottom-right, clear in the middle  
  Fix: linear-gradient(135deg,#630ed426,#1e1b1999),url('/stitch/studio.png') center/cover
- **[LOW] 1440 style** — Heading line-height, title-subtitle gap and subtitle wrap width differ slightly  
  Stitch: desktop code.html:151-152: h1 headline-md 24px/32px weight 600 (JSON h 32), mb-2 (8px) to the subtitle. Subtitle has px-4 inside a 360px content box (about 328px line width)  
  Client: Rendered as h2: globals.css:3402-3405 margin 0 0 12px and the h2 default line-height 28px (:84-88), so JSON H2 h=28. The subtitle is capped at max-width 280px (:623-626)  
  Fix: .auth-forgot .auth-heading h2{line-height:32px;margin-bottom:8px} and desktop p{max-width:none;padding:0 16px}
- **[LOW] both style** — Submit button height, weight and shadow differ  
  Stitch: desktop: py-3.5 + title-lg 28px line-height gives h 56 (JSON), shadow-md. mobile code.html:157: py-4, label-md 14px/500, so h 52 and weight 500 (JSON), shadow-lg (0 10px 15px -3px #0000001a)  
  Client: JSON current BUTTON is h 60 at 1440 (globals.css:1025-1028 .auth-submit height 60px) and h 56, weight 600 at 390 (:503-509). Shadow is 0 4px 6px #0002 at both widths  
  Fix: .auth-forgot .auth-submit{height:52px;font-weight:500;box-shadow:0 10px 15px -3px #0000001a,0 4px 6px -4px #0000001a} on mobile; height 56 on desktop
- **[LOW] 390 style** — Mobile 'Quên mật khẩu?' is weight 600 / 28px line-height instead of 700 / 32px  
  Stitch: mobile code.html:141: text-headline-lg-mobile (24px/32px, weight 700). JSON stitch H2 weight 700, h 32  
  Client: globals.css h2 default weight 600, line-height 28 (:84-88). .auth-forgot .auth-heading h2 (:619-622, :3402) sets only size and margin. JSON current H2 weight 600, h 28  
  Fix: .auth-forgot .auth-heading h2{font-weight:700;line-height:32px} under max-width 1023px
- **[LOW] 390 style** — Mobile field label is 12px with a 4px gap; input is 56px tall without shadow-sm  
  Stitch: mobile code.html:148-154: label text-label-md (14px/20px/500) ml-1, space-y-2 (8px) to the input. Input py-4 gives h 58 (JSON), rounded-xl, shadow-sm. Icon colour text-on-surface-variant (#4a4455), group-focus-within:text-primary  
  Client: globals.css:496-502 .auth-field>label 12px/16px; .auth-field gap 4px (:491-495); .input height 56 with no shadow (:188-198). Icon colour var(--outline) #7b7487 (:209-216). Focus-within to primary does exist (:230)  
  Fix: Under max-width 1023px: .auth-forgot .auth-field{gap:8px} .auth-forgot .auth-field>label{font-size:14px;line-height:20px} .auth-forgot .input{height:58px;box-shadow:0 1px 2px #0000000d} .auth-forgot .input-icon{color:var(--on-surface-variant)}
- **[LOW] 390 style** — Copyright footer colour and weight differ  
  Stitch: mobile code.html:171: text-label-sm (12px/16px, weight 500, letter-spacing .02em), text-outline (#7b7487), opacity-60  
  Client: globals.css:3418-3423 .auth-copyright: 12px, opacity .6, colour inherited from .auth-footer (var(--on-surface-variant) #4a4455), weight 400, no letter-spacing. It looks darker in the 390 capture  
  Fix: .auth-copyright{color:var(--outline);font-weight:500;letter-spacing:.02em;line-height:16px}
- **[LOW] 390 style** — Lock emblem lacks shadow-sm; brand title lacks tracking-tight  
  Stitch: mobile code.html:137: emblem 'shadow-sm'. code.html:131: VidsAI 'tracking-tight' (-0.025em), JSON H1 w 74  
  Client: globals.css:3389-3401 .reset-emblem has no box-shadow. .auth-forgot .auth-heading h1 (:3385) has no letter-spacing, so JSON H1 w 78  
  Fix: .reset-emblem{box-shadow:0 1px 2px #0000000d} .auth-forgot .auth-heading h1{letter-spacing:-.025em}
- **[INTENTIONAL] both extra-element** — Extra dev notice box between input and submit pushes the form down (deliberate)  
  Stitch: No element between the input and the submit button (desktop code.html:155-169, mobile :147-161). Desktop card height 505px (y 198-703)  
  Client: forgot-password/page.tsx:30 adds <p className="notice">Bản dev cung cấp mã khôi phục tại đây, không gửi email.</p> (about 64px plus a 24px gap). The desktop card grows to 595px (y 153-748), and the mobile button drops from y 482 to 549. This is documented policy (docs/T3.2_client_design_parity.md rows 6/10: no mail server, dev token copy)  
  Why intentional: page.tsx:30 adds the .notice 'Bản dev cung cấp mã khôi phục tại đây, không gửi email.' The button moves from y 482 to y 549 at 390 (JSON) and from y 525 to y 569 at 1440, and the card grows (PNG). This is justified by docs/T3.2_client_design_parity.md:11 ('Forgot/reset dùng API dev đã có; không dựng mail server') and row 6 (:43, 'forgot copy dev thay email theo yêu cầu đã có'). It follows the truthful-data policy.
- **[INTENTIONAL] both content** — Subtitle and mobile CTA copy differ from the design (documented dev-copy override)  
  Stitch: desktop code.html:152 'Nhập email của bạn để nhận hướng dẫn đặt lại mật khẩu'. mobile :143 'Chúng tôi sẽ gửi liên kết khôi phục mật khẩu qua email của bạn'. mobile CTA :158 'Gửi liên kết'. Loading text 'Đang xử lý...'  
  Client: AuthFrame.tsx:15 uses 'Đừng lo lắng, chúng tôi sẽ giúp bạn khôi phục tài khoản.' at both widths. page.tsx:30 CTA is 'Gửi yêu cầu' at both widths, and the loading text is 'Đang gửi…'. This is deliberate under T3.2 row 6 ('forgot copy dev thay email'), since no email is sent  
  Why intentional: AuthFrame.tsx:15 uses the subtitle 'Đừng lo lắng, chúng tôi sẽ giúp bạn khôi phục tài khoản.' and page.tsx:30 uses CTA 'Gửi yêu cầu' and loading text 'Đang gửi…'. The Stitch copy (desktop :152, mobile :143, :158) promises email delivery, which does not exist. T3.2 row 6 (docs/T3.2_client_design_parity.md:43) and :11 justify replacing it. The loading text 'Đang gửi…' vs 'Đang xử lý...' is not covered by any doc but is trivial.

## interest_onboarding

- **[MEDIUM] 390 layout** — Wide interest card: the white label panel doesn't fill the card's height, so coloured bands show above and below it  
  Stitch: interest_onboarding_mobile/code.html wide card (Thể thao / Phim ảnh): text panel `p-4 flex-1 flex justify-between items-center bg-white` is a stretched flex child, so white fills the full 128px height right of the 1/3 image  
  Client: globals.css:61-66 sets a global `button{display:inline-flex;align-items:center}`. `.interest-card` (globals.css:696) never resets align-items, so in `.interest-card.wide` (row direction, :710) the `.interest-label` (bg #fff from globals.css:3658) is only as tall as its content and is vertically centred. The capture shows a white strip in the middle with #ede0ff bands on the selected Thể thao card (y 389-517) and #fff8f5 bands on Phim ảnh  
  Fix: Add `align-items: stretch` to `.interest-card` (or `align-self: stretch` on `.interest-label`)
- **[MEDIUM] 1440 layout** — Desktop card label: category icon sits above the text centre, and the label row and card are taller  
  Stitch: desktop code.html:166-168 `flex items-center gap-3` wraps the 24px icon and the 20px/28 title, so icon and text are vertically centred with a 12px gap. Card height is 226px (y 260→486, row 2 at y 506)  
  Client: page.tsx:64 puts the icon inside the text span as `.desktop-only` with `display:inline-flex; margin-right:8px` (globals.css:1211-1215). It sits on the text baseline, so the icon appears about 6px above the text centre in the capture. The gap is 8px, not 12px. `min-height:232px` (globals.css:1182) makes cards 232px tall, so row 2 starts at y 512, not 506  
  Fix: Make the label's inner span `display:flex; align-items:center; gap:12px`; drop min-height (or set 226px)
- **[LOW] both effect** — Check badge appears instantly; no fade/scale-in animation  
  Stitch: desktop code.html:170 `.check-icon opacity-0 scale-50 transition-all duration-300` grows to scale(1) on select (:20-23). Mobile `<style>` `.interest-card .check-icon{opacity:0;transform:scale(.5);transition:all .2s ease}` animates to scale(1) on `.active`  
  Client: globals.css:741-751 only toggles `opacity` 0→1 on `.interest-label>.check`. There is no transform and no transition, so the badge pops in  
  Fix: `.interest-label>.check{transform:scale(.5);transition:opacity .3s,transform .3s}` and `.selected .check{transform:scale(1)}`
- **[LOW] 1440 effect** — Desktop cards don't shrink when pressed  
  Stitch: desktop code.html:348-357 sets `scale(0.97)` on mousedown and resets on mouseup/mouseleave for every `.interest-card`  
  Client: globals.css:755-759 limits `.interest-card:active{transform:scale(.95)}` to `max-width:1023px`, so desktop has no press feedback (hover translateY(-4px) only)  
  Fix: Add `.interest-card:active{transform:scale(.97)}` inside the ≥1024 media block
- **[LOW] 1440 effect** — Desktop hover hides the card border, including the purple border of selected cards  
  Stitch: desktop cards only add `hover:shadow-lg hover:-translate-y-1` (code.html:161). The border stays #ccc3d8, or #630ed4 when `.interest-card-checked`  
  Client: globals.css:3670 `.interest-card:hover{border-color:transparent}` comes after `.interest-card.selected` (:1190 / :745) with the same specificity, so hovering a selected card removes its primary border. Mobile also adds a primary hover border (:752) that Stitch mobile doesn't have  
  Fix: Remove the hover border-color overrides or scope them to `:not(.selected)`
- **[LOW] both effect** — No spinning icon while saving preferences  
  Stitch: desktop code.html:363 replaces the button content with `<span class="animate-spin material-symbols-outlined">progress_activity</span><span>Đang cá nhân hóa...</span>`. Mobile code.html replaces it with an `animate-spin` `sync` icon  
  Client: page.tsx:71 shows the text "Đang cá nhân hóa..." only. There is no spinner, and no spin keyframe exists for it in globals.css  
  Fix: Render a spinning progress icon next to the saving text
- **[LOW] 1440 effect** — Desktop "Hoàn tất và khám phá" button doesn't shrink when pressed  
  Stitch: desktop code.html:293 `active:scale-95 transition-all duration-300`  
  Client: `.btn-primary` / `.onboard-complete` (globals.css:134-148, 792-799, 1243, 3662-3667) have no `:active` transform and no transition  
  Fix: `.onboard-complete:active:not(:disabled){transform:scale(.95)}` with a transition
- **[LOW] both effect** — Desktop footer progress bar jumps instead of animating; top bar timing differs  
  Stitch: desktop code.html:288 `#progress-bar ... transition-all duration-500`. Mobile top bar `transition-all duration-500 ease-out`  
  Client: `.onboard-progress-bottom>div` (globals.css:1257) has no transition. `.onboard-progress>div` (:659-663) uses `transition: width .3s` (300ms, default easing)  
  Fix: Use `transition: width .5s cubic-bezier(0,0,.2,1)` on both bars
- **[LOW] 1440 missing-element** — Faint blurred background colour glows are missing on desktop  
  Stitch: desktop code.html:301-304 has a fixed `z-[-1] opacity-50` layer with two `w-[50%] h-[50%] rounded-full blur-[120px]` blobs (bg-primary top-right, bg-secondary bottom-left, opacity-5). They show as faint shading in the Stitch 1440 capture  
  Client: There is no equivalent element or CSS. A grep for blur(120px) / pseudo-elements on .onboarding-page finds nothing; the background is plain var(--background)  
  Fix: Add a `.onboarding-page::before` with two radial gradients, or blurred circles, at about 2.5% opacity
- **[LOW] 1440 style** — Desktop count turns brown/amber at 3/3; Stitch desktop keeps it primary  
  Stitch: desktop script updateUI (code.html:323-345) never changes the `#selected-count span` colour; it stays `text-primary font-bold`. Only the mobile script adds `text-secondary`  
  Client: globals.css:3661 `.onboard-count.done b{color:#855300}` applies at all widths. The 1440 capture shows "3" in brown  
  Fix: Reset to var(--primary) inside the ≥1024 block
- **[LOW] 1440 style** — Enabled desktop button uses the mobile purple shadow, not a neutral shadow-md  
  Stitch: desktop code.html:338 adds `shadow-md` (0 4px 6px -1px rgb(0 0 0/.1), 0 2px 4px -2px rgb(0 0 0/.1)) when enabled  
  Client: globals.css:3662 applies `box-shadow: 0 10px 15px -3px #630ed440, 0 4px 6px -4px #630ed440` (the mobile shadow-lg shadow-primary/25) at all widths. The JSON confirms the purple shadow at 1440  
  Fix: Override with a neutral shadow-md inside the ≥1024 block
- **[LOW] 1440 layout** — Desktop footer: button 48px tall vs 52px, and progress bar gap 24px vs 16px  
  Stitch: `#next-btn` is 255x52 at y 832 (py-3 + 28px-line arrow icon), so the footer is 84px with its top at y 815. Count and bar use `gap-4` (16px), so the bar starts at x 311. Count text is `font-label-md text-label-md` (14px, weight 500)  
  Client: globals.css:1244 sets `height:48px`, so the button is 255x48 at y 836 and the footer top is at y 819. `.onboard-count gap:24px` (:1234) puts the bar at x 318. Count weight is 400 (no font-weight set)  
  Fix: `height:auto` or 52px; `gap:16px` between count and bar; `font-weight:500` on the count
- **[LOW] 390 layout** — Mobile header is sticky at top:4px, so all header content sits 4px lower  
  Stitch: `glass-header sticky top-0` sits under the fixed 4px progress bar. Header at y 0, back arrow at y 24, H1 at y 64  
  Client: globals.css:670 `top:4px`. JSON shows the header at y 4, the back button at y 28 and the H1 at y 68, overlapping the grid's top 4px  
  Fix: Use `top:0` (the progress bar has a higher z-index anyway)
- **[LOW] 390 layout** — Spacer on the right of the step row is 40px vs 24px, so "BƯỚC 2/5" sits off-centre  
  Stitch: Step row: 24px arrow, label, `<div class="w-6">` spacer (24px) in `justify-between`, so the label is centred  
  Client: page.tsx:55 `<span style={{ width: 40 }}/>` next to a 24px back button (globals.css:3366-3369), so the label is pushed about 8px left  
  Fix: Use a 24px spacer
- **[LOW] 390 style** — "Bỏ qua" underline is too dark and the text weight is too light  
  Stitch: `text-label-sm font-label-sm text-on-surface-variant underline decoration-outline-variant`: 12px, weight 500, underline colour #ccc3d8 (barely visible in the capture)  
  Client: globals.css:787-791 uses `text-decoration: underline` in currentColor (#4a4455) with weight 400. JSON: weight 400 vs Stitch 500; the underline is clearly dark in the capture  
  Fix: `text-decoration-color: var(--outline-variant); font-weight:500`
- **[LOW] 390 style** — Wide-card label padding 12px vs 16px; check icon always 24px  
  Stitch: Wide card text panel uses `p-4` (16px), so "Thể thao" starts at x 152. Check icon is `text-[20px]` on normal cards and `text-[24px]` on wide cards  
  Client: `.interest-label padding:12px` (globals.css:724) is not overridden for `.wide`, so the text starts at x 148. page.tsx:64 renders `check_circle` with `size={24}` on all cards  
  Fix: `.interest-card.wide .interest-label{padding:16px}`; use size 20 on non-wide cards
- **[LOW] both content** — Different categories share the same thumbnail  
  Stitch: Each of the 8 desktop and 10 mobile cards has its own image  
  Client: page.tsx:16-20 categoryArt maps Giải trí, Ẩm thực and Du lịch all to desktop image 7, and Tin tức and Giáo dục both to desktop 4 and mobile 6. The 1440 capture shows the same bokeh image on Du lịch and Ẩm thực side by side. This comes from the hard-coded map, not the mock data  
  Fix: Add distinct art for the extra product categories (Ẩm thực, Du lịch, Giáo dục), or use a neutral placeholder

## short_video_feed

- **[MEDIUM] 1440 layout** — 'Sắp phát tiếp' panel is narrower, shifted left and lower than in Stitch, leaving an empty 215px strip on the right  
  Stitch: code.html:198 `grid grid-cols-12 gap-gutter px-container-margin-desktop`. The right panel (l.296 `col-span-4 flex flex-col gap-6`) sits at x=960, w=440 and runs to the 40px margin (x=1400). Its heading is at y=80, level with the top of main. There is a 24px gap between heading and list, and items are 16px apart (l.301 `gap-4`) with a 16px radius (`p-2 rounded-2xl`)  
  Client: globals.css:1799-1801 uses `grid-template-columns: 80px minmax(0,1fr) auto 32px minmax(300px,380px) minmax(0,1fr)`, so the frame and queue are centred as a pair. The SECTION sits at x=805, w=380 and ends at x=1185, which leaves 1185-1400 empty (visible in current/short_video_feed-1440.png). The heading is at y=92 because .feed-upnext matches the frame height (l.1855-1858). Heading-to-list gap is 16px (l.1859), row gap is 4px (globals.css:3789) and row radius is 12px (l.3790)  
  Fix: Use a 1/7/4 split like Stitch (rail | frame centred in a flexible column | 440px queue pinned to the right margin). Start the queue at the top of main, and use gap 24 (heading) / 16 (rows) with 16px row radius
- **[MEDIUM] 1440 effect** — Hovering the 'Xu hướng' tile turns it grey and the icon nearly disappears; Stitch scales it up instead  
  Stitch: code.html:202 `p-3 rounded-xl bg-primary-container text-on-primary-container group-hover:scale-105 transition-transform`: on hover the purple tile grows 5%  
  Client: feed/page.tsx:165 puts `.icon-button` on the tile. `.icon-button:hover:not(:disabled){background:var(--surface-variant)}` (globals.css:128, specificity 0,3,0) beats `.feed-trending-nav .icon-button{background:var(--primary-container)}` (l.1824, 0,2,0). On hover the tile becomes #e9e1dd with #ede0ff icon text, which is close to invisible. There is no scale transition  
  Fix: Add `.feed-trending-nav .icon-button:hover{background:var(--primary-container);transform:scale(1.05)}` plus `transition:transform .15s`
- **[MEDIUM] 1440 effect** — Heatmap seek bar is missing its hover reveal and bar-grow effects; the progress is a native range with a thumb instead of a 6px rounded bar  
  Stitch: code.html:224-240: heatmap is `h-12` (48px), `opacity-60 group-hover/seekbar:opacity-100 transition-opacity`, and bars grow on hover (`transition-all hover:h-[40%]`, script l.389-396 `scale-y-110`). Progress (l.238) is `h-1.5 bg-white/30 rounded-full` with a `bg-primary` fill and no thumb, inset px-4 pb-4  
  Client: globals.css:3558-3570 `.feed-heatmap{height:40px;opacity:.6}` has no :hover rule and no transition. Bars have no hover. Progress is `<input type=range>` (feed/page.tsx:113) at 4px with accent-color #7c3aed and a visible round thumb (screenshot), preceded by a 32px play button (INT-64, allowed)  
  Fix: `.feed-bottom:hover .feed-heatmap{opacity:1}` with `transition:opacity .15s`, a heatmap height of 48px, and a span:hover scaleY(1.1). Style the range track as 6px white/30 rounded with a primary fill and a small or hidden thumb
- **[MEDIUM] both style** — Side action buttons use a dark glass tint, outline icons on desktop, and no hover state  
  Stitch: Desktop code.html:263-281 uses `bg-white/10 backdrop-blur-md ... group-hover:bg-white/20 transition-all` with icons `FILL 1` (filled heart/comment/bookmark), labels `text-label-sm font-bold drop-shadow-md`, and `gap-6` at `bottom-28`. Mobile l.190-211 uses `bg-black/20 backdrop-blur-md` with 32px outline icons  
  Client: globals.css:1598-1607 sets `background:#0000004d` (black/30) with blur 12px at both widths, so desktop looks darker than Stitch's light glass (compare the PNGs). There is no :hover rule for .feed-action. Icons are outline unless pressed (feed/page.tsx:104-105 `filled={marks.liked}`). Labels are weight 600 with a text-shadow (globals.css:3805)  
  Fix: Desktop: `.feed-action>span:first-child{background:#ffffff1a}` and `:hover` → #ffffff33 with a transition. Mobile: #0003. Optionally render the icons filled on desktop
- **[MEDIUM] 1440 style** — Desktop video title is 20px instead of 24px headline  
  Stitch: code.html:254 `font-headline-md text-headline-md mb-2 leading-tight` → 24px/600, rendered H2 379x30 at y=724  
  Client: globals.css:1851-1853 `.feed-copy h1{font-size:20px;line-height:28px}` (json H1 20px, 307x28)  
  Fix: Desktop .feed-copy h1 → 24px, line-height 1.25
- **[MEDIUM] 390 style** — Mobile channel handle is 14px instead of the 24px headline; title is semibold instead of regular  
  Stitch: Mobile code.html:225 `@sportvibe_vn` uses `font-headline-md text-headline-md` (24px/600). l.228 title `font-body-md text-body-md` (16px/400) `line-clamp-2`  
  Client: globals.css:1634-1638 `.feed-copy strong{font-size:14px;font-weight:600}` for '@VidsAI'. l.1639-1645 `.feed-copy h1{font-size:16px;font-weight:600}` (json H1 16px/600). The handle text itself is a policy choice; only the size and weight differ  
  Fix: Mobile: strong → 24px/32px 600, h1 weight 400
- **[MEDIUM] 390 style** — Mobile seek bar is missing the purple→orange→red gradient heatmap progress  
  Stitch: Mobile code.html:128-137 `.ai-heatmap{height:4px;background:rgba(255,255,255,.2);border-radius:2px}` with `.ai-heatmap-progress{background:linear-gradient(90deg,#7c3aed 0%,#fea619 70%,#ba1a1a 100%)}`. There is no thumb, and progress animates via setInterval (l.296-300)  
  Client: feed/page.tsx:113 native `<input type=range>` (globals.css:1668-1673, accent-color primary-container). The fill is a solid colour with a round thumb (screenshot 390 at y≈740). The heatmap is desktop-only (`feed-heatmap desktop-only`, page.tsx:111)  
  Fix: Style the range track with a white/20 background and paint the filled part with the gradient (e.g. background-size via a CSS var for progress). Hide or shrink the thumb
- **[LOW] 1440 effect** — The center play icon is always visible when paused (56px dark disc) instead of an 80px filled play_circle that appears on hover  
  Stitch: code.html:220-222 `absolute inset-0 ... opacity-0 group-hover:opacity-100 transition-opacity` with `play_circle text-[80px] drop-shadow-lg FILL 1`: it shows only while hovering the frame and has no background disc  
  Client: feed/page.tsx:101 renders `.feed-player-button` whenever `!playing`. globals.css:1531-1542 gives it a 56x56 #0004 circle with a 36px play_arrow, and there is no hover/opacity transition (json BUTTON 526,408 56x56)  
  Fix: On desktop, set opacity:0, raise it to 1 on .feed-clip:hover with a transition, and use the 80px play_circle with a drop shadow. Keep the always-visible state for touch/mobile, where autoplay can be blocked
- **[LOW] both effect** — Missing press/tap micro-interactions: scale-on-active, like ping, click pop  
  Stitch: Mobile code.html:145 `.interaction-btn:active{transform:scale(0.9)}` with `transition: transform .15s` (l.139-144). The like toggle adds `animate-ping` for 400ms (l.288-291). Back button `active:scale-95` (l.165), FAB `active:scale-90` (l.265), nav items `active:bg-surface-variant transition-colors` (l.259/270/275). Desktop script l.383-384 adds `scale-125` for 150ms on any action click, and avatar `active:scale-95` (l.179)  
  Client: globals.css has no :active rules for .feed-action, .camera-nav, .bottom-nav>a or .feed-mobile-top links (grep ':active' only finds .interest-card:active l.756). Liking only changes the colour/fill (globals.css:3646), with no pop or ping  
  Fix: Add `.feed-action{transition:transform .15s}.feed-action:active{transform:scale(.9)}`, `.camera-nav:active{transform:scale(.9)}`, and a `.bottom-nav>a:active` bg, plus a short keyframe pop on aria-pressed=true. Respect prefers-reduced-motion
- **[LOW] 390 effect** — AI insights button does not pulse  
  Stitch: Mobile code.html:217 `w-10 h-10 rounded-full bg-primary/40 backdrop-blur-md animate-pulse` (opacity 1→.5 loop, 2s)  
  Client: globals.css:1611-1620 `.feed-insights` has a static #630ed466 background with blur and no animation (json A 'Phân tích AI' animation empty). An `@keyframes pulse` already exists at globals.css:278  
  Fix: `.feed-insights{animation:pulse 2s cubic-bezier(.4,0,.6,1) infinite}` inside `@media (prefers-reduced-motion:no-preference)`
- **[LOW] 1440 missing-element** — Desktop 'Gốc' thumbnail tile in the action column is replaced by the mobile insights circle  
  Stitch: code.html:286-291: a 48x48 `rounded-xl bg-primary border-2 border-white/50` tile with the source thumbnail and a 'Gốc' 10px uppercase caption, `group-hover:scale-110 transition-transform`, linking to the detail page. Desktop has no insights circle  
  Client: feed/page.tsx:108 shows the `.feed-insights` 40px purple circle (from the mobile design) at both widths. Links to the original video go through the 'Xem video gốc' text link (l.110). There is no thumbnail tile and no hover scale  
  Fix: On desktop, render a 48px rounded-xl tile with clip.thumbnail_url and a 'Gốc' label, using hover scale(1.1)
- **[LOW] 1440 effect** — Up-next rows: no thumbnail shadow or shadow-on-hover, no colour transitions, and the duration badge has no blur  
  Stitch: code.html:303-306: row `hover:bg-surface-container transition-colors`, thumb `shadow-sm group-hover:shadow-md transition-shadow`, title `group-hover:text-primary transition-colors`, badge `bottom-1 right-1 bg-black/60 backdrop-blur-sm text-[10px] px-1.5 py-0.5 font-bold`  
  Client: globals.css:3791/3799 have the hover bg and title colour but no `transition`. .media-frame in the row has no shadow. The badge (l.3796) is #0009, 11px, bottom/right 4px, with no backdrop-filter  
  Fix: Add `transition:background-color .15s,color .15s`, `box-shadow` sm→md on hover, and `backdrop-filter:blur(4px)` on the badge at 10px
- **[LOW] 1440 effect** — Top nav is missing link hover colour, the search focus ring, the camera icon hover scale and the avatar press scale  
  Stitch: code.html:157-158 `hover:text-primary transition-colors duration-200` on Khám phá/Thư viện. l.164 input `focus:ring-2 focus:ring-primary/20 transition-all`. l.166 add_a_photo `hover:scale-110 transition-transform`. l.179 avatar `active:scale-95 duration-150`. l.173 bell/history icons `text-on-surface-variant` (#4a4455)  
  Client: globals.css:849-857 `.nav-brand-group>nav a` has no :hover or transition. `.nav-search input` (l.874-885) has no focus style beyond the global `:focus-visible{outline:2px solid var(--primary);outline-offset:3px}` (l.109), which is a hard outline rather than a soft 20% ring. No hover rule for `.input-icon--right`. No :active rule for `.account-menu summary`. Bell/history icons inherit #1e1b19  
  Fix: Add `nav a:hover{color:var(--primary)}` with a .2s transition, `.nav-search input:focus{outline:none;box-shadow:0 0 0 2px #630ed433}`, `.input-icon--right:hover{transform:translateY(-50%) scale(1.1)}`, `summary:active{transform:scale(.95)}`, and color var(--on-surface-variant) on the nav icon buttons
- **[LOW] 1440 style** — Rail is 80px instead of 95px; 'Xu hướng' label is weight 400 instead of label-sm 500  
  Stitch: code.html:200 aside `col-span-1` renders 95px wide (x 40-135), so the item is centred at x≈87. l.205 `text-label-sm font-label-sm` → 12px/16px, 500, letter-spacing .02em  
  Client: globals.css:1801 has an 80px first column (ASIDE w=80, item centred at x≈80). l.1816 sets font-size 12px only, so weight is 400 (json ASIDE weight 400)  
  Fix: `.feed-trending-nav a{font-weight:500;letter-spacing:.02em}`. The width difference is minor
- **[INTENTIONAL] 1440 layout** — Up-next thumbnails are small 16:9 tiles instead of tall 9:16 portraits; the client also adds a 'Đang phát' current row and number column  
  Stitch: code.html:304/319/334 `relative w-32 aspect-[9/16] rounded-xl shadow-sm` gives 128x228 portrait thumbnails. The list shows only the next items, with no current row and no index column  
  Client: globals.css:3790 `grid-template-columns: 20px 120px 1fr`, l.3795 `.upnext-row .media-frame{width:120px;border-radius:8px}` with the default 16:9 aspect gives 120x68 (json IMG 845,150 120x68). feed/page.tsx:171-174 adds the current clip as row 0 with a play icon, the 'Đang phát' label (primary-fixed bg, globals.css:3792) and a 1/2/3 position column. This is a deliberate INT-64 change (user said the queue was 'hơi thô'), but it is still a visible difference from the design  
  Why intentional: Real. The IMG is 120x68 (.media-frame is 16:9 at globals.css:302, width 120 at 3795), while Stitch shows 128x228 portraits. feed/page.tsx:171-174 adds the 'Đang phát' row and the position column. This was deliberate: the INT-64 review (OPEN_TASKS.md:170, item 5) flagged Stitch's 'thumbnail dọc lớn và rời feed', and INT-64 evidence README:26 records the replacement as a 'compact "Sắp phát tiếp" queue that scrolls the feed', made after the user said the queue was 'hơi thô'.
- **[INTENTIONAL] 1440 content** — Desktop overlay uses the mobile caption card instead of Stitch's inline meta row  
  Stitch: code.html:255-258: under the title, a `flex gap-4 text-label-sm` row with music_note audio and `translate` 'Bản dịch AI: …' inline (12px, no box)  
  Client: feed/page.tsx:110 shows 'Xem video gốc' plus the `.feed-caption` card (blurred box, border, 'BẢN NHÁP PHỤ ĐỀ AI' label) at 1440 as well (screenshot y≈697-760). Audio attribution has no API, so leaving it out is fine. The difference is the card versus the inline row  
  Why intentional: Real: at 1440 the client shows the .feed-caption card (page.tsx:110), whereas Stitch has the inline music_note/translate row at code.html:255-258. This is justified. CẮT-list 04_client_ui_plan.md:574 removes 'Bản dịch AI'/translate. Audio attribution has no API (truthful-data policy). The subtitle card with 'Bản nháp phụ đề AI' is the HC-12/D23 disclosure the user approved (04_client_ui_plan.md:581-585; INT-06 README:15).
- **[INTENTIONAL] 1440 missing-element** — Up-next items have no 'AI Highlight' / 'Hot' tag line  
  Stitch: code.html:311-314 / 326-329: under the meta line, `bolt` + 'AI HIGHLIGHT' (primary, 10px bold uppercase tracking-wider) or `trending_up` + 'HOT' (secondary-container)  
  Client: feed/page.tsx:174 shows only the title and 'VidsAI · N lượt xem'. This only applies if the Clip API exposes a highlight or trending flag. Otherwise it is correctly omitted under the no-fake-data policy  
  Why intentional: The tag line is missing (page.tsx:174). The OpenAPI Clip schema (infra/openapi.yaml) has no highlight or trending flag: its fields are view_count, created_by_name, category_name, average_score, etc. Showing 'HOT' or 'AI HIGHLIGHT' selectively would therefore be fabricated, and the truthful-data policy (T3.2 line 58) correctly leaves it out.
- **[INTENTIONAL] 390 extra-element** — Extra 'Xem video gốc' link under the mobile title  
  Stitch: Mobile footer (code.html:223-235) has the handle, title and transcript box, with no link to the source video  
  Client: feed/page.tsx:110 `.feed-original` 'Xem video gốc' (json A 16,599 109x18) on mobile, which pushes the caption card down. Probably intentional for navigation, but it is not in the design  
  Why intentional: Present in the client at JSON A feed-original 16,599 109x18 and absent from Stitch mobile. The owner explicitly kept and approved it in INT-06 decision 3 (coordination/claude/evidence/INT-06_2026-11-02/README.md:41 and :54, '"Xem video gốc" link on feed clips — not in Stitch; links clip → source video').

## discovery

- **[HIGH] 1440 layout** — 'Xem nhanh' action row (speed/Thích/Xem sau/Danh sách/Chia sẻ) gets pulled to the page's top-right corner on desktop, partly hidden under the fixed header  
  Stitch: There is no quick player in Stitch (discovery_desktop/code.html:203-270 starts with 'Highlight mới'). If the user-requested INT-61 actions are kept, they belong in normal flow under the video frame.  
  Client: page.tsx:44 reuses class `detail-quick-actions` for the quick-player toolbar. In globals.css:2376-2383 (@media min-width:1024px, rule meant for video detail) that class gets `position:absolute; right:0; top:24px; max-width:25%`. The capture shows Thích at (1210,24) and Xem sau at (1323,24), both under the 64px fixed AppNav, so they can't be seen or clicked. Danh sách (1185,77) and Chia sẻ (1331,77, right edge 1440) float next to the category chips, outside the 960px quick-player section (40..1000). The speed <select> also sits under the header. The 1024-1199px override at globals.css:3326 resets it, so only ≥1200px is broken. Mobile is fine.  
  Fix: Drop `detail-quick-actions` from the quick-player div, or add `.quick-player-actions{position:static;max-width:none;justify-content:flex-start;margin-top:8px}` inside @media(min-width:1024px).
- **[MEDIUM] 1440 layout** — The added 'Xem nhanh' block (960px wide, 632px tall) pushes 'Highlight mới' below the fold and leaves a 400px empty column  
  Stitch: discovery_desktop/code.html:193-212: chips are at y=96 and the 'Highlight mới' heading at y=172. The 520px bento hero (8/4 columns, 1360px wide) is the first thing in view at 1440x900.  
  Client: page.tsx:82 renders QuickPlayer before .desktop-discovery. globals.css:3766 sets `.quick-player{max-width:960px}`, so the section spans x 40..1000 with 400px of empty space on the right (1000..1400) next to the video. 'Highlight mới' moves to y=845 and the hero to y=901-1421, below the 900px viewport. Chips-to-first-heading gap is 64px vs 40px, because `.desktop-discovery>.discovery-section:first-child{margin-top:16px}` (globals.css:3533) doesn't apply to the quick player.  
  Fix: This is a user-added region (INT-61), so it stays. To match the Stitch structure, place it after 'Highlight mới' or fit it into the 12-column grid (e.g. 8 columns for the player + 4 columns for an up-next/actions column). Give it the 16px first-section margin.
- **[MEDIUM] 1440 effect** — Highlight hero cards are missing all hover effects: image zoom, purple glow, lift and the blurred play button  
  Stitch: code.html:214 and 250/259 `.video-card-glow` + `transition-all`. CSS at :136-138 gives box-shadow 0 4px 20px -2px rgba(99,14,212,.15) on hover, and the JS at :538-545 adds translateY(-4px) on mouseenter. Images (:216, :251, :260) use `transition-transform duration-700/500 group-hover:scale-105`. The main card (:241-245) has a play overlay `opacity-0 group-hover:opacity-100 transition-opacity` with a 64px circle `bg-white/20 backdrop-blur-md border-white/30` and a FILL play_arrow icon at 40px.  
  Client: page.tsx:96-100 (.discovery-hero-main / .discovery-hero-side a) has no hover rule. globals.css has no :hover, transition or transform for .discovery-hero*, .media-frame or .thumbnail img (grep: none), and there's no play overlay element.  
  Fix: `.discovery-hero-main,.discovery-hero-side>a{transition:transform .2s,box-shadow .2s}` + `:hover{transform:translateY(-4px);box-shadow:0 4px 20px -2px #630ed426}`. Add `.thumbnail img{transition:transform .5s}` and `a:hover .thumbnail img{transform:scale(1.05)}`. Add a hidden play overlay span that shows on hover.
- **[MEDIUM] 1440 effect** — Trending and recommendation cards are missing the thumbnail zoom and title-turns-purple hover  
  Stitch: Trending cards (code.html:288,308,323,343) and grid cards (:391-498) use `group-hover:scale-105 transition-transform duration-500` on the img. Titles (:299, :380 etc.) use `group-hover:text-primary transition-colors`.  
  Client: VideoCard/ClipCard (page.tsx:18,23) use `.video-card`. globals.css:1451-1460 has no :hover and no transition. The only card hover in the app is `.result-card` (globals.css:3692-3693, search page).  
  Fix: `.video-card .thumbnail img{transition:transform .5s}` `.video-card:hover .thumbnail img{transform:scale(1.05)}` `.video-card h3{transition:color .15s}` `.video-card:hover h3{color:var(--primary)}`
- **[MEDIUM] 1440 style** — Desktop category chips have the wrong weight, colour and background: the intended override never matches  
  Stitch: code.html:195-201 inactive chip: `bg-surface-container` (#f4ece8), `text-on-surface-variant` (#4a4455), font-label-md 14px/500, height 36. JSON: bg rgb(244,236,232), color rgb(74,68,85), weight 500.  
  Client: globals.css:3679-3680 targets `.desktop-discovery .pill`, but the chips render in `section.category-chips` outside `.desktop-discovery` (page.tsx:79), so the rule never applies. Current JSON: weight 400 (active chip too), color rgb(30,27,25), bg rgb(238,231,227), height 37.  
  Fix: Change the selector to `.discovery-page .category-chips .pill` inside @media(min-width:1024px).
- **[MEDIUM] 1440 style** — Third-section (recommendation grid) card titles are 18px/600 instead of 14px/500  
  Stitch: code.html:380/401/414 grid card h3: `font-label-md text-label-md leading-tight` = 14px/500, h=18 for one line (JSON y=1455). Image-to-text gap is mb-3 (12px). Meta lines are 13px and 12px.  
  Client: globals.css:1774-1777 `.video-grid h3{font-size:18px;line-height:24px}` and weight 600 (JSON: 18px 600, h=24). Title sits 8px below the image (2108→2116) because of `.video-card h3{margin:8px 0 4px}` (globals.css:1454).  
  Fix: @media(min-width:1024px){.video-grid h3{font-size:14px;line-height:1.25;font-weight:500}.video-card h3{margin-top:12px}}
- **[MEDIUM] 390 missing-element** — 'Tiếp tục xem' cards are missing the watch-progress bar and thumbnail shadow  
  Stitch: discovery_mobile/code.html:168-172: thumbnail `shadow-md` with a 4px progress bar at the bottom (`h-1 bg-surface-variant` + `bg-primary` fill at width %). Title `line-clamp-1` (:175).  
  Client: page.tsx:85 continue-card renders only Thumbnail + time-badge, no progress bar and no shadow (globals.css:1337-1343). The real API provides `duration_watched` (infra/openapi.yaml:231), so progress = duration_watched / (end_time-start_time) can be real data, not fake. Title uses line-clamp-2.  
  Fix: Add <span className="continue-progress" style={{width:`${pct}%`}}/> inside the media-frame (absolute bottom, 4px, primary on a surface-variant track) when duration_watched is present. Add box-shadow 0 4px 6px -1px #0000001a and use line-clamp-1.
- **[LOW] both effect** — Category chips have no hover background and no press-scale  
  Stitch: Desktop code.html:194-201: `hover:bg-surface-variant active:scale-95 transition-transform` on every chip.  
  Client: globals.css:163-174 `.pill` / `.pill.active`: no :hover, :active or transition.  
  Fix: .category-chips .pill{transition:transform .15s,background .15s}.category-chips .pill:hover:not(.active){background:var(--surface-variant)}.category-chips .pill:active{transform:scale(.95)}
- **[LOW] 1440 style** — Hero heatmap bar is 4px with no playhead knob; Stitch has a 6px rounded bar with a white dot  
  Stitch: code.html:226-229: track `h-1.5 bg-white/20 rounded-full mb-4`, fill `.heatmap-bar` gradient #630ed4→#fea619→#ba1a1a and a 12px white `rounded-full shadow-lg` knob at the fill end. The badge row (:220-224) sits above it with mb-4.  
  Client: globals.css:1471-1482 `.mini-heatmap{height:4px;margin:12px 0}`. It shows per-score segments from real timeline_scores (page.tsx:98), which is fine as data, but the bar is thinner and has no knob or shadow.  
  Fix: height:6px; border-radius:9999px; margin:0 0 16px. Optionally add a decorative knob only if a real position exists, otherwise leave it out.
- **[LOW] 1440 style** — Main-hero 'AI Highlight' badge is smaller than in Stitch  
  Stitch: code.html:221 `bg-primary/90 px-3 py-1 rounded text-label-sm` = 12px/500, letter-spacing .02em, 14px icon.  
  Client: page.tsx:97 uses `.ai-badge` (globals.css:316-326): 10px/700, padding 2px 8px, solid primary, 12px icon.  
  Fix: .discovery-hero-main .ai-badge{font-size:12px;padding:4px 12px;font-weight:500;background:#630ed4e6}
- **[LOW] 1440 style** — Side highlight card titles are 18px and wrap to 2 lines instead of 20px on 1 line  
  Stitch: code.html:255/264 h4 `font-title-lg text-title-lg line-clamp-1` = 20px/28px/600. 'MỚI' badge text is on-secondary-container #684000 (:254).  
  Client: globals.css:1765-1769 `.discovery-hero-side h3{font-size:18px;line-height:26px}` + `line-clamp-2` (page.tsx:100). 'MỚI' badge text is white (ai-badge color #fff, only the background is overridden inline at page.tsx:100).  
  Fix: font-size:20px;line-height:28px;-webkit-line-clamp:1. Set the 'MỚI' badge color to #684000.
- **[LOW] both style** — Duration badge weight, offset and backdrop blur don't match  
  Stitch: Desktop code.html:289: `bottom-2 right-2 bg-black/70 text-[10px] font-bold px-1.5 py-0.5 rounded`. Mobile :173: `bg-black/60 backdrop-blur-sm`.  
  Client: globals.css:305-315 `.time-badge`: bottom/right 6px, #000b, weight 400, padding 1px 6px, no backdrop-filter.  
  Fix: bottom:8px;right:8px;font-weight:700;padding:2px 6px; on mobile add backdrop-filter:blur(4px).
- **[LOW] 1440 effect** — Top-nav micro-interactions are missing: link hover colour, icon-button press scale, search focus ring/scale, image-button hover scale  
  Stitch: code.html:150/152 nav links `hover:text-primary transition-colors duration-200`. :165/168 icon buttons `hover:bg-surface-container transition-colors active:scale-95` with text-on-surface-variant (#4a4455). :158 input `focus:ring-2 focus:ring-primary/20 transition-all`, and the JS at :548-556 adds `shadow-lg scale-[1.02]` to the form on focus. :159 image button `hover:scale-110 transition-transform`. :172 avatar `active:scale-95`.  
  Client: globals.css:849-857 nav links have no :hover. `.icon-button:hover` (128) uses surface-variant #e9e1dd with no transition or :active. Icons are rgb(30,27,25) instead of #4a4455 (JSON). `.nav-search input` (874-885) has no :focus rule (only the global :focus-visible outline), no scale and no shadow. The image link (`.input-icon--right`) has no hover.  
  Fix: Add `.nav-brand-group>nav a:hover{color:var(--primary)}` with a transition. Add `.nav-actions .icon-button{color:var(--on-surface-variant)}` and `:active{transform:scale(.95)}`. Add `.nav-search:focus-within{transform:scale(1.02);box-shadow:0 10px 15px -3px #0000001a}` and `.nav-search input:focus{outline:none;box-shadow:0 0 0 2px #630ed433}`.
- **[LOW] 1440 effect** — Trending chevron buttons: wrong hover colour and no press scale  
  Stitch: code.html:276/279 `hover:bg-surface-container transition-colors active:scale-90`.  
  Client: Border matches (globals.css:3599). Hover uses `.icon-button:hover` = surface-variant #e9e1dd, with no transition and no :active scale.  
  Fix: .desktop-discovery .section-heading .icon-button:hover{background:#f4ece8}:active{transform:scale(.9)}
- **[LOW] 390 style** — Small bento card icon badge is purple at top-left; Stitch has a translucent black blurred chip at top-right  
  Stitch: code.html:218/228: `absolute top-2 right-2 bg-black/50 backdrop-blur-sm p-1 rounded-lg`, white 18px icon. Tiles are `rounded-2xl` (16px) with `shadow-sm border border-outline-variant/10`. Large tile (:198) is `rounded-2xl shadow-lg border-outline-variant/20`.  
  Client: page.tsx:88 `card-badge ai-badge` → top:8px left:8px (globals.css:1461-1465) with purple primary background. `.bento-card .media-frame` radius is 20px (globals.css:1358), with no shadow and no border.  
  Fix: .bento-card .card-badge{left:auto;right:8px;background:#00000080;backdrop-filter:blur(4px);border-radius:8px;padding:4px} .bento-card .media-frame{border-radius:16px;box-shadow:0 1px 2px #0000000d;border:1px solid #ccc3d81a} and use shadow-lg on the first card.
- **[LOW] 390 style** — 'NỔI BẬT' badge is square-cornered and not letter-spaced  
  Stitch: code.html:202: `rounded-full uppercase tracking-wider px-2 py-0.5 text-[10px] font-bold`.  
  Client: page.tsx:88 `.ai-badge` uses radius 4px with no letter-spacing (globals.css:316-326).  
  Fix: .bento-overlay .ai-badge{border-radius:9999px;letter-spacing:.05em}
- **[LOW] 390 layout** — 'MỚI NHẤT' callout: image stretches to 100x152 and padding/spacing differ  
  Stitch: code.html:235-250: card in the bento grid with `mt-4`, `rounded-3xl p-5 items-center`. Image `w-24 h-32` (96x128, JSON 96x128) `rounded-xl` with a `bg-primary/10` tint overlay.  
  Client: globals.css:1386-1398 `.newest-callout` has padding 24px, margin-top 32px and no align-items, so the image stretches to 100x152 (JSON) despite aspect-ratio 3/4. There's no primary tint.  
  Fix: padding:20px; margin-top:16px; align-items:center; set .newest-callout>.media-frame width:96px;height:128px; add an ::after tint #630ed41a.
- **[LOW] 390 style** — Trending thumbnails are 128x72 with 12px radius instead of 128x80 with 8px radius and shadow; row gap is 20px instead of 24px; header icon isn't amber/filled  
  Stitch: code.html:263: `w-32 h-20 rounded-lg shadow-sm` (JSON 128x80). :260 `space-y-6` (24px). :257 trending_up icon `text-secondary` (#855300) with FILL 1.  
  Client: globals.css:1428-1432 `.trending-card>.media-frame{width:128px;aspect-ratio:16/9}` gives 128x72 with radius 12 (from .media-frame). `.trending-row{gap:20px}` (1424). The h2 icon (page.tsx:91) inherits on-surface colour.  
  Fix: .trending-card>.media-frame{height:80px;aspect-ratio:auto;border-radius:8px;box-shadow:0 1px 2px #0000000d} .trending-row{gap:24px} .mobile-discovery .section-heading h2 svg{color:var(--secondary)}
- **[LOW] 390 layout** — Mobile section spacing is 32px instead of 40px between Continue / Recommended / Trending  
  Stitch: code.html:193/255: `mt-10` (40px). JSON: Continue ends 447 → 'Gợi ý' at 487; recommendation ends 1154 → Trending at 1194.  
  Client: globals.css:1326-1328 `.discovery-section{margin-top:32px}`. JSON: 877→909 and 1630→1662 (32px).  
  Fix: .mobile-discovery .discovery-section+.discovery-section{margin-top:40px}
- **[LOW] 390 style** — Mobile chips are 14px text, 37px tall; Stitch renders 16px, 40px tall  
  Stitch: code.html:151-156: `px-4 py-2 rounded-full font-label-md`. The class sets only the font family, so the capture renders 16px/24px, height 40 (JSON).  
  Client: `.pill` 14px, height 37 (JSON). The 14px is the DESIGN.md label-md token, so this is a judgment call between token and rendered output.  
  Fix: Keep 14px if following DESIGN.md tokens. Otherwise use .category-chips .pill{font-size:16px;line-height:24px} at <1024px.
- **[LOW] 390 effect** — Missing mobile touch press-scale and image fade-in on scroll  
  Stitch: code.html:169/181 continue thumbnails `group-active:scale-95 transition-transform duration-200`. Bottom-nav items :295/305/310 `active:scale-95 duration-200`, plus touchstart/touchend scale script :317-320. IntersectionObserver fade-in for every img (`transition-opacity duration-700 opacity-0→100`, :323-340).  
  Client: globals.css has no :active rules for the bottom nav or cards (grep `:active` finds only .interest-card:active at 756). `.bottom-nav > a` has a transform transition (3639) but nothing triggers it except .active. `.thumbnail img` has no fade-in (globals.css:293-297).  
  Fix: .bottom-nav>a:active,.continue-card:active .thumbnail img{transform:scale(.95)}. For fade-in, use `@keyframes fade{from{opacity:0}}` with `.thumbnail img{animation:fade .7s}` (CSS only, no observer needed).

## multimodal_search

- **[MEDIUM] 1440 effect** — Result card hover lift + shadow-lg not applied (CSS targets an unused class)  
  Stitch: desktop code.html:303/329/355 card `group ... transition-all duration-300 hover:-translate-y-2 hover:shadow-lg cursor-pointer`  
  Client: page.tsx:101 renders `<article className="search-result">`; the lift lives in globals.css:3692-3693 under `.result-card` / `.result-card:hover`, and no TSX file uses `result-card` (grep finds none). `.search-result` (globals.css:2663, 3077) has no :hover or transition, so cards stay still on hover.  
  Fix: Rename `.result-card` to `.search-result` in globals.css:3692-3693 (inside the min-width:1024px block).
- **[MEDIUM] 1440 missing-element** — Missing hover overlay with a 'Phát từ đoạn này' pill on the thumbnail  
  Stitch: desktop code.html:306-311 `absolute inset-0 bg-black/20 opacity-0 group-hover:opacity-100 transition-opacity` holding a button `bg-white/90 text-primary px-4 py-2 rounded-full backdrop-blur active:scale-95` with a filled play_arrow icon and the label 'Phát từ đoạn này' (metrics: 192x40, blur(8px))  
  Client: page.tsx:102 the media-frame Link contains only Thumbnail + time-badge. There is no overlay or play pill. `.result-play` is hidden on desktop (globals.css:3130).  
  Fix: Add a span inside the media-frame Link (the link already jumps to ?t=), hidden by default and fading in on `.search-result:hover`.
- **[MEDIUM] 1440 style** — Result count '(N kết quả)' is 16px outline instead of 24px semibold on-surface-variant  
  Stitch: desktop code.html:294 `<span class="text-on-surface-variant font-body-md ml-2">`. `font-body-md` sets only the font family, so the count inherits the h2's 24px/600 in #4a4455 (metrics: H2 358px wide with the count at full heading size)  
  Client: globals.css:3151-3152 `.result-count{font-size:16px}` plus 2655-2657 `color: var(--outline)` (#7b7487). The count renders small and light next to the title (H2 is 283px wide).  
  Fix: Desktop `.result-count{font-size:inherit;color:var(--on-surface-variant);margin-left:8px}`
- **[MEDIUM] 390 layout** — Mobile results header: count is inline in parentheses instead of right-aligned '128 kết quả'  
  Stitch: mobile code.html:188-190 `flex items-center justify-between mb-4`: h2 title-lg 20px/600 on the left, and a separate span `text-label-sm text-outline` '128 kết quả' (no parentheses) on the right  
  Client: page.tsx:100 puts the count inside the h2 as `(N kết quả)`. globals.css:2651-2653 sets the h2 to 20px/700 (metrics: weight 700 vs 600). The count sits next to the title rather than at the right edge, and the view controls are hidden on mobile.  
  Fix: On mobile, render the count outside the h2 (or use `.section-heading{justify-content:space-between}` with the count as a sibling), drop the parentheses below 1024px, and set h2 weight 600.
- **[MEDIUM] both style** — Duration badge is smaller, sits closer to the corner and has no backdrop blur  
  Stitch: desktop code.html:313 `absolute bottom-3 right-3 bg-black/60 text-white px-2 py-1 rounded text-label-sm backdrop-blur` (12px/500, 12px inset, 4/8 padding, blur 8px). Mobile code.html:199 `bottom-1 right-1 text-[10px] px-1.5 py-0.5 backdrop-blur-sm`.  
  Client: globals.css:305-315 `.time-badge` uses 10px, padding 1px 6px, 6px inset, #000b, no backdrop-filter, at both widths. It is visibly much smaller on the 1440 cards ('02:00' vs '08:45').  
  Fix: Desktop `.search-result .time-badge{bottom:12px;right:12px;padding:4px 8px;font-size:12px;font-weight:500;background:#0009;backdrop-filter:blur(8px)}`; mobile 4px inset + blur(4px).
- **[LOW] 1440 effect** — Thumbnail does not zoom on card hover  
  Stitch: desktop code.html:305 img `transition-transform duration-500 group-hover:scale-110` (metrics: IMG transition `transform 0.5s`)  
  Client: page.tsx:102 Thumbnail inside `.media-frame`. globals.css:293 `.thumbnail img` has no transition and there is no `.search-result:hover img` rule. Metrics show no transition on the client IMG.  
  Fix: `.search-result .thumbnail img{transition:transform .5s}` `.search-result:hover .thumbnail img{transform:scale(1.1)}` (desktop only)
- **[LOW] 390 layout** — Mobile result title wraps to 2 lines at weight 600; Stitch is a single line at weight 500  
  Stitch: mobile code.html:203 h3 `font-label-md text-label-md line-clamp-1` (14px/500, h=20). All cards have the same height (img 80 + padding 24).  
  Client: page.tsx:103 h3 `line-clamp-2`; globals.css:2685-2689 sets 14px/600. Metrics: first card h3 is 48px tall, so the cards are 125px vs 106px tall and uneven.  
  Fix: Mobile `.result-body h3` → weight 500 with a single-line clamp (the desktop rule already does nowrap/ellipsis).
- **[LOW] 1440 style** — Filter labels, duration buttons, recent chips and 'Chi tiết' are 14px; Stitch renders them at 16px  
  Stitch: Stitch classes give only the font family (`font-label-md`/`font-label-sm` with no text-* size): labels code.html:254/262/279, duration buttons :264-274, recent chips :218-220, 'Chi tiết' :324. Metrics: duration buttons 16px, chips 16px (h=32), Chi tiết 16px (w=53). The filter card is 428px tall.  
  Client: globals.css:3009-3010 labels 14px; 3549-3551 duration buttons 14px; 2989-2991 chips 14px (h=29); 3143-3145 'Chi tiết' 14px (w=47). The filter card is 415px tall. The active duration colour is var(--primary) #630ed4 vs Stitch on-primary-fixed-variant #5a00c6.  
  Fix: Set these desktop rules to 16px/24px (chips/labels/duration/footer link).
- **[LOW] 1440 effect** — No scroll-in reveal animation on result cards  
  Stitch: desktop code.html:436-453 IntersectionObserver adds `transition-all duration-700 opacity-0 translate-y-10` to every `.group` card, then switches them to opacity-100/translate-y-0 as they enter the viewport  
  Client: No reveal: globals.css has no keyframes or IntersectionObserver for `.search-result`, and page.tsx has none.  
  Fix: CSS-only option: `@keyframes` fade-up on `.search-result` with animation-timeline:view(), or a plain on-mount fade; respect prefers-reduced-motion.
- **[LOW] both effect** — Search tabs have no hover colour or transition; desktop inactive tab is darker  
  Stitch: desktop code.html:207-208 tabs `transition-all hover:text-primary`, inactive `text-on-surface-variant` (#4a4455). Mobile :142-145 `.tab-transition{transition:all .3s cubic-bezier(.4,0,.2,1)}` (line 117) for the pill swap.  
  Client: globals.css:2513-2526 / 2965-2977 have no transition or :hover. The desktop inactive tab uses var(--on-surface) (#1e1b19; metrics rgb(30,27,25) vs Stitch rgb(74,68,85)).  
  Fix: `.search-tabs>button{transition:all .3s cubic-bezier(.4,0,.2,1)}`, desktop `:hover{color:var(--primary)}`, and inactive colour on-surface-variant.
- **[LOW] 1440 effect** — Recent-search chips and duration buttons have no hover state  
  Stitch: code.html:218-220 chips `hover:bg-primary-fixed transition-colors`; :264-273 duration buttons `hover:border-primary transition-colors`  
  Client: globals.css:2538 `.search-tags button` and 2633 `.duration-buttons button` have no :hover and no transition.  
  Fix: Add `:hover{background:var(--primary-fixed)}` and `:hover{border-color:var(--primary)}` with `transition:.15s`.
- **[LOW] 1440 effect** — 'Chi tiết' link does not underline on hover  
  Stitch: code.html:324 `text-primary hover:underline`  
  Client: globals.css:3143 `.result-footer a{font-size:14px;color:var(--primary)}` has no :hover rule.  
  Fix: `.result-footer a:hover{text-decoration:underline}`
- **[LOW] 1440 style** — 'Tải thêm kết quả' button is a small generic pill with no hover  
  Stitch: code.html:383-384 `mt-12` wrapper, button `px-8 py-3 bg-surface-container-high rounded-full hover:bg-primary-fixed hover:text-on-primary-fixed-variant transition-all` (metrics 222x48)  
  Client: page.tsx:105 uses `.pill` (globals.css:163: padding 8px 16px, 14px, no :hover). `.load-more` (1466) uses padding 32px 0 vs Stitch mt-48. It is only rendered when there are more than 12 results, which is correct real-pagination behaviour.  
  Fix: `.load-more{padding:48px 0 0}` `.load-more .pill{padding:12px 32px;display:flex;gap:8px}` plus a hover rule.
- **[LOW] 390 effect** — Mobile result card has no hover shadow and the play button has no scale feedback  
  Stitch: mobile code.html:195 card `hover:shadow-md transition-shadow`; :211 play button `hover:scale-105 active:scale-95 transition-transform` (metrics: transition transform 0.15s)  
  Client: globals.css:2663 `.search-result` and 2725 `.result-play` have no :hover/:active and no transition.  
  Fix: `.result-play{transition:transform .15s}` `.result-play:hover{transform:scale(1.05)}` `:active{transform:scale(.95)}`
- **[LOW] 1440 effect** — Top-nav links and icon buttons are missing Stitch hover/press feedback  
  Stitch: code.html:166-168 links `hover:text-primary transition-colors duration-200`; :172-175 icon buttons `hover:bg-surface-container transition-all duration-150 active:scale-95`; avatar `active:scale-95`  
  Client: globals.css:875-878 `.nav-brand-group>nav a` has no :hover or transition. `.icon-button:hover` (128) uses surface-variant #e9e1dd vs #f4ece8 and has no active scale or transition.  
  Fix: Add hover colour + transition to the nav links; `.desktop-nav .icon-button:hover{background:var(--surface-container)}` `:active{transform:scale(.95)}`.
- **[LOW] 1440 style** — Desktop nav highlights 'Khám phá' on the search page; Stitch has no active link  
  Stitch: code.html:166-168 all three links are on-surface-variant 500 with no active indicator  
  Client: AppNav active="search" (page.tsx:88) makes 'Khám phá' bold primary with a 2px underline (globals.css:880-884; metrics weight 700, color rgb(99,14,212)).  
  Fix: Keep it if the active state is intentional for navigation clarity; otherwise don't mark any link active for `search`.
- **[LOW] 1440 layout** — Input/filter column split is 891/445 instead of 898/437  
  Stitch: code.html:203-205/246 `grid grid-cols-12 gap-6`, `lg:col-span-8` / `lg:col-span-4` → input panel 40→938, filter card 963→1399  
  Client: globals.css:2942-2947 `grid-template-columns:2fr 1fr` → panel 40→931 (w=891), aside 955→1400 (w=445)  
  Fix: `grid-template-columns:repeat(12,1fr)` with spans 8/4, or `minmax(0,8fr) minmax(0,4fr)` plus a matching gap calculation.
- **[LOW] 1440 style** — 'Tìm kiếm gần đây:' label is dark and too close to the first chip  
  Stitch: code.html:217 `text-on-surface-variant font-label-sm mr-2 py-1` → #4a4455, 16px, 16px total gap to the first chip (label end 211 → chip 227)  
  Client: page.tsx:92 desktop-only span has no class styling, so it inherits on-surface #1e1b19 with an 8px gap (chip x=219).  
  Fix: `.search-tags>span{color:var(--on-surface-variant);margin-right:8px}`
- **[LOW] 1440 effect** — Desktop search input focus shows a lavender ring instead of a primary border  
  Stitch: code.html:214 `border-transparent focus:border-primary focus:ring-0` → 1px primary border on focus, no ring  
  Client: globals.css:2978-2984 sets `border:0`, so `.input:focus` (198-201) shows only `box-shadow:0 0 0 2px #d2bbff` with no border. The icon focus colour does match (globals.css:230).  
  Fix: Desktop: `border:1px solid transparent` and `:focus{border-color:var(--primary);box-shadow:none}`.
- **[LOW] 1440 content** — Desktop placeholder text differs  
  Stitch: desktop code.html:214 placeholder 'Nhập từ khóa hoặc mô tả cảnh quay...'  
  Client: page.tsx:91 uses the mobile text 'Nhập mô tả video hoặc khoảnh khắc...' at every width.  
  Fix: Switch the placeholder by viewport (matchMedia) or accept the difference.
- **[LOW] 1440 style** — Sort select shows the native OS chevron  
  Stitch: code.html:280 select with the Tailwind forms plugin: custom grey chevron background-image, padding-right 40px, 16px body-md, h≈42, focus ring primary  
  Client: globals.css:3015-3021 `.filter-sort select` has no appearance reset, so it renders a native black chevron, about 40px tall (visible in current/multimodal_search-1440.png).  
  Fix: `appearance:none` plus an SVG chevron background, padding-right 40px, and `:focus{border-color:var(--primary)}`.
- **[LOW] both style** — Result description weight and line-height differ; mobile snippet lacks quotes and is 12px  
  Stitch: desktop code.html:321 `text-label-md` 14px/20px weight 500. Mobile :210 `text-[11px] italic line-clamp-1` wrapped in quotes "...".  
  Client: globals.css:3119-3128 desktop 14px/22px weight 400 (min-height 44). Mobile globals.css:2704-2711 is 12px italic and page.tsx:103 has no quotes.  
  Fix: Desktop line-height 20px, weight 500; mobile 11px, and wrap matched_text in quotes on text results.
- **[LOW] both layout** — Spacing from the results heading to the first card is off by 4px  
  Stitch: desktop code.html:293 `mb-6` (24px: buttons bottom 686 → cards 711). Mobile :188 `mb-4` (16px).  
  Client: globals.css:2648-2650 `.section-heading{margin-bottom:20px}` at both widths (desktop 671→691; mobile h2 bottom 317 → card 337).  
  Fix: Mobile 16px, desktop 24px.
- **[LOW] 390 layout** — Mobile header is 56px with a bottom border; Stitch is 72px with no border  
  Stitch: mobile code.html:126 `fixed top-0 bg-background/80 backdrop-blur-md px-4 py-4` (metrics h=72) with no border  
  Client: globals.css:339-351 `.mobile-header` height 56 with `border-bottom:1px solid #ccc3d84d` (visible line under the header). Content still starts at y=80 because of main padding-top 24.  
  Fix: Low priority shared component: drop the border on this page or accept it.
- **[LOW] both effect** — Image dropzone background, hover and 'Chọn ảnh' button differ from Stitch  
  Stitch: desktop code.html:226-232 dropzone `bg-surface-container-low hover:bg-surface-container transition-colors`, icon circle `group-hover:scale-110 transition-transform`, button `rounded-full px-6 py-2 hover:bg-opacity-90`. Mobile :168-169 `hover:border-primary hover:bg-primary-fixed/10` + icon `group-hover:scale-110`.  
  Client: globals.css:2551-2567 `.image-uploader` is white (#fff) at both widths, :hover changes only border-color, the icon circle (2568) has no transition or scale, and 'Chọn ảnh' uses `.btn-primary` (radius 12px, 12/20 padding, bold) instead of a full pill. Source review only: the capture shows the text tab.  
  Fix: Desktop bg surface-container-low + hover surface-container; `.image-uploader:hover>span:first-child{transform:scale(1.1)}`; `.image-uploader .btn-primary{border-radius:9999px;padding:8px 24px;font-weight:500}`.
- **[LOW] 390 style** — Mobile hashtag chips are weight 400 instead of 500 with letter-spacing  
  Stitch: mobile code.html:159-162 `text-label-sm font-label-sm` → 12px/16px weight 500, letter-spacing .02em  
  Client: globals.css:2538-2545 `.search-tags button` 12px, no weight or letter-spacing (metrics weight 400)  
  Fix: `font-weight:500;letter-spacing:.02em;line-height:16px`
- **[LOW] 390 effect** — Bottom nav: active item is permanently scaled 0.95 instead of scaling only on press; labels are 11px vs 10px  
  Stitch: mobile code.html:271-285 items `active:scale-95 duration-200` (press feedback only), label `text-[10px]`  
  Client: globals.css:3639-3640: the `.bottom-nav > a.active` item always has `transform: scale(.95)`, there is no `:active` press scale on the other items, and labels are 11px (metrics 11px). This is a shared component.  
  Fix: Replace with `.bottom-nav>a:active{transform:scale(.95)}`; labels 10px if strict parity is wanted.
- **[INTENTIONAL] 390 extra-element** — Mobile card shows a 'Xuất hiện tại mm:ss' row where Stitch shows the similarity badge + views  
  Stitch: mobile code.html:204-207 second row: `% TƯƠNG ĐỒNG` badge + '• 12k lượt xem'. There is no timestamp row on mobile.  
  Client: page.tsx:103 `.jump-scene` (clock icon + 'Xuất hiện tại 00:24', secondary colour) is always shown on mobile. The match badge appears only for visual results, because the TextSearchResult schema (infra/openapi.yaml:1687-1693) has no score. View counts are omitted under the no-fake-data policy.  
  Why intentional: Real difference (page.tsx:103 always renders .jump-scene). It is justified: TextSearchResult (infra/openapi.yaml:1687-1692) has no score, so the % badge only shows for visual results; view counts are omitted by the no-fake-data policy; and the timestamp is real data documented in T3.2_client_design_parity.md:15 ('timestamp Jump to Scene'), matching the Stitch desktop 'Xuất hiện tại' row.

## personal_library

- **[MEDIUM] 1440 effect** — Library card has no hover lift or hover title color  
  Stitch: personal_library_desktop/code.html:249 thumbnail `transition-transform duration-300 group-hover:-translate-y-1`; :261 h3 `group-hover:text-primary transition-colors`; :248 whole card is `cursor-pointer` with an onclick  
  Client: globals.css has no `.library-card:hover`, `.library-card .media-frame` transition or h3 hover color rules (grep finds only `.library-sidebar > button:hover` at 3687). Only the thumbnail and title links are clickable (page.tsx:135-136)  
  Fix: `.library-card>.media-frame{transition:transform .3s}` `.library-card:hover>.media-frame{transform:translateY(-4px)}` `.library-card h3{transition:color .15s}` `.library-card:hover h3{color:var(--primary)}` inside the desktop media block
- **[MEDIUM] 1440 style** — AI heatmap bar has no visible track and different styling  
  Stitch: code.html:273-278 shows a full-width 4px track `bg-surface-variant` (#e9e1dd) `rounded-full`. Inside it are segmented bars: primary at opacity .2/.4, plus a taller `h-[150%] bg-tertiary-container` red or `bg-secondary-container` amber peak. The label is 'Khoảnh khắc nổi bật AI' in `text-[10px] text-outline` (#7b7487)  
  Client: globals.css:1471-1482 `.mini-heatmap{background:#fff4}`, a translucent white track that is invisible on the #fff8f5 page. The fill is a single purple→amber→red gradient whose width is the score % (page.tsx:138), so the bar looks shorter than the card (it ends at about x=556 of 577 in the screenshot). The label is styled on-surface-variant, not outline  
  Fix: In .library-card scope: `.library-card .mini-heatmap{background:var(--surface-variant)}`. Set the label color to var(--outline)
- **[MEDIUM] 390 layout** — Mobile library tabs are not sticky  
  Stitch: personal_library_mobile/code.html:51 `<nav class="sticky top-14 bg-background z-40 border-b">` keeps the tab strip pinned under the 56px header  
  Client: globals.css:2744-2750 / 3734 `.library-tabs` has no position, top, background or z-index, so the tabs scroll away with the list (page.tsx:119)  
  Fix: `.library-tabs{position:sticky;top:56px;z-index:39;background:var(--background)}` (mobile only)
- **[MEDIUM] 390 style** — Mobile tab labels are 16px/400 instead of label-md 14px/500  
  Stitch: code.html:53-55 `text-label-md font-label-md` with inactive `font-medium` and active `font-bold`. label-md = 14px/20px/500 (desktop config :120). The mobile file has no tailwind config, so its render falls back to 16px; docs/T3.2_client_design_parity.md:39 says to use the desktop tokens  
  Client: globals.css:2751-2759 `.library-tabs>button{font-size:16px}` and inactive weight 400 (390 json: Xem sau 16px/400). Tabs also have no `transition-all duration-200` (:53), so the color and weight switch instantly  
  Fix: `font-size:14px;line-height:20px;font-weight:500;transition:color .2s,border-color .2s`
- **[MEDIUM] 390 style** — Mobile section title and count use the wrong type scale  
  Stitch: code.html:63-64: h2 `font-title-lg text-title-lg` (20px/28px/600) and the count `text-label-sm text-on-surface-variant` (12px/500, #4a4455)  
  Client: globals.css:2771-2775 `.library-title h1{font-size:16px;font-weight:500}`. The mobile count `<span class="mobile-only">` (page.tsx:125) has no rule, so it renders at 16px in on-surface. This copies the token-less Stitch render instead of the declared tokens  
  Fix: Mobile: h1 20px/28px/600. `.library-title>span{font-size:12px;color:var(--on-surface-variant)}`
- **[MEDIUM] 390 extra-element** — The desktop-only 'Khoảnh khắc nổi bật AI · NN/100' label shows on mobile cards  
  Stitch: Mobile cards (code.html:67-85) have only the title, meta and a 'Đã thích …' status row, with no heatmap or label  
  Client: page.tsx:138 renders `<small className="desktop-only">`, but `.library-card small{display:block}` (globals.css:2809, specificity 0,1,1) overrides `.desktop-only{display:none}` (:113, 0,1,0). The 390 screenshot shows the label under each card. The mini-heatmap itself is correctly hidden (:2821)  
  Fix: `.library-card small.desktop-only{display:none}` on mobile, or render a span
- **[MEDIUM] 390 missing-element** — The illustrated empty state with its CTA is missing  
  Stitch: code.html:128-140 'Saved' empty state: a 120px filled `bookmark` in primary/20 over a `bg-primary/5 rounded-full blur-3xl` glow, the 24px bold heading 'Bạn chưa lưu video nào', a description line, and a 'Khám phá ngay' primary pill button with `shadow-lg shadow-primary/20 active:scale-95 transition-transform`  
  Client: page.tsx:134 uses the generic PageState (Media.tsx:17), which is a 36px video_library icon plus one sentence with no CTA. The `.empty-library` styles at globals.css:2838-2862 exist but no TSX uses them  
  Fix: Render the empty-library markup (icon, h2, p, Link to /discover) when the list has no items
- **[LOW] 1440 style** — Sort select uses the native arrow and is narrower  
  Stitch: code.html:236-241 `<select class="appearance-none ... rounded-lg px-md py-2 pr-10">` with an absolutely positioned Material `expand_more` icon at right-3. Rendered at about 150px wide (x 1258-1408)  
  Client: globals.css:3252-3260 `.library-sort` has no `appearance:none` and no icon (page.tsx:126). Shows the native Chrome chevron at about 109px wide (x 1299-1408). Focus uses the global `:focus-visible` 2px primary outline, not the soft `ring-2 ring-primary/20`  
  Fix: `appearance:none; padding-right:40px;` plus a background-image chevron, or wrap it with Icon expand_more
- **[LOW] both style** — Duration badge is smaller with tighter padding than Stitch on desktop  
  Stitch: Desktop code.html:251 `absolute bottom-2 right-2 bg-black/70 px-2 py-0.5 rounded font-label-sm text-label-sm` = 12px/500, letter-spacing .02em, 8px inset. Mobile :70 is `bottom-1 right-1 text-[10px] px-1.5 py-0.5`  
  Client: globals.css:305-315 `.time-badge{bottom:6px;right:6px;font-size:10px;padding:1px 6px;background:#000b}` on both widths. The desktop badge is visibly smaller ('00:08' vs '12:45'). Mobile is offset 6px instead of 4px  
  Fix: In the desktop block: `.library-card .time-badge{bottom:8px;right:8px;font-size:12px;font-weight:500;padding:2px 8px}`. Mobile: bottom/right 4px
- **[LOW] 1440 layout** — Desktop page is 32px taller than the viewport and leaves a bare strip at the bottom  
  Stitch: `main.pt-16.min-h-screen` gives a 900px page with no scroll. The fixed sidebar reaches the bottom (stitch PNG 1440x900)  
  Client: Client PNG is 1440x932. `.content-page{padding:64px 0 32px}` (globals.css:1714-1716) plus `.library-layout{min-height:calc(100dvh - 64px)}` (:3182-3185) adds 32px of scroll. Below 900px the sidebar border stops and an empty band shows  
  Fix: `.library-layout` page: padding-bottom 0, or min-height calc(100dvh - 96px)
- **[LOW] 1440 effect** — Nav, sidebar and icon buttons have no hover color, transition or press-scale  
  Stitch: Top nav links `hover:text-primary transition-colors duration-200` (code.html:156-157). Header icons `hover:bg-surface-variant transition-colors active:scale-95 duration-150` (:168,171). Sidebar items `transition-all ... active:scale-95 duration-150` (:203,207). Search `focus:ring-2 focus:ring-primary/20 transition-all` (:164)  
  Client: `.nav-brand-group>nav a` (globals.css:849-852) has no :hover rule. `.icon-button:hover` (:128) changes the background instantly with no transition or :active scale. `.library-sidebar > button:hover` (:3687) is also instant. `.nav-search input` has no :focus style beyond the global outline (:109)  
  Fix: Add `transition:color .2s` with a :hover primary color, `transition:background-color .15s`, `:active{transform:scale(.95)}` and a focus box-shadow of 0 0 0 2px #630ed433
- **[LOW] 1440 style** — The 'Danh sách của bạn' add icon is gray, not primary, and has a 40px hit circle  
  Stitch: code.html:214 `material-symbols-outlined text-primary text-[18px]`. Metrics give 18x18 in rgb(99,14,212). The label is `uppercase tracking-wider` (0.05em) on a header row about 18px tall  
  Client: page.tsx:120 uses `.icon-button` (40x40) inside `.library-folders` (globals.css:3221-3229, color on-surface-variant). Metrics give rgb(74,68,85). The taller row pushes the header from y≈377 to y≈384  
  Fix: `.library-folders .icon-button{color:var(--primary);width:24px;height:24px}`
- **[LOW] 1440 style** — Small differences in card text and thumbnail  
  Stitch: Card text row and heatmap use `px-1` (4px inset; title x=324 vs thumb x=320) (code.html:259,272). The thumbnail has `shadow-sm` (:249). more_vert is `text-on-surface-variant` (#4a4455) at 24px  
  Client: `.library-card-body` has no inset (title x=320). `.media-frame` has no shadow (globals.css:298-304). The ⋮ icon-button inherits on-surface (#1e1b19) at 20px (page.tsx:137, globals.css:2834)  
  Fix: `.library-card-body{padding:0 4px}`, `.library-card>.media-frame{box-shadow:0 1px 2px #0000000d}`, `.card-menu summary{color:var(--on-surface-variant)}`
- **[LOW] 1440 extra-element** — Desktop cards add a '♡ Đã thích' status row  
  Stitch: Desktop cards (code.html:259-279) go title → channel → stats → heatmap, with no liked-status row (that row is mobile-only, :80-83)  
  Client: page.tsx:138 `.library-status` row renders at both widths (globals.css:3290 restyles it in outline color on desktop), adding about 20px per card  
  Fix: Hide `.library-status` at ≥1024px, or keep it as a deliberate cue
- **[LOW] 390 style** — Mobile liked-status heart is an outline, not filled, and not bottom-aligned  
  Stitch: code.html:80-82: `favorite` with `font-variation-settings:'FILL' 1` in primary, inside a `flex flex-col justify-between` column so the status sits on the bottom edge of the 96px thumbnail  
  Client: page.tsx:138 uses `<Icon name="favorite" size={14}/>` without `filled`, and `.library-card-body` (globals.css:2824) is plain block flow, so the status follows the meta line directly  
  Fix: Pass `filled` for liked. Make `.library-card-body` a flex column with justify-content:space-between on mobile
- **[LOW] 390 style** — Mobile header is translucent with blur instead of solid  
  Stitch: code.html:39 `fixed ... bg-background border-b border-outline-variant` (solid #fff8f5, full #ccc3d8 border)  
  Client: globals.css:339-352 `.mobile-header{background:#fff8f5d9;backdrop-filter:blur(12px);border-bottom:1px solid #ccc3d84d}` (json: blur 12px, bg alpha .85). It is shared across screens  
  Fix: Per screen: `.library-page .mobile-header{background:var(--background);backdrop-filter:none;border-color:var(--outline-variant)}`, or accept the shared style
- **[LOW] 390 effect** — No touch press-scale on mobile cards  
  Stitch: code.html:204-211 script sets card `transform:scale(0.98)` on touchstart and resets it on touchend  
  Client: No `.library-card:active` rule and no transition (globals.css:2794-2798)  
  Fix: `.library-card{transition:transform .15s}` `.library-card:active{transform:scale(.98)}`
- **[LOW] both effect** — Loading state is one pulse block, not card-shaped skeletons  
  Stitch: code.html:367-376 grid placeholders: an aspect-video `rounded-xl bg-surface-container-highest animate-pulse` block plus two text bars (w-3/4 h-4 and w-1/2 h-3) at opacity-50  
  Client: Media.tsx:17 PageState loading = a single `.skeleton` 110px block plus the text 'Đang tải…'. It uses the same pulse keyframes (globals.css:272-282) but not the grid or card shape  
  Fix: While pending, render 4 (desktop) or 3 (mobile) card-shaped skeletons inside .library-grid. Do not show permanent fake placeholders
- **[LOW] both content** — Labels differ from Stitch  
  Stitch: Desktop subtitle '24 video lưu trữ trong danh sách này' (:232). Sort options include 'Phổ biến nhất' (:239). Mobile tabs are 'Đã thích / Đã lưu / Lịch sử' (:53-55). History header is 'Gần đây' with a text-only 'Xóa tất cả' link in primary bold (:144-145)  
  Client: 'N video trong mục này' (page.tsx:124). Sort has only Gần đây/Cũ nhất (:126). Tabs are 'Đã thích / Xem sau / Lịch sử / Danh sách' (:17), which follows the INT-61 decision. History title is 'Lịch sử xem' with an outlined 'Xóa toàn bộ lịch sử' button with icon (:129)  
  Fix: Subtitle 'video lưu trữ trong danh sách này'. Leave out 'Phổ biến nhất' (no view counts) and record that as deliberate. Optionally make the clear-history button a text link
- **[INTENTIONAL] 1440 effect** — No hover delete overlay or animated card removal  
  Stitch: code.html:253-257 `.delete-overlay absolute inset-0 bg-black/20 opacity-0 transition-opacity duration-200`, made visible by `.video-card-hover:hover .delete-overlay{opacity:1}` (:135). It holds a top-right round `bg-white/90 shadow-lg` delete button with `hover:bg-error-container active:scale-90`. Clicking it runs a script (:401-410) that scales the card to 0.95 and fades it out over 300ms before removing it  
  Client: Removal only exists inside the ⋮ `<details class=card-menu>` menu ('Bỏ thích'), page.tsx:137. There is no thumbnail overlay, and the card vanishes on refetch with no exit animation  
  Why intentional: There is no overlay or exit animation in page.tsx:135-138. Stitch has one at :253-257, :135 and :401-410. However, INT-61 acceptance 5 (OPEN_TASKS.md:129) chose 'menu trên thẻ (bỏ khỏi tab/danh sách, thêm vào danh sách)' as the removal mechanism, and it is implemented as the details.card-menu at page.tsx:137. So removal exists by decision. The fade/scale exit animation is the only missing polish.
- **[INTENTIONAL] 1440 extra-element** — Extra 'Sửa chủ đề yêu thích' link at the bottom of the sidebar  
  Stitch: The sidebar (code.html:196-224) ends with the user lists ('Học tập AI', 'Phim ngắn yêu thích', with folder/movie icons)  
  Client: page.tsx:122 adds `<Link className="link" href="/onboarding" style={{padding:16}}>` in primary color. The same link is already in the avatar dropdown (1440 json, y=247). User-list rows use the `playlist_play` icon rather than folder/movie (page.tsx:121)  
  Why intentional: The link at page.tsx:122 is present in the PNG. .claude/plan/04_client_ui_plan.md:393-395 (Màn 7 Profile wireframe) explicitly puts '[ Sửa chủ đề yêu thích ]' on the profile/library page, with PUT /api/users/me/preferences at :418. User lists use playlist_play because user-created lists (INT-61, OPEN_TASKS.md:121) have no per-list icon, so the folder/movie icons would be invented.

## video_detail

- **[HIGH] 1440 layout** — Desktop title action buttons stack in a column and cover the AI summary card  
  Stitch: code.html (desktop) L278-292: the title row is `flex justify-between items-start`. The title block sits on the left (h2 x=40, w=715). On the right, `flex gap-md` holds 2 pill buttons side by side (like at x=755, share at x=851, both y=610). The summary card starts below at y~718 with a 16px gap-md.  
  Client: globals.css L2376-2383 positions `.detail-quick-actions` absolutely (right:0, top:24px, max-width:25%, flex-wrap). With 4 buttons (page.tsx L133: Thích / Xem sau / Thêm vào danh sách / Chia sẻ), they wrap into a vertical stack at x=742-940, y=680-876. `.detail-metadata` ends at y=793 and `.summary-section` starts at y=793. 'Thêm vào danh sách' (y=786-823) and 'Chia sẻ' (y=839-876) are drawn on top of the summary heading chevron and summary text. The screenshot shows the text hidden behind the buttons.  
  Fix: Drop the absolute positioning. Make `.detail-metadata` a flex row (title column flex:1, actions `display:flex; gap:16px; flex-shrink:0`), as Stitch does. Or put the actions on their own row under the title, left-aligned, as the 1024-1199 rule at globals.css L3326 already does.
- **[HIGH] 390 layout** — Mobile quick-action pills shrink and their labels overlap  
  Stitch: code.html (animated_mobile) L259-276: `flex gap-2 overflow-x-auto` with `whitespace-nowrap` pills. They keep their natural widths (91 / 110 / 136 / 117px, h=44) and the row scrolls horizontally.  
  Client: globals.css L74-76 sets `button{min-width:0}` for every button, and `.detail-quick-actions>button` (L2052-2059) has no `flex-shrink:0`. The 5 pills shrink to 54 / 61 / 88 / 64 / 58px, and their nowrap labels spill into each other: 'Thích', 'Xem sau', 'Thêm vào dan…', 'Tóm tắt', and 'Bản gh…' overlap. No horizontal scroll happens because nothing overflows.  
  Fix: Add `flex-shrink:0` (or `flex:none`) to `.detail-quick-actions>button`. Optionally add `min-height:44px` to match Stitch's height.
- **[MEDIUM] 390 effect** — Mobile AI summary card is missing the animated ai-glow pulse  
  Stitch: code.html (animated_mobile) L286 `animate-ai-glow`. Keyframes in the tailwind config (~L102-120) pulse the box-shadow from 0 to `0 0 15px 2px rgba(99,14,212,.15)` and the background from rgba(124,58,237,.05) to .12 over 2s ease-in-out infinite.  
  Client: globals.css L2081-2088: `.summary-content` has a static background #7c3aed1a and a border, and no animation. The only @keyframes in globals.css are `pulse` (L278) and `hm-pulse` (L3619).  
  Fix: Add `@keyframes ai-glow` and apply it to `.summary-content` below 1024px, and also turn it off in the prefers-reduced-motion rule.
- **[MEDIUM] 1440 layout** — Desktop key-moment cards center their content instead of aligning it left  
  Stitch: code.html (desktop) L306-322: `<li class="flex items-start gap-sm bg-white p-3 rounded-lg">`. The timestamp and text sit at the left edge, and the text wraps under itself.  
  Client: globals.css L2421-2429 makes `.moment-grid>button` display:flex but never sets justify-content. It inherits the global `button{justify-content:center}` (L61-67), so '00:24 Vật liệu sinh học' is centered in the 425px card (visible in the screenshot). The radius is also 12px instead of Stitch's 8px (rounded-lg).  
  Fix: Set `justify-content:flex-start; text-align:left; border-radius:8px` on `.moment-grid>button` at >=1024px.
- **[MEDIUM] 390 layout** — Mobile transcript sheet has a different layout and no slide-up animation  
  Stitch: code.html (animated_mobile) L134-140: `.transcript-sheet` uses translateY(100%)→0 with `transition: transform .4s cubic-bezier(.32,.72,0,1)`. L358-383: the sheet is h-[751px] with a 40x6 handle, a centered title 'Bản ghi Nội dung', and rows as `flex gap-4` (time inline on the left, 16px body text in on-surface-variant, `group-hover:text-primary`). The active row is `bg-primary-container/10 border-l-4`. The search pill and close button are docked at the bottom of the sheet.  
  Client: page.tsx L137 uses `<dialog>.showModal()` with no enter/exit animation; globals.css L2248-2286 has no transition or @starting-style. The height is 75dvh (~633px at 844). The handle is 40x4. Transcript.tsx L169-173 puts a left-aligned title with an icon and a close button at the top, then the search at the top. Rows stack the time above the text (display:block, 14px). The active row uses #7c3aed33 and a 2px left border.  
  Fix: Inside `.transcript-dialog`, make `.transcript-row` a flex row (time shrink-0, 16px text), use a 4px active border and #7c3aed1a, and add a translateY slide-in (@starting-style or a keyframe on [open]). Keeping search at the top is acceptable (plan 04 L568), but moving it to the bottom would match Stitch.
- **[LOW] 1440 missing-element** — Desktop player has no large centered frosted play button  
  Stitch: code.html (desktop) L222-226: a centered `w-16 h-16 rounded-full bg-white/20 backdrop-blur-md border border-white/30` play button with `hover:scale-110 transition-transform` (metrics: blur(12px), transform 0.15s).  
  Client: globals.css L2326-2328 hides `.detail-center-controls` (`display:none`) at >=1024px. At desktop the only play control is the small 28px toolbar button (page.tsx L127). There is no central glass play overlay and no hover-scale effect.  
  Fix: At >=1024px, show a single centered 64px glass play/pause button (bg #fff3, backdrop-filter blur(12px), 1px #ffffff4d border, hover scale 1.1) when the video is paused.
- **[LOW] 1440 effect** — Summary collapse has no height transition and the chevron does not rotate  
  Stitch: code.html (desktop) L295 `transition-all duration-300 overflow-hidden` on the card. Clicking toggles `max-h-16`, so the card animates closed. The script at L404-411 rotates `#summary-toggle` (expand_more) 180deg, and the icon has `transform transition-transform`.  
  Client: page.tsx L134 unmounts the body with `{summaryOpen && …}`, so it changes instantly with no transition. The `<Icon name="expand_more"/>` has no rotation tied to `aria-expanded`, and globals.css has no `.summary-heading[aria-expanded=false] svg` rule.  
  Fix: Add `.summary-heading>svg:last-child{transition:transform .3s}` and `[aria-expanded=false]>svg:last-child{transform:rotate(180deg)}`. Optionally animate the collapse with a grid-rows or max-height transition.
- **[LOW] 1440 effect** — Related-video cards lack the hover zoom and the title color change  
  Stitch: code.html (desktop) L332/L340: the image has `group-hover:scale-105 transition-transform duration-500` (metrics: transform 0.5s). L335/L343: the title has `group-hover:text-primary transition-colors` and `font-bold` (700).  
  Client: globals.css L2449-2466 and L293 (`.thumbnail img`) have no transition and no `.related-card:hover` rule. The title weight is 600, not 700.  
  Fix: Add `.related-card .thumbnail img{transition:transform .5s}`, `.related-card:hover img{transform:scale(1.05)}`, `.related-card:hover h3{color:var(--primary)}`, and set the desktop h3 to weight 700.
- **[LOW] 1440 effect** — Desktop action pills have no hover background  
  Stitch: code.html (desktop) L284/L288: `hover:bg-surface-variant transition-colors` on the like and share pills.  
  Client: globals.css L2052-2059 and L3634 give `.detail-quick-actions button` a static #f4ece8 background, with no :hover rule and no transition.  
  Fix: Add `.detail-quick-actions>button:hover:not(:disabled){background:var(--surface-variant)}` and `transition:background-color .15s`.
- **[LOW] 1440 effect** — Auto-highlight button has no press-scale or transition  
  Stitch: code.html (desktop) L266: `hover:bg-primary-container transition-all active:scale-95` (metrics: transition all 0.15s). The `.highlight-active` class (L146-150) also transitions over 0.3s.  
  Client: globals.css L2000-2012 and L3630-3631: the hover background and pressed glow exist, but there is no `transition` (metrics transition '') and no :active scale.  
  Fix: Add `transition:all .15s` and `.auto-highlight:active:not(:disabled){transform:scale(.95)}`.
- **[LOW] 1440 effect** — Desktop heatmap peaks scale-pulse instead of fading the way Stitch does  
  Stitch: code.html (desktop) L140-145: `.heatmap-peak{animation:pulse-peak 2s cubic-bezier(.4,0,.6,1) infinite}`, with opacity 1→0.6. The mobile version (animated_mobile config) uses opacity 1→0.8 plus scaleY 1.05.  
  Client: globals.css L3618-3619: `hm-pulse` only animates scaleY 1→1.05 on ::after, at every width. It never changes opacity, so the desktop peaks barely move.  
  Fix: Add opacity to hm-pulse (0.8 on mobile), and use an opacity 0.6 variant at >=1024px.
- **[LOW] both extra-element** — Heatmap has an extra white playhead line, and desktop has an extra seek slider  
  Stitch: code.html (desktop) L234-258: the heatmap bars sit directly above the control row (mb-4), with no progress line or playhead. On mobile (L224-227) the only progress indicator is a 3px progress line with a thumb.  
  Client: page.tsx L125 renders `.heatmap-cursor`, a 2px white vertical line across the heatmap (globals.css L1974-1981, visible at x~200 at 1440 and x~77 at 390). page.tsx L126 renders the `.detail-seek` range input on desktop as well.  
  Fix: These are likely deliberate usability additions. If they stay, consider removing the heatmap cursor (the seek thumb already shows the position) to match Stitch.
- **[LOW] 1440 style** — Desktop transport icons are spaced 8px apart instead of 16px  
  Stitch: code.html (desktop) L259: `flex items-center gap-md` (16px) between skip_previous, play_arrow, skip_next, and the time.  
  Client: globals.css L2342-2346 `.player-toolbar .desktop-player-controls{gap:8px}` (specificity 0,2,0) overrides the INT-06 rule `.desktop-player-controls{gap:16px}` (L3629). Measured buttons are at x=56/92/128 (28px wide, 8px gaps).  
  Fix: Change L2345 to 16px, or raise the specificity of the L3629 rule.
- **[LOW] 1440 style** — Desktop transcript row padding, spacing, weights, and hover differ from Stitch  
  Stitch: code.html (desktop) L364-371: rows are `p-2` (8px) with `space-y-4` (16px). The time is 12px bold (700). Text is 14px leading-relaxed. Active text is font-semibold (600). Hover is `bg-white/50` plus `border-primary` on the 2px left border, with transition-colors.  
  Client: globals.css L2205-2234: padding is 12px and margin-bottom 12px. The time weight is 600. Active text weight is 500. Hover is a #7c3aed1a background with no left-border color change and no transition.  
  Fix: Set padding to 8px and margin to 16px, time weight 700, active weight 600. Use hover `background:#ffffff80; border-left-color:var(--primary)` with `transition:background-color .15s,border-color .15s`.
- **[LOW] 1440 style** — Transcript download footer uses a smaller font, has no footer tint, and has no hover  
  Stitch: code.html (desktop) L393-397: the footer is `bg-surface-container-high rounded-b-xl`. The button is text-label-md 14px bold (metrics 14px/700) with `hover:bg-primary-container/10 transition-colors`.  
  Client: globals.css L2235-2247: the footer has no background and the button is 12px/700 with no hover.  
  Fix: Set `.transcript-footer{background:var(--surface-container-high)}`, button font-size 14px, and a hover background of #7c3aed1a.
- **[LOW] 1440 style** — Desktop summary bolt icon is outlined, not filled, and the card padding is 20px instead of 16px  
  Stitch: code.html (desktop) L298: `bolt` with `font-variation-settings:'FILL' 1` (solid). The card is `p-md` (16px all sides).  
  Client: page.tsx L134 `<Icon name="bolt"/>` has no `filled` prop and renders as an outline. globals.css L2390-2396 sets padding 20px 16px.  
  Fix: Use `<Icon name="bolt" filled/>` and padding:16px.
- **[LOW] 390 style** — Mobile related-video titles are 14px instead of 16px  
  Stitch: code.html (animated_mobile) L311: `font-label-md` only sets the family, so the h3 renders at 16px/24px (metrics h3 16px, h=48 for 2 lines).  
  Client: globals.css L2146-2150: `.related-card h3{font-size:14px;line-height:20px}` (metrics 14px, h=40).  
  Fix: Use 16px/24px below 1024px.
- **[LOW] 390 effect** — Mobile related rows have no press-scale feedback  
  Stitch: code.html (animated_mobile) L305/315/325: `active:scale-95 transition-transform duration-150`, plus touchstart scale(.98) (script L426-433).  
  Client: globals.css L2133-2139: `.related-card` has no :active or transition rule.  
  Fix: Add `.related-card{transition:transform .15s} .related-card:active{transform:scale(.95)}` below 1024px.
- **[LOW] 390 extra-element** — Mobile summary heading shows a collapse chevron that Stitch does not have  
  Stitch: code.html (animated_mobile) L280-283: the heading is just the auto_awesome icon and the h2. It has no chevron and is not collapsible.  
  Client: page.tsx L134 renders `<Icon name="expand_more"/>` next to 'Tóm tắt Thông minh bởi AI' at every width (visible at x~265 in the 390 capture).  
  Fix: Hide the chevron below 1024px (`.summary-heading>svg:last-child{display:none}` in the mobile scope), or accept it as intended.
- **[LOW] 390 content** — Mobile metadata line has no '•' separators  
  Stitch: code.html (animated_mobile) L239-243: `<span>1.2M lượt xem</span><span>•</span><span>2 ngày trước</span>` plus the #AI chip, gap-4.  
  Client: page.tsx L131 renders date, duration, and category with a 16px gap and no separator ('14/10/2026   02:00   #Bóng đá'). The bare '02:00' has no label, so it reads ambiguously.  
  Fix: Insert a `•` span between the date and the duration, or label the duration.
- **[LOW] 1440 missing-element** — Header search on the detail page has no image-search button  
  Stitch: code.html (desktop) L185: the search form ends with an `image` icon button (`hover:text-primary`), which links to multimodal search.  
  Client: AppNav.tsx L53 renders the 'Tìm bằng hình ảnh' link only when `variant !== "detail"`, so the detail page hides it.  
  Fix: Drop the `variant !== "detail"` condition unless it was a deliberate cut.
- **[LOW] 1440 style** — Transcript list uses the default scrollbar instead of the thin 4px one  
  Stitch: code.html (desktop) L151-160: `.transcript-container::-webkit-scrollbar{width:4px}`, thumb #ccc3d8 with 10px radius, transparent track.  
  Client: globals.css L2198-2204: `.transcript-list` has no scrollbar styling (the only scrollbar rules in the file are `.hide-scrollbar` and the library tabs).  
  Fix: Add the 3 webkit scrollbar rules (or `scrollbar-width:thin; scrollbar-color:#ccc3d8 transparent`).
- **[INTENTIONAL] 1440 content** — Transcript header has an always-visible search field instead of compact icon buttons  
  Stitch: code.html (desktop) L357-360: the header has small `search` and `more_vert` icon buttons with `hover:bg-surface-variant rounded`. There is no visible input.  
  Client: Transcript.tsx L170-172 adds the 'BẢN NHÁP MÁY' note and a full-width rounded search input under the header. There is no more_vert. The draft note is required policy, and search is in plan 04 L568, so only the presentation differs.  
  Why intentional: Stitch L357-360 has search and more_vert icon buttons. The client's always-visible search input follows plan 04 L568 (transcript panel adds the 'Tìm trong bản ghi' box). The BẢN NHÁP MÁY note is required by plan 04 L587. more_vert has no function or API. Only the presentation differs.
- **[INTENTIONAL] both extra-element** — Bordered clip notice between the player and the title pushes content down  
  Stitch: Stitch has nothing between the player and the title. The title is at y=610 at 1440 (24px below the player) and y=291 at 390 (16px below).  
  Client: page.tsx L130 renders `.notice.detail-error` ('Đang xem clip đã xuất bản (00:20–00:28). Video gốc chưa có nguồn phát.'), a 44-60px bordered card (globals.css L249-256). The title moves to y=680 at 1440 and y=380 at 390. This is deliberate (T3.2 contract gap 1), but it is visually heavy.  
  Why intentional: page.tsx L130 renders the .notice.detail-error card, visible in both PNGs. It is justified by docs/T3.2_client_design_parity.md contract gap 1 ('VideoDetail không có URL video gốc … chỉ báo chưa có nguồn phát') and table row 1 ('PARTIAL với các notice'). Only its visual weight could be lighter.

## Fixes (user 2026-12-04: "hãy làm theo bạn đề xuất" = fix 3 high + 38 medium; 123 low deferred)

- Commit `e905f96` (client only: 7 pages/components + `globals.css`, blocks commented `/* INT-65 <screen> */`). Applied by one agent per screen
  group, sequentially (shared CSS); then an independent verifier per group (`after/verify.json`) on the re-captured `after/` pairs.
- Result: **39 fixed, 2 partial (justified)**, 0 not fixed:
  - `heatmap-track-style` (library): track/label colours match; Stitch's segmented peaks need per-segment data the API does not have → one bar by `average_score` (truthful data).
  - `submit-feedback-flow` (forgot password): spinner + fade-up success card + bounce done; Stitch mobile's 3 s green "Đã gửi!" button not ported (the page switches to the success view).
  - Also partial by design inside "fixed" items: feed action icons not always-filled (filled = `aria-pressed` state); mobile transcript keeps search/close at the top (focus order, plan 04 L568).
- Verifier regressions (all low): bounce snapped at its end → keyframes now start/end at rest; feed desktop light-glass buttons lost contrast on bright
  frames → icon `drop-shadow` added. Left as is: 24px desktop feed title wraps on long titles (Stitch size); discover 390 quick actions now 44px tall
  (shared touch-target rule, better tap size); discover 1440 quick-player right column has free space under the actions.
- Fixed one fixture failure on the way: register 1440 inputs moved 0.5px because the new footer divider was a 1px border → painted as a 0-height
  line like Stitch (`my-8` + `pt-2`), geometry test back to the Stitch values.

## Verified (VERIFIED-NOW, 2026-12-04)
- Client `tsc --noEmit` 0 errors; `lint` 0 errors (1 pre-existing warning `AppNav.tsx:52`); `next build` OK (host, Next 16.4.3).
- Fixture E2E against the built client (mocked API): `client_design` + `feed_layout` + `client_player` + `feed_player_ui` + `client_onboarding_layout`
  **104 passed** (20 opt-in skipped); INT-65 capture 19/19 → `after/stitch`, `after/current`.
- Not done: no live-stack run / redeploy — Docker Desktop is off on this machine; the running client image is unchanged until redeployed.
- Screenshots (`*.png`, ~19 MB before + after) stay local, not committed; metrics `.json` + `review.json` + `after/verify.json` are committed.

## Follow-up 2026-12-04 — "Xu hướng" rail tile removed
- User: "bỏ icon xu hướng đi". The feed desktop left rail (`aside.feed-trending-nav`, a link to /discover styled as a selected tab) and its CSS are removed.
  Stitch pairs it with a "Đang theo dõi" tab, which is cut (plan 04 L575, T3.2 CẮT #10: no follow/channels). Frame and "Sắp phát tiếp" keep their grid columns.
- Verified: client tsc/lint (0 errors)/build, fixture 104/104, feed recapture `after/current/short_video_feed-1440.png`.

## Deploy 2026-12-04 (user: "xóa cache build docker và rebuild lại để cập nhật code mới")
- `docker builder prune -af`: all build cache removed (7.4 GB reclaimed inside the Docker VHDX; images/volumes/containers untouched).
- `video-ai-client:int65-220b5b5` built `--no-cache` from `git archive HEAD client` with `deploy/Dockerfile.client-overlay` (base `int11-843a56e`, lockfile unchanged; lint 0 errors + next build + tsc inside Linux). Image checked: no `feed-trending-nav`, INT-65 CSS present.
- Pinned in `docker-compose.cms-completion.yml` (rollback `feedui-94e6fcf`); `up -d --no-deps --no-build client` → healthy, `/login` 200, client env hash before = after `b69b9cb1a53651da` (`deploy/deploy_before.txt` → `deploy_after.txt`).
- Gateway/CMS unchanged (no backend/cms commits since their images). The rest of the `video-ai` stack was found stopped (exited ~1 min before this deploy, not by me) and was left stopped.
