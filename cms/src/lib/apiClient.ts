import axios from "axios";
import { useAuthStore } from "../stores/authStore";
import type { components, paths } from "../api-types";

// INT-66: the UI shows a Vietnamese sentence chosen from the stable error code (infra/openapi.yaml Error.code),
// never the server's error.message or axios' English text.
const CODE_MESSAGES: Record<string, string> = {
  VALIDATION_ERROR: "Thông tin nhập chưa hợp lệ. Vui lòng kiểm tra lại.",
  INVALID_IMAGE: "Ảnh không hợp lệ. Hãy chọn ảnh JPEG, PNG hoặc WebP dưới 5 MB.",
  TRANSCRIPT_INSUFFICIENT: "Phụ đề chưa đủ lời thoại tiếng Việt để tạo tóm tắt.",
  NO_AI_HIGHLIGHTS: "Video chưa có đoạn highlight AI phù hợp.",
  SUMMARY_UNAVAILABLE: "AI chưa tạo được tóm tắt đủ tin cậy cho video này. Bạn có thể tự viết tóm tắt.",
  MOMENTS_UNCONFIRMED: "Còn mốc chưa xác nhận nhãn. Chọn nhãn hoặc bỏ mốc trước khi duyệt.",
  SUMMARY_CHANGED: "Bản nháp vừa thay đổi. Tải lại và kiểm tra trước khi duyệt.",
  INVALID_CURRENT_PASSWORD: "Mật khẩu hiện tại không đúng.",
  UNAUTHORIZED: "Bạn cần đăng nhập để tiếp tục.",
  INVALID_CREDENTIALS: "Email hoặc mật khẩu không đúng.",
  SESSION_EXPIRED: "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.",
  INVALID_RESET_TOKEN: "Mã đặt lại mật khẩu không hợp lệ.",
  RESET_TOKEN_EXPIRED: "Mã đặt lại mật khẩu đã hết hạn. Vui lòng yêu cầu mã mới.",
  FORBIDDEN: "Bạn không có quyền thực hiện thao tác này.",
  ADMIN_ONLY: "Chỉ quản trị viên được thay đổi mục này.",
  CLIENT_ONLY: "Tính năng này chỉ dành cho tài khoản người xem.",
  NOT_FOUND: "Không tìm thấy nội dung bạn yêu cầu.",
  VIDEO_NOT_FOUND: "Không tìm thấy video.",
  CLIP_NOT_FOUND: "Không tìm thấy clip.",
  JOB_NOT_FOUND: "Không tìm thấy tác vụ xử lý.",
  USER_NOT_FOUND: "Không tìm thấy tài khoản.",
  CATEGORY_NOT_FOUND: "Không tìm thấy danh mục.",
  LIST_NOT_FOUND: "Không tìm thấy danh sách.",
  EMAIL_TAKEN: "Email này đã được sử dụng.",
  USERNAME_TAKEN: "Tên người dùng này đã được sử dụng.",
  CATEGORY_NAME_TAKEN: "Tên danh mục đã tồn tại.",
  CATEGORY_IN_USE: "Danh mục đang được sử dụng nên chưa thể xóa.",
  VIDEO_NOT_PROCESSED: "Video chưa xử lý xong. Vui lòng thử lại sau.",
  VIDEO_DELETED: "Video đã bị xóa nên không thể xử lý lại.",
  JOB_ACTIVE: "Video đang được xử lý. Vui lòng chờ xong rồi xóa.",
  JOB_FINISHED: "Tác vụ đã kết thúc nên không thể hủy.",
  JOB_NOT_RETRYABLE: "Chỉ có thể chạy lại tác vụ bị lỗi.",
  JOB_NOT_CANCELABLE: "Chỉ có thể hủy tác vụ đang chờ hoặc đang chạy.",
  CLIP_PROCESSING: "Clip đang được xử lý. Vui lòng chờ xong rồi thử lại.",
  CLIP_NOT_READY: "Clip chưa sẵn sàng để xuất bản.",
  SELF_PASSWORD_RESET: "Hãy đổi mật khẩu của bạn trong mục Bảo mật.",
  LIST_NAME_TAKEN: "Bạn đã có danh sách trùng tên.",
  LIST_LIMIT: "Bạn đã đạt số danh sách tối đa.",
  LIST_FULL: "Danh sách này đã đầy.",
  CONFLICT: "Thao tác không thực hiện được do trạng thái hiện tại. Vui lòng tải lại và thử lại.",
  PAYLOAD_TOO_LARGE: "Tệp quá lớn. Dung lượng tối đa là 2 GB.",
  INTERNAL: "Đã có lỗi xảy ra. Vui lòng thử lại sau.",
  SPEC_ERROR: "Đã có lỗi xảy ra. Vui lòng thử lại sau.",
  AI_UNAVAILABLE: "Tính năng AI tạm thời chưa sẵn sàng. Vui lòng thử lại sau.",
  SERVICE_UNAVAILABLE: "Hệ thống đang bận. Vui lòng thử lại sau ít phút.",
  STORAGE_UNAVAILABLE: "Không tải được video lúc này. Vui lòng thử lại sau.",
};

