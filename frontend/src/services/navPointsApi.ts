/* Tra cứu điểm dẫn đường: sân bay, lộ điểm đường bay, điểm phương thức, đài.
 *
 * Gọi `/api/navpoints/search` — xem `WebATM/server/navpoints_api.py` để biết
 * ba nguồn dữ liệu và vì sao đài dẫn đường lấy từ KMZ chứ không từ AIXM. */

export type LoaiDiem = 'san_bay' | 'lo_diem' | 'diem_phuong_thuc' | 'dai_dan_duong';

export interface NavPoint {
    ten: string;
    ten_day_du: string;
    lat: number | null;
    lon: number | null;
    loai: LoaiDiem[];
    /** Sân bay nào tham chiếu điểm này (với điểm phương thức), hoặc tên đầy
     *  đủ của đài dẫn đường. Rỗng với lộ điểm en-route thuần. */
    thuoc: string[];
    /** `false` khi biết tên nhưng KHÔNG biết vị trí — giao diện phải báo rõ
     *  thay vì lặng lẽ bỏ qua hoặc nhảy về (0, 0). */
    co_toa_do: boolean;
}

interface KetQua {
    q: string;
    tong?: number;
    ket_qua: NavPoint[];
    thong_bao?: string;
}

export const navPointsApi = {
    /** Trả về tối đa 50 điểm, đã xếp theo độ khớp (khớp đúng tên lên đầu). */
    search: async (q: string): Promise<NavPoint[]> => {
        const res = await fetch(`/api/navpoints/search?q=${encodeURIComponent(q)}`);
        if (!res.ok) {
            const d = await res.json().catch(() => ({} as { error?: string }));
            throw new Error(d.error || `HTTP ${res.status}`);
        }
        const d = (await res.json()) as KetQua;
        return d.ket_qua ?? [];
    },
};
