/* ATWI trung bình theo 03 nhóm — CHỈ một cột, không gì khác.
 *
 * Người dùng yêu cầu 28/12/2026: "Đơn giản chỉ có cột ATWI TB, theo 03 nhóm:
 * Nhóm A: Các sân bay địa phương. Nhóm B: APP, Nhóm C: Các phân khu ACC, có
 * thanh bar rõ (không đưa thông tin khác vào) chỉ ATWI TB thôi."
 *
 * => KHÔNG thêm p95, đỉnh, số chuyến, mức tải, vạch ngưỡng hay cột nào khác.
 * Mỗi lần ai đó muốn "thêm một cột nhỏ nữa" thì đọc lại câu trên.
 *
 * Đây là BẢN WEB của `FTS Server/tools/ve_bieu_do_atwi_3nhom.py`. Hai bên phải
 * ra cùng con số và cùng cách chia nhóm — `tests/test_atwi_3nhom_web.py` khoá
 * điều đó. Sửa một bên thì sửa cả hai.
 *
 * MỖI NHÓM MỘT THANG ĐO. Dùng chung thang tới 47 % thì cả nhóm A (0,08–2,12 %)
 * thành những vạch mờ không đọc được — đo được bằng cách vẽ ra rồi mở ảnh xem.
 * Đổi lại thanh 2,12 % của Liên Khương dài bằng thanh 40,37 % của Phân khu 4
 * ACC Hà Nội, nên thang đo được ghi ngay trên tiêu đề từng nhóm. */
import React from 'react';
import { Panel } from '../../../components/ui';
import { useI18n } from '../../../i18n';
import type { AtwiAssessment, AtwiAssessmentUnit } from '../../../types/atwi';
import { soVn, tenHienThi } from './atwiAssessment';

type MaNhom = 'A' | 'B' | 'C';

interface Props {
  data: AtwiAssessment;
}

/** Chia đơn vị vào ba nhóm — PHẢI khớp `phan_nhom()` của bộ vẽ Python.
 *
 *  Nhóm A là các dòng `san_bay` KHÔNG có nhánh APP. Sáu sân lớn có tách
 *  TWR/APP nằm ở nhóm B theo nhánh tiếp cận; để dòng gộp của chúng ở nhóm A
 *  nữa thì cộng trùng với chính nhánh của nó. */
export const chiaBaNhom = (
  ds: AtwiAssessmentUnit[],
): Record<MaNhom, AtwiAssessmentUnit[]> => {
  const coApp = new Set(
    ds.filter(u => u.loai === 'san_bay_app').map(u => u.ma.split('-')[0]),
  );
  const g: Record<MaNhom, AtwiAssessmentUnit[]> = { A: [], B: [], C: [] };
  for (const u of ds) {
    if (u.mean === null || u.mean === undefined) continue;
    if (u.loai === 'san_bay' && !coApp.has(u.ma)) g.A.push(u);
    else if (u.loai === 'san_bay_app') g.B.push(u);
    else if (u.loai === 'acc_phan_khu') g.C.push(u);
  }
  for (const k of ['A', 'B', 'C'] as MaNhom[]) {
    g[k].sort((a, b) => (b.mean ?? 0) - (a.mean ?? 0));
  }
  return g;
};

export const AtwiThreeGroups: React.FC<Props> = ({ data }) => {
  const { t } = useI18n();
  const tf = (key: string, vars: Record<string, string | number>): string =>
    Object.entries(vars).reduce((s, [k, v]) => s.split(`{${k}}`).join(String(v)), t(key));

  const g = chiaBaNhom(data.don_vi);

  const veNhom = (k: MaNhom) => {
    const ds = g[k];
    if (!ds.length) return null;
    // Trần = giá trị lớn nhất của CHÍNH nhóm, chừa 16 % để nhãn số không đè
    // ra ngoài khung — cùng hệ số với bản Python.
    const tran = Math.max(...ds.map(u => u.mean ?? 0)) * 1.16;
    return (
      <section key={k} className="atwi-3n__nhom">
        <h3 className={`atwi-3n__tieude atwi-3n__tieude--${k.toLowerCase()}`}>
          {t(`atwi.as.g3.nhom${k}`)}
          <span className="atwi-3n__thang">
            {tf('atwi.as.g3.scale', { max: soVn(tran, 2) })}
          </span>
        </h3>
        <ul className="atwi-3n__ds">
          {ds.map(u => (
            <li key={u.ma} className="atwi-3n__hang">
              <span className="atwi-3n__ten" title={u.ten ?? u.ma}>
                {tenHienThi(u)}
              </span>
              {/* Con so nam NGAY SAU thanh, khong phai o cot phai co dinh.
                  Nguoi dung yeu cau 28/12/2026 — va cach nay giong ban PNG/Word.
                  Thanh chiem dung ti le cua no trong `__ray`, con so la phan tu
                  ke tiep nen tu truot theo do dai thanh. */}
              <span className="atwi-3n__ray">
                <span
                  className={`atwi-3n__thanh atwi-3n__thanh--${k.toLowerCase()}`}
                  style={{ width: `${Math.max(0.6, ((u.mean ?? 0) / tran) * 100)}%` }}
                  role="img"
                  aria-label={`${tenHienThi(u)}: ${soVn(u.mean, 2)}%`}
                />
                <span className={`atwi-3n__so atwi-3n__so--${k.toLowerCase()}`}>
                  {soVn(u.mean, 2)}
                </span>
              </span>
            </li>
          ))}
        </ul>
      </section>
    );
  };

  return (
    <Panel
      title={t('atwi.as.g3.title')}
      subtitle={t('atwi.as.g3.subtitle')}
      icon="fa-chart-column"
      footer={(
        <div className="atwi-as__notes">
          {/* Nói rõ cái gì KHÔNG có trong hình. Cơ sở biến mất im lặng là kiểu
              hỏng khó phát hiện nhất — nguyên tắc dùng xuyên suốt bộ báo cáo. */}
          <p className="u-muted u-sm">
            {tf('atwi.as.g3.scopeNote', {
              a: g.A.length, b: g.B.length, c: g.C.length,
            })}
          </p>
          <p className="u-muted u-sm">{t('atwi.as.g3.scaleNote')}</p>
        </div>
      )}
    >
      <div className="atwi-3n">{(['A', 'B', 'C'] as MaNhom[]).map(veNhom)}</div>
    </Panel>
  );
};

export default AtwiThreeGroups;
