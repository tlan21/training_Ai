import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import type { components, paths } from "@/api-types";
import { apiClient } from "@/lib/apiClient";
import { useAuthStore } from "@/stores/authStore";
// INT-72: machine subtitles below the transcript_quality bar (0.7, same as the CMS flag) stay hidden until editors fix them in the CMS.
export const MIN_TRANSCRIPT_QUALITY = 0.7;
export function readableSegments(subs?: components["schemas"]["Subtitles"]) {
    return (subs?.transcript_quality ?? 1) < MIN_TRANSCRIPT_QUALITY ? [] : subs?.segments ?? [];
}
export type RecommendationMode = components["schemas"]["FeedPage"]["recommendation_mode"];
export function recommendationLabel(mode?: RecommendationMode) {
    return mode === "personalized" ? "Dành cho bạn" : mode === "popularity" ? "Phổ biến" : mode === "fallback" ? "Phổ biến (dự phòng)" : "Đề xuất";
}
export type Clip = components["schemas"]["Clip"];
export type Video = components["schemas"]["Video"];
type HistoryPage = paths["/api/users/me/history"]["get"]["responses"][200]["content"]["application/json"];
type VideoPage = paths["/api/videos"]["get"]["responses"][200]["content"]["application/json"];
export type VisualResults = paths["/api/search/visual"]["post"]["responses"][200]["content"]["application/json"];
export type TextResults = paths["/api/search"]["get"]["responses"][200]["content"]["application/json"];
export function useCategories() {
    return useQuery({ queryKey: ["categories"], queryFn: async () => (await apiClient.get<components["schemas"]["Category"][]>("/api/categories")).data });
}
export function useClipPage(endpoint: "/api/feed" | "/api/users/me/likes" | "/api/users/me/saved", categoryId?: string) {
    const ready = useAuthStore(s => s.ready);
    return useInfiniteQuery({ queryKey: [endpoint, categoryId ?? ""], enabled: ready, initialPageParam: null as string | null,
        queryFn: async ({ pageParam }) => (await apiClient.get<components["schemas"]["ClipPage"] & Partial<components["schemas"]["FeedPage"]>>(endpoint, { params: { cursor: pageParam || undefined, limit: 10, category_id: categoryId || undefined } })).data,
        getNextPageParam: page => page.next_cursor || undefined });
}
export function useHistory() {
    const ready = useAuthStore(s => s.ready);
    return useInfiniteQuery({ queryKey: ["history"], enabled: ready, initialPageParam: null as string | null,
        queryFn: async ({ pageParam }) => (await apiClient.get<HistoryPage>("/api/users/me/history", { params: { cursor: pageParam || undefined, limit: 10 } })).data,
        getNextPageParam: page => page.next_cursor || undefined });
}
export function useVideos(categoryId: string, sort: "newest" | "trending") {
    const ready = useAuthStore(s => s.ready);
    return useInfiniteQuery({ queryKey: ["videos", categoryId, sort], enabled: ready, initialPageParam: null as string | null,
        queryFn: async ({ pageParam }) => (await apiClient.get<VideoPage>("/api/videos", { params: { category_id: categoryId || undefined, sort, cursor: pageParam || undefined, limit: 10 } })).data,
        getNextPageParam: page => page.next_cursor || undefined });
}
export function formatTime(seconds = 0) {
    const n = Math.floor(Number.isFinite(seconds) ? Math.max(0, seconds) : 0);
    return `${String(Math.floor(n / 60)).padStart(2, "0")}:${String(n % 60).padStart(2, "0")}`;
}
export function formatDate(date?: string) {
    return date ? new Date(date).toLocaleDateString("vi-VN") : "—";
}
type Interaction = paths["/api/interactions"]["post"]["requestBody"]["content"]["application/json"];
export function track(body: Interaction, keepalive = false) {
    const { user, accessToken } = useAuthStore.getState();
    if (user?.role !== "client" || !accessToken) return;
    // Capture this session's Bearer; a queued event must never acquire another user's token.
    void fetch(`${apiClient.defaults.baseURL}/api/interactions`, { method: "POST", credentials: "include", keepalive,
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${accessToken}` }, body: JSON.stringify(body) }).catch(() => {});
}
export async function shareVideo(videoId: string, clipId?: string) {
    const url = `${window.location.origin}/videos/${videoId}${clipId ? `?clip=${clipId}` : ""}`;
    if (navigator.share)
        await navigator.share({ title: "VidsAI", url });
    else
        await navigator.clipboard.writeText(url);
    track({ video_id: videoId, clip_id: clipId, interaction_type: "share" });
}
