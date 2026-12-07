"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { components } from "@/api-types";
import { AppNav, MobileHeader } from "@/components/AppNav";
import { BottomNav } from "@/components/BottomNav";
import { Icon } from "@/components/Icon";
import { Thumbnail } from "@/components/Media";
import { apiClient, errorMessage } from "@/lib/apiClient";
import { useCategories, formatTime, type TextResults } from "@/lib/content";
import { checkVideoFile, highlightErrors, highlightStatusText, parseIntent, uploadForHighlight, type UserHighlight } from "@/lib/assistant";
import { useAuthStore } from "@/stores/authStore";

type Hit = { id: string; title: string; time?: number; thumb?: string | null; note?: string | null };
type Message = { id: number; from: "user" | "bot"; text: string; hits?: Hit[]; highlightId?: string; upload?: number };

const WELCOME = "Xin chào! Mình có thể:\n• Tìm video, ví dụ: \"video bóng đá xu hướng\", \"bàn thắng phút cuối\", \"tin tức mới nhất\".\n• Tạo highlight từ video của bạn: bấm nút máy quay rồi chọn video (tối đa 500 MB, 30 phút). Hỗ trợ tốt nhất cho video bóng đá.";
const HOW_TO = "Bấm nút máy quay bên cạnh ô nhập rồi chọn video (tối đa 500 MB, 30 phút). Mình sẽ ghép các khoảnh khắc nổi bật nhất thành một video ngắn (tối đa 3 phút).";
const ACTIVE: UserHighlight["status"][] = ["processing", "compiling"];
let nextId = 1;

function HighlightCard({ item, compact = false }: { item: UserHighlight; compact?: boolean }) {
    const query = useQueryClient();
    const remove = useMutation({
        mutationFn: async () => apiClient.delete(`/api/users/me/highlights/${item.id}`),
        onSuccess: () => query.invalidateQueries({ queryKey: ["my-highlights"] }),
    });
    const busy = ACTIVE.includes(item.status);
    const length = item.status === "ready" && item.highlight_seconds != null ? `Dài ${formatTime(item.highlight_seconds)}` : item.duration_seconds != null ? `Video gốc ${formatTime(item.duration_seconds)}` : "";
    return <article className={`highlight-card ${compact ? "compact" : ""}`} data-status={item.status}>
    <header><strong className="line-clamp-2">{item.title}</strong><span className={`status-chip ${item.status}`}>{highlightStatusText[item.status]}</span></header>
    {busy && <div className="progress" role="progressbar" aria-label="Tiến độ xử lý" aria-valuenow={item.progress} aria-valuemin={0} aria-valuemax={100}><span style={{ width: `${Math.max(4, item.progress)}%` }}/></div>}
    {item.status === "ready" && item.playback_url && <video className="highlight-video" src={item.playback_url} controls preload="metadata" playsInline/>}
    {item.status === "failed" && <p className="error-text">{highlightErrors[item.error_code ?? ""] ?? highlightErrors.PROCESSING_FAILED}</p>}
    <footer>
      <small>{[length, `Tự xóa ${new Date(item.expires_at).toLocaleDateString("vi-VN")}`].filter(Boolean).join(" · ")}</small>
      <span className="card-actions">
        {item.status === "ready" && item.playback_url && <a className="icon-button" href={item.playback_url} target="_blank" rel="noreferrer" download aria-label="Tải highlight về"><Icon name="download"/></a>}
        {!compact && <button className="icon-button" disabled={busy || remove.isPending} onClick={() => remove.mutate()} aria-label="Xóa highlight" title={busy ? "Chờ xử lý xong rồi mới xóa được" : "Xóa video và highlight"}><Icon name="delete"/></button>}
      </span>
    </footer>
    {remove.error && <p className="error-text" role="alert">{errorMessage(remove.error)}</p>}
  </article>;
}

