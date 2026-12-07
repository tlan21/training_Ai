import axios from "axios";
import type { components, paths } from "@/api-types";
import { apiClient } from "@/lib/apiClient";

// INT-68 Client assistant. Rule-based Vietnamese intent parsing (no LLM): search the existing catalog or make a
// personal highlight from an uploaded video.
export type Category = components["schemas"]["Category"];
export type UserHighlight = components["schemas"]["UserHighlight"];
type CreateResponse = paths["/api/users/me/highlights"]["post"]["responses"][201]["content"]["application/json"];

export const MAX_UPLOAD_BYTES = 500 * 1024 * 1024;

export type Intent =
    | { kind: "help" }
    | { kind: "highlight" }
    | { kind: "search"; keywords: string; category?: Category; sort: "newest" | "trending" };

/** Lowercase, no diacritics/punctuation, đ→d, single spaces — for matching only. */
export function fold(text: string) {
    return text.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[đĐ]/g, "d").toLowerCase()
        .replace(/[^\p{L}\p{N}]+/gu, " ").trim();
}

const HELP = /^(xin chao|chao|hello|hi|alo|giup( toi)?|help|ban (lam|giup) (duoc )?gi|huong dan)\b/;
const HIGHLIGHT = /\b(highlight|tom tat video|cat (video|clip)|tai (video )?len|upload)\b/;
const TRENDING = /\b(xu huong|thinh hanh|hot|noi bat|pho bien|xem nhieu)\b/;
// Filler removed from the keywords (folded form); phrases before single words.
const FILLER = ["tim kiem", "hom nay", "tuan nay", "thang nay", "gan day", "moi nhat", "xu huong", "thinh hanh", "noi bat", "pho bien",
    "xem nhieu", "cho toi", "cho minh", "giup toi", "giup minh", "toi muon", "minh muon", "lien quan", "the loai", "chu de", "danh muc",
    "tim", "kiem", "xem", "video", "clip", "ve", "cac", "nhung", "mot", "vai", "co", "nao", "hay", "giup", "muon", "voi", "cua", "trong",
    "la", "toi", "minh", "di", "nhe", "hot", "moi"];
const ALIASES: Record<string, string[]> = { "bong da": ["da bong", "football", "soccer"], "tin tuc": ["thoi su", "ban tin", "news"],
    "ca nhac": ["am nhac", "bai hat", "music"], "the thao": ["sport", "sports"] };

/** Parse one chat message against the catalog categories. Keywords keep the user's original spelling. */
export function parseIntent(message: string, categories: Category[]): Intent {
    const all = fold(message);
    if (HELP.test(all) && all.split(" ").length <= 5) return { kind: "help" };
    if (HIGHLIGHT.test(all)) return { kind: "highlight" };
    const sort = TRENDING.test(all) ? "trending" : "newest";
    let folded = ` ${all} `;
    let category: Category | undefined;
    for (const c of [...categories].sort((a, b) => (b.name?.length ?? 0) - (a.name?.length ?? 0))) {
        const name = fold(c.name ?? "");
        const hit = [name, ...(ALIASES[name] ?? [])].find(n => n && folded.includes(` ${n} `));
        if (hit) {
            category = c;
            folded = folded.replace(` ${hit} `, " ");
            break;
        }
    }
    for (const word of FILLER) while (folded.includes(` ${word} `)) folded = folded.replace(` ${word} `, " ");
    const keep = new Set(folded.trim().split(" ").filter(Boolean));
    // Map kept folded words back to the original words so diacritics are searched as typed.
    const keywords = message.split(/\s+/).map(w => w.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, "")).filter(w => w && keep.has(fold(w))).join(" ");
    return { kind: "search", keywords, category, sort };
}

/** Friendly text for UserHighlight.error_code. */
export const highlightErrors: Record<string, string> = {
    VIDEO_UNSUPPORTED: "Không đọc được video này. Hãy thử tệp MP4, MOV hoặc WebM khác.",
    VIDEO_TOO_LONG: "Video dài hơn 30 phút. Hãy cắt ngắn rồi thử lại.",
    NO_AI_HIGHLIGHTS: "AI không tìm thấy khoảnh khắc nổi bật nào đủ rõ trong video này.",
    CLIP_FAILED: "Không ghép được video highlight. Bạn có thể xóa và thử lại.",
    PROCESSING_FAILED: "Xử lý video thất bại. Bạn có thể xóa và thử lại.",
};

export const highlightStatusText: Record<UserHighlight["status"], string> = {
    awaiting_upload: "Chưa tải lên xong",
    processing: "AI đang phân tích video",
    compiling: "Đang ghép các khoảnh khắc",
    ready: "Đã xong",
    failed: "Không thành công",
};

/** Check a picked file before any request (the server and storage re-check). */
export function checkVideoFile(file: File): string | null {
    if (!file.type.startsWith("video/")) return "Hãy chọn một tệp video (MP4, MOV, WebM…).";
    if (file.size > MAX_UPLOAD_BYTES) return "Video vượt quá 500 MB.";
    if (file.size === 0) return "Tệp video trống.";
    return null;
}

/** Reserve → upload straight to storage (no auth header, no Next proxy) → start. Returns the started highlight. */
export async function uploadForHighlight(file: File, onProgress: (percent: number) => void, signal?: AbortSignal): Promise<UserHighlight> {
    const title = (file.name.replace(/\.[^.]+$/, "").trim() || "Video của tôi").slice(0, 120);
    const { data } = await apiClient.post<CreateResponse>("/api/users/me/highlights", { title, file_size: file.size, content_type: file.type }, { signal });
    const form = new FormData();
    // The signed fields carry the policy prefix "video/" as Content-Type; send the file's real type once instead.
    for (const [key, value] of Object.entries(data.upload.fields)) if (key.toLowerCase() !== "content-type") form.append(key, value);
    form.append("Content-Type", file.type);
    form.append("file", file);
    try {
        await axios.post(data.upload.url, form, { signal, timeout: 0, onUploadProgress: e => onProgress(e.total ? Math.round(e.loaded / e.total * 100) : 0) });
    } catch (error) {
        if (axios.isCancel(error)) throw error;
        throw new Error("Tải video lên kho lưu trữ thất bại. Kiểm tra mạng và thử lại.");
    }
    return (await apiClient.post<UserHighlight>(`/api/users/me/highlights/${data.highlight.id}/start`, null, { signal })).data;
}
