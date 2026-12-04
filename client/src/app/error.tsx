"use client";
import Link from "next/link";

// INT-66: Vietnamese fallback for render errors instead of Next's English "Application error"; no error details shown.
export default function RouteError({ reset }: { error: Error; reset: () => void }) {
    return <main className="page-state state-error" role="alert" style={{ minHeight: "60vh", flexDirection: "column", gap: 16 }}>
        <h1>Đã xảy ra lỗi</h1>
        <p>Trang gặp sự cố khi hiển thị. Vui lòng thử lại.</p>
        <div style={{ display: "flex", gap: 12 }}>
            <button className="btn-primary" onClick={reset}>Thử lại</button>
            <Link href="/feed" className="btn-outline">Về trang chủ</Link>
        </div>
    </main>;
}