export default function AssistantPage() {
    const ready = useAuthStore(s => s.ready);
    const categories = useCategories();
    const [messages, setMessages] = useState<Message[]>([{ id: 0, from: "bot", text: WELCOME }]);
    const [text, setText] = useState("");
    const [busy, setBusy] = useState(false);
    const [tab, setTab] = useState<"chat" | "mine">("chat");
    const fileInput = useRef<HTMLInputElement>(null);
    const log = useRef<HTMLDivElement>(null);
    const query = useQueryClient();
    const mine = useQuery({
        queryKey: ["my-highlights"], enabled: ready,
        queryFn: async () => (await apiClient.get<{ items: UserHighlight[] }>("/api/users/me/highlights")).data.items,
        refetchInterval: q => q.state.data?.some(h => ACTIVE.includes(h.status)) ? 3000 : false,
    });
    const byId = new Map((mine.data ?? []).map(h => [h.id, h]));
    useEffect(() => { log.current?.scrollTo({ top: log.current.scrollHeight }); }, [messages, mine.data]);
    const push = (m: Omit<Message, "id">) => { const id = nextId++; setMessages(list => [...list, { ...m, id }]); return id; };
    const patch = (id: number, m: Partial<Message>) => setMessages(list => list.map(x => x.id === id ? { ...x, ...m } : x));

    const ask = async (message: string) => {
        push({ from: "user", text: message });
        const intent = parseIntent(message, categories.data ?? []);
        if (intent.kind === "help") return push({ from: "bot", text: WELCOME });
        if (intent.kind === "highlight") return push({ from: "bot", text: HOW_TO });
        setBusy(true);
        try {
            let hits: Hit[];
            if (intent.keywords) {
                const { data } = await apiClient.get<TextResults>("/api/search", { params: { q: intent.keywords } });
                hits = (data.items ?? []).filter(r => r.video_id).map(r => ({ id: r.video_id!, title: r.title || "Video", time: r.timestamp ?? undefined, note: r.matched_text }));
                if (intent.category) { // search has no category filter: keep hits whose video is in the asked category
                    const top = hits.slice(0, 12);
                    const details = await Promise.all(top.map(h => apiClient.get<components["schemas"]["VideoDetail"]>(`/api/videos/${h.id}`).then(r => r.data).catch(() => null)));
                    hits = top.map((h, i) => ({ ...h, thumb: details[i]?.thumbnail_url })).filter((_, i) => details[i]?.category?.id === intent.category!.id);
                }
            } else {
                const { data } = await apiClient.get<{ items: components["schemas"]["Video"][] }>("/api/videos", { params: { category_id: intent.category?.id, sort: intent.sort, limit: 6 } });
                hits = data.items.map(v => ({ id: v.id!, title: v.title || "Video", thumb: v.thumbnail_url, note: v.duration_seconds ? `Dài ${formatTime(v.duration_seconds)}` : null }));
            }
            const where = [intent.category && `chủ đề ${intent.category.name}`, intent.keywords && `"${intent.keywords}"`].filter(Boolean).join(", ");
            const order = intent.keywords ? "" : intent.sort === "trending" ? " đang xu hướng" : " mới nhất";
            push(hits.length
                ? { from: "bot", text: `Đây là các video${order}${where ? ` cho ${where}` : ""}:`, hits: hits.slice(0, 6) }
                : { from: "bot", text: `Mình chưa tìm thấy video nào${where ? ` cho ${where}` : ""}. Thử từ khóa khác, ví dụ tên đội, tên chương trình hoặc chủ đề.` });
        } catch (e) {
            push({ from: "bot", text: errorMessage(e) });
        } finally {
            setBusy(false);
        }
    };

    const sendVideo = async (file?: File) => {
        if (!file) return;
        push({ from: "user", text: `Video: ${file.name}` });
        const problem = checkVideoFile(file);
        if (problem) return push({ from: "bot", text: problem });
        setBusy(true);
        const id = push({ from: "bot", text: "Đang tải video lên…", upload: 0 });
        try {
            const started = await uploadForHighlight(file, percent => patch(id, { upload: percent }));
            patch(id, { text: "Đã nhận video. AI đang tìm các khoảnh khắc nổi bật — bạn có thể rời trang, kết quả sẽ nằm trong \"Highlight của tôi\".", upload: undefined, highlightId: started.id });
        } catch (e) {
            patch(id, { text: errorMessage(e, { PAYLOAD_TOO_LARGE: "Video vượt quá 500 MB." }), upload: undefined });
        } finally {
            setBusy(false);
            void query.invalidateQueries({ queryKey: ["my-highlights"] });
        }
    };

    const list = mine.data ?? [];
    return <div className="content-page assistant-page"><AppNav active="assistant"/><MobileHeader title="Trợ lý AI" back/>
  <main className="assistant-main">
    <div className="assistant-tabs mobile-only" role="tablist" aria-label="Trợ lý">
      <button role="tab" aria-selected={tab === "chat"} className={tab === "chat" ? "active" : ""} onClick={() => setTab("chat")}>Trò chuyện</button>
      <button role="tab" aria-selected={tab === "mine"} className={tab === "mine" ? "active" : ""} onClick={() => setTab("mine")}>Highlight của tôi{list.length ? ` (${list.length})` : ""}</button>
    </div>
    <section className={`assistant-chat ${tab === "chat" ? "" : "tab-hidden"}`} aria-label="Trò chuyện với trợ lý">
      <h1 className="desktop-only">Trợ lý AI</h1>
      <div className="chat-log" ref={log} role="log" aria-live="polite">
        {messages.map(m => <div key={m.id} className={`chat-message ${m.from}`}>
          {m.from === "bot" && <span className="chat-avatar" aria-hidden="true"><Icon name="auto_awesome" size={18}/></span>}
          <div className="chat-bubble">
            <p>{m.text}</p>
            {m.upload != null && <div className="progress" role="progressbar" aria-label="Tiến độ tải lên" aria-valuenow={m.upload} aria-valuemin={0} aria-valuemax={100}><span style={{ width: `${Math.max(2, m.upload)}%` }}/></div>}
            {m.hits && <div className="chat-hits">{m.hits.map((h, i) => <Link key={`${h.id}-${i}`} className="chat-hit" href={`/videos/${h.id}${h.time != null ? `?t=${Math.floor(h.time)}` : ""}`}>
              <Thumbnail src={h.thumb}/><span><strong className="line-clamp-2">{h.title}</strong>{(h.time != null || h.note) && <small className="line-clamp-2">{h.time != null && `${formatTime(h.time)} · `}{h.note}</small>}</span>
            </Link>)}</div>}
            {m.highlightId && byId.get(m.highlightId) && <HighlightCard item={byId.get(m.highlightId)!} compact/>}
          </div>
        </div>)}
        {busy && <div className="chat-message bot"><span className="chat-avatar" aria-hidden="true"><Icon name="auto_awesome" size={18}/></span><div className="chat-bubble typing" aria-label="Trợ lý đang trả lời"><span/><span/><span/></div></div>}
      </div>
      <form className="chat-composer" onSubmit={e => { e.preventDefault(); const t = text.trim(); if (!t || busy) return; setText(""); void ask(t); }}>
        <button type="button" className="icon-button" onClick={() => fileInput.current?.click()} disabled={busy} aria-label="Gửi video để tạo highlight" title="Gửi video để tạo highlight"><Icon name="videocam"/></button>
        <input className="input" aria-label="Tin nhắn cho trợ lý" placeholder="Tìm video, hoặc gửi video để tạo highlight…" value={text} maxLength={300} onChange={e => setText(e.target.value)}/>
        <button type="submit" className="icon-button send" disabled={busy || !text.trim()} aria-label="Gửi"><Icon name="send"/></button>
        <input ref={fileInput} type="file" accept="video/*" hidden aria-label="Chọn video" onChange={e => { void sendVideo(e.target.files?.[0]); e.target.value = ""; }}/>
      </form>
    </section>
    <aside className={`assistant-highlights ${tab === "mine" ? "" : "tab-hidden"}`} aria-label="Highlight của tôi">
      <h2><Icon name="movie_filter"/>Highlight của tôi</h2>
      <p className="hint">Chỉ bạn xem được. Video và highlight tự xóa sau 7 ngày; tối đa 3 video mỗi 24 giờ.</p>
      {mine.isPending ? <p className="hint">Đang tải…</p> : mine.error ? <p className="error-text" role="alert">{errorMessage(mine.error)}</p>
        : !list.length ? <p className="hint">Chưa có highlight nào. Gửi một video trong khung trò chuyện để bắt đầu.</p>
        : <div className="highlight-list">{list.map(h => <HighlightCard key={h.id} item={h}/>)}</div>}
    </aside>
  </main><BottomNav active="assistant"/></div>;
}