function statusMessage(status: number): string {
  if (status === 400 || status === 422) return CODE_MESSAGES.VALIDATION_ERROR;
  if (status === 401) return CODE_MESSAGES.SESSION_EXPIRED;
  if (status === 403) return CODE_MESSAGES.FORBIDDEN;
  if (status === 404) return CODE_MESSAGES.NOT_FOUND;
  if (status === 409) return CODE_MESSAGES.CONFLICT;
  if (status === 413) return CODE_MESSAGES.PAYLOAD_TOO_LARGE;
  if (status === 429) return "Bạn thao tác quá nhanh. Vui lòng thử lại sau ít phút.";
  if (status >= 500) return "Hệ thống đang bận, vui lòng thử lại sau.";
  return "Không thực hiện được thao tác.";
}

/** Friendly Vietnamese message for any error; `overrides` lets a screen reword specific codes. */
export function errorMessage(error: unknown, overrides?: Record<string, string>): string {
  if (axios.isAxiosError<components["schemas"]["Error"]>(error)) {
    if (!error.response) {
      if (error.code === "ECONNABORTED" || error.code === "ETIMEDOUT") return "Máy chủ phản hồi quá lâu. Vui lòng thử lại.";
      if (error.code === "ERR_CANCELED") return "Đã hủy thao tác.";
      return "Không kết nối được máy chủ. Kiểm tra mạng và thử lại.";
    }
    const code = error.response.data?.error?.code;
    return (code && (overrides?.[code] ?? CODE_MESSAGES[code])) || statusMessage(error.response.status);
  }
  // ponytail: the app's own throws carry Vietnamese text; anything else (TypeError, English runtime text) gets the generic line.
  return error instanceof Error && /[À-ỹ]/.test(error.message) ? error.message : "Không thực hiện được thao tác.";
}

// INT-63: the CMS session lives in its own cookie (cms_refresh). Cookies ignore ports, so without this header the CMS
// and the Client on one host shared one refresh cookie and logged each other in/out.
const APP_HEADER = { "X-App": "cms" } as const;

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || "",
  withCredentials: true,
  headers: APP_HEADER,
});

apiClient.interceptors.request.use((cfg) => {
  const tok = useAuthStore.getState().accessToken;
  if (tok) cfg.headers.Authorization = `Bearer ${tok}`;
  return cfg;
});

let refreshRequest: Promise<string> | null = null;
let logoutRequest: Promise<void> | null = null;

export function refreshSession() {
  if (logoutRequest) return Promise.reject(new Error("Phiên đăng nhập đã kết thúc."));
  if (!refreshRequest) {
    const previousToken = useAuthStore.getState().accessToken;
    refreshRequest = axios.post<paths["/api/auth/refresh"]["post"]["responses"][200]["content"]["application/json"]>(
      `${apiClient.defaults.baseURL}/api/auth/refresh`, {}, { withCredentials: true, timeout: 10_000, headers: APP_HEADER },
    ).then(({ data }) => {
      if (!data.access_token) throw new Error("Phiên đăng nhập không hợp lệ.");
      if (useAuthStore.getState().accessToken !== previousToken) throw new Error("Phiên đăng nhập đã thay đổi.");
      useAuthStore.getState().setToken(data.access_token);
      return data.access_token;
    }).finally(() => { refreshRequest = null; });
  }
  return refreshRequest;
}

export function logoutSession() {
  if (!logoutRequest) {
    localStorage.setItem("cms-signed-out", "1");
    const pendingRefresh = refreshRequest;
    logoutRequest = (async () => {
      try {
        if (pendingRefresh) await pendingRefresh.catch(() => {});
        await apiClient.post("/api/auth/logout", {}, { timeout: 10_000 });
      } finally {
        useAuthStore.getState().logout();
        logoutRequest = null;
      }
    })();
  }
  return logoutRequest;
}

export async function loginSession(credentials: paths["/api/auth/login"]["post"]["requestBody"]["content"]["application/json"]) {
  if (logoutRequest) await logoutRequest.catch(() => {});
  if (refreshRequest) await refreshRequest.catch(() => {});
  const { data } = await apiClient.post<components["schemas"]["AuthResponse"]>("/api/auth/login", credentials, { timeout: 10_000 });
  if (!data.access_token || !data.user?.id || !data.user.role) throw new Error("Phản hồi đăng nhập không hợp lệ.");
  if (data.user.role !== "admin" && data.user.role !== "editor") {
    await apiClient.post("/api/auth/logout", {}, { headers: { Authorization: `Bearer ${data.access_token}` }, timeout: 10_000 }).catch(() => {});
    throw new Error("Tài khoản này không có quyền truy cập CMS.");
  }
  return { access_token: data.access_token, user: data.user };
}

apiClient.interceptors.response.use(
  (r) => r,
  async (err) => {
    const orig = err.config;
    if (err.response?.status === 401 && orig?._retry && orig.headers.Authorization === `Bearer ${useAuthStore.getState().accessToken}`) {
      useAuthStore.getState().logout();
    }
    if (err.response?.status === 401 && orig && !orig._retry && !orig.url?.startsWith("/api/auth/")) {
      orig._retry = true;
      const previousToken = useAuthStore.getState().accessToken;
      if (!previousToken) return Promise.reject(err);
      try {
        const token = previousToken && orig.headers.Authorization !== `Bearer ${previousToken}`
          ? previousToken : await refreshSession();
        orig.headers.Authorization = `Bearer ${token}`;
        return apiClient(orig);
      } catch (e) {
        if (useAuthStore.getState().accessToken === previousToken) useAuthStore.getState().logout();
        return Promise.reject(e);
      }
    }
    // unwrap error envelope
    const data = err.response?.data;
    if (data?.error) err.apiError = data.error;
    return Promise.reject(err);
  },
);
