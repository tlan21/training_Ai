import axios from "axios";
import type { InternalAxiosRequestConfig } from "axios";
import { useAuthStore } from "@/stores/authStore";
import type { components, paths } from "@/api-types";
export const apiClient = axios.create({ baseURL: process.env.NEXT_PUBLIC_API_BASE || "", withCredentials: true, timeout: 10_000 });
let refreshRequest: Promise<string> | null = null;
let logoutRequest: Promise<void> | null = null;
type SessionRequest = InternalAxiosRequestConfig & { _retry?: boolean; _sessionUser?: string | null };
apiClient.interceptors.request.use(async (cfg: SessionRequest) => {
    if (cfg.url === "/api/auth/login" || cfg.url === "/api/auth/register") {
        if (logoutRequest) await logoutRequest.catch(() => {});
        if (refreshRequest) await refreshRequest.catch(() => {});
    }
    const state = useAuthStore.getState();
    if (cfg._retry && cfg._sessionUser !== (state.user?.id ?? null)) throw new axios.CanceledError("Phiên đăng nhập đã thay đổi.");
    const token = state.accessToken;
    if (token)
        cfg.headers.Authorization = `Bearer ${token}`;
    cfg._sessionUser = state.user?.id ?? null;
    return cfg;
});
export function refreshSession() {
    if (logoutRequest) return Promise.reject(new Error("Phiên đăng nhập đã kết thúc."));
    if (!refreshRequest) {
        const previousToken = useAuthStore.getState().accessToken;
        const previousUser = useAuthStore.getState().user;
        refreshRequest = axios.post<paths["/api/auth/refresh"]["post"]["responses"][200]["content"]["application/json"]>(`${apiClient.defaults.baseURL}/api/auth/refresh`, {}, { withCredentials: true, timeout: 10_000 }).then(async ({ data }) => {
            if (!data.access_token)
                throw new Error("Phiên đăng nhập không hợp lệ.");
            if (useAuthStore.getState().accessToken !== previousToken) throw new Error("Phiên đăng nhập đã thay đổi.");
            if (previousUser?.id) {
                const { data: user } = await axios.get<components["schemas"]["UserMe"]>(`${apiClient.defaults.baseURL}/api/users/me`, { headers: { Authorization: `Bearer ${data.access_token}` }, withCredentials: true, timeout: 10_000 });
                if (user.id !== previousUser.id || useAuthStore.getState().accessToken !== previousToken) throw new Error("Phiên đăng nhập đã thay đổi.");
                if (!logoutRequest) useAuthStore.getState().setAuth({ accessToken: data.access_token, user });
                else useAuthStore.getState().setToken(data.access_token);
            } else useAuthStore.getState().setToken(data.access_token);
            return data.access_token;
        }).finally(() => { refreshRequest = null; });
    }
    return refreshRequest;
}
export function logoutSession() {
    if (!logoutRequest) {
        localStorage.setItem("client-signed-out", "1");
        const pendingRefresh = refreshRequest;
        logoutRequest = (async () => {
            try {
                if (pendingRefresh) await pendingRefresh.catch(() => {});
                await apiClient.post("/api/auth/logout");
            } finally {
                useAuthStore.getState().logout();
                logoutRequest = null;
            }
        })();
    }
    return logoutRequest;
}
apiClient.interceptors.response.use(r => r, async (err) => {
    const orig = err.config;
    const state = useAuthStore.getState();
    if (orig && err.response?.status === 401 && orig._retry && orig._sessionUser === (state.user?.id ?? null) && orig.headers.Authorization === `Bearer ${state.accessToken}`) state.logout();
    if (orig && err.response?.status === 401 && !orig._retry && !orig.url?.startsWith("/api/auth/")) {
        orig._retry = true;
        const previousToken = state.accessToken;
        if (!previousToken || orig._sessionUser !== (state.user?.id ?? null)) return Promise.reject(err);
        try {
            const token = orig.headers.Authorization !== `Bearer ${previousToken}` ? previousToken : await refreshSession();
            orig.headers.Authorization = `Bearer ${token}`;
            return apiClient(orig);
        }
        catch (error) {
            if (useAuthStore.getState().accessToken === previousToken) useAuthStore.getState().logout();
            return Promise.reject(error);
        }
    }
    return Promise.reject(err);
});
/** Friendly Vietnamese text per stable error code (infra/openapi.yaml Error.code). Server message text is never shown. */
const codeMessages: Record<string, string> = {
    VALIDATION_ERROR: "Thông tin nhập chưa hợp lệ. Vui lòng kiểm tra lại.",
    INVALID_IMAGE: "Ảnh không hợp lệ. Hãy chọn ảnh JPG, PNG hoặc WebP dưới 5 MB.",
    TRANSCRIPT_INSUFFICIENT: "Phụ đề chưa đủ lời thoại tiếng Việt để tạo tóm tắt.",
    INVALID_CURRENT_PASSWORD: "Mật khẩu hiện tại không đúng.",
    UNAUTHORIZED: "Bạn cần đăng nhập để tiếp tục.",
    INVALID_CREDENTIALS: "Email hoặc mật khẩu không đúng.",
    SESSION_EXPIRED: "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.",
    INVALID_RESET_TOKEN: "Mã khôi phục không hợp lệ hoặc đã được sử dụng.",
    RESET_TOKEN_EXPIRED: "Mã khôi phục đã hết hạn. Vui lòng yêu cầu mã mới.",
    FORBIDDEN: "Bạn không có quyền thực hiện thao tác này.",
    CLIENT_ONLY: "Tính năng này chỉ dành cho tài khoản người xem.",
    NOT_FOUND: "Không tìm thấy nội dung bạn yêu cầu.",
    VIDEO_NOT_FOUND: "Không tìm thấy video.",
    CLIP_NOT_FOUND: "Không tìm thấy clip.",
    USER_NOT_FOUND: "Không tìm thấy tài khoản.",
    CATEGORY_NOT_FOUND: "Không tìm thấy chủ đề.",
    LIST_NOT_FOUND: "Không tìm thấy danh sách.",
    EMAIL_TAKEN: "Email này đã được sử dụng.",
    USERNAME_TAKEN: "Tên người dùng này đã được sử dụng.",
    VIDEO_NOT_PROCESSED: "Video chưa xử lý xong. Vui lòng thử lại sau.",
    CLIP_NOT_READY: "Clip chưa sẵn sàng để phát.",
    LIST_NAME_TAKEN: "Bạn đã có danh sách trùng tên.",
    LIST_LIMIT: "Bạn đã đạt số danh sách tối đa (50 danh sách).",
    LIST_FULL: "Danh sách này đã đầy (tối đa 500 clip).",
    PAYLOAD_TOO_LARGE: "Tệp quá lớn.",
    AI_UNAVAILABLE: "Tính năng AI tạm thời chưa sẵn sàng. Vui lòng thử lại sau.",
    SERVICE_UNAVAILABLE: "Hệ thống đang bận. Vui lòng thử lại sau ít phút.",
    STORAGE_UNAVAILABLE: "Không tải được video lúc này. Vui lòng thử lại sau.",
    VIDEO_UNSUPPORTED: "Hãy chọn một tệp video (MP4, MOV, WebM…).",
    HIGHLIGHT_NOT_FOUND: "Không tìm thấy highlight này. Có thể nó đã bị xóa hoặc hết hạn.",
    HIGHLIGHT_PROCESSING: "Video đang được xử lý, chờ xong rồi mới xóa được.",
    HIGHLIGHT_QUOTA_EXCEEDED: "Bạn đã tạo 3 highlight trong 24 giờ qua. Hãy thử lại sau.",
    HIGHLIGHT_QUEUE_FULL: "Hệ thống đang xử lý nhiều video. Vui lòng thử lại sau ít phút.",
    UPLOAD_MISSING: "Video chưa được tải lên xong. Vui lòng thử lại.",
};
const statusMessages: Record<number, string> = {
    400: codeMessages.VALIDATION_ERROR,
    401: "Phiên đăng nhập không hợp lệ. Vui lòng đăng nhập lại.",
    403: codeMessages.FORBIDDEN,
    404: codeMessages.NOT_FOUND,
    409: "Thao tác không thực hiện được do trạng thái hiện tại. Vui lòng tải lại và thử lại.",
    413: codeMessages.PAYLOAD_TOO_LARGE,
    422: codeMessages.VALIDATION_ERROR,
    429: "Bạn thao tác quá nhanh. Vui lòng thử lại sau giây lát.",
};
/**
 * Friendly Vietnamese message for any error. `overrides` maps an error code (or an HTTP status as string, e.g. "404")
 * to wording for the calling screen; it wins over the shared table.
 */
export function errorMessage(error: unknown, overrides: Record<string, string> = {}) {
    if (axios.isCancel(error)) return "Yêu cầu đã bị hủy. Vui lòng thử lại.";
    if (axios.isAxiosError<components["schemas"]["Error"]>(error)) {
        const status = error.response?.status;
        if (!status) return error.code === "ECONNABORTED" || error.code === "ETIMEDOUT" ? "Máy chủ phản hồi quá lâu. Vui lòng thử lại." : "Không kết nối được máy chủ. Kiểm tra mạng và thử lại.";
        const code = error.response?.data?.error?.code ?? "";
        return overrides[code] || codeMessages[code] || overrides[String(status)] || statusMessages[status] || (status >= 500 ? "Hệ thống đang bận, vui lòng thử lại sau." : "Không thể thực hiện yêu cầu. Vui lòng thử lại.");
    }
    // ponytail: errors thrown in this app carry Vietnamese text; anything else (TypeError, English runtime text) gets the generic line.
    return error instanceof Error && /[À-ỹ]/.test(error.message) ? error.message : "Không thể thực hiện yêu cầu. Vui lòng thử lại.";
}
