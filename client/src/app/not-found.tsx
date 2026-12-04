import Link from "next/link";

// INT-66: Vietnamese 404 instead of Next's English default.
export default function NotFound() {
    return <main className="page-state" role="alert" style={{ minHeight: "60vh", flexDirection: "column", gap: 16 }}>
        <h1>Không tìm thấy trang</h1>
        <p>Đường dẫn không tồn tại hoặc nội dung đã bị gỡ.</p>
        <Link href="/feed" className="btn-primary">Về trang chủ</Link>
    </main>;
}
